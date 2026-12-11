import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, FastAPI
from fastapi.responses import FileResponse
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


def create_app() -> FastAPI:
    dev = get_settings().APP_ENV != "production"
    app = FastAPI(
        title="Project",
        lifespan=lifespan,
        docs_url="/api/docs" if dev else None,
        redoc_url=None,
        openapi_url="/api/openapi.json" if dev else None,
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

        @app.get("/{path:path}", include_in_schema=False)
        def spa(path: str):
            # Toute adresse hors /api renvoie l'application React
            if path.startswith("api/"):
                from fastapi import HTTPException

                raise HTTPException(404)
            return FileResponse(FRONTEND_DIST / "index.html")

    return app


app = create_app()
