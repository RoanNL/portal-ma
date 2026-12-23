"""Barramento tempo real via PostgreSQL LISTEN/NOTIFY + Server-Sent Events (SSE)."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import logging
import threading
import time
from typing import Any

import psycopg

logger = logging.getLogger(__name__)

CANAL_PG = "portal_eventos"


@dataclass(eq=False)
class Assinante:
    queue: asyncio.Queue[dict[str, Any]]
    perfil: str
    setor: str = ""


class RealTimeBroker:
    """Distribui eventos em memoria para conexoes SSE respeitando RBAC."""

    def __init__(self, max_fila: int = 50) -> None:
        self._assinantes: set[Assinante] = set()
        self._max_fila = max_fila
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def assinar(self, perfil: str, setor: str = "") -> Assinante:
        sub = Assinante(queue=asyncio.Queue(maxsize=self._max_fila), perfil=perfil, setor=setor)
        self._assinantes.add(sub)
        return sub

    def cancelar(self, sub: Assinante) -> None:
        self._assinantes.discard(sub)

    @property
    def total_conectados(self) -> int:
        return len(self._assinantes)

    def publicar(self, evento: dict[str, Any]) -> int:
        """Entrega o evento aos assinantes autorizados. Retorna quantos receberam."""
        restrito_ceo = bool(evento.get("restrito_ceo"))
        entregues = 0
        for sub in list(self._assinantes):
            if restrito_ceo and sub.perfil != "ceo":
                continue
            if sub.queue.full():
                try:
                    sub.queue.get_nowait()
                except asyncio.QueueEmpty:
                    pass
            try:
                sub.queue.put_nowait(evento)
                entregues += 1
            except asyncio.QueueFull:
                pass
        return entregues

    def iniciar_listener(self, loop: asyncio.AbstractEventLoop, database_url: str | None) -> None:
        """Inicia thread dedicada escutando LISTEN no PostgreSQL (compativel com Windows e Linux)."""
        if not database_url or (self._thread and self._thread.is_alive()):
            return
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._loop_pg,
            args=(loop, database_url),
            name="pg-realtime-listener",
            daemon=True,
        )
        self._thread.start()

    def parar_listener(self) -> None:
        self._stop.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=4)

    def _loop_pg(self, loop: asyncio.AbstractEventLoop, database_url: str) -> None:
        while not self._stop.is_set():
            try:
                with psycopg.connect(database_url, autocommit=True) as conn:
                    conn.execute(f"LISTEN {CANAL_PG}")
                    logger.info("Listener tempo real conectado ao canal %s", CANAL_PG)
                    while not self._stop.is_set():
                        for notify in conn.notifies(timeout=3.0):
                            try:
                                evento = json.loads(notify.payload)
                            except json.JSONDecodeError:
                                continue
                            if not loop.is_closed():
                                loop.call_soon_threadsafe(self.publicar, evento)
            except psycopg.Error as exc:
                if not self._stop.is_set():
                    logger.warning("Listener tempo real reconectando apos erro: %s", exc)
                    time.sleep(3)
            except Exception as exc:
                if not self._stop.is_set():
                    logger.exception("Erro inesperado no listener tempo real: %s", exc)
                    time.sleep(3)


broker = RealTimeBroker()


def montar_evento(
    tipo: str,
    chave: str = "",
    *,
    restrito_ceo: bool = False,
    setor: str = "",
) -> dict[str, Any]:
    return {
        "tipo": tipo,
        "chave": chave,
        "restrito_ceo": restrito_ceo,
        "setor": setor,
        "ts": datetime.now(timezone.utc).isoformat(),
    }


def notificar_evento(
    conn: Any,
    tipo: str,
    chave: str = "",
    *,
    restrito_ceo: bool = False,
    setor: str = "",
) -> dict[str, Any]:
    """Emite pg_notify dentro da transacao atual (entregue somente apos COMMIT)."""
    evento = montar_evento(tipo, chave, restrito_ceo=restrito_ceo, setor=setor)
    conn.execute(
        "SELECT pg_notify(%s, %s)",
        (CANAL_PG, json.dumps(evento, ensure_ascii=False)),
    )
    return evento