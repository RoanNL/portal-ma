"""Blindagem de producao: rate limit por IP e validacao de API Key para automacoes."""
from __future__ import annotations

from collections import deque
import hmac
import math
import threading
import time
from typing import Callable

from fastapi import Request

TAMANHO_MIN_API_KEY = 24


def extrair_ip_cliente(request: Request) -> str:
    """Obtem o IP real do cliente considerando proxy reverso (Cloud Run / Render / Load Balancer)."""
    xff = (request.headers.get("x-forwarded-for") or "").strip()
    if xff:
        primeiro = xff.split(",")[0].strip()
        if primeiro:
            return primeiro
    real_ip = (request.headers.get("x-real-ip") or "").strip()
    if real_ip:
        return real_ip
    if request.client and request.client.host:
        return request.client.host
    return "desconhecido"


def validar_api_key(chave_recebida: str | None, chave_esperada: str | None) -> bool:
    """Valida a chave X-API-Key em tempo constante exigindo tamanho minimo seguro."""
    recebida = (chave_recebida or "").strip()
    esperada = (chave_esperada or "").strip()
    if len(esperada) < TAMANHO_MIN_API_KEY or not recebida:
        return False
    return hmac.compare_digest(recebida.encode("utf-8"), esperada.encode("utf-8"))


class RateLimiter:
    """Limitador de requisicoes por janela deslizante em memoria (thread-safe)."""

    def __init__(
        self,
        max_requisicoes: int,
        janela_segundos: int,
        *,
        clock: Callable[[], float] = time.monotonic,
        max_chaves: int = 5000,
    ) -> None:
        self.max_requisicoes = max_requisicoes
        self.janela_segundos = janela_segundos
        self._clock = clock
        self._max_chaves = max_chaves
        self._lock = threading.Lock()
        self._eventos: dict[str, deque[float]] = {}

    def verificar(self, chave: str) -> tuple[bool, int]:
        """Registra uma tentativa. Retorna (permitido, retry_after_segundos)."""
        agora = self._clock()
        limite = agora - self.janela_segundos

        with self._lock:
            if len(self._eventos) > self._max_chaves:
                self._limpar_expirados(limite)

            fila = self._eventos.get(chave)
            if fila is None:
                fila = deque()
                self._eventos[chave] = fila

            while fila and fila[0] <= limite:
                fila.popleft()

            if len(fila) >= self.max_requisicoes:
                restante = max(1, math.ceil(self.janela_segundos - (agora - fila[0])))
                return False, restante

            fila.append(agora)
            return True, 0

    def limpar(self, chave: str | None = None) -> None:
        with self._lock:
            if chave is None:
                self._eventos.clear()
            else:
                self._eventos.pop(chave, None)

    def _limpar_expirados(self, limite: float) -> None:
        vazias = []
        for k, fila in self._eventos.items():
            while fila and fila[0] <= limite:
                fila.popleft()
            if not fila:
                vazias.append(k)
        for k in vazias:
            del self._eventos[k]


# Limitadores padrao para rotas sensiveis de autenticacao
limiter_login = RateLimiter(max_requisicoes=15, janela_segundos=300)        # 15 tentativas / 5 min por IP
limiter_troca_senha = RateLimiter(max_requisicoes=10, janela_segundos=600)  # 10 tentativas / 10 min por IP