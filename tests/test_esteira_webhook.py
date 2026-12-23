import pytest

from backend.app.routers.esteira_router import EsteiraEventoIn, normalizar_evento_esteira


def test_normalizar_evento_esteira_extrai_processo_e_raiz():
    ev = normalizar_evento_esteira(
        EsteiraEventoIn(
            acao="Moveu ",
            arquivo="Replica - Autor x Re - 0001234-56_rev2.docx",
            pasta="Para_protocolar/Prazos",
            erros=[" ", "Falta anexo"],
        ),
        quem_padrao="Automação (API Key)",
        perfil_padrao="automacao",
    )
    assert ev["acao"] == "moveu"
    assert ev["raiz"] == "Replica - Autor x Re - 0001234-56_rev2"
    assert ev["processo"] == "0001234-56"
    assert ev["quem"] == "Automação (API Key)"
    assert ev["erros"] == ["Falta anexo"]


def test_normalizar_evento_esteira_exige_acao_e_arquivo():
    with pytest.raises(ValueError, match="acao"):
        normalizar_evento_esteira(
            EsteiraEventoIn(acao="  ", arquivo="peca.docx"),
            quem_padrao="Automação",
            perfil_padrao="automacao",
        )