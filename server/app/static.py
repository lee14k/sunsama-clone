from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles


class ImmutableStaticFiles(StaticFiles):
    """StaticFiles that marks responses as long-lived and immutable.

    Vite emits content-hashed filenames under assets/, so a year-long immutable
    cache is safe: any content change produces a new URL.
    """

    def file_response(self, *args, **kwargs) -> Response:
        response = super().file_response(*args, **kwargs)
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return response


def mount_spa(app: FastAPI, dist_dir: Path) -> None:
    if not dist_dir.exists():
        return  # dev mode, Vite handles the SPA

    assets_dir = dist_dir / "assets"
    if assets_dir.exists():
        app.mount("/assets", ImmutableStaticFiles(directory=assets_dir), name="assets")

    index_file = dist_dir / "index.html"
    resolved_dist = dist_dir.resolve()

    def _index_response() -> FileResponse:
        # index.html is the un-hashed entry point: always revalidate so a new
        # deploy takes effect immediately.
        return FileResponse(index_file, headers={"Cache-Control": "no-cache"})

    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa_fallback(full_path: str, request: Request) -> Response:
        if full_path.startswith(("api/", "auth/")):
            return Response(status_code=404)
        # Containment: resolve the joined path and only serve files that live
        # inside dist_dir. An absolute full_path would otherwise replace the
        # base in the join (Path("/a") / "/etc/passwd" == Path("/etc/passwd")),
        # and ".." segments (including percent-encoded ones the ASGI server
        # decodes) would otherwise escape upward. Anything else falls through
        # to the SPA index.
        candidate = (dist_dir / full_path).resolve()
        if full_path and candidate.is_file() and candidate.is_relative_to(resolved_dist):
            return FileResponse(candidate)
        return _index_response()
