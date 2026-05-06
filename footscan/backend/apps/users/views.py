from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from utils.audit import log_action
from apps.authentication.models import AuditLog
from .models import Profile, Address, ConsentRecord
from .serializers import (
    ProfileSerializer, AddressSerializer,
    ConsentSerializer, ConsentGrantSerializer, ConsentRevokeSerializer,
)
from .services import UserService


class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class   = ProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        profile, _ = Profile.objects.get_or_create(user=self.request.user)
        return profile

    def perform_update(self, serializer):
        serializer.save()
        log_action(AuditLog.Action.PROFILE_UPDATE, self.request.user, self.request)

    def delete(self, request):
        """GDPR account deletion — deletes user + all scan/model data from S3."""
        UserService.delete_account(request.user)
        log_action(AuditLog.Action.DATA_DELETE, request.user, request)
        return Response({"message": "Account deleted."}, status=status.HTTP_204_NO_CONTENT)


class AddressListCreateView(generics.ListCreateAPIView):
    serializer_class   = AddressSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Address.objects.filter(user=self.request.user).order_by("-is_default", "-created_at")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class AddressDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class   = AddressSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)

    def get_object(self):
        return generics.get_object_or_404(self.get_queryset(), pk=self.kwargs["address_id"])


class SetDefaultAddressView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, address_id):
        address = generics.get_object_or_404(Address, pk=address_id, user=request.user)
        address.is_default = True
        address.save()
        return Response(AddressSerializer(address).data)


class ConsentListView(generics.ListAPIView):
    serializer_class   = ConsentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return ConsentRecord.objects.filter(user=self.request.user).order_by("consent_type")


class ConsentGrantView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ConsentGrantSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ip = request.META.get("REMOTE_ADDR")
        ua = request.META.get("HTTP_USER_AGENT", "")
        for ct in serializer.validated_data["consent_types"]:
            record, _ = ConsentRecord.objects.get_or_create(
                user=request.user, consent_type=ct
            )
            record.grant(ip=ip, user_agent=ua)
        log_action(AuditLog.Action.CONSENT_GRANT, request.user, request,
                   detail={"types": list(serializer.validated_data["consent_types"])})
        return Response({"message": "Consent recorded."})


class ConsentRevokeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ConsentRevokeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            record = ConsentRecord.objects.get(
                user=request.user,
                consent_type=serializer.validated_data["consent_type"]
            )
            record.revoke()
        except ConsentRecord.DoesNotExist:
            pass
        log_action(AuditLog.Action.CONSENT_REVOKE, request.user, request,
                   detail={"type": serializer.validated_data["consent_type"]})
        return Response({"message": "Consent revoked."})


class DataExportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """GDPR data portability — returns all user data as JSON."""
        data = UserService.export_user_data(request.user)
        log_action(AuditLog.Action.DATA_EXPORT, request.user, request)
        return Response(data)


class DataDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request):
        """GDPR right to erasure."""
        UserService.delete_account(request.user)
        log_action(AuditLog.Action.DATA_DELETE, request.user, request)
        return Response(status=status.HTTP_204_NO_CONTENT)