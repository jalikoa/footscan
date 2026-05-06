#!/usr/bin/env bash
set -euo pipefail

# ============================================================
# FootScan Platform — Full Project Scaffold
# Run: chmod +x scaffold.sh && ./scaffold.sh
# ============================================================

PROJECT_ROOT="footscan"

echo "🚀 Scaffolding FootScan Platform..."

# ============================================================
# DIRECTORY STRUCTURE
# ============================================================
dirs=(
  "$PROJECT_ROOT/backend/config"
  "$PROJECT_ROOT/backend/config/settings"
  "$PROJECT_ROOT/backend/apps/authentication/migrations"
  "$PROJECT_ROOT/backend/apps/authentication/tests"
  "$PROJECT_ROOT/backend/apps/users/migrations"
  "$PROJECT_ROOT/backend/apps/users/tests"
  "$PROJECT_ROOT/backend/apps/scans/migrations"
  "$PROJECT_ROOT/backend/apps/scans/tests"
  "$PROJECT_ROOT/backend/apps/models3d/migrations"
  "$PROJECT_ROOT/backend/apps/models3d/tests"
  "$PROJECT_ROOT/backend/apps/orders/migrations"
  "$PROJECT_ROOT/backend/apps/orders/tests"
  "$PROJECT_ROOT/backend/apps/admin_panel/migrations"
  "$PROJECT_ROOT/backend/apps/admin_panel/tests"
  "$PROJECT_ROOT/backend/processing"
  "$PROJECT_ROOT/backend/workers"
  "$PROJECT_ROOT/backend/utils"
  "$PROJECT_ROOT/backend/middleware"
  "$PROJECT_ROOT/frontend/src/context"
  "$PROJECT_ROOT/frontend/src/pages"
  "$PROJECT_ROOT/frontend/src/components"
  "$PROJECT_ROOT/frontend/src/hooks"
  "$PROJECT_ROOT/frontend/src/services"
  "$PROJECT_ROOT/frontend/src/utils"
  "$PROJECT_ROOT/nginx"
  "$PROJECT_ROOT/scripts"
  "$PROJECT_ROOT/database"
)

for d in "${dirs[@]}"; do
  mkdir -p "$d"
  echo "  ✓ $d"
done

# ============================================================
# TOUCH ALL FILES
# ============================================================
files=(
  # Root
  "$PROJECT_ROOT/.env.example"
  "$PROJECT_ROOT/.gitignore"
  "$PROJECT_ROOT/docker-compose.yml"
  "$PROJECT_ROOT/docker-compose.prod.yml"
  "$PROJECT_ROOT/Makefile"

  # Backend root
  "$PROJECT_ROOT/backend/Dockerfile"
  "$PROJECT_ROOT/backend/requirements.txt"
  "$PROJECT_ROOT/backend/manage.py"
  "$PROJECT_ROOT/backend/entrypoint.sh"

  # Config (Django settings package)
  "$PROJECT_ROOT/backend/config/__init__.py"
  "$PROJECT_ROOT/backend/config/settings/__init__.py"
  "$PROJECT_ROOT/backend/config/settings/base.py"
  "$PROJECT_ROOT/backend/config/settings/development.py"
  "$PROJECT_ROOT/backend/config/settings/production.py"
  "$PROJECT_ROOT/backend/config/settings/test.py"
  "$PROJECT_ROOT/backend/config/urls.py"
  "$PROJECT_ROOT/backend/config/wsgi.py"
  "$PROJECT_ROOT/backend/config/asgi.py"
  "$PROJECT_ROOT/backend/config/celery.py"
  "$PROJECT_ROOT/backend/config/channels.py"

  # App: authentication
  "$PROJECT_ROOT/backend/apps/authentication/__init__.py"
  "$PROJECT_ROOT/backend/apps/authentication/models.py"
  "$PROJECT_ROOT/backend/apps/authentication/serializers.py"
  "$PROJECT_ROOT/backend/apps/authentication/views.py"
  "$PROJECT_ROOT/backend/apps/authentication/urls.py"
  "$PROJECT_ROOT/backend/apps/authentication/services.py"
  "$PROJECT_ROOT/backend/apps/authentication/permissions.py"
  "$PROJECT_ROOT/backend/apps/authentication/admin.py"
  "$PROJECT_ROOT/backend/apps/authentication/apps.py"
  "$PROJECT_ROOT/backend/apps/authentication/migrations/__init__.py"
  "$PROJECT_ROOT/backend/apps/authentication/tests/__init__.py"
  "$PROJECT_ROOT/backend/apps/authentication/tests/test_models.py"
  "$PROJECT_ROOT/backend/apps/authentication/tests/test_views.py"
  "$PROJECT_ROOT/backend/apps/authentication/tests/test_services.py"
  "$PROJECT_ROOT/backend/apps/authentication/tests/factories.py"

  # App: users
  "$PROJECT_ROOT/backend/apps/users/__init__.py"
  "$PROJECT_ROOT/backend/apps/users/models.py"
  "$PROJECT_ROOT/backend/apps/users/serializers.py"
  "$PROJECT_ROOT/backend/apps/users/views.py"
  "$PROJECT_ROOT/backend/apps/users/urls.py"
  "$PROJECT_ROOT/backend/apps/users/services.py"
  "$PROJECT_ROOT/backend/apps/users/permissions.py"
  "$PROJECT_ROOT/backend/apps/users/admin.py"
  "$PROJECT_ROOT/backend/apps/users/apps.py"
  "$PROJECT_ROOT/backend/apps/users/migrations/__init__.py"
  "$PROJECT_ROOT/backend/apps/users/tests/__init__.py"
  "$PROJECT_ROOT/backend/apps/users/tests/test_models.py"
  "$PROJECT_ROOT/backend/apps/users/tests/test_views.py"
  "$PROJECT_ROOT/backend/apps/users/tests/test_services.py"
  "$PROJECT_ROOT/backend/apps/users/tests/factories.py"

  # App: scans
  "$PROJECT_ROOT/backend/apps/scans/__init__.py"
  "$PROJECT_ROOT/backend/apps/scans/models.py"
  "$PROJECT_ROOT/backend/apps/scans/serializers.py"
  "$PROJECT_ROOT/backend/apps/scans/views.py"
  "$PROJECT_ROOT/backend/apps/scans/urls.py"
  "$PROJECT_ROOT/backend/apps/scans/services.py"
  "$PROJECT_ROOT/backend/apps/scans/consumers.py"
  "$PROJECT_ROOT/backend/apps/scans/permissions.py"
  "$PROJECT_ROOT/backend/apps/scans/admin.py"
  "$PROJECT_ROOT/backend/apps/scans/apps.py"
  "$PROJECT_ROOT/backend/apps/scans/migrations/__init__.py"
  "$PROJECT_ROOT/backend/apps/scans/tests/__init__.py"
  "$PROJECT_ROOT/backend/apps/scans/tests/test_models.py"
  "$PROJECT_ROOT/backend/apps/scans/tests/test_views.py"
  "$PROJECT_ROOT/backend/apps/scans/tests/test_services.py"
  "$PROJECT_ROOT/backend/apps/scans/tests/test_consumers.py"
  "$PROJECT_ROOT/backend/apps/scans/tests/factories.py"

  # App: models3d
  "$PROJECT_ROOT/backend/apps/models3d/__init__.py"
  "$PROJECT_ROOT/backend/apps/models3d/models.py"
  "$PROJECT_ROOT/backend/apps/models3d/serializers.py"
  "$PROJECT_ROOT/backend/apps/models3d/views.py"
  "$PROJECT_ROOT/backend/apps/models3d/urls.py"
  "$PROJECT_ROOT/backend/apps/models3d/services.py"
  "$PROJECT_ROOT/backend/apps/models3d/permissions.py"
  "$PROJECT_ROOT/backend/apps/models3d/admin.py"
  "$PROJECT_ROOT/backend/apps/models3d/apps.py"
  "$PROJECT_ROOT/backend/apps/models3d/migrations/__init__.py"
  "$PROJECT_ROOT/backend/apps/models3d/tests/__init__.py"
  "$PROJECT_ROOT/backend/apps/models3d/tests/test_models.py"
  "$PROJECT_ROOT/backend/apps/models3d/tests/test_views.py"
  "$PROJECT_ROOT/backend/apps/models3d/tests/test_services.py"
  "$PROJECT_ROOT/backend/apps/models3d/tests/factories.py"

  # App: orders
  "$PROJECT_ROOT/backend/apps/orders/__init__.py"
  "$PROJECT_ROOT/backend/apps/orders/models.py"
  "$PROJECT_ROOT/backend/apps/orders/serializers.py"
  "$PROJECT_ROOT/backend/apps/orders/views.py"
  "$PROJECT_ROOT/backend/apps/orders/urls.py"
  "$PROJECT_ROOT/backend/apps/orders/services.py"
  "$PROJECT_ROOT/backend/apps/orders/permissions.py"
  "$PROJECT_ROOT/backend/apps/orders/admin.py"
  "$PROJECT_ROOT/backend/apps/orders/apps.py"
  "$PROJECT_ROOT/backend/apps/orders/migrations/__init__.py"
  "$PROJECT_ROOT/backend/apps/orders/tests/__init__.py"
  "$PROJECT_ROOT/backend/apps/orders/tests/test_models.py"
  "$PROJECT_ROOT/backend/apps/orders/tests/test_views.py"
  "$PROJECT_ROOT/backend/apps/orders/tests/test_services.py"
  "$PROJECT_ROOT/backend/apps/orders/tests/factories.py"

  # App: admin_panel
  "$PROJECT_ROOT/backend/apps/admin_panel/__init__.py"
  "$PROJECT_ROOT/backend/apps/admin_panel/models.py"
  "$PROJECT_ROOT/backend/apps/admin_panel/serializers.py"
  "$PROJECT_ROOT/backend/apps/admin_panel/views.py"
  "$PROJECT_ROOT/backend/apps/admin_panel/urls.py"
  "$PROJECT_ROOT/backend/apps/admin_panel/services.py"
  "$PROJECT_ROOT/backend/apps/admin_panel/permissions.py"
  "$PROJECT_ROOT/backend/apps/admin_panel/admin.py"
  "$PROJECT_ROOT/backend/apps/admin_panel/apps.py"
  "$PROJECT_ROOT/backend/apps/admin_panel/migrations/__init__.py"
  "$PROJECT_ROOT/backend/apps/admin_panel/tests/__init__.py"
  "$PROJECT_ROOT/backend/apps/admin_panel/tests/test_views.py"
  "$PROJECT_ROOT/backend/apps/admin_panel/tests/factories.py"

  # Processing (OpenCV / TF / trimesh)
  "$PROJECT_ROOT/backend/processing/__init__.py"
  "$PROJECT_ROOT/backend/processing/calibration.py"
  "$PROJECT_ROOT/backend/processing/point_cloud.py"
  "$PROJECT_ROOT/backend/processing/classifier.py"
  "$PROJECT_ROOT/backend/processing/stl_morpher.py"
  "$PROJECT_ROOT/backend/processing/mesh_validator.py"
  "$PROJECT_ROOT/backend/processing/preview_generator.py"

  # Workers (Celery tasks)
  "$PROJECT_ROOT/backend/workers/__init__.py"
  "$PROJECT_ROOT/backend/workers/scan_tasks.py"
  "$PROJECT_ROOT/backend/workers/email_tasks.py"
  "$PROJECT_ROOT/backend/workers/ml_tasks.py"
  "$PROJECT_ROOT/backend/workers/cleanup_tasks.py"

  # Utils
  "$PROJECT_ROOT/backend/utils/__init__.py"
  "$PROJECT_ROOT/backend/utils/storage.py"
  "$PROJECT_ROOT/backend/utils/security.py"
  "$PROJECT_ROOT/backend/utils/email.py"
  "$PROJECT_ROOT/backend/utils/pagination.py"
  "$PROJECT_ROOT/backend/utils/exceptions.py"
  "$PROJECT_ROOT/backend/utils/audit.py"

  # Middleware
  "$PROJECT_ROOT/backend/middleware/__init__.py"
  "$PROJECT_ROOT/backend/middleware/audit_log.py"
  "$PROJECT_ROOT/backend/middleware/security_headers.py"

  # Nginx
  "$PROJECT_ROOT/nginx/nginx.conf"
  "$PROJECT_ROOT/nginx/Dockerfile"

  # Database
  "$PROJECT_ROOT/database/schema.sql"
  "$PROJECT_ROOT/database/seed.sql"

  # Scripts
  "$PROJECT_ROOT/scripts/create_superuser.py"
  "$PROJECT_ROOT/scripts/wait_for_db.py"
)

for f in "${files[@]}"; do
  touch "$f"
  echo "  ✓ $f"
done

echo ""
echo "✅ Scaffold complete!"
echo "📁 Structure created at: $PROJECT_ROOT/"
echo ""
echo "Next steps:"
echo "  1. cd $PROJECT_ROOT"
echo "  2. Paste file contents as provided"
echo "  3. cp .env.example .env && fill in values"
echo "  4. docker-compose up --build"
