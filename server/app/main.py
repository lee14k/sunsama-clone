from pathlib import Path

from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware

from app.routers import auth as auth_router
from app.routers import channels as channels_router
from app.routers import focus as focus_router
from app.routers import me as me_router
from app.routers import subtasks as subtasks_router
from app.routers import tasks as tasks_router
from app.routers import time_blocks as time_blocks_router
from app.routers import tokens as tokens_router
from app.settings import get_settings
from app.static import mount_spa


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="sunsama-clone")

    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.session_secret,
        session_cookie="sunsama_oauth_state",
        same_site="lax",
        https_only=settings.secure_cookies,
        max_age=600,
    )

    app.include_router(auth_router.router)
    app.include_router(channels_router.router)
    app.include_router(focus_router.router)
    app.include_router(me_router.router)
    app.include_router(subtasks_router.router)
    app.include_router(tasks_router.router)
    app.include_router(time_blocks_router.router)
    app.include_router(tokens_router.router)

    @app.get("/api/v1/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    dist_dir = Path(__file__).resolve().parents[2] / "client" / "dist"
    mount_spa(app, dist_dir)

    return app


app = create_app()
