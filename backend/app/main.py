import base64
import binascii
import logging
import secrets
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from app import bootstrap
from app.api.routes import auth, boards, portfolios, users, workspaces
from app.core.settings import get_settings

logging.basicConfig(level=logging.INFO)

# Interface React compilée (frontend/dist), servie par FastAPI en production
FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    if get_settings().APP_ENV != "test":
        bootstrap.run()
    yield


def _site_credentials_ok(header: str | None, user: str, password: str) -> bool:
    """FLY-32 / FLY-34 : vérifie l'en-tête « Authorization: Basic … » en temps constant."""
    if not header or not header.lower().startswith("basic "):
        return False
    try:
        decoded = base64.b64decode(header[6:].strip(), validate=True).decode("utf-8")
    except (binascii.Error, UnicodeDecodeError):
        return False
    given_user, sep, given_password = decoded.partition(":")
    user_ok = secrets.compare_digest(given_user.encode(), user.encode())
    password_ok = secrets.compare_digest(given_password.encode(), password.encode())
    return bool(sep) and user_ok and password_ok


def create_app() -> FastAPI:
    dev = get_settings().APP_ENV != "production"
    app = FastAPI(
        title="Project",
        lifespan=lifespan,
        docs_url="/api/docs" if dev else None,
        redoc_url=None,
        openapi_url="/api/openapi.json" if dev else None,
    )

    settings = get_settings()
    if settings.SITE_USER and settings.SITE_PASSWORD:
        site_user, site_password = settings.SITE_USER, settings.SITE_PASSWORD

        @app.middleware("http")
        async def site_protection(request: Request, call_next):
            # FLY-32 : tout le site est protégé, sauf la vérification de santé de Fly.io
            if request.url.path == "/api/health" or _site_credentials_ok(
                request.headers.get("authorization"), site_user, site_password
            ):
                return await call_next(request)
            return PlainTextResponse(
                "Accès protégé : identifiant et mot de passe du site requis.",
                status_code=401,
                headers={"WWW-Authenticate": 'Basic realm="Project", charset="UTF-8"'},
            )

    api = APIRouter(prefix="/api")
    for module in (auth, users, workspaces, boards, portfolios):
        api.include_router(module.router)

    @api.get("/health", include_in_schema=False)
    def health():
        return {"ok": True}

    app.include_router(api)

    if FRONTEND_DIST.is_dir():
        app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

        @app.api_route(
            "/{path:path}",
            methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
            include_in_schema=False,
        )
        def spa(path: str, request: Request):
            # Toute adresse hors /api renvoie l'application React (GET uniquement)
            if path == "api" or path.startswith("api/") or request.method != "GET":
                from fastapi import HTTPException

                raise HTTPException(404)
            return FileResponse(FRONTEND_DIST / "index.html")

    return app


app = create_app()
