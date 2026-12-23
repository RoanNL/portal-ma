import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from psycopg.types.json import Jsonb

from ..auth import exigir_ceo, exigir_usuario
from ..db import get_conn, registrar_auditoria
from ..realtime import notificar_evento

router = APIRouter(tags=["bancos"])

BANCOS_VALIDOS = {"projetos", "parceiros", "compliance", "checkins", "problemas"}


def _novo_id() -> str:
    t = datetime.datetime.now()
    return f"{t:%Y%m%d%H%M%S}{t.microsecond // 1000:03d}"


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


@router.get("/privado/banco/{nome}.json")
def ler_banco(nome: str, _: dict[str, Any] = Depends(exigir_usuario)) -> list[dict[str, Any]]:
    if nome not in BANCOS_VALIDOS:
        raise HTTPException(status_code=404, detail="banco desconhecido")

    with get_conn() as conn:
        if nome == "projetos":
            rows = conn.execute("SELECT * FROM projetos ORDER BY criado_em ASC").fetchall()
            return [
                {
                    "id": r["id"], "titulo": r["titulo"], "setor": r["setor"], "responsavel": r["responsavel"],
                    "participantes": r["participantes"], "inicio": _iso(r["inicio"]), "fim": _iso(r["fim"]),
                    "indicador": r["indicador"], "etapas": r["etapas"], "situacao": r["situacao"],
                    "bonus": r["bonus"], "bonus_em": _iso(r["bonus_em"]), "origem": r["origem"],
                    "mexeu": r["mexeu"], "criado_em": _iso(r["criado_em"]), "alterado_em": _iso(r["alterado_em"]),
                }
                for r in rows
            ]
        if nome == "parceiros":
            rows = conn.execute("SELECT * FROM parceiros ORDER BY criado_em ASC").fetchall()
            return [
                {
                    "id": r["id"], "tipo": r["tipo"], "nome": r["nome"], "area": r["area"], "contato": r["contato"],
                    "situacao": r["situacao"], "obs": r["obs"], "cliente": r["cliente"], "motivo": r["motivo"],
                    "autorizou": r["autorizou"], "pessoa": r["pessoa"],
                    "criado_em": _iso(r["criado_em"]), "alterado_em": _iso(r["alterado_em"]),
                }
                for r in rows
            ]
        if nome == "compliance":
            rows = conn.execute("SELECT * FROM compliance_checks ORDER BY criado_em ASC").fetchall()
            return [
                {"id": r["id"], "item": r["item_idx"], "ok": r["ok"], "pessoa": r["pessoa"], "criado_em": _iso(r["criado_em"])}
                for r in rows
            ]
        if nome == "checkins":
            rows = conn.execute("SELECT * FROM checkins ORDER BY criado_em ASC").fetchall()
            return [
                {
                    "id": r["id"], "data": _iso(r["data"]), "pessoa": r["pessoa"], "perfil": r["perfil"],
                    "tipo": r["tipo"], "fiz": r["fiz"], "vou": r["vou"], "trava": r["trava"],
                    "humor": r["humor"], "audio": r["audio_arquivo"], "criado_em": _iso(r["criado_em"]),
                }
                for r in rows
            ]
        rows = conn.execute("SELECT * FROM problemas ORDER BY criado_em ASC").fetchall()
        return [
            {
                "id": r["id"], "pessoa": r["pessoa"], "perfil": r["perfil"], "onde": r["onde"],
                "gravidade": r["gravidade"], "texto": r["texto"], "audio": r["audio_arquivo"],
                "pagina": r["pagina"], "situacao": r["situacao"],
                "criado_em": _iso(r["criado_em"]), "alterado_em": _iso(r["alterado_em"]),
            }
            for r in rows
        ]


@router.post("/banco")
def salvar_banco(
    body: dict[str, Any],
    nome: str = Query(...),
    u: dict[str, Any] = Depends(exigir_usuario),
) -> dict[str, Any]:
    if nome not in BANCOS_VALIDOS:
        raise HTTPException(status_code=400, detail="pedido inválido")

    reg_id = str(body.get("id") or "").strip() or _novo_id()
    atualizacao = bool(body.get("id"))

    with get_conn() as conn:
        if nome == "projetos":
            if atualizacao:
                ant = conn.execute("SELECT * FROM projetos WHERE id = %s FOR UPDATE", (reg_id,)).fetchone()
                if not ant:
                    raise HTTPException(status_code=404, detail="registro não encontrado")
                conn.execute(
                    """
                    UPDATE projetos
                    SET titulo = %s, setor = %s, responsavel = %s, participantes = %s,
                        inicio = %s, fim = %s, indicador = %s, etapas = %s,
                        situacao = %s, bonus = %s, bonus_em = %s, mexeu = %s, alterado_em = NOW()
                    WHERE id = %s
                    """,
                    (
                        str(body.get("titulo", ant["titulo"]))[:300],
                        str(body.get("setor", ant["setor"]))[:120],
                        str(body.get("responsavel", ant["responsavel"]))[:200],
                        Jsonb(body.get("participantes", ant["participantes"])),
                        _parse_date(body["inicio"]) if "inicio" in body else ant["inicio"],
                        _parse_date(body["fim"]) if "fim" in body else ant["fim"],
                        str(body.get("indicador", ant["indicador"]))[:500],
                        Jsonb(body.get("etapas", ant["etapas"])),
                        str(body.get("situacao", ant["situacao"]))[:40],
                        str(body.get("bonus", ant["bonus"]))[:40],
                        _parse_date(body["bonus_em"]) if "bonus_em" in body else ant["bonus_em"],
                        str(body.get("mexeu") or u["nome"])[:120],
                        reg_id,
                    ),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO projetos (
                        id, titulo, setor, responsavel, participantes, inicio, fim,
                        indicador, etapas, situacao, bonus, origem, mexeu
                    )
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    """,
                    (
                        reg_id,
                        str(body.get("titulo") or "Sem título")[:300],
                        str(body.get("setor") or "Geral")[:120],
                        str(body.get("responsavel") or "")[:200],
                        Jsonb(body.get("participantes") or []),
                        _parse_date(body.get("inicio")),
                        _parse_date(body.get("fim")),
                        str(body.get("indicador") or "")[:500],
                        Jsonb(body.get("etapas") or []),
                        str(body.get("situacao") or "proposto")[:40],
                        str(body.get("bonus") or "a apurar")[:40],
                        str(body.get("origem") or "")[:300],
                        u["nome"],
                    ),
                )
        elif nome == "parceiros":
            if atualizacao:
                ant = conn.execute("SELECT * FROM parceiros WHERE id = %s FOR UPDATE", (reg_id,)).fetchone()
                if not ant:
                    raise HTTPException(status_code=404, detail="registro não encontrado")
                conn.execute(
                    "UPDATE parceiros SET situacao = %s, obs = %s, alterado_em = NOW() WHERE id = %s",
                    (str(body.get("situacao", ant["situacao"]))[:40], str(body.get("obs", ant["obs"]))[:500], reg_id),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO parceiros (id, tipo, nome, area, contato, situacao, obs, cliente, motivo, autorizou, pessoa)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    """,
                    (
                        reg_id,
                        str(body.get("tipo") or "parceiro")[:30],
                        str(body.get("nome") or "")[:200],
                        str(body.get("area") or "")[:120],
                        str(body.get("contato") or "")[:200],
                        str(body.get("situacao") or "ativo")[:40],
                        str(body.get("obs") or "")[:500],
                        str(body.get("cliente") or "")[:200],
                        str(body.get("motivo") or "")[:500],
                        bool(body.get("autorizou", False)),
                        str(body.get("pessoa") or u["nome"])[:120],
                    ),
                )
        elif nome == "compliance":
            conn.execute(
                "INSERT INTO compliance_checks (id, item_idx, ok, pessoa, usuario_id) VALUES (%s,%s,%s,%s,%s)",
                (reg_id, int(body.get("item", 0)), bool(body.get("ok", True)), str(body.get("pessoa") or u["nome"])[:120], u["id"]),
            )
        elif nome == "checkins":
            conn.execute(
                """
                INSERT INTO checkins (id, data, pessoa, usuario_id, perfil, tipo, fiz, vou, trava, humor, audio_arquivo)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """,
                (
                    reg_id,
                    _parse_date(body.get("data")) or datetime.date.today(),
                    str(body.get("pessoa") or u["nome"])[:120],
                    u["id"],
                    u["perfil"],
                    str(body.get("tipo") or "")[:120],
                    str(body.get("fiz") or "")[:3000],
                    str(body.get("vou") or "")[:3000],
                    str(body.get("trava") or "")[:3000],
                    str(body.get("humor") or "")[:60],
                    str(body.get("audio") or "")[:255],
                ),
            )
        elif nome == "problemas":
            if atualizacao:
                ant = conn.execute("SELECT * FROM problemas WHERE id = %s FOR UPDATE", (reg_id,)).fetchone()
                if not ant:
                    raise HTTPException(status_code=404, detail="registro não encontrado")
                conn.execute(
                    "UPDATE problemas SET situacao = %s, alterado_em = NOW() WHERE id = %s",
                    (str(body.get("situacao", ant["situacao"]))[:40], reg_id),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO problemas (id, pessoa, usuario_id, perfil, onde, gravidade, texto, audio_arquivo, pagina, situacao)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    """,
                    (
                        reg_id,
                        str(body.get("pessoa") or u["nome"])[:120],
                        u["id"],
                        u["perfil"],
                        str(body.get("onde") or "")[:120],
                        str(body.get("gravidade") or "média")[:20],
                        str(body.get("texto") or "")[:3000],
                        str(body.get("audio") or "")[:255],
                        str(body.get("pagina") or "")[:120],
                        str(body.get("situacao") or "aberto")[:40],
                    ),
                )

        registrar_auditoria(
            conn,
            usuario_id=u["id"],
            quem_nome=u["nome"],
            acao="atualizou" if atualizacao else "criou",
            entidade=nome,
            entidade_id=reg_id,
            depois=body,
        )

        notificar_evento(
            conn,
            tipo=nome,
            chave=reg_id,
            setor=str(body.get("setor") or body.get("onde") or ""),
        )

    return {"ok": True, "id": reg_id}


@router.get("/privado/decisoes.json")
def listar_decisoes(_: dict[str, Any] = Depends(exigir_ceo)) -> dict[str, Any]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM decisoes_ceo WHERE estado != 'cancelado' ORDER BY quando ASC").fetchall()
    return {
        r["id"]: {
            "id": r["id"], "n": r["seq_n"], "titulo": r["titulo"], "processo": r["processo"],
            "opcao": r["opcao"], "faz": r["faz"], "texto": r["texto"], "para": r["para"],
            "peca": r["peca"], "link": r["link"], "audio": r["audio"], "estado": r["estado"],
            "resultado": r["resultado"], "quando": _iso(r["quando"]),
            "feito_em": _iso(r["feito_em"]) if r["feito_em"] else "",
        }
        for r in rows
    }


@router.post("/decisao")
def gravar_decisao(body: dict[str, Any], u: dict[str, Any] = Depends(exigir_ceo)) -> dict[str, Any]:
    dec_id = str(body.get("id") or "").strip()[:1500]
    cancelar = bool(body.get("cancelar"))
    opcao = str(body.get("opcao") or "")[:1500]
    if not dec_id or not (opcao or cancelar):
        raise HTTPException(status_code=400, detail="pedido inválido")

    seq_n = datetime.datetime.now().strftime("%Y%m%d%H%M%S%f")
    estado = "cancelado" if cancelar else "enviado"

    with get_conn() as conn:
        ant = conn.execute("SELECT estado FROM decisoes_ceo WHERE id = %s FOR UPDATE", (dec_id,)).fetchone()
        if ant and ant["estado"] not in ("enviado", "falta"):
            raise HTTPException(status_code=409, detail="o Claude já começou esta")

        conn.execute(
            """
            INSERT INTO decisoes_ceo (
                id, seq_n, titulo, processo, opcao, faz, texto, para, peca, link, audio, estado, cancelar, quando
            )
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW())
            ON CONFLICT (id) DO UPDATE SET
                seq_n = EXCLUDED.seq_n,
                titulo = EXCLUDED.titulo,
                processo = EXCLUDED.processo,
                opcao = EXCLUDED.opcao,
                faz = EXCLUDED.faz,
                texto = EXCLUDED.texto,
                para = EXCLUDED.para,
                peca = EXCLUDED.peca,
                link = EXCLUDED.link,
                audio = EXCLUDED.audio,
                estado = EXCLUDED.estado,
                cancelar = EXCLUDED.cancelar,
                quando = NOW()
            """,
            (
                dec_id, seq_n,
                str(body.get("titulo") or "")[:1500],
                str(body.get("processo") or "")[:1500],
                opcao,
                str(body.get("faz") or "")[:1500],
                str(body.get("texto") or "")[:1500],
                str(body.get("para") or "")[:1500],
                str(body.get("peca") or "")[:1500],
                str(body.get("link") or "")[:1500],
                str(body.get("audio") or "")[:1500],
                estado,
                cancelar,
            ),
        )
        registrar_auditoria(
            conn,
            usuario_id=u["id"],
            quem_nome=u["nome"],
            acao="cancelou decisao" if cancelar else "registrou decisao",
            entidade="decisoes_ceo",
            entidade_id=dec_id,
            depois={"opcao": opcao, "estado": estado},
        )
        
        notificar_evento(conn, tipo="decisoes", chave=dec_id, restrito_ceo=True)
    return {"ok": True}