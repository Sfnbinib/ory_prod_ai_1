FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY apps/model_structure /app/apps/model_structure

RUN pip install --no-cache-dir -r /app/apps/model_structure/requirements.txt

EXPOSE 8001
CMD ["uvicorn", "apps.model_structure.app.main:app", "--host", "0.0.0.0", "--port", "8001"]
