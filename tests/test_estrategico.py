import pytest
import datetime

from backend.app.estrategico import filtrar_painel_estrategico, agregar_metricas_ao_vivo

AMOSTRA = {
    "gerado_em": "2026-12-23T14:00",
    "fonte": "Teste",
    "resumo_executivo": "Visão geral do escritório sem valores.",
    "resumo_ceo": "Caixa projetado de R$ 420 mil.",
    "cruzamentos": [
        {
            "id": "c1",
            "titulo": "Gargalo em Execuções",
            "severidade": "alta",
            "setores_ids": ["execucao"],
            "evidencias": ["19 vencidas", "R$ 4,4 mi parados"],
            "acao_sugerida": "Mutirão de baixas",
            "restrito_ceo": False,
        },
        {
            "id": "c2",
            "titulo": "Risco de margem societária",
            "severidade": "alta",
            "setores_ids": ["execucao", "financeiro"],
            "evidencias": ["R$ 120 mil em risco"],
            "acao_sugerida": "Rever contrato",
            "restrito_ceo": True,
        },
    ],
    "setores": [
        {"id": "execucao", "nome": "Execuções", "saude": "atencao", "nota_ceo": "R$ 4,4 mi em alvarás"},
        {"id": "comercial", "nome": "Comercial", "saude": "ok", "nota_ceo": "Ticket R$ 8 mil"},
        {"id": "financeiro", "nome": "Financeiro", "saude": "ok", "nota_ceo": "Caixa R$ 400 mil"},
    ],
    "funcionarios": [
        {"nome": "Matheus", "setor_id": "execucao", "setor": "Execuções", "nota_ceo": "Feedback reservado"},
        {"nome": "Gilberto", "setor_id": "comercial", "setor": "Comercial", "nota_ceo": "Meta R$ 100 mil"},
    ],
}


def test_ceo_ve_tudo():
    res = filtrar_painel_estrategico(AMOSTRA, "ceo")
    assert res["escopo"]["visao"] == "global"
    assert len(res["setores"]) == 3
    assert len(res["cruzamentos"]) == 2
    assert "nota_ceo" in res["setores"][0]
    assert "R$ 4,4 mi" in res["setores"][0]["nota_ceo"]


def test_coord_ve_apenas_juridico_sem_rs_e_sem_nota_ceo():
    res = filtrar_painel_estrategico(AMOSTRA, "coord")
    ids = {s["id"] for s in res["setores"]}
    assert ids == {"execucao"}
    assert "nota_ceo" not in res["setores"][0]
    assert "resumo_ceo" not in res
    assert len(res["cruzamentos"]) == 1
    assert "R$" not in str(res)


def test_lider_ve_apenas_seu_setor():
    res = filtrar_painel_estrategico(AMOSTRA, "lider", setor_usuario="Execuções e Cálculos")
    assert [s["id"] for s in res["setores"]] == ["execucao"]
    assert [f["nome"] for f in res["funcionarios"]] == ["Matheus"]
    assert "nota_ceo" not in res["funcionarios"][0]


def test_cfin_ve_financeiro_e_pode_rs_mas_nao_nota_ceo():
    res = filtrar_painel_estrategico(AMOSTRA, "cfin")
    assert [s["id"] for s in res["setores"]] == ["financeiro"]
    assert res["escopo"]["pode_ver_rs"] is True
    assert "nota_ceo" not in res["setores"][0]

def test_metricas_ao_vivo_ceo_agrega_tudo():
    hoje = datetime.date(2026, 12, 23)
    projetos = [
        {"setor": "Execuções", "situacao": "em andamento", "fim": datetime.date(2026, 12, 20)},
        {"setor": "Comercial", "situacao": "concluído", "fim": datetime.date(2026, 12, 10)},
        {"setor": "Comercial", "situacao": "em andamento", "fim": datetime.date(2026, 12, 30)},
    ]
    checkins = [
        {"data": hoje, "pessoa": "Matheus", "setor_usuario": "Execuções", "trava": "PJe-Calc travou em R$ 50 mil"},
        {"data": hoje, "pessoa": "Lara", "setor_usuario": "Controladoria", "trava": "Nenhuma"},
    ]
    problemas = [
        {"pessoa": "Gilberto", "onde": "Comercial", "gravidade": "alta", "texto": "Lead sem retorno", "situacao": "aberto"},
        {"pessoa": "Matheus", "onde": "Execuções", "gravidade": "média", "texto": "Resolvido", "situacao": "resolvido"},
    ]

    res = agregar_metricas_ao_vivo(projetos, checkins, problemas, "ceo", hoje=hoje)
    assert res["projetos_ativos"] == 2
    assert res["projetos_atrasados"] == 1
    assert res["checkins_hoje"] == 2
    assert res["travas_7d"] == 1
    assert res["problemas_abertos"] == 1
    assert res["problemas_alta"] == 1
    assert "R$ 50 mil" in res["ultimas_travas"][0]["trava"]


def test_metricas_ao_vivo_lider_filtra_setor_e_mascara_rs():
    hoje = datetime.date(2026, 12, 23)
    projetos = [
        {"setor": "Execuções", "situacao": "em andamento", "fim": datetime.date(2026, 12, 20)},
        {"setor": "Comercial", "situacao": "em andamento", "fim": datetime.date(2026, 12, 20)},
    ]
    checkins = [
        {"data": hoje, "pessoa": "Matheus", "setor_usuario": "Execuções", "trava": "Alvará de R$ 80 mil travado"},
        {"data": hoje, "pessoa": "Gilberto", "setor_usuario": "Comercial", "trava": "CRM lento"},
    ]
    problemas = [
        {"pessoa": "Gilberto", "onde": "Comercial", "gravidade": "alta", "texto": "Fora do setor", "situacao": "aberto"},
    ]

    res = agregar_metricas_ao_vivo(projetos, checkins, problemas, "lider", setor_usuario="Execuções", hoje=hoje)
    assert res["projetos_ativos"] == 1
    assert res["problemas_abertos"] == 0
    assert res["travas_7d"] == 1
    assert "R$" not in res["ultimas_travas"][0]["trava"]


@pytest.mark.parametrize("perfil", ["adv", "est", "colab"])
def test_perfis_operacionais_bloqueados(perfil):
    with pytest.raises(PermissionError):
        filtrar_painel_estrategico(AMOSTRA, perfil)