# ============================================================
# FootScan Backend — Dockerfile
# Python 3.12 slim with all processing libraries
# ============================================================

FROM python:3.12-slim

# Prevent Python from writing .pyc files and buffering stdout
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

# ── System dependencies ────────────────────────────────────
RUN apt-get update && apt-get install -y --no-install-recommends \
    # PostgreSQL client
    libpq-dev \
    # OpenCV dependencies
    libglib2.0-0 libsm6 libxext6 libxrender-dev libgl1-mesa-glx \
    # LibMagic (MIME detection)
    libmagic1 \
    # Build tools
    gcc g++ build-essential \
    # Networking
    curl netcat-openbsd \
    && rm -rf /var/lib/apt/lists/*

# ── Python dependencies ────────────────────────────────────
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# ── Application code ───────────────────────────────────────
COPY . .

# ── JWT key generation (dev only) ─────────────────────────
RUN mkdir -p /app/keys && \
    openssl genrsa -out /app/keys/private.pem 2048 && \
    openssl rsa -in /app/keys/private.pem -pubout -out /app/keys/public.pem

# ── Entrypoint ─────────────────────────────────────────────
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["/entrypoint.sh"]