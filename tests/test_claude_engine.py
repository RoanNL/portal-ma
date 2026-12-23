import httpx
import pytest

from backend.app.claude_engine import (
    classificar_texto_rapido,
    extrair_json_resposta,
    montar_payload_anthropic,
    validar_painel_gerado,
)
from backend.app.config import settings


def test_montar_payload_ativa_prompt_caching():
    payload = montar_payload_anthropic(
        "Dados de teste",
        modelo="claude-sonnet-5-6",
        prompt_sistema="Regras do escritorio",
    )
    assert payload["model"] == "claude-sonnet-5-6"
    assert payload["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert payload["messages"][0]["role"] == "user"


def test_extrair_json_resposta_aceita_bloco_markdown_e_rejeita_invalido():
    bruto = 'Aqui vai:\n```json\n{"setores": [], "cruzamentos": [], "funcionarios": []}\n```'
    extraido = extrair_json_resposta(bruto)
    assert extraido["setores"] == []

    with pytest.raises(ValueError):
        extrair_json_resposta("texto sem json valido")


def test_validar_painel_gerado_exige_chaves_principais():
    ok = validar_painel_gerado(
        {"setores": [], "cruzamentos": [], "funcionarios": []},
        modelo="claude-sonnet-5-6",
    )
    assert "claude-sonnet-5-6" in ok["fonte"]
    assert ok["gerado_em"]

    with pytest.raises(ValueError, match="cruzamentos"):
        validar_painel_gerado({"setores": [], "funcionarios": []}, modelo="claude-sonnet-5-6")


def test_classificar_texto_rapido_usa_haiku_com_mock_http(monkeypatch):
    monkeypatch.setattr(settings, "anthropic_api_key", "sk-ant-teste-123")
    monkeypatch.setattr(settings, "claude_model_fast", "claude-haiku-5-5")

    capturado = {}

    def handler(request: httpx.Request) -> httpx.Response:
        capturado["url"] = str(request.url)
        capturado["api_key"] = request.headers.get("x-api-key")
        capturado["body"] = request.read().decode("utf-8")
        return httpx.Response(
            200,
            json={
                "content": [{"type": "text", "text": '{"gravidade": "alta", "setor": "prazos"}'}],
                "usage": {"input_tokens": 120, "cache_read_input_tokens": 80, "output_tokens": 15},
            },
        )

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as cli:
        res, uso = classificar_texto_rapido(
            "Prazo fatal vence hoje e o PJe caiu",
            instrucao="Classifique gravidade e setor.",
            client=cli,
        )

    assert capturado["api_key"] == "sk-ant-teste-123"
    assert '"claude-haiku-5-5"' in capturado["body"]
    assert res["gravidade"] == "alta"
    assert uso["cache_read_input_tokens"] == 80