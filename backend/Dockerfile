# ─── Cloud Run Dockerfile ─────────────────────────────────────────
# AI Stadium Experience Orchestrator — Backend
#
# Build:  docker build -t stadium-ai-backend ./backend
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy code
COPY . ./backend/

# Expose fixed port (not env-based)
EXPOSE 8080

# Run app (Cloud Run injects PORT automatically)
CMD exec gunicorn -k uvicorn.workers.UvicornWorker backend.main:app --bind 0.0.0.0:$PORT
