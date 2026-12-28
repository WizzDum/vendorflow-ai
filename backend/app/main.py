import base64
import hmac
import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .db import Base, engine
from .routes import router

Base.metadata.create_all(engine)

app = FastAPI(
    title="VendorFlow AI",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)

app.include_router(router)


@app.middleware("http")
async def demo_authentication(request: Request, call_next):
    if request.url.path == "/api/health":
        return await call_next(request)

    username = os.getenv("VENDORFLOW_AUTH_USER")
    password = os.getenv("VENDORFLOW_AUTH_PASSWORD")

    if not username and not password:
        return await call_next(request)

    if not username or not password:
        return JSONResponse(
            status_code=503,
            content={"detail": "Authentication is not configured correctly"},
        )

    authorization = request.headers.get("authorization", "")

    try:
        scheme, encoded = authorization.split(" ", 1)

        if scheme.lower() != "basic":
            raise ValueError("Invalid authentication scheme")

        decoded = base64.b64decode(encoded, validate=True).decode("utf-8")
        supplied_username, supplied_password = decoded.split(":", 1)

        username_ok = hmac.compare_digest(supplied_username, username)
        password_ok = hmac.compare_digest(supplied_password, password)

        if not (username_ok and password_ok):
            raise ValueError("Invalid credentials")

    except (ValueError, UnicodeDecodeError):
        return JSONResponse(
            status_code=401,
            content={"detail": "Authentication required"},
            headers={"WWW-Authenticate": 'Basic realm="VendorFlow Demo"'},
        )

    return await call_next(request)


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "vendorflow-api"}


default_frontend_dist = (
    Path(__file__).resolve().parents[2] / "frontend" / "dist"
)
frontend_dist = Path(
    os.getenv("VENDORFLOW_FRONTEND_DIST") or default_frontend_dist
)

assets_dir = frontend_dist / "assets"

if assets_dir.is_dir():
    app.mount(
        "/assets",
        StaticFiles(directory=assets_dir),
        name="assets",
    )


@app.get("/{full_path:path}")
def serve_frontend(full_path: str):
    if full_path == "api" or full_path.startswith("api/"):
        return JSONResponse(
            status_code=404,
            content={"detail": "Not Found"},
        )

    index_file = frontend_dist / "index.html"

    if index_file.is_file():
        return FileResponse(index_file)

    return JSONResponse(
        status_code=404,
        content={"detail": "Frontend build not found"},
    )
