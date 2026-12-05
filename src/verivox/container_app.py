

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from verivox.api import create_app


ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend" / "dist"

DATABASE_PATH = os.getenv("VERIVOX_DATABASE_PATH")

if DATABASE_PATH:
    Path(DATABASE_PATH).parent.mkdir(
        parents=True,
        exist_ok=True,
    )

gateway = create_app(database_path=DATABASE_PATH)


@asynccontextmanager
async def gateway_lifespan(application):
    async with gateway.router.lifespan_context(gateway):
        yield


app = FastAPI(
    title="VeriVox",
    description="Financial voice agent safety gateway",
    lifespan=gateway_lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)

app.mount("/gateway", gateway)


if FRONTEND.is_dir():
    app.mount(
        "/",
        StaticFiles(
            directory=str(FRONTEND),
            html=True,
        ),
        name="frontend",
    )
else:
    @app.get("/")
    def frontend_unavailable():
        return {
            "service": "VeriVox",
            "frontend": "Build frontend before serving.",
            "documentation": "/gateway/docs",
        }
