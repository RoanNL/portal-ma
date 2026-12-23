import datetime
import re
import unicodedata
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from ..auth import JURIDICO, SENIOR, eh_ctr, exigir_usuario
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