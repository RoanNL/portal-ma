"""Modulo operacional (Marketing, Comercial e Adm-Financeiro) com fila de validacao e webhook."""
from __future__ import annotations

import datetime
import re
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

from ..auth import exigir_ceo_ou_automacao, exigir_usuario, sem_rs
from ..db import get_conn, registrar_auditoria
from ..realtime import notificar_evento

router = APIRouter(tags=["operacao"])

SETORES_VALIDOS = {"marketing", "comercial", "financeiro"}

STATUS_VALIDOS = {
    "a_fazer",
    "em_andamento",
    "aguardando_validacao",
    "aprovado",
    "ajuste_solicitado",
    "concluido",
    "arquivado",
}

PRIORIDADES_VALIDAS = {"alta", "media", "baixa"}

CATEGORIAS_POR_SETOR: dict[str, set[str]] = {
    "marketing": {"tema", "criativo", "campanha", "tarefa", "automacao"},
    "comercial": {"tarefa", "proposta", "followup", "campanha", "automacao"},
    "financeiro": {"tarefa", "aprovacao", "pagamento", "rotina", "automacao"},
}

ACESSO_SETOR: dict[str, set[str]] = {
    "marketing": {"ceo", "coord", "cmkt", "colab"},
    "comercial": {"ceo", "coord", "ccom", "colab"},
    "financeiro": {"ceo", "cfin"},
}

VALIDADORES_SETOR: dict[str, set[str]] = {
    "marketing": {"ceo", "coord", "cmkt"},
    "comercial": {"ceo", "coord", "ccom"},
    "financeiro": {"ceo", "cfin"},
}

PERFIS_COM_RS = {"ceo", "cfin"}


class OperacaoItemIn(BaseModel):
    id: str = ""
    categoria: str = "tarefa"
    titulo: str
    descricao: str = ""
    status: str = ""
    prioridade: str = "media"
    responsavel: str = ""
    prazo: str = ""
    link_externo: str = ""
    detalhes: dict[str, Any] = Field(default_factory=dict)


class OperacaoWebhookIn(OperacaoItemIn):
    setor: str
    origem: str = "automacao"
    criado_por: str = ""


class ValidacaoIn(BaseModel):
    decisao: str  # "aprovado" | "ajuste_solicitado"
    feedback: str = ""


def _novo_id(prefixo: str) -> str:
    t = datetime.datetime.now()
    return f"{prefixo}-{t:%Y%m%d%H%M%S}{t.microsecond // 1000:03d}"


def _iso(v: Any) -> str:
    if isinstance(v, datetime.datetime):
        return v.strftime("%Y-%m-%dT%H:%M")
    if isinstance(v, datetime.date):
        return v.isoformat()
    return str(v or "")


def _parse_date(v: Any) -> datetime.date | None:
    if not v:
        return None
    try:
        return datetime.date.fromisoformat(str(v)[:10])
    except ValueError:
        return None


def _sanitizar_link(url: str) -> str:
    limpo = (url or "").strip()[:1000]
    if not limpo:
        return ""
    if not re.match(r"^https?://", limpo, flags=re.IGNORECASE):
        raise ValueError("O link externo precisa começar com http:// ou https://.")
    return limpo


def verificar_permissao_setor(setor: str, perfil: str, *, validar: bool = False) -> None:
    if setor not in SETORES_VALIDOS:
        raise ValueError("Setor operacional desconhecido.")
    mapa = VALIDADORES_SETOR if validar else ACESSO_SETOR
    if perfil not in mapa[setor]:
        raise PermissionError(
            "Sem permissão para validar itens deste setor."
            if validar
            else "Sem permissão para acessar este setor."
        )


def normalizar_item_operacao(
    setor: str,
    body: OperacaoItemIn,
    *,
    origem: str = "manual",
    criado_por: str = "",
) -> dict[str, Any]:
    setor_norm = (setor or "").strip().lower()
    if setor_norm not in SETORES_VALIDOS:
        raise ValueError("Setor inválido (use: marketing, comercial ou financeiro).")

    titulo = re.sub(r"\s+", " ", (body.titulo or "")).strip()[:300]
    if not titulo:
        raise ValueError("Informe o título do item.")

    categoria = (body.categoria or "tarefa").strip().lower()
    if categoria not in CATEGORIAS_POR_SETOR[setor_norm]:
        categoria = "tarefa"

    origem_norm = "automacao" if (origem or "").strip().lower() == "automacao" else "manual"

    status_norm = (body.status or "").strip().lower()
    if not status_norm:
        if origem_norm == "automacao" and categoria in {"tema", "criativo", "aprovacao", "proposta"}:
            status_norm = "aguardando_validacao"
        else:
            status_norm = "a_fazer"
    if status_norm not in STATUS_VALIDOS:
        raise ValueError("Status inválido.")

    prioridade = (body.prioridade or "media").strip().lower()
    if prioridade not in PRIORIDADES_VALIDAS:
        prioridade = "media"

    item_id = re.sub(r"[^a-zA-Z0-9._-]", "", (body.id or "").strip())[:120]
    if not item_id:
        item_id = _novo_id(setor_norm[:3])

    detalhes = body.detalhes if isinstance(body.detalhes, dict) else {}

    return {
        "id": item_id,
        "setor": setor_norm,
        "categoria": categoria,
        "titulo": titulo,
        "descricao": (body.descricao or "").strip()[:4000],
        "status": status_norm,
        "prioridade": prioridade,
        "responsavel": (body.responsavel or "").strip()[:120],
        "prazo": _parse_date(body.prazo),
        "origem": origem_norm,
        "link_externo": _sanitizar_link(body.link_externo),
        "detalhes": detalhes,
        "criado_por": (criado_por or "").strip()[:120],
    }


def _serializar_item(r: dict[str, Any], *, pode_rs: bool) -> dict[str, Any]:
    item = {
        "id": r["id"],
        "setor": r["setor"],
        "categoria": r["categoria"],
        "titulo": r["titulo"],
        "descricao": r["descricao"],
        "status": r["status"],
        "prioridade": r["prioridade"],
        "responsavel": r["responsavel"],
        "prazo": _iso(r["prazo"]),
        "origem": r["origem"],
        "link_externo": r["link_externo"],
        "detalhes": r["detalhes"] or {},
        "validado_por": r["validado_por"],
        "validado_em": _iso(r["validado_em"]),
        "feedback_validacao": r["feedback_validacao"],
        "criado_por": r["criado_por"],
        "criado_em": _iso(r["criado_em"]),
        "alterado_em": _iso(r["alterado_em"]),
    }
    return item if pode_rs else sem_rs(item)


@router.get("/privado/operacao/{setor}.json")
def listar_operacao_setor(
    setor: str,
    incluir_arquivados: bool = Query(default=False),
    u: dict[str, Any] = Depends(exigir_usuario),
) -> dict[str, Any]:
    setor_norm = setor.strip().lower()
    try:
        verificar_permissao_setor(setor_norm, u["perfil"])
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))

    with get_conn() as conn:
        if incluir_arquivados:
            rows = conn.execute(
                "SELECT * FROM operacao_itens WHERE setor = %s ORDER BY alterado_em DESC, criado_em DESC",
                (setor_norm,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM operacao_itens
                WHERE setor = %s AND status != 'arquivado'
                ORDER BY
                    CASE status
                        WHEN 'aguardando_validacao' THEN 1
                        WHEN 'ajuste_solicitado' THEN 2
                        WHEN 'em_andamento' THEN 3
                        WHEN 'a_fazer' THEN 4
                        WHEN 'aprovado' THEN 5
                        ELSE 6
                    END,
                    alterado_em DESC
                """,
                (setor_norm,),
            ).fetchall()

    pode_rs = u["perfil"] in PERFIS_COM_RS
    itens = [_serializar_item(r, pode_rs=pode_rs) for r in rows]
    resumo = {
        "total": len(itens),
        "aguardando_validacao": sum(1 for i in itens if i["status"] == "aguardando_validacao"),
        "em_andamento": sum(1 for i in itens if i["status"] in {"a_fazer", "em_andamento"}),
        "ajuste_solicitado": sum(1 for i in itens if i["status"] == "ajuste_solicitado"),
        "aprovados": sum(1 for i in itens if i["status"] in {"aprovado", "concluido"}),
        "da_automacao": sum(1 for i in itens if i["origem"] == "automacao"),
    }
    return {
        "setor": setor_norm,
        "pode_validar": u["perfil"] in VALIDADORES_SETOR[setor_norm],
        "categorias": sorted(CATEGORIAS_POR_SETOR[setor_norm]),
        "resumo": resumo,
        "itens": itens,
    }


@router.post("/api/operacao/{setor}")
def salvar_item_operacao(
    setor: str,
    body: OperacaoItemIn,
    u: dict[str, Any] = Depends(exigir_usuario),
) -> dict[str, Any]:
    setor_norm = setor.strip().lower()
    try:
        verificar_permissao_setor(setor_norm, u["perfil"])
        ev = normalizar_item_operacao(setor_norm, body, origem="manual", criado_por=u["nome"])
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    atualizacao = bool((body.id or "").strip())

    with get_conn() as conn:
        if atualizacao:
            ant = conn.execute(
                "SELECT * FROM operacao_itens WHERE id = %s AND setor = %s FOR UPDATE",
                (ev["id"], setor_norm),
            ).fetchone()
            if not ant:
                raise HTTPException(status_code=404, detail="Item não encontrado neste setor.")
            conn.execute(
                """
                UPDATE operacao_itens
                SET categoria = %s, titulo = %s, descricao = %s, status = %s,
                    prioridade = %s, responsavel = %s, prazo = %s,
                    link_externo = %s, detalhes = %s, alterado_em = NOW()
                WHERE id = %s
                """,
                (
                    ev["categoria"],
                    ev["titulo"],
                    ev["descricao"],
                    ev["status"],
                    ev["prioridade"],
                    ev["responsavel"],
                    ev["prazo"],
                    ev["link_externo"],
                    Jsonb(ev["detalhes"]),
                    ev["id"],
                ),
            )
        else:
            conn.execute(
                """
                INSERT INTO operacao_itens (
                    id, setor, categoria, titulo, descricao, status, prioridade,
                    responsavel, prazo, origem, link_externo, detalhes, criado_por, usuario_id
                )
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """,
                (
                    ev["id"],
                    ev["setor"],
                    ev["categoria"],
                    ev["titulo"],
                    ev["descricao"],
                    ev["status"],
                    ev["prioridade"],
                    ev["responsavel"],
                    ev["prazo"],
                    ev["origem"],
                    ev["link_externo"],
                    Jsonb(ev["detalhes"]),
                    ev["criado_por"],
                    u["id"],
                ),
            )

        registrar_auditoria(
            conn,
            usuario_id=u["id"],
            quem_nome=u["nome"],
            acao="atualizou item" if atualizacao else "criou item",
            entidade=f"operacao_{setor_norm}",
            entidade_id=ev["id"],
            alvo=ev["titulo"],
            depois={"categoria": ev["categoria"], "status": ev["status"]},
        )
        notificar_evento(conn, tipo=f"operacao:{setor_norm}", chave=ev["id"], setor=setor_norm)

    return {"ok": True, "id": ev["id"]}


@router.post("/api/operacao/{setor}/{item_id}/validar")
def validar_item_operacao(
    setor: str,
    item_id: str,
    body: ValidacaoIn,
    u: dict[str, Any] = Depends(exigir_usuario),
) -> dict[str, Any]:
    setor_norm = setor.strip().lower()
    try:
        verificar_permissao_setor(setor_norm, u["perfil"], validar=True)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    decisao = (body.decisao or "").strip().lower()
    if decisao not in {"aprovado", "ajuste_solicitado"}:
        raise HTTPException(status_code=400, detail="Decisão deve ser 'aprovado' ou 'ajuste_solicitado'.")

    feedback = re.sub(r"\s+", " ", (body.feedback or "")).strip()[:1000]
    if decisao == "ajuste_solicitado" and not feedback:
        raise HTTPException(status_code=400, detail="Informe o que precisa ser ajustado.")

    with get_conn() as conn:
        ant = conn.execute(
            "SELECT * FROM operacao_itens WHERE id = %s AND setor = %s FOR UPDATE",
            (item_id, setor_norm),
        ).fetchone()
        if not ant:
            raise HTTPException(status_code=404, detail="Item não encontrado neste setor.")

        conn.execute(
            """
            UPDATE operacao_itens
            SET status = %s, validado_por = %s, validado_em = NOW(),
                feedback_validacao = %s, alterado_em = NOW()
            WHERE id = %s
            """,
            (decisao, u["nome"], feedback, item_id),
        )
        registrar_auditoria(
            conn,
            usuario_id=u["id"],
            quem_nome=u["nome"],
            acao="aprovou item" if decisao == "aprovado" else "solicitou ajuste",
            entidade=f"operacao_{setor_norm}",
            entidade_id=item_id,
            alvo=ant["titulo"],
            detalhe=feedback,
            depois={"status": decisao, "feedback": feedback},
        )
        notificar_evento(conn, tipo=f"operacao:{setor_norm}", chave=item_id, setor=setor_norm)

    return {"ok": True, "id": item_id, "status": decisao}


@router.post("/api/operacao/webhook")
def receber_item_automacao(
    body: OperacaoWebhookIn,
    u: dict[str, Any] = Depends(exigir_ceo_ou_automacao),
) -> dict[str, Any]:
    """Webhook autenticado (X-API-Key ou CEO) para automacoes de Marketing, Comercial e Financeiro."""
    try:
        ev = normalizar_item_operacao(
            body.setor,
            body,
            origem=body.origem or "automacao",
            criado_por=body.criado_por or u["nome"],
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO operacao_itens (
                id, setor, categoria, titulo, descricao, status, prioridade,
                responsavel, prazo, origem, link_externo, detalhes, criado_por, usuario_id
            )
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT (id) DO UPDATE SET
                categoria = EXCLUDED.categoria,
                titulo = EXCLUDED.titulo,
                descricao = EXCLUDED.descricao,
                status = EXCLUDED.status,
                prioridade = EXCLUDED.prioridade,
                responsavel = EXCLUDED.responsavel,
                prazo = EXCLUDED.prazo,
                link_externo = EXCLUDED.link_externo,
                detalhes = EXCLUDED.detalhes,
                alterado_em = NOW()
            """,
            (
                ev["id"],
                ev["setor"],
                ev["categoria"],
                ev["titulo"],
                ev["descricao"],
                ev["status"],
                ev["prioridade"],
                ev["responsavel"],
                ev["prazo"],
                ev["origem"],
                ev["link_externo"],
                Jsonb(ev["detalhes"]),
                ev["criado_por"],
                u.get("id"),
            ),
        )
        registrar_auditoria(
            conn,
            usuario_id=u.get("id"),
            quem_nome=ev["criado_por"] or u["nome"],
            acao="automacao enviou item",
            entidade=f"operacao_{ev['setor']}",
            entidade_id=ev["id"],
            alvo=ev["titulo"],
            detalhe=f"categoria={ev['categoria']} status={ev['status']}",
        )
        notificar_evento(conn, tipo=f"operacao:{ev['setor']}", chave=ev["id"], setor=ev["setor"])

    return {"ok": True, "id": ev["id"], "setor": ev["setor"], "status": ev["status"]}