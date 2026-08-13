# CareerMatch AI backend image.
#
# Built from the REPO ROOT (see docker-compose.yml's `context: ..`), not
# from docker/, because the backend imports `ml.src.*` directly at
# runtime (see backend/app/services/ml_inference_service.py) -- the image
# needs both backend/ and ml/ on PYTHONPATH, mirroring the local dev
# setup documented in the root README ("Backend: Running it").
#
# Requires Python 3.10+: several backend modules (app/models/models.py,
# app/schemas/*.py) use the `X | None` union syntax directly as runtime
# type annotations (PEP 604), without `from __future__ import
# annotations`, so 3.11 is used here as a safe modern default.
FROM python:3.11-slim AS base

# Build tools needed to compile a couple of ML dependencies (e.g. some
# scikit-learn/xgboost wheels aren't published for every platform) plus
# libpq for psycopg2. Removed from the final layer's apt cache to keep
# the image reasonably small.
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# backend/requirements.txt already includes the ML libraries needed for
# inference (scikit-learn, sentence-transformers, shap -- see its
# "shared with ml/ at inference time" section), so installing it alone
# is sufficient; ml/requirements.txt is only needed if you also want to
# run training inside this image (not required for serving the API).
COPY backend/requirements.txt backend/requirements.txt
COPY ml/requirements.txt ml/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

# Pre-download the sentence-transformers model at build time so the
# first API request isn't the first time it's fetched from the internet
# (and so a fully offline container still works after the image is
# built once with network access).
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')" \
    || echo "WARNING: could not pre-download embedding model at build time; it will be fetched on first request instead."

COPY backend backend
COPY ml ml

ENV PYTHONPATH=/app \
    PYTHONUNBUFFERED=1

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--app-dir", "backend"]
