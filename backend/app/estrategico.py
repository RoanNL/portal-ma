"""Regras de recorte RBAC e sanitizacao do Painel Estrategico."""
from copy import deepcopy
import re
import unicodedata
from typing import Any

PERFIS_AUTORIZADOS = {"ceo", "coord", "ctr", "cfin", "ccom", "cmkt", "lider"}
PERFIS_COM_RS = {"ceo", "cfin"}

SETORES_POR_PERFIL: dict[str, set[str]] = {
    "coord": {"prazos", "execucao", "calculos", "iniciais", "acordos", "controladoria", "sucesso"},
    "ctr": {"controladoria", "sucesso"},
    "cfin": {"financeiro", "administrativo"},
    "ccom": {"comercial"},
    "cmkt": {"marketing"},
}

MAPA_SETOR_LIDER: list[tuple[tuple[str, ...], set[str]]] = [
    (("prazo", "memorial"), {"prazos"}),
    (("execu", "calculo"), {"execucao", "calculos"}),
    (("inicia",), {"iniciais"}),
    (("acordo",), {"acordos"}),
    (("controlad",), {"controladoria"}),
    (("sucesso", "cliente", "audiencia"), {"sucesso"}),
    (("comercial", "venda"), {"comercial"}),
    (("marketing", "mkt"), {"marketing"}),
    (("financ", "adm"), {"financeiro", "administrativo"}),
]

RE_VALOR_RS = re.compile(r"R\$\s*[\d.,]+(?:\s*(?:mil|mi|milh(?:ões|oes)|bi))?", re.IGNORECASE)


def _norm(texto: str) -> str:
    s = unicodedata.normalize("NFD", texto or "")
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn").lower().strip()


def setores_permitidos(perfil: str, setor_usuario: str = "") -> set[str] | None:
    """Retorna None para acesso total (CEO) ou o conjunto de IDs de setor permitidos."""
    if perfil == "ceo":
        return None
    if perfil in SETORES_POR_PERFIL:
        return set(SETORES_POR_PERFIL[perfil])
    if perfil == "lider":
        norm = _norm(setor_usuario)
        encontrados: set[str] = set()
        for chaves, ids in MAPA_SETOR_LIDER:
            if any(c in norm for c in chaves):
                encontrados.update(ids)
        return encontrados
    raise PermissionError("Perfil sem acesso ao Painel Estratégico.")


def _mascarar_rs(valor: Any) -> Any:
    if isinstance(valor, str):
        return RE_VALOR_RS.sub("[valor restrito]", valor)
    if isinstance(valor, list):
        return [_mascarar_rs(v) for v in valor]
    if isinstance(valor, dict):
        return {k: _mascarar_rs(v) for k, v in valor.items()}
    return valor


def filtrar_painel_estrategico(
    payload: dict[str, Any],
    perfil: str,
    setor_usuario: str = "",
) -> dict[str, Any]:
    """Aplica filtro de setor, remove notas exclusivas do CEO e mascara R$ quando necessario."""
    if perfil not in PERFIS_AUTORIZADOS:
        raise PermissionError("Perfil sem acesso ao Painel Estratégico.")

    dados = deepcopy(payload or {})
    permitidos = setores_permitidos(perfil, setor_usuario)
    eh_ceo = perfil == "ceo"
    pode_rs = perfil in PERFIS_COM_RS

    setores = dados.get("setores") or []
    funcionarios = dados.get("funcionarios") or []
    cruzamentos = dados.get("cruzamentos") or []

    if permitidos is not None:
        setores = [s for s in setores if s.get("id") in permitidos]
        funcionarios = [f for f in funcionarios if f.get("setor_id") in permitidos]
        cruzamentos = [
            c
            for c in cruzamentos
            if not c.get("restrito_ceo")
            and (not c.get("setores_ids") or bool(set(c["setores_ids"]) & permitidos))
        ]

    if not eh_ceo:
        for s in setores:
            s.pop("nota_ceo", None)
        for f in funcionarios:
            f.pop("nota_ceo", None)
        dados.pop("resumo_ceo", None)

    resultado: dict[str, Any] = {
        "gerado_em": dados.get("gerado_em", ""),
        "fonte": dados.get("fonte", ""),
        "escopo": {
            "perfil": perfil,
            "visao": "global" if eh_ceo else ("setor" if perfil == "lider" else "coordenacao"),
            "setores_visiveis": [s.get("nome") for s in setores],
            "pode_ver_rs": pode_rs,
        },
        "resumo_executivo": dados.get("resumo_executivo", ""),
        "cruzamentos": cruzamentos,
        "setores": setores,
        "funcionarios": funcionarios,
    }
    if eh_ceo and dados.get("resumo_ceo"):
        resultado["resumo_ceo"] = dados["resumo_ceo"]

    if not pode_rs:
        resultado = _mascarar_rs(resultado)

    return resultado