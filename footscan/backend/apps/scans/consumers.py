"""
FootScan — WebSocket Consumer
Real-time scan processing progress updates.
Client connects immediately after initiating scan,
receives live events as Celery worker progresses.
"""
import json
import logging
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser

logger = logging.getLogger(__name__)


class ScanProgressConsumer(AsyncWebsocketConsumer):
    """
    WebSocket: ws://host/ws/scan/{task_id}/

    Events sent to client:
      { "type": "progress", "status": "calibrating",     "progress": 20 }
      { "type": "progress", "status": "point_cloud",     "progress": 35 }
      { "type": "progress", "status": "classifying",     "progress": 50 }
      { "type": "progress", "status": "morphing_mesh",   "progress": 70 }
      { "type": "progress", "status": "generating_preview", "progress": 85 }
      { "type": "progress", "status": "complete",        "progress": 100,
        "preview_url": "...", "model_id": "...", "measurements": {...} }
      { "type": "error",    "message": "..." }
    """

    async def connect(self):
        self.task_id   = self.scope["url_route"]["kwargs"]["task_id"]
        self.group_name = f"scan_{self.task_id}"
        user = self.scope.get("user", AnonymousUser())

        # Reject unauthenticated connections
        if not user or isinstance(user, AnonymousUser) or not user.is_authenticated:
            await self.close(code=4001)
            return

        # Verify this task belongs to this user
        scan_belongs = await self._verify_scan_ownership(user, self.task_id)
        if not scan_belongs:
            await self.close(code=4003)
            return

        # Join the task group
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

        # Send last known state immediately (handles reconnections)
        last_state = await self._get_last_state()
        if last_state:
            await self.send(text_data=json.dumps(last_state))

        logger.info(f"WS connected: task={self.task_id} user={user.id}")

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)
        logger.info(f"WS disconnected: task={self.task_id} code={close_code}")

    # Client messages — we mostly just receive pings
    async def receive(self, text_data=None, bytes_data=None):
        try:
            data = json.loads(text_data or "{}")
            if data.get("type") == "ping":
                await self.send(text_data=json.dumps({"type": "pong"}))
        except json.JSONDecodeError:
            pass

    # ── Channel layer event handlers ────────────────────────
    async def scan_progress(self, event):
        """Receives events pushed by Celery worker via channel layer."""
        await self.send(text_data=json.dumps({
            "type":     "progress",
            "status":   event.get("status"),
            "progress": event.get("progress"),
            **{k: v for k, v in event.items()
               if k not in ("type", "status", "progress")},
        }))

    async def scan_error(self, event):
        await self.send(text_data=json.dumps({
            "type":    "error",
            "message": event.get("message", "Processing failed. Please retry."),
        }))

    # ── Helpers ─────────────────────────────────────────────
    @database_sync_to_async
    def _verify_scan_ownership(self, user, task_id: str) -> bool:
        from apps.scans.models import Scan
        return Scan.objects.filter(
            celery_task_id=task_id,
            user=user
        ).exists()

    @database_sync_to_async
    def _get_last_state(self):
        """Fetch last progress from Redis cache for reconnecting clients."""
        from django.core.cache import cache
        return cache.get(f"scan_progress:{self.task_id}")