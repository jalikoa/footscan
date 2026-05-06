"""
FootScan — Create Superuser Script
Run: docker-compose exec django python scripts/create_superuser.py
"""
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")
django.setup()

from apps.authentication.models import User  # noqa

email    = os.environ.get("SUPERUSER_EMAIL",    "admin@footscan.local")
password = os.environ.get("SUPERUSER_PASSWORD", "AdminPass123!")

if User.objects.filter(email=email).exists():
    print(f"✅ Superuser already exists: {email}")
else:
    User.objects.create_superuser(email=email, password=password)
    print(f"✅ Superuser created: {email}")