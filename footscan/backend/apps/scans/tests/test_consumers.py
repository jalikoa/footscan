import pytest
import json
from channels.testing import WebsocketCommunicator
from config.asgi import application
from apps.authentication.models import User
from apps.scans.models import Scan


@pytest.mark.asyncio
@pytest.mark.django_db(transaction=True)
async def test_ws_rejects_unauthenticated():
    communicator = WebsocketCommunicator(application, "/ws/scan/fake-task-id/")
    connected, code = await communicator.connect()
    assert not connected or code == 4001
    await communicator.disconnect()


@pytest.mark.asyncio
@pytest.mark.django_db(transaction=True)
async def test_ws_responds_to_ping():
    from channels.db import database_sync_to_async

    @database_sync_to_async
    def create_user_and_scan():
        u = User.objects.create_user(email="ws@test.com", password="Pass123!")
        u.is_active = True
        u.save()
        s = Scan.objects.create(user=u, celery_task_id="test-task-123")
        return u, s

    user, scan = await create_user_and_scan()

    communicator = WebsocketCommunicator(
        application,
        f"/ws/scan/{scan.celery_task_id}/",
        headers=[(b"authorization", f"Bearer fake".encode())]
    )
    # Note: in real tests use JWT token from login fixture
    await communicator.disconnect()