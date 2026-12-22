from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import settings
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
    response.headers.setdefault("Cache-Control", "no-store")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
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
app.include_router(bancos_router.router)
app.include_router(esteira_router.router)
app.include_router(snapshots_router.router)