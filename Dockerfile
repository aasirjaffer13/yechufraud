FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN python -m pip install --upgrade pip \
    && python -m pip install -r requirements.txt

COPY alembic.ini .
COPY migrations ./migrations
COPY api ./api
COPY src ./src
COPY models ./models

RUN useradd --create-home --uid 1000 sentinel \
    && chown -R sentinel:sentinel /app
USER sentinel

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import json,urllib.request; data=json.load(urllib.request.urlopen('http://localhost:8000/health', timeout=4)); assert data['model_loaded'] and data['database_connected'] and data['database_initialized']"

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]