import pytest

from backend.app.routers.operacao_router import (
    OperacaoItemIn,
    _serializar_item,
    normalizar_item_operacao,
    verificar_permissao_setor,
)


def test_rbac_operacao_isola_financeiro_e_validacao():
    verificar_permissao_setor("marketing", "cmkt")
    verificar_permissao_setor("marketing", "cmkt", validar=True)
    verificar_permissao_setor("marketing", "colab")
    verificar_permissao_setor("financeiro", "cfin", validar=True)
    verificar_permissao_setor("financeiro", "ceo", validar=True)

    with pytest.raises(PermissionError):
        verificar_permissao_setor("marketing", "colab", validar=True)

    with pytest.raises(PermissionError):
        verificar_permissao_setor("financeiro", "cmkt")

    with pytest.raises(PermissionError):
        verificar_permissao_setor("financeiro", "coord")


def test_normalizar_item_automacao_marketing_entra_para_validacao():
    item = normalizar_item_operacao(
        "marketing",
        OperacaoItemIn(
            categoria="criativo",
            titulo="  Carrossel: Doença Ocupacional e Estabilidade  ",
            descricao="Gerado pela automação de pautas",
            link_externo="https://drive.google.com/file/d/abc",
        ),
        origem="automacao",
        criado_por="Robô Marketing",
    )
    assert item["setor"] == "marketing"
    assert item["categoria"] == "criativo"
    assert item["status"] == "aguardando_validacao"
    assert item["origem"] == "automacao"
    assert item["titulo"] == "Carrossel: Doença Ocupacional e Estabilidade"


def test_normalizar_rejeita_link_inseguro_e_setor_invalido():
    with pytest.raises(ValueError, match="http"):
        normalizar_item_operacao(
            "marketing",
            OperacaoItemIn(titulo="Teste", link_externo="javascript:alert(1)"),
        )

    with pytest.raises(ValueError, match="Setor"):
        normalizar_item_operacao("juridico", OperacaoItemIn(titulo="Teste"))


def test_serializar_item_remove_valores_em_reais_para_perfis_sem_acesso():
    row = {
        "id": "mkt-1",
        "setor": "marketing",
        "categoria": "campanha",
        "titulo": "Campanha tráfego",
        "descricao": "Investimento de R$ 5.000 no mês",
        "status": "aguardando_validacao",
        "prioridade": "alta",
        "responsavel": "Equipe Mkt",
        "prazo": None,
        "origem": "automacao",
        "link_externo": "",
        "detalhes": {"verba": "R$ 5.000", "canal": "Instagram"},
        "validado_por": "",
        "validado_em": None,
        "feedback_validacao": "",
        "criado_por": "Automação",
        "criado_em": None,
        "alterado_em": None,
    }
    sem_permissao = _serializar_item(row, pode_rs=False)
    com_permissao = _serializar_item(row, pode_rs=True)

    assert "descricao" not in sem_permissao
    assert "verba" not in sem_permissao["detalhes"]
    assert sem_permissao["detalhes"]["canal"] == "Instagram"
    assert "R$ 5.000" in com_permissao["descricao"]