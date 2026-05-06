from django.conf import settings
from django.core.cache import cache
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from utils.storage import SecureStorage
from utils.audit import log_action
from apps.authentication.models import AuditLog
from workers.scan_tasks import process_foot_scan
from .models import Scan, ScanImage
from .serializers import ScanSerializer, UploadURLSerializer
from .services import ScanService


class ScanListView(generics.ListAPIView):
    serializer_class   = ScanSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Scan.objects.filter(user=self.request.user).prefetch_related("images").order_by("-created_at")


class InitiateScanView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # Enforce max concurrent scans
        active = Scan.objects.filter(
            user=request.user,
            status__in=[Scan.Status.QUEUED, Scan.Status.PROCESSING, Scan.Status.UPLOADING]
        ).count()
        if active >= settings.MAX_CONCURRENT_SCANS:
            return Response(
                {"error": {"code": "rate_limited",
                           "message": f"Max {settings.MAX_CONCURRENT_SCANS} concurrent scans allowed."}},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        scan = Scan.objects.create(user=request.user, status=Scan.Status.UPLOADING)
        log_action(AuditLog.Action.SCAN_UPLOAD, request.user, request, detail={"scan_id": str(scan.id)})
        return Response({
            "scan_id": str(scan.id),
            "ws_url":  f"/ws/scan/{scan.id}/",
            "required_angles": ScanImage.REQUIRED_ANGLES,
        }, status=status.HTTP_201_CREATED)


class ScanDetailView(generics.RetrieveDestroyAPIView):
    serializer_class   = ScanSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Scan.objects.filter(user=self.request.user).prefetch_related("images")

    def get_object(self):
        return generics.get_object_or_404(self.get_queryset(), pk=self.kwargs["scan_id"])


class CancelScanView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, scan_id):
        scan = generics.get_object_or_404(Scan, pk=scan_id, user=request.user)
        if scan.status in [Scan.Status.COMPLETED, Scan.Status.CANCELLED]:
            return Response({"error": {"message": "Cannot cancel this scan."}},
                            status=status.HTTP_400_BAD_REQUEST)
        scan.status = Scan.Status.CANCELLED
        scan.save(update_fields=["status", "updated_at"])
        return Response({"message": "Scan cancelled."})


class GetUploadURLView(APIView):
    """
    Returns a presigned S3 PUT URL.
    Client uploads image DIRECTLY to S3 — Django never handles file bytes.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, scan_id):
        scan = generics.get_object_or_404(Scan, pk=scan_id, user=request.user)
        if scan.status == Scan.Status.CANCELLED:
            return Response({"error": {"message": "Scan is cancelled."}},
                            status=status.HTTP_400_BAD_REQUEST)

        serializer = UploadURLSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        angle = serializer.validated_data["angle"]

        storage = SecureStorage()
        result  = storage.generate_upload_url(str(request.user.id), str(scan_id), angle)

        # Track image record
        ScanImage.objects.update_or_create(
            scan=scan, angle=angle,
            defaults={"s3_key": result["key"], "is_verified": False}
        )
        return Response(result)


class ConfirmUploadView(APIView):
    """
    Called after all images are uploaded to S3.
    Verifies each image (ClamAV + MIME), then fires Celery task.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, scan_id):
        scan = generics.get_object_or_404(Scan, pk=scan_id, user=request.user)

        verified_count = ScanService.verify_scan_images(scan)
        if verified_count < len(ScanImage.REQUIRED_ANGLES):
            return Response(
                {"error": {"code": "insufficient_images",
                           "message": f"Need {len(ScanImage.REQUIRED_ANGLES)} verified images, got {verified_count}."}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        scan.status = Scan.Status.QUEUED
        scan.save(update_fields=["status", "updated_at"])

        task = process_foot_scan.delay(str(scan.id))

        scan.celery_task_id = task.id
        scan.save(update_fields=["celery_task_id"])

        return Response({
            "message": "Processing started.",
            "task_id": task.id,
            "ws_url":  f"/ws/scan/{task.id}/",
        }, status=status.HTTP_202_ACCEPTED)


class ScanStatusView(APIView):
    """
    Fallback REST endpoint for reconnecting WebSocket clients.
    Returns last known progress from Redis cache, or DB status.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, scan_id):
        scan = generics.get_object_or_404(Scan, pk=scan_id, user=request.user)
        cached = cache.get(f"scan_progress:{scan.celery_task_id}")
        if cached:
            return Response(cached)
        return Response({"status": scan.status, "progress": None})