from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from utils.storage import SecureStorage
from .models import FootModel, Customization
from .serializers import FootModelSerializer, CustomizationSerializer


class FootModelListView(generics.ListAPIView):
    serializer_class   = FootModelSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return FootModel.objects.filter(user=self.request.user).select_related("measurement").order_by("-created_at")


class FootModelDetailView(generics.RetrieveDestroyAPIView):
    serializer_class   = FootModelSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return generics.get_object_or_404(FootModel, pk=self.kwargs["model_id"], user=self.request.user)


class PreviewURLView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, model_id):
        model = generics.get_object_or_404(FootModel, pk=model_id, user=request.user)
        if not model.preview_glb_key:
            return Response({"error": {"message": "Preview not yet generated."}},
                            status=status.HTTP_404_NOT_FOUND)
        url = SecureStorage().generate_preview_url(str(model_id), str(request.user.id))
        return Response({"preview_url": url, "expires_in": 300})


class STLURLView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, model_id):
        model = generics.get_object_or_404(FootModel, pk=model_id, user=request.user)
        from utils.audit import log_action
        from apps.authentication.models import AuditLog
        log_action(AuditLog.Action.STL_DOWNLOAD, request.user, request, detail={"model_id": str(model_id)})
        url = SecureStorage().generate_stl_url(str(model_id), str(request.user.id))
        return Response({"stl_url": url, "expires_in": 300})


class CustomizationListCreateView(generics.ListCreateAPIView):
    serializer_class   = CustomizationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Customization.objects.filter(
            foot_model_id=self.kwargs["model_id"],
            user=self.request.user
        ).order_by("-created_at")

    def perform_create(self, serializer):
        model = generics.get_object_or_404(FootModel, pk=self.kwargs["model_id"], user=self.request.user)
        serializer.save(foot_model=model, user=self.request.user)


class CustomizationDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class   = CustomizationSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return generics.get_object_or_404(
            Customization,
            pk=self.kwargs["cid"],
            foot_model_id=self.kwargs["model_id"],
            user=self.request.user,
        )


class SetActiveCustomizationView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, model_id, cid):
        c = generics.get_object_or_404(Customization, pk=cid, foot_model_id=model_id, user=request.user)
        c.is_active = True
        c.save()
        return Response(CustomizationSerializer(c).data)