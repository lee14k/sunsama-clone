"""SPA static serving: path-traversal containment and cache headers.

Traversal vectors pinned here (httpx/ASGITransport normalizes literal dot
segments in URLs, so each test names the vector it exercises):

- ``/%2e%2e/...``   — percent-encoded dot segments. httpx does not collapse
  encoded dots, and ASGITransport decodes them into scope["path"], so
  spa_fallback receives a full_path with real ".." segments (exactly what a
  raw-socket client can send an ASGI server in production).
- ``/..%2f...``     — encoded slashes: a single URL segment that decodes to
  "../..", again reaching spa_fallback as "..".
- ``http://test//<abs path>`` — a doubled leading slash makes the captured
  full_path absolute, which would replace the base dir in a naive
  ``dist_dir / full_path`` join (the /proc/self/environ vector).

In every case the containment check must fall through to index.html (or 404),
never serve the traversal target's content.
"""

from pathlib import Path

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.static import mount_spa

INDEX_HTML = "<html><body>SPA INDEX</body></html>"
ASSET_JS = "console.log('hashed asset');"
SECRET = "TOP-SECRET-DO-NOT-SERVE"


@pytest.fixture
def dist_dir(tmp_path: Path) -> Path:
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text(INDEX_HTML)
    (dist / "assets" / "app-abc123.js").write_text(ASSET_JS)
    # A file just OUTSIDE dist — the traversal target.
    (tmp_path / "outside.txt").write_text(SECRET)
    return dist


@pytest.fixture
async def spa_client(dist_dir: Path):
    app = FastAPI()
    mount_spa(app, dist_dir)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


async def test_asset_served_with_immutable_cache(spa_client: AsyncClient):
    r = await spa_client.get("/assets/app-abc123.js")
    assert r.status_code == 200
    assert r.text == ASSET_JS
    assert r.headers["cache-control"] == "public, max-age=31536000, immutable"


async def test_unknown_route_serves_index_with_no_cache(spa_client: AsyncClient):
    r = await spa_client.get("/some/client/route")
    assert r.status_code == 200
    assert r.text == INDEX_HTML
    assert r.headers["cache-control"] == "no-cache"


async def test_root_serves_index_with_no_cache(spa_client: AsyncClient):
    r = await spa_client.get("/")
    assert r.status_code == 200
    assert r.text == INDEX_HTML
    assert r.headers["cache-control"] == "no-cache"


async def test_real_file_in_dist_is_served(spa_client: AsyncClient):
    r = await spa_client.get("/index.html")
    assert r.status_code == 200
    assert r.text == INDEX_HTML


async def test_api_and_auth_prefixes_still_404(spa_client: AsyncClient):
    assert (await spa_client.get("/api/nope")).status_code == 404
    assert (await spa_client.get("/auth/nope")).status_code == 404


async def test_encoded_dot_segment_traversal_contained(spa_client: AsyncClient):
    # Vector: percent-encoded ".." segments ("/%2e%2e/outside.txt" decodes to
    # "../outside.txt", which resolves to a real file one level above dist).
    r = await spa_client.get("/%2e%2e/outside.txt")
    assert r.status_code in (200, 404)
    assert SECRET not in r.text
    if r.status_code == 200:
        assert r.text == INDEX_HTML


async def test_encoded_dot_segment_deep_traversal_contained(spa_client: AsyncClient):
    # Vector: the classic /etc/passwd climb via encoded dots.
    r = await spa_client.get("/%2e%2e/%2e%2e/%2e%2e/%2e%2e/%2e%2e/etc/passwd")
    assert r.status_code in (200, 404)
    assert "root:" not in r.text
    if r.status_code == 200:
        assert r.text == INDEX_HTML


async def test_encoded_slash_traversal_contained(spa_client: AsyncClient):
    # Vector: encoded slashes make one URL segment that decodes to "../".
    r = await spa_client.get("/..%2foutside.txt")
    assert r.status_code in (200, 404)
    assert SECRET not in r.text


async def test_absolute_path_join_contained(spa_client: AsyncClient, dist_dir: Path):
    # Vector: doubled leading slash -> captured full_path is an ABSOLUTE path,
    # which a naive Path join would let replace dist_dir entirely
    # (Path(dist) / "/x/outside.txt" == Path("/x/outside.txt")).
    outside = (dist_dir.parent / "outside.txt").resolve()
    r = await spa_client.get(f"http://test/{outside}")  # yields path "//tmp/.../outside.txt"
    assert r.status_code in (200, 404)
    assert SECRET not in r.text
    if r.status_code == 200:
        assert r.text == INDEX_HTML


async def test_proc_self_environ_style_absolute_path_contained(spa_client: AsyncClient):
    # Vector: the concrete production finding — //proc/self/environ.
    r = await spa_client.get("http://test//proc/self/environ")
    assert r.status_code in (200, 404)
    assert "PATH=" not in r.text
    if r.status_code == 200:
        assert r.text == INDEX_HTML
