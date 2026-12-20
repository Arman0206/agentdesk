# Stage 1: build the React console
FROM node:20-alpine AS ui
WORKDIR /ui
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Stage 2: API + the built console served from the same origin
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
COPY --from=ui /ui/dist /app/frontend/dist
# non-root user (Hugging Face Spaces and most hosts require it); the database lives on a volume-able path
RUN useradd -m -u 1000 appuser && mkdir -p /var/lib/agentdesk && chown -R appuser /app /var/lib/agentdesk
USER appuser

# Demo defaults: offline mock model, so a public URL can never burn an API quota.
# Logins: set ADMIN_EMAIL + ADMIN_PASSWORD (first run), or DEMO_SEED=1 for public demos with the mock model only.
ENV LLM_PROVIDER=mock EMBEDDING_PROVIDER=hash PYTHONUNBUFFERED=1 DB_PATH=/var/lib/agentdesk/agentdesk.db
VOLUME /var/lib/agentdesk
EXPOSE 7860
CMD ["uvicorn", "app.api.main:app", "--host", "0.0.0.0", "--port", "7860"]
