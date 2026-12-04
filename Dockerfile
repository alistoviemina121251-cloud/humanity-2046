# HUMANITY 2046 – image unique pour l'hébergement (Render, Railway, Fly.io…) :
# l'API FastAPI sert aussi le frontend compilé, sur la même origine.
# (Pour un déploiement nginx + API + PostgreSQL sur votre machine : docker-compose.yml.)

# Étape 1 : build du frontend (Vite)
FROM node:22-alpine AS frontend
WORKDIR /app
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Étape 2 : API Python + fichiers statiques
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    FRONTEND_DIST=/app/static \
    PORT=8000
WORKDIR /app
COPY backend/requirements.txt backend/requirements-postgres.txt ./
RUN pip install -r requirements-postgres.txt
COPY backend/ ./
COPY --from=frontend /app/dist /app/static
RUN useradd --create-home appuser && mkdir -p /app/uploads && chown -R appuser /app
USER appuser
EXPOSE 8000
# Migrations + données de démonstration (idempotent), puis API sur le port fourni par l'hébergeur
CMD ["sh", "-c", "alembic upgrade head && python -m app.database.seed && uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
