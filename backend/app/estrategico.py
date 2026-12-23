"""Regras de recorte RBAC e sanitizacao do Painel Estrategico."""

from copy import deepcopy
import re
import unicodedata
from typing import Any
import datetime

PERFIS_AUTORIZADOS = {"ceo", "coord", "ctr", "cfin", "ccom", "cmkt", "lider"}
PERFIS_COM_RS = {"ceo", "cfin"}

SETORES_POR_PERFIL: dict[str, set[str]] = {
    "coord": {
        "prazos",
        "execucao",
        "calculos",
        "iniciais",
        "acordos",
        "controladoria",
        "sucesso",
    },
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

RE_VALOR_RS = re.compile(
    r"R\$\s*[\d.,]+(?:\s*(?:mil|mi|milh(?:ões|oes)|bi))?", re.IGNORECASE
)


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
            "visao": "global"
            if eh_ceo
            else ("setor" if perfil == "lider" else "coordenacao"),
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


TRAVAS_VAZIAS = {
    "",
    "-",
    "nao",
    "nada",
    "nenhum",
    "nenhuma",
    "sem trava",
    "sem travas",
    "ok",
}
SITUACOES_ENCERRADAS = {"concluido", "cancelado", "arquivado", "resolvido", "fechado"}
GRAVIDADES_ALTAS = {"alta", "critica", "urgente"}


def _identificar_setores(texto: str) -> set[str]:
    norm = _norm(texto)
    if not norm:
        return set()
    encontrados: set[str] = set()
    for chaves, ids in MAPA_SETOR_LIDER:
        if any(c in norm for c in chaves):
            encontrados.update(ids)
    return encontrados


def _como_data(v: Any) -> datetime.date | None:
    if isinstance(v, datetime.datetime):
        return v.date()
    if isinstance(v, datetime.date):
        return v
    if isinstance(v, str) and len(v) >= 10:
        try:
            return datetime.date.fromisoformat(v[:10])
        except ValueError:
            return None
    return None


def _iso_curto(v: Any) -> str:
    if isinstance(v, datetime.datetime):
        return v.strftime("%Y-%m-%dT%H:%M")
    if isinstance(v, datetime.date):
        return v.isoformat()
    return str(v or "")


def _trava_valida(texto: str) -> bool:
    return _norm(texto) not in TRAVAS_VAZIAS


def agregar_metricas_ao_vivo(
    projetos: list[dict[str, Any]],
    checkins: list[dict[str, Any]],
    problemas: list[dict[str, Any]],
    perfil: str,
    setor_usuario: str = "",
    hoje: datetime.date | None = None,
) -> dict[str, Any]:
    """Calcula indicadores operacionais em tempo real respeitando o recorte RBAC."""
    if perfil not in PERFIS_AUTORIZADOS:
        raise PermissionError("Perfil sem acesso ao Painel Estratégico.")

    permitidos = setores_permitidos(perfil, setor_usuario)
    pode_rs = perfil in PERFIS_COM_RS
    ref_hoje = hoje or datetime.date.today()
    limite_7d = ref_hoje - datetime.timedelta(days=7)

    def _visivel(texto_setor: str) -> bool:
        if permitidos is None:
            return True
        return bool(_identificar_setores(texto_setor) & permitidos)

    proj_ativos = 0
    proj_atrasados = 0
    for p in projetos:
        if not _visivel(str(p.get("setor") or "")):
            continue
        if _norm(str(p.get("situacao") or "")) in SITUACOES_ENCERRADAS:
            continue
        proj_ativos += 1
        fim = _como_data(p.get("fim"))
        if fim and fim < ref_hoje:
            proj_atrasados += 1

    checkins_hoje = 0
    travas_recentes: list[dict[str, Any]] = []
    for c in checkins:
        if not _visivel(str(c.get("setor_usuario") or c.get("setor") or "")):
            continue
        dt = _como_data(c.get("data"))
        if dt == ref_hoje:
            checkins_hoje += 1
        if dt and dt >= limite_7d and _trava_valida(str(c.get("trava") or "")):
            travas_recentes.append(
                {
                    "pessoa": str(c.get("pessoa") or ""),
                    "setor": str(c.get("setor_usuario") or c.get("setor") or ""),
                    "trava": str(c.get("trava") or "").strip(),
                    "data": _iso_curto(dt),
                }
            )

    prob_abertos = 0
    prob_alta = 0
    ultimos_problemas: list[dict[str, Any]] = []
    for pr in problemas:
        texto_setor = f"{pr.get('onde') or ''} {pr.get('setor_usuario') or ''}"
        if not _visivel(texto_setor):
            continue
        if _norm(str(pr.get("situacao") or "aberto")) in SITUACOES_ENCERRADAS:
            continue
        prob_abertos += 1
        grav = str(pr.get("gravidade") or "média")
        if _norm(grav) in GRAVIDADES_ALTAS:
            prob_alta += 1
        if len(ultimos_problemas) < 5:
            ultimos_problemas.append(
                {
                    "pessoa": str(pr.get("pessoa") or ""),
                    "onde": str(pr.get("onde") or ""),
                    "gravidade": grav,
                    "texto": str(pr.get("texto") or "").strip(),
                    "criado_em": _iso_curto(pr.get("criado_em")),
                }
            )

    resultado: dict[str, Any] = {
        "calculado_em": datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        "projetos_ativos": proj_ativos,
        "projetos_atrasados": proj_atrasados,
        "problemas_abertos": prob_abertos,
        "problemas_alta": prob_alta,
        "checkins_hoje": checkins_hoje,
        "travas_7d": len(travas_recentes),
        "ultimas_travas": travas_recentes[:5],
        "ultimos_problemas": ultimos_problemas,
    }
    return resultado if pode_rs else _mascarar_rs(resultado)


def coletar_metricas_ao_vivo(
    conn: Any, perfil: str, setor_usuario: str = ""
) -> dict[str, Any]:
    """Consulta o PostgreSQL em tempo real para compor o pulso operacional do painel."""
    projetos = conn.execute(
        """
        SELECT id, titulo, setor, responsavel, fim, situacao
        FROM projetos
        ORDER BY alterado_em DESC NULLS LAST, criado_em DESC
        """
    ).fetchall()
    checkins = conn.execute(
        """
        SELECT c.id, c.data, c.pessoa, c.trava, c.humor, c.criado_em,
               COALESCE(u.setor, '') AS setor_usuario
        FROM checkins c
        LEFT JOIN usuarios u ON u.id = c.usuario_id
        WHERE c.data >= CURRENT_DATE - INTERVAL '7 days'
        ORDER BY c.criado_em DESC
        """
    ).fetchall()
    problemas = conn.execute(
        """
        SELECT p.id, p.pessoa, p.onde, p.gravidade, p.texto, p.situacao, p.criado_em,
               COALESCE(u.setor, '') AS setor_usuario
        FROM problemas p
        LEFT JOIN usuarios u ON u.id = p.usuario_id
        ORDER BY p.criado_em DESC
        """
    ).fetchall()
    return agregar_metricas_ao_vivo(
        projetos, checkins, problemas, perfil, setor_usuario
    )
