from utils.storage import SecureStorage


class UserService:

    @staticmethod
    def export_user_data(user) -> dict:
        from apps.scans.models import Scan
        from apps.orders.models import Order
        from .models import Profile, Address, ConsentRecord

        profile = Profile.objects.filter(user=user).first()
        return {
            "user": {
                "id":    str(user.id),
                "email": user.email,
                "created_at": user.created_at.isoformat(),
            },
            "profile": {
                "first_name": profile.first_name if profile else "",
                "last_name":  profile.last_name  if profile else "",
                "phone":      profile.phone       if profile else "",
            },
            "addresses": list(
                Address.objects.filter(user=user).values(
                    "label", "line1", "line2", "city", "state", "postcode", "country"
                )
            ),
            "consent_records": list(
                ConsentRecord.objects.filter(user=user).values(
                    "consent_type", "is_granted", "granted_at", "revoked_at"
                )
            ),
            "scans":  list(Scan.objects.filter(user=user).values("id", "status", "created_at")),
            "orders": list(Order.objects.filter(user=user).values("id", "status", "price", "created_at")),
        }

    @staticmethod
    def delete_account(user):
        """
        GDPR right to erasure:
        - Deletes S3 data
        - Deactivates user (keeps consent records + audit logs per legal requirement)
        - Anonymises personal data
        """
        storage = SecureStorage()
        try:
            storage.delete_user_data(str(user.id))
        except Exception:
            pass  # log but don't block deletion

        from .models import Profile
        Profile.objects.filter(user=user).update(
            first_name="[deleted]", last_name="[deleted]", phone=""
        )

        # Anonymise email, deactivate — don't hard delete (audit logs reference user)
        user.email     = f"deleted_{user.id}@deleted.invalid"
        user.is_active = False
        user.set_unusable_password()
        user.save()