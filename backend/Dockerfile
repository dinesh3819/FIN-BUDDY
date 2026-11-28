# Production image for the FinBuddy backend (Railway / Render / any container host).
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install deps first for better layer caching. psycopg2-binary ships wheels,
# so no system build tools are required.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY scripts ./scripts
COPY data ./data
# Train the lightweight NLU models at build time so the container starts fast.
RUN python -m scripts.train_models

EXPOSE 8001

# Hosts inject $PORT; default to 8001 for plain `docker run`.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8001} --proxy-headers --forwarded-allow-ips='*'"]
