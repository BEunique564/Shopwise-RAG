FROM python:3.11-slim

WORKDIR /app

COPY shopwise/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY shopwise/ .

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -sf http://localhost:$PORT/health || exit 1

CMD uvicorn app.api:app --host 0.0.0.0 --port ${PORT:-8000} --workers ${WORKERS:-2} --proxy-headers
