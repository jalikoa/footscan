from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from utils.audit import log_action
from apps.authentication.models import AuditLog
from .models import Order, OrderStatusLog
from .serializers import OrderSerializer, OrderStatusLogSerializer, CreateOrderSerializer
from .services import OrderService


class OrderListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        orders = Order.objects.filter(user=request.user).order_by("-created_at")
        return Response(OrderSerializer(orders, many=True).data)

    def post(self, request):
        serializer = CreateOrderSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        order = OrderService.create_order(request.user, serializer.validated_data)
        log_action(AuditLog.Action.ORDER_CREATE, request.user, request, detail={"order_id": str(order.id)})
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class OrderDetailView(generics.RetrieveDestroyAPIView):
    serializer_class   = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return generics.get_object_or_404(Order, pk=self.kwargs["order_id"], user=self.request.user)

    def delete(self, request, order_id):
        order = self.get_object()
        if order.status not in [Order.Status.RECEIVED, Order.Status.PRICED]:
            return Response(
                {"error": {"message": "Order cannot be cancelled at this stage."}},
                status=status.HTTP_400_BAD_REQUEST
            )
        order.transition_to(Order.Status.CANCELLED, updated_by=request.user, note="Cancelled by customer")
        return Response({"message": "Order cancelled."})


class OrderStatusHistoryView(generics.ListAPIView):
    serializer_class   = OrderStatusLogSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        order = generics.get_object_or_404(Order, pk=self.kwargs["order_id"], user=self.request.user)
        return OrderStatusLog.objects.filter(order=order).order_by("created_at")


class ConfirmPriceView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, order_id):
        order = generics.get_object_or_404(Order, pk=order_id, user=request.user)
        if order.status != Order.Status.PRICED:
            return Response({"error": {"message": "Order is not in priced state."}},
                            status=status.HTTP_400_BAD_REQUEST)
        order.transition_to(Order.Status.PAYMENT_PENDING, updated_by=request.user, note="Customer confirmed price")
        return Response(OrderSerializer(order).data)


class TrackingView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, order_id):
        order = generics.get_object_or_404(Order, pk=order_id, user=request.user)
        return Response({
            "status":          order.status,
            "tracking_number": order.tracking_number,
            "tracking_url":    order.tracking_url,
        })