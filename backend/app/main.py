import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app import bootstrap
from app.api import erreurs
from app.api.routes import auth, boards, portfolios, templates, users, workspaces
from app.core.settings import get_settings

logging.basicConfig(level=logging.INFO)

# Interface React compilée (frontend/dist), servie par FastAPI en production
FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    if get_settings().APP_ENV != "test":
        bootstrap.run()
    yield


def create_app() -> FastAPI:
    dev = get_settings().APP_ENV != "production"
    app = FastAPI(
        title="project-management",
        lifespan=lifespan,
        docs_url="/api/docs" if dev else None,
        redoc_url=None,
        openapi_url="/api/openapi.json" if dev else None,
    )

    api = APIRouter(prefix="/api")
    for module in (auth, users, workspaces, boards, portfolios, templates):
        api.include_router(module.router)

    @api.get("/health", include_in_schema=False)
    def health():
        return {"ok": True}

    app.include_router(api)
    erreurs.installer(app)  # UI-07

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
