from types import SimpleNamespace
import pytest
from fastapi import HTTPException

from backend.app.auth import exigir_ceo_ou_automacao
from backend.app.config import settings
from backend.app.routers.auth_router import validar_identidade_google

from backend.app.security import RateLimiter, extrair_ip_cliente, validar_api_key


class RelogioFalso:
    def __init__(self, inicial: float = 1000.0) -> None:
        self.t = inicial

    def __call__(self) -> float:
        return self.t

    def avancar(self, segundos: float) -> None:
        self.t += segundos


def test_rate_limiter_bloqueia_apos_limite_e_libera_apos_janela():
    relogio = RelogioFalso()
    rl = RateLimiter(max_requisicoes=3, janela_segundos=60, clock=relogio)

    assert rl.verificar("10.0.0.1") == (True, 0)
    assert rl.verificar("10.0.0.1") == (True, 0)
    assert rl.verificar("10.0.0.1") == (True, 0)

    permitido, retry = rl.verificar("10.0.0.1")
    assert permitido is False
    assert retry == 60

    # Outro IP nao e afetado
    assert rl.verificar("10.0.0.2") == (True, 0)

    # Apos passar a janela, volta a liberar
    relogio.avancar(61)
    assert rl.verificar("10.0.0.1") == (True, 0)


def test_extrair_ip_cliente_prioriza_forwarded_for():
    req = SimpleNamespace(
        headers={"x-forwarded-for": "189.10.20.30, 10.0.0.5"},
        client=SimpleNamespace(host="127.0.0.1"),
    )
    assert extrair_ip_cliente(req) == "189.10.20.30"

    req_direto = SimpleNamespace(headers={}, client=SimpleNamespace(host="192.168.1.50"))
    assert extrair_ip_cliente(req_direto) == "192.168.1.50"


def test_validar_api_key_exige_tamanho_minimo_e_correspondencia_exata():
    chave_forte = "ma_auto_9f8e7d6c5b4a3210fedcba987654"
    assert validar_api_key(chave_forte, chave_forte) is True
    assert validar_api_key(f"  {chave_forte}  ", chave_forte) is True
    assert validar_api_key("chave-errada", chave_forte) is False
    assert validar_api_key("", chave_forte) is False
    assert validar_api_key("curta123", "curta123") is False
    assert validar_api_key(chave_forte, None) is False

def test_exigir_ceo_ou_automacao_aceita_api_key_valida_e_bloqueia_invalida(monkeypatch):
    chave = "ma_auto_chave_forte_producao_9876543210"
    monkeypatch.setattr(settings, "automation_api_key", chave)

    u = exigir_ceo_ou_automacao(ma_sessao=None, x_api_key=chave)
    assert u["perfil"] == "ceo"
    assert u["automacao"] is True

    with pytest.raises(HTTPException) as exc:
        exigir_ceo_ou_automacao(ma_sessao=None, x_api_key="chave-incorreta")
    assert exc.value.status_code == 401


def test_validar_identidade_google_trava_dominios_do_escritorio():
    dominios = ["mataide.adv.br", "mataidejuridico.adv.br"]

    assert (
        validar_identidade_google(
            {"email": "Max@Mataide.adv.br", "email_verified": True},
            dominios,
        )
        == "max@mataide.adv.br"
    )

    with pytest.raises(ValueError, match="dominio_nao_permitido"):
        validar_identidade_google(
            {"email": "externo@gmail.com", "email_verified": True},
            dominios,
        )

    with pytest.raises(ValueError, match="email_nao_verificado"):
        validar_identidade_google(
            {"email": "max@mataide.adv.br", "email_verified": False},
            dominios,
        )