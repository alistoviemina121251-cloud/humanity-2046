"""Point d'entrée de l'API HUMANITY 2046."""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api import admin, auth, museum, visitors
from app.core.config import get_settings

settings = get_settings()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("humanity2046")

settings.check_production()

app = FastAPI(
    title=settings.app_name, version="1.0.0",
    docs_url=None if settings.is_production else "/api/docs",
    openapi_url=None if settings.is_production else "/api/openapi.json",
)

# CORS restrictif : seules les origines listées dans CORS_ORIGINS sont autorisées.
app.add_middleware(
    CORSMiddleware, allow_origins=settings.cors_origin_list, allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type", "X-Requested-With", "X-Visitor-Token"],
)

UNSAFE = {"POST", "PUT", "PATCH", "DELETE"}


@app.middleware("http")
async def security_middleware(request: Request, call_next):
    # Protection CSRF : les requêtes modifiantes doivent porter un en-tête personnalisé.
    # Un site tiers ne peut pas l'ajouter sans passer le contrôle CORS (pré-vol refusé).
    if request.method in UNSAFE and request.url.path.startswith("/api/"):
        if request.headers.get("X-Requested-With") != "humanity2046":
            return JSONResponse({"detail": "Requête refusée (protection CSRF)."}, status_code=403)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if request.url.path.startswith("/api/") and not request.url.path.startswith("/api/docs"):
        response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    return response


@app.exception_handler(StarletteHTTPException)
async def http_error(_: Request, exc: StarletteHTTPException):
    return JSONResponse({"detail": exc.detail}, status_code=exc.status_code, headers=getattr(exc, "headers", None))


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError):
    errors = [{"field": ".".join(str(p) for p in e["loc"][1:]), "message": e["msg"]} for e in exc.errors()]
    return JSONResponse({"detail": "Données invalides.", "errors": errors}, status_code=422)


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    # Journalisé côté serveur, jamais divulgué au client
    log.exception("Erreur non gérée sur %s %s", request.method, request.url.path)
    return JSONResponse({"detail": "Erreur interne du serveur."}, status_code=500)


for r in (auth.router, museum.router, visitors.router, admin.router):
    app.include_router(r, prefix="/api")


@app.get("/api/health")
def health():
    return {"status": "ok"}


settings.upload_dir.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")


# ── Frontend compilé (déploiement en un seul service, ex. Render) ──
# Même origine que l'API : le cookie de session httpOnly fonctionne sans CORS.
if settings.frontend_dist and (settings.frontend_dist / "index.html").is_file():
    dist = settings.frontend_dist.resolve()
    app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        # Une route d'API inconnue reste une 404 JSON, jamais la page d'accueil
        if path.startswith(("api/", "uploads/")):
            return JSONResponse({"detail": "Introuvable."}, status_code=404)
        candidate = (dist / path).resolve()
        # Fichier public (favicon…) s'il existe dans dist, sans sortir du dossier
        if path and candidate.is_file() and candidate.is_relative_to(dist):
            return FileResponse(candidate)
        # Application monopage : toutes les autres routes renvoient index.html
        return FileResponse(dist / "index.html", headers={"Cache-Control": "no-cache"})
