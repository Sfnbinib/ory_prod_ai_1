
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY ml /app/ml
COPY apps/backend /app/apps/backend

RUN pip install --no-cache-dir -r /app/apps/backend/requirements.txt

EXPOSE 8000
CMD ["uvicorn", "apps.backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
