# BOWG /point API + landing page, for Google Cloud Run (see docs/DECISIONS.md).
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

# Only what the service needs: the API, the trained model, the page.
COPY phase1/api.py phase1/correction_obbi_hourofday.json phase1/
COPY phase1/static/ phase1/static/

RUN useradd --create-home --uid 10001 bowg
USER bowg

# Cloud Run sets $PORT.
CMD ["sh", "-c", "exec uvicorn phase1.api:app --host 0.0.0.0 --port ${PORT:-8080} --proxy-headers --forwarded-allow-ips='*'"]
