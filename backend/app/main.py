from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import ROOT_DIR, settings
from .db import get_conn
from .routers import auth_router, bancos_router, esteira_router, snapshots_router

app = FastAPI(
    title="Portal MA API",
    version="2.2.0",
    description="Back-end FastAPI + PostgreSQL do Portal MA",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "OPTIONS"],
    allow_headers=["Content-Type"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/assets/"):
        response.headers.setdefault("Cache-Control", "public, max-age=31536000, immutable")
    else:
        response.headers.setdefault("Cache-Control", "no-store")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), geolocation=(), microphone=(self)")
    if request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https":
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response

@app.exception_handler(HTTPException)
async def compat_http_exception(_: Request, exc: HTTPException):
    """Retorna 'erro' junto com 'detail' para manter compatibilidade com o front-end atual."""
    return JSONResponse(status_code=exc.status_code, content={"erro": exc.detail, "detail": exc.detail})


@app.get("/saude")
def saude():
    with get_conn() as conn:
        conn.execute("SELECT 1")
    return {"ok": True, "banco": "ok"}


app.include_router(auth_router.router)
app.include_router(esteira_router.router)
app.include_router(bancos_router.router)
app.include_router(snapshots_router.router)

# Servir SPA buildado em produção (quando frontend/dist existir)
DIST_DIR = (ROOT_DIR / "frontend" / "dist").resolve()
PREFIXOS_API = ("api/", "privado/", "acessos/", "esteira/", "auth/")

if (DIST_DIR / "index.html").is_file():
    if (DIST_DIR / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=DIST_DIR / "assets"), name="assets")

    @app.get("/{caminho:path}", include_in_schema=False)
    def servir_spa(caminho: str):
        if caminho.startswith(PREFIXOS_API):
            raise HTTPException(status_code=404, detail="rota não encontrada")
        alvo = (DIST_DIR / caminho).resolve()
        if caminho and str(alvo).startswith(str(DIST_DIR)) and alvo.is_file():
            return FileResponse(alvo)
        return FileResponse(DIST_DIR / "index.html")