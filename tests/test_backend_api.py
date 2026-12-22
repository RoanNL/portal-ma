import datetime
import os
import sys
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient

from psycopg.types.json import Jsonb


@pytest.fixture
def preservar_snapshots():
    chaves = ["plano2027", "relatorios"]
    with psycopg.connect(settings.database_url) as conn:
        anteriores = conn.execute(
            "SELECT chave, payload, restrito_ceo, contem_rs, gerado_em FROM snapshots_dados WHERE chave = ANY(%s)",
            (chaves,),
        ).fetchall()
    try:
        yield
    finally:
        with psycopg.connect(settings.database_url) as conn:
            conn.execute("DELETE FROM snapshots_dados WHERE chave = ANY(%s)", (chaves,))
            for chave, payload, restrito_ceo, contem_rs, gerado_em in anteriores:
                conn.execute(
                    """
                    INSERT INTO snapshots_dados (chave, payload, restrito_ceo, contem_rs, gerado_em, atualizado_em)
                    VALUES (%s, %s, %s, %s, %s, NOW())
                    """,
                    (chave, Jsonb(payload), restrito_ceo, contem_rs, gerado_em),
                )



ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.app.config import settings  # noqa: E402
from backend.app.main import app  # noqa: E402


def _postgres_disponivel() -> bool:
    try:
        with psycopg.connect(settings.database_url, connect_timeout=2) as conn:
            conn.execute("SELECT 1")
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(
    not _postgres_disponivel(),
    reason="PostgreSQL local indisponivel (rode docker compose up -d)",
)


def test_saude_e_bloqueio_sem_sessao():
    with TestClient(app) as client:
        assert client.get("/saude").status_code == 200
        assert client.get("/sessao.json").status_code == 401
        assert client.get("/privado/acessos.json").status_code == 401
        assert client.get("/privado/banco/projetos.json").status_code == 401


def test_login_ceo_snapshots_e_corte_de_reais(preservar_snapshots):
    with TestClient(app) as ceo, TestClient(app) as adv:
        assert ceo.post("/entrar", json={"email": "dev@mataide.adv.br", "senha": "dev12345"}).status_code == 200
        assert adv.post("/entrar", json={"email": "adv.dev@mataide.adv.br", "senha": "dev12345"}).status_code == 200

        assert ceo.get("/sessao.json").json()["ceo"] is True
        assert adv.get("/privado/acessos.json").status_code == 403
        assert ceo.get("/privado/acessos.json").status_code == 200

        # Grava snapshot de plano2027 e relatorios via CEO
        r = ceo.put(
            "/api/snapshots/plano2027",
            json={
                "payload": {
                    "gerado_em": "2026-12-22T14:00",
                    "fonte": "teste",
                    "metas": {"itens": ["Meta limpa", "Sigilo R$ 99 mil"]},
                    "ceo": {"faturamento": "R$ 500 mil"},
                },
                "contem_rs": True,
            },
        )
        assert r.status_code == 200
        assert "R$" in ceo.get("/privado/plano2027.json").text
        assert adv.get("/privado/plano2027.json").status_code == 403

        r2 = ceo.put(
            "/api/snapshots/relatorios",
            json={"payload": {"resumo": ["40 processos", "Depósito R$ 150 mil"]}, "contem_rs": True},
        )
        assert r2.status_code == 200
        assert "R$" in ceo.get("/privado/relatorios.json").text
        assert "R$" not in adv.get("/privado/relatorios.json").text


def test_banco_projetos_e_protocolo_auditoria():
    sufixo = datetime.datetime.now().strftime("%H%M%S%f")
    with TestClient(app) as ctr:
        assert ctr.post("/entrar", json={"email": "ctr.dev@mataide.adv.br", "senha": "dev12345"}).status_code == 200

        rp = ctr.post("/banco?nome=projetos", json={"titulo": f"Projeto API {sufixo}", "setor": "Controladoria"})
        assert rp.status_code == 200
        pid = rp.json()["id"]
        lista = ctr.get("/privado/banco/projetos.json").json()
        assert any(p["id"] == pid for p in lista)

        rc = ctr.post(
            "/esteira/conferido",
            json={"raiz": f"Peca - Autor x Re - 0000123-45-{sufixo}", "arquivo": "Peca_rev2.docx", "pasta": "Para_protocolar/Prazos"},
        )
        assert rc.status_code == 200
        assert ctr.get("/privado/banco/esteira.json").status_code == 200
        assert ctr.get("/privado/banco/conferencias.json").status_code == 200
        assert ctr.get("/privado/banco/protocolos.json").status_code == 200

        # Confirma que a tabela auditoria bloqueia DELETE (trigger imutavel)
        with psycopg.connect(settings.database_url) as conn:
            with pytest.raises(psycopg.errors.RaiseException):
                conn.execute("DELETE FROM auditoria WHERE id = (SELECT MAX(id) FROM auditoria)")