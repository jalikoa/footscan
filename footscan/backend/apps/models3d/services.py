from .models import FootModel, Customization


class Models3dService:

    @staticmethod
    def get_or_create_default_customization(foot_model: FootModel, user) -> Customization:
        existing = Customization.objects.filter(foot_model=foot_model, user=user, is_active=True).first()
        if existing:
            return existing
        return Customization.objects.create(
            foot_model=foot_model,
            user=user,
            name="Default",
            is_active=True,
            zones={
                "upper":    "#FFFFFF",
                "sole":     "#000000",
                "laces":    "#CCCCCC",
                "toe_cap":  "#FFFFFF",
                "heel_cap": "#000000",
                "insole":   "#F5F5DC",
            },
        )