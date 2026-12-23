"""Rota SSE (Server-Sent Events) para atualizacoes em tempo real no Portal MA."""
import asyncio
import json
from typing import Any, AsyncIterator

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse

from ..auth import exigir_usuario
from ..realtime import broker

router = APIRouter(tags=["realtime"])

HEARTBEAT_SEGUNDOS = 25.0


@router.get("/api/eventos")
async def stream_eventos(
    request: Request,
    u: dict[str, Any] = Depends(exigir_usuario),
) -> StreamingResponse:
    assinante = broker.assinar(perfil=u["perfil"], setor=u.get("setor") or "")

    async def gerar() -> AsyncIterator[str]:
        try:
            inicial = json.dumps({"ok": True, "perfil": u["perfil"]}, ensure_ascii=False)
            yield f"event: conectado\ndata: {inicial}\n\n"
            while not await request.is_disconnected():
                try:
                    evento = await asyncio.wait_for(assinante.queue.get(), timeout=HEARTBEAT_SEGUNDOS)
                    yield f"event: atualizacao\ndata: {json.dumps(evento, ensure_ascii=False)}\n\n"
                except asyncio.TimeoutError:
                    yield ": ping\n\n"
        except asyncio.CancelledError:
            pass
        finally:
            broker.cancelar(assinante)

    return StreamingResponse(
        gerar(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )