from .models import Order


class OrderService:

    @staticmethod
    def create_order(user, data: dict) -> Order:
        from apps.models3d.models import FootModel, Customization
        from apps.users.models import Address, ConsentRecord
        from utils.exceptions import ConsentRequiredError

        if not ConsentRecord.has_manufacturing_consent(user):
            raise ConsentRequiredError(
                "Manufacturing consent is required before placing an order. "
                "Please provide consent in your account settings."
            )

        foot_model    = FootModel.objects.get(pk=data["foot_model_id"])
        customization = None
        address       = None

        if data.get("customization_id"):
            customization = Customization.objects.filter(
                pk=data["customization_id"], user=user
            ).first()

        if data.get("address_id"):
            address = Address.objects.filter(pk=data["address_id"], user=user).first()

        order = Order.objects.create(
            user=user,
            foot_model=foot_model,
            customization=customization,
            shipping_address=address,
            notes=data.get("notes", ""),
        )

        # Notify admin via email
        from workers.email_tasks import send_admin_new_order_task
        send_admin_new_order_task.delay(str(order.id))

        return order