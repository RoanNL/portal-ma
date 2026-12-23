from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from psycopg.types.json import Jsonb

from ..auth import PLANO_PERFIS, PRAZOS_PERFIS, exigir_ceo_ou_automacao, exigir_usuario, sem_rs
from ..db import get_conn, registrar_auditoria
from ..estrategico import PERFIS_AUTORIZADOS, coletar_metricas_ao_vivo, filtrar_painel_estrategico
from ..realtime import notificar_evento

from ..claude_engine import reanalisar_painel_estrategico
from ..config import settings


router = APIRouter(tags=["snapshots"])

SO_CEO_CHAVES = {
    "pessoas", "mapas", "ceo", "equipe", "avaliacao", "acordos",
    "receita", "perfil", "encaixe", "estrategia-sindical",
}

class SnapshotIn(BaseModel):
    payload: dict[str, Any] | list[Any]
    restrito_ceo: bool = False
    contem_rs: bool = False
    gerado_em: str | None = None


def _buscar_snapshot(chave: str) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM snapshots_dados WHERE chave = %s", (chave,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail=f"sem dado para '{chave}'")
    return row


@router.put("/api/snapshots/{chave}")
def gravar_snapshot(chave: str, body: SnapshotIn, u: dict[str, Any] = Depends(exigir_ceo_ou_automacao)) -> dict[str, Any]:
    """Permite ao CEO ou job autenticado atualizar um snapshot JSONB no Postgres."""
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO snapshots_dados (chave, payload, restrito_ceo, contem_rs, gerado_em, atualizado_em)
            VALUES (%s, %s, %s, %s, %s, NOW())
            ON CONFLICT (chave) DO UPDATE SET
                payload = EXCLUDED.payload,
                restrito_ceo = EXCLUDED.restrito_ceo,
                contem_rs = EXCLUDED.contem_rs,
                gerado_em = EXCLUDED.gerado_em,
                atualizado_em = NOW()
            """,
            (chave, Jsonb(body.payload), body.restrito_ceo or (chave in SO_CEO_CHAVES), body.contem_rs, body.gerado_em),
        )
        registrar_auditoria(
            conn,
            usuario_id=u["id"],
            quem_nome=u["nome"],
            acao="atualizou snapshot",
            entidade="snapshots_dados",
            entidade_id=chave,
        )

        eh_restrito = body.restrito_ceo or (chave in SO_CEO_CHAVES)
        notificar_evento(conn, tipo="snapshot", chave=chave, restrito_ceo=eh_restrito)
    return {"ok": True, "chave": chave}


@router.get("/privado/painel-prazos.json")
def ler_painel_prazos(u: dict[str, Any] = Depends(exigir_usuario)) -> Any:
    if u["perfil"] not in PRAZOS_PERFIS:
        raise HTTPException(status_code=403, detail="só CEO, coordenação, Controladoria, líderes e advogados")
    return _buscar_snapshot("painel-prazos")["payload"]


@router.get("/privado/plano2027.json")
def ler_plano2027(u: dict[str, Any] = Depends(exigir_usuario)) -> Any:
    if u["perfil"] not in PLANO_PERFIS:
        raise HTTPException(status_code=403, detail="só o CEO e as coordenações")
    d = _buscar_snapshot("plano2027")["payload"]
    if u["perfil"] == "ceo":
        return d
    return {
        "gerado_em": d.get("gerado_em"),
        "fonte": d.get("fonte"),
        "metas": sem_rs(d.get("metas") or {}),
    }


@router.get("/privado/relatorios.json")
def ler_relatorios(u: dict[str, Any] = Depends(exigir_usuario)) -> Any:
    d = _buscar_snapshot("relatorios")["payload"]
    return d if u["perfil"] in ("ceo", "cfin") else sem_rs(d)

@router.get("/privado/painel-estrategico.json")
def ler_painel_estrategico(u: dict[str, Any] = Depends(exigir_usuario)) -> Any:
    if u["perfil"] not in PERFIS_AUTORIZADOS:
        raise HTTPException(status_code=403, detail="só CEO, coordenações e líderes de setor")
    payload = _buscar_snapshot("painel-estrategico")["payload"]
    try:
        resultado = filtrar_painel_estrategico(
            payload,
            perfil=u["perfil"],
            setor_usuario=u.get("setor") or "",
        )
        with get_conn() as conn:
            resultado["ao_vivo"] = coletar_metricas_ao_vivo(
                conn,
                perfil=u["perfil"],
                setor_usuario=u.get("setor") or "",
            )
        return resultado
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))

class ReanaliseIn(BaseModel):
    foco: str = ""


@router.get("/api/estrategico/status")
def status_motor_ia(_: dict[str, Any] = Depends(exigir_usuario)) -> dict[str, Any]:
    return {
        "claude_ativo": settings.claude_ativo,
        "modelo_estrategico": settings.claude_model_strategic,
        "modelo_rapido": settings.claude_model_fast,
    }


@router.post("/api/estrategico/reanalisar")
def acionar_reanalise_estrategica(
    body: ReanaliseIn | None = None,
    u: dict[str, Any] = Depends(exigir_ceo_ou_automacao),
) -> dict[str, Any]:
    if not settings.claude_ativo:
        raise HTTPException(
            status_code=503,
            detail="API do Claude ainda não configurada (defina ANTHROPIC_API_KEY no servidor).",
        )
    try:
        with get_conn() as conn:
            return reanalisar_painel_estrategico(
                conn,
                usuario_id=u.get("id"),
                quem_nome=u["nome"],
                foco_extra=(body.foco if body else ""),
            )
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@router.get("/privado/{chave}.json")
def ler_snapshot_privado(chave: str, u: dict[str, Any] = Depends(exigir_usuario)) -> Any:
    if chave in SO_CEO_CHAVES and u["perfil"] != "ceo":
        raise HTTPException(status_code=403, detail="só o CEO")
    row = _buscar_snapshot(chave)
    if row["restrito_ceo"] and u["perfil"] != "ceo":
        raise HTTPException(status_code=403, detail="só o CEO")
    payload = row["payload"]
    if row["contem_rs"] and u["perfil"] not in ("ceo", "cfin"):
        return sem_rs(payload)
    return payload

