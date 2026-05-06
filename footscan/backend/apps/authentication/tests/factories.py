import factory
from factory.django import DjangoModelFactory
from apps.authentication.models import User


class UserFactory(DjangoModelFactory):
    class Meta:
        model = User

    email          = factory.Sequence(lambda n: f"user{n}@test.com")
    password       = factory.PostGenerationMethodCall("set_password", "SecurePass123!")
    is_active      = True
    email_verified = True
    role           = User.Role.USER


class AdminFactory(UserFactory):
    role     = User.Role.ADMIN
    is_staff = True


class InactiveUserFactory(UserFactory):
    is_active      = False
    email_verified = False