# ---- Etapa 1: build del frontend ----
FROM node:20-alpine AS frontend
WORKDIR /build
COPY frontend/package*.json ./
RUN npm ci || npm install
COPY frontend/ ./
RUN npm run build

# ---- Etapa 2: backend + estáticos ----
FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ .
COPY --from=frontend /build/dist ./static

ENV STATIC_DIR=/app/static
# En Railway monta un volumen en /app/data para que el SQLite persista
# Migra la BD (alembic upgrade head) y luego arranca
CMD python -m app.migrate && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
