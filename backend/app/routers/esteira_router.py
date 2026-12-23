import datetime
import re
import unicodedata
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

from ..auth import JURIDICO, SENIOR, eh_ctr, exigir_ceo_ou_automacao, exigir_usuario
from ..db import get_conn, registrar_auditoria
from ..realtime import notificar_evento

router = APIRouter(tags=["esteira"])

RADRE = re.compile(r"(?<!\d)(\d{7}-\d{2})(?![\d.])")


def _iso(v: Any) -> str:
    if isinstance(v, datetime.datetime):
        return v.strftime("%Y-%m-%dT%H:%M")
    if isinstance(v, datetime.date):
        return v.isoformat()
    return str(v or "")


def _extrair_processo(texto: str) -> str:
    m = RADRE.search(texto or "")
    return m.group(1) if m else ""


class ConferidoIn(BaseModel):
    raiz: str
    arquivo: str
    pasta: str = ""
    hash_sha256: str = ""
    obs: str = ""


class ProtocoloIn(BaseModel):
    raiz: str
    arquivo: str
    pasta: str = ""
    data: str = ""
    numero: str = ""
    obs: str = ""

class EsteiraEventoIn(BaseModel):
    acao: str
    arquivo: str
    pasta: str = ""
    raiz: str = ""
    processo: str = ""
    sufixo: str = ""
    de_arquivo: str = ""
    quem: str = ""
    perfil: str = ""
    hash_sha256: str = ""
    erros: list[str] = Field(default_factory=list)
    pessoa_destino: str = ""
    motivo: str = ""

@router.get("/privado/banco/esteira.json")
def listar_eventos_esteira(u: dict[str, Any] = Depends(exigir_usuario)) -> list[dict[str, Any]]:
    if u["perfil"] not in JURIDICO and not eh_ctr(u):
        raise HTTPException(status_code=403, detail="só a operação jurídica")
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM esteira_eventos ORDER BY quando ASC").fetchall()
    return [
        {
            "acao": r["acao"], "arquivo": r["arquivo"], "pasta": r["pasta"], "sufixo": r["sufixo"],
            "de": r["de_arquivo"], "quem": r["quem"], "perfil": r["perfil"], "quando": _iso(r["quando"]),
            "hash": r["hash_sha256"], "erros": r["erros"], "pessoa": r["pessoa_destino"], "motivo": r["motivo"],
        }
        for r in rows
    ]


@router.get("/privado/banco/conferencias.json")
def listar_conferencias(u: dict[str, Any] = Depends(exigir_usuario)) -> list[dict[str, Any]]:
    if u["perfil"] not in JURIDICO and not eh_ctr(u):
        raise HTTPException(status_code=403, detail="só a operação jurídica")
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM conferencias ORDER BY quando ASC").fetchall()
    return [
        {
            "raiz": r["raiz"], "pasta": r["pasta"], "processo": r["processo"], "arquivo": r["arquivo"],
            "hash": r["hash_sha256"], "quem": r["quem"], "perfil": r["perfil"],
            "quando": _iso(r["quando"]), "obs": r["obs"],
        }
        for r in rows
    ]


@router.get("/privado/banco/protocolos.json")
def listar_protocolos(u: dict[str, Any] = Depends(exigir_usuario)) -> list[dict[str, Any]]:
    if u["perfil"] not in JURIDICO and not eh_ctr(u):
        raise HTTPException(status_code=403, detail="só a operação jurídica")
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM protocolos ORDER BY quando ASC").fetchall()
    return [
        {
            "raiz": r["raiz"], "pasta": r["pasta"], "processo": r["processo"], "arquivo": r["arquivo"],
            "data_protocolo": _iso(r["data_protocolo"]), "numero": r["numero"],
            "quem": r["quem"], "perfil": r["perfil"], "quando": _iso(r["quando"]), "obs": r["obs"],
        }
        for r in rows
    ]


@router.post("/esteira/conferido")
def registrar_conferido(body: ConferidoIn, u: dict[str, Any] = Depends(exigir_usuario)) -> dict[str, Any]:
    if not eh_ctr(u):
        raise HTTPException(status_code=403, detail="Só a Controladoria (Lara ou Alice), o coordenador ou o CEO marca Conferido.")
    raiz = unicodedata.normalize("NFC", body.raiz.strip())
    arq = unicodedata.normalize("NFC", body.arquivo.strip())
    if not raiz or not arq:
        raise HTTPException(status_code=400, detail="Informe raiz e arquivo _rev2.")
    obs = re.sub(r"\s+", " ", body.obs).strip()[:300]
    proc = _extrair_processo(f"{raiz} {body.pasta}")

    with get_conn() as conn:
        ant = conn.execute(
            "SELECT quem, quando, arquivo, hash_sha256 FROM conferencias WHERE UPPER(raiz) = UPPER(%s) ORDER BY quando DESC LIMIT 1",
            (raiz,),
        ).fetchone()
        if ant and ant["arquivo"] == arq and (not body.hash_sha256 or ant["hash_sha256"] == body.hash_sha256):
            raise HTTPException(status_code=409, detail=f"Já conferida por {ant['quem']} em {_iso(ant['quando']).replace('T', ' ')}.")

        row = conn.execute(
            """
            INSERT INTO conferencias (raiz, pasta, processo, arquivo, hash_sha256, quem, perfil, usuario_id, obs)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
            RETURNING id
            """,
            (raiz, body.pasta.strip(), proc, arq, body.hash_sha256.strip(), u["nome"], u["perfil"], u["id"], obs),
        ).fetchone()
        registrar_auditoria(
            conn,
            usuario_id=u["id"],
            quem_nome=u["nome"],
            acao="conferido",
            entidade="conferencias",
            entidade_id=str(row["id"]),
            alvo=arq,
            detalhe=obs,
            depois={"raiz": raiz, "processo": proc, "arquivo": arq},
        )
        notificar_evento(conn, tipo="conferencias", chave=str(row["id"]), setor="Controladoria")
    return {"ok": True, "msg": f"Conferido registrado: {arq}, por {u['nome']}."}


@router.post("/esteira/protocolo")
def registrar_protocolo(body: ProtocoloIn, u: dict[str, Any] = Depends(exigir_usuario)) -> dict[str, Any]:
    if u["perfil"] not in SENIOR and not eh_ctr(u):
        raise HTTPException(status_code=403, detail="Só quem protocola (advogado, líder, Controladoria, coordenador ou CEO) registra o protocolo.")

    dp_str = (body.data or "")[:10] or datetime.date.today().isoformat()
    try:
        dd = datetime.date.fromisoformat(dp_str)
    except ValueError:
        raise HTTPException(status_code=400, detail="Data do protocolo inválida.")
    hoje = datetime.date.today()
    if dd > hoje or (hoje - dd).days > 60:
        raise HTTPException(status_code=400, detail="A data do protocolo precisa ser de hoje ou dos últimos 60 dias.")

    raiz = unicodedata.normalize("NFC", body.raiz.strip())
    arq = unicodedata.normalize("NFC", body.arquivo.strip())
    pasta = body.pasta.strip()
    num = re.sub(r"[^\w ./:-]", "", body.numero)[:60].strip()
    obs = re.sub(r"\s+", " ", body.obs).strip()[:300]
    proc = _extrair_processo(f"{raiz} {pasta}")

    with get_conn() as conn:
        ant = conn.execute(
            "SELECT quem, quando, pasta FROM protocolos WHERE UPPER(raiz) = UPPER(%s) ORDER BY quando DESC LIMIT 1",
            (raiz,),
        ).fetchone()
        if ant and ant["pasta"] == pasta:
            raise HTTPException(status_code=409, detail=f"Protocolo já registrado por {ant['quem']} em {_iso(ant['quando']).replace('T', ' ')}.")

        row = conn.execute(
            """
            INSERT INTO protocolos (raiz, pasta, processo, arquivo, data_protocolo, numero, quem, perfil, usuario_id, obs)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            RETURNING id
            """,
            (raiz, pasta, proc, arq, dd, num, u["nome"], u["perfil"], u["id"], obs),
        ).fetchone()
        registrar_auditoria(
            conn,
            usuario_id=u["id"],
            quem_nome=u["nome"],
            acao="protocolo",
            entidade="protocolos",
            entidade_id=str(row["id"]),
            alvo=arq,
            detalhe=f"data={dd.isoformat()} numero={num}",
            depois={"raiz": raiz, "processo": proc, "data_protocolo": dd.isoformat(), "numero": num},
        )
        notificar_evento(conn, tipo="protocolos", chave=str(row["id"]), setor="Prazos")
    return {"ok": True, "msg": f"Protocolo registrado no portal ({dd:%d/%m}), por {u['nome']}."}

def normalizar_evento_esteira(
    body: EsteiraEventoIn,
    *,
    quem_padrao: str,
    perfil_padrao: str,
) -> dict[str, Any]:
    acao = re.sub(r"\s+", "_", body.acao.strip().lower())[:40]
    arq = unicodedata.normalize("NFC", body.arquivo.strip())[:300]
    if not acao or not arq:
        raise ValueError("Informe 'acao' e 'arquivo' para registrar o evento da esteira.")

    pasta = unicodedata.normalize("NFC", body.pasta.strip())[:300]
    raiz_informada = unicodedata.normalize("NFC", body.raiz.strip())[:300]
    raiz = raiz_informada or re.sub(r"\.[^./\\]+$", "", arq)
    proc = body.processo.strip()[:60] or _extrair_processo(f"{raiz} {arq} {pasta}")
    erros = [str(e).strip()[:300] for e in (body.erros or []) if str(e).strip()][:20]

    return {
        "acao": acao,
        "arquivo": arq,
        "pasta": pasta,
        "raiz": raiz,
        "processo": proc,
        "sufixo": body.sufixo.strip()[:40],
        "de_arquivo": unicodedata.normalize("NFC", body.de_arquivo.strip())[:300],
        "quem": (body.quem.strip() or quem_padrao)[:120],
        "perfil": (body.perfil.strip() or perfil_padrao)[:40],
        "hash_sha256": body.hash_sha256.strip()[:128],
        "erros": erros,
        "pessoa_destino": body.pessoa_destino.strip()[:120],
        "motivo": re.sub(r"\s+", " ", body.motivo).strip()[:500],
    }


@router.post("/api/esteira/evento")
def registrar_evento_esteira(
    body: EsteiraEventoIn,
    u: dict[str, Any] = Depends(exigir_ceo_ou_automacao),
) -> dict[str, Any]:
    """Webhook autenticado (X-API-Key ou CEO) para a automacao registrar movimentacoes em tempo real."""
    try:
        ev = normalizar_evento_esteira(
            body,
            quem_padrao=u["nome"],
            perfil_padrao="automacao" if u.get("automacao") else u["perfil"],
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    with get_conn() as conn:
        row = conn.execute(
            """
            INSERT INTO esteira_eventos (
                acao, arquivo, pasta, raiz, processo, sufixo, de_arquivo,
                quem, perfil, usuario_id, hash_sha256, erros, pessoa_destino, motivo
            )
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            RETURNING id
            """,
            (
                ev["acao"],
                ev["arquivo"],
                ev["pasta"],
                ev["raiz"],
                ev["processo"],
                ev["sufixo"],
                ev["de_arquivo"],
                ev["quem"],
                ev["perfil"],
                u.get("id"),
                ev["hash_sha256"],
                Jsonb(ev["erros"]),
                ev["pessoa_destino"],
                ev["motivo"],
            ),
        ).fetchone()
        registrar_auditoria(
            conn,
            usuario_id=u.get("id"),
            quem_nome=ev["quem"],
            acao=f"esteira:{ev['acao']}",
            entidade="esteira_eventos",
            entidade_id=str(row["id"]),
            alvo=ev["arquivo"],
            detalhe=ev["pasta"] or ev["motivo"],
            depois={"acao": ev["acao"], "pasta": ev["pasta"], "processo": ev["processo"]},
        )
        notificar_evento(conn, tipo="esteira", chave=str(row["id"]), setor="Prazos")

    return {"ok": True, "id": row["id"], "processo": ev["processo"]}