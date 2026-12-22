#!/usr/bin/env python3
"""Migra dados legados (usuarios.json, Portal_MA_bancos/*.json, decisoes/*.jsonl e snapshots) para PostgreSQL.

Nunca apaga arquivos de origem. Pode ser executado mais de uma vez com seguranca (idempotente).
"""
import argparse
import datetime
import json
import os
import sys
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
import psycopg
from psycopg.types.json import Jsonb

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

SO_CEO_CHAVES = {
    "pessoas", "mapas", "ceo", "equipe", "avaliacao", "acordos",
    "receita", "perfil", "encaixe", "estrategia-sindical",
}
CONTEM_RS_CHAVES = {"plano2027", "relatorios", "acordos", "receita", "comercial-kommo"}


def _ler_json(path: Path) -> Any:
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _parse_date(v: Any) -> datetime.date | None:
    if not v:
        return None
    try:
        return datetime.date.fromisoformat(str(v)[:10])
    except ValueError:
        return None


def _parse_ts(v: Any) -> datetime.datetime | None:
    if not v:
        return None
    s = str(v).strip().replace("Z", "+00:00")
    try:
        dt = datetime.datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone(datetime.timedelta(hours=-3)))
        return dt
    except ValueError:
        return None


def _migrar_usuarios(conn: psycopg.Connection, path: Path) -> int:
    raw = _ler_json(path)
    if not raw:
        return 0
    lista = raw.get("usuarios", []) if isinstance(raw, dict) else raw
    total = 0
    for u in lista:
        if not isinstance(u, dict) or not u.get("nome"):
            continue
        email = (u.get("email") or "").strip().lower()[:120] or None
        ini = u.get("inicial") if isinstance(u.get("inicial"), dict) else {}
        sen = u.get("senha") if isinstance(u.get("senha"), dict) else {}

        cur = conn.execute(
            """
            INSERT INTO usuarios (
                nome, email, funcao, setor, perfil, conferir, pode_acessos,
                inicial_sal, inicial_hash, inicial_alg,
                senha_sal, senha_hash, senha_alg,
                bloqueado, erros, ultimo_acesso, trocou_em
            )
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT (email) DO NOTHING
            """,
            (
                str(u["nome"])[:200],
                email,
                str(u.get("funcao") or "")[:200],
                str(u.get("setor") or "")[:120],
                str(u.get("perfil") or "colab")[:30],
                str(u.get("conferir") or "")[:200],
                bool(u.get("acessos") or u.get("pode_acessos") or False),
                ini.get("sal") or u.get("inicial_sal"),
                ini.get("hash") or u.get("inicial_hash"),
                ini.get("alg") or u.get("inicial_alg"),
                sen.get("sal") or u.get("senha_sal"),
                sen.get("hash") or u.get("senha_hash"),
                sen.get("alg") or u.get("senha_alg"),
                bool(u.get("bloqueado", False)),
                int(u.get("erros") or 0),
                _parse_ts(u.get("ultimo_acesso")),
                _parse_ts(u.get("trocou_em")),
            ),
        )
        total += cur.rowcount
    return total


def _migrar_bancos(conn: psycopg.Connection, bancos_dir: Path) -> dict[str, int]:
    cont: dict[str, int] = {}

    # Projetos
    itens = _ler_json(bancos_dir / "projetos.json") or []
    n = 0
    for r in itens:
        if not isinstance(r, dict) or not r.get("id"):
            continue
        cur = conn.execute(
            """
            INSERT INTO projetos (
                id, titulo, setor, responsavel, participantes, inicio, fim,
                indicador, etapas, situacao, bonus, bonus_em, origem, mexeu
            )
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT (id) DO NOTHING
            """,
            (
                str(r["id"]),
                str(r.get("titulo") or "Sem título")[:300],
                str(r.get("setor") or "Geral")[:120],
                str(r.get("responsavel") or "")[:200],
                Jsonb(r.get("participantes") or []),
                _parse_date(r.get("inicio")),
                _parse_date(r.get("fim")),
                str(r.get("indicador") or "")[:500],
                Jsonb(r.get("etapas") or []),
                str(r.get("situacao") or "proposto")[:40],
                str(r.get("bonus") or "a apurar")[:40],
                _parse_date(r.get("bonus_em")),
                str(r.get("origem") or "")[:300],
                str(r.get("mexeu") or "")[:120],
            ),
        )
        n += cur.rowcount
    cont["projetos"] = n

    # Parceiros
    itens = _ler_json(bancos_dir / "parceiros.json") or []
    n = 0
    for r in itens:
        if not isinstance(r, dict) or not r.get("id"):
            continue
        cur = conn.execute(
            """
            INSERT INTO parceiros (id, tipo, nome, area, contato, situacao, obs, cliente, motivo, autorizou, pessoa)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT (id) DO NOTHING
            """,
            (
                str(r["id"]),
                str(r.get("tipo") or "parceiro")[:30],
                str(r.get("nome") or "")[:200],
                str(r.get("area") or "")[:120],
                str(r.get("contato") or "")[:200],
                str(r.get("situacao") or "ativo")[:40],
                str(r.get("obs") or "")[:500],
                str(r.get("cliente") or "")[:200],
                str(r.get("motivo") or "")[:500],
                bool(r.get("autorizou", False)),
                str(r.get("pessoa") or "")[:120],
            ),
        )
        n += cur.rowcount
    cont["parceiros"] = n

    # Compliance
    itens = _ler_json(bancos_dir / "compliance.json") or []
    n = 0
    for r in itens:
        if not isinstance(r, dict) or not r.get("id"):
            continue
        cur = conn.execute(
            """
            INSERT INTO compliance_checks (id, item_idx, ok, pessoa)
            VALUES (%s,%s,%s,%s)
            ON CONFLICT (id) DO NOTHING
            """,
            (str(r["id"]), int(r.get("item", 0)), bool(r.get("ok", True)), str(r.get("pessoa") or "")[:120]),
        )
        n += cur.rowcount
    cont["compliance_checks"] = n

    # Check-ins
    itens = _ler_json(bancos_dir / "checkins.json") or []
    n = 0
    for r in itens:
        if not isinstance(r, dict) or not r.get("id"):
            continue
        cur = conn.execute(
            """
            INSERT INTO checkins (id, data, pessoa, perfil, tipo, fiz, vou, trava, humor, audio_arquivo)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT (id) DO NOTHING
            """,
            (
                str(r["id"]),
                _parse_date(r.get("data")) or datetime.date.today(),
                str(r.get("pessoa") or "")[:120],
                str(r.get("perfil") or "")[:30],
                str(r.get("tipo") or "")[:120],
                str(r.get("fiz") or "")[:3000],
                str(r.get("vou") or "")[:3000],
                str(r.get("trava") or "")[:3000],
                str(r.get("humor") or "")[:60],
                str(r.get("audio") or "")[:255],
            ),
        )
        n += cur.rowcount
    cont["checkins"] = n

    # Problemas
    itens = _ler_json(bancos_dir / "problemas.json") or []
    n = 0
    for r in itens:
        if not isinstance(r, dict) or not r.get("id"):
            continue
        cur = conn.execute(
            """
            INSERT INTO problemas (id, pessoa, perfil, onde, gravidade, texto, audio_arquivo, pagina, situacao)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT (id) DO NOTHING
            """,
            (
                str(r["id"]),
                str(r.get("pessoa") or "")[:120],
                str(r.get("perfil") or "")[:30],
                str(r.get("onde") or "")[:120],
                str(r.get("gravidade") or "média")[:20],
                str(r.get("texto") or "")[:3000],
                str(r.get("audio") or "")[:255],
                str(r.get("pagina") or "")[:120],
                str(r.get("situacao") or "aberto")[:40],
            ),
        )
        n += cur.rowcount
    cont["problemas"] = n

    # Conferências e protocolos (evita duplicatas por raiz+arquivo+quando)
    itens = _ler_json(bancos_dir / "conferencias.json") or []
    n = 0
    for r in itens:
        if not isinstance(r, dict) or not r.get("raiz"):
            continue
        q = _parse_ts(r.get("quando")) or datetime.datetime.now(datetime.timezone.utc)
        existe = conn.execute(
            "SELECT 1 FROM conferencias WHERE raiz = %s AND arquivo = %s AND quando = %s",
            (str(r["raiz"]), str(r.get("arquivo") or ""), q),
        ).fetchone()
        if not existe:
            conn.execute(
                """
                INSERT INTO conferencias (raiz, pasta, processo, arquivo, hash_sha256, quem, perfil, obs, quando)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """,
                (
                    str(r["raiz"]), str(r.get("pasta") or ""), str(r.get("processo") or ""),
                    str(r.get("arquivo") or ""), str(r.get("hash") or ""), str(r.get("quem") or ""),
                    str(r.get("perfil") or ""), str(r.get("obs") or "")[:300], q,
                ),
            )
            n += 1
    cont["conferencias"] = n

    itens = _ler_json(bancos_dir / "protocolos.json") or []
    n = 0
    for r in itens:
        if not isinstance(r, dict) or not r.get("raiz"):
            continue
        dp = _parse_date(r.get("data_protocolo") or r.get("data")) or datetime.date.today()
        q = _parse_ts(r.get("quando")) or datetime.datetime.now(datetime.timezone.utc)
        existe = conn.execute(
            "SELECT 1 FROM protocolos WHERE raiz = %s AND data_protocolo = %s AND quem = %s",
            (str(r["raiz"]), dp, str(r.get("quem") or "")),
        ).fetchone()
        if not existe:
            conn.execute(
                """
                INSERT INTO protocolos (raiz, pasta, processo, arquivo, data_protocolo, numero, quem, perfil, obs, quando)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """,
                (
                    str(r["raiz"]), str(r.get("pasta") or ""), str(r.get("processo") or ""),
                    str(r.get("arquivo") or ""), dp, str(r.get("numero") or ""),
                    str(r.get("quem") or ""), str(r.get("perfil") or ""), str(r.get("obs") or "")[:300], q,
                ),
            )
            n += 1
    cont["protocolos"] = n

    return cont


def _migrar_decisoes(conn: psycopg.Connection, decisoes_dir: Path) -> int:
    if not decisoes_dir.is_dir():
        return 0
    total = 0
    for arq in sorted(decisoes_dir.glob("*.jsonl")):
        for linha in arq.read_text(encoding="utf-8").splitlines():
            linha = linha.strip()
            if not linha:
                continue
            r = json.loads(linha)
            if not isinstance(r, dict) or not r.get("id"):
                continue
            cur = conn.execute(
                """
                INSERT INTO decisoes_ceo (
                    id, seq_n, titulo, processo, opcao, faz, texto, para, peca, link, audio, estado, resultado, cancelar, quando
                )
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (id) DO NOTHING
                """,
                (
                    str(r["id"])[:1500], str(r.get("n") or ""), str(r.get("titulo") or "")[:1500],
                    str(r.get("processo") or "")[:1500], str(r.get("opcao") or "")[:1500],
                    str(r.get("faz") or "")[:1500], str(r.get("texto") or "")[:1500],
                    str(r.get("para") or "")[:1500], str(r.get("peca") or "")[:1500],
                    str(r.get("link") or "")[:1500], str(r.get("audio") or "")[:1500],
                    str(r.get("estado") or "enviado")[:30], str(r.get("resultado") or ""),
                    bool(r.get("cancelar", False)),
                    _parse_ts(r.get("quando")) or datetime.datetime.now(datetime.timezone.utc),
                ),
            )
            total += cur.rowcount
    return total


def _migrar_snapshots(conn: psycopg.Connection, pastas: list[Path]) -> int:
    chaves_permitidas = {
        "painel-prazos", "plano2027", "relatorios", "comercial-kommo",
        "quadro", "filas", "painel", "execucoes", "sindicatos",
        *SO_CEO_CHAVES,
    }
    total = 0
    for pasta in pastas:
        if not pasta.is_dir():
            continue
        for arq in sorted(pasta.glob("*.json")):
            chave = arq.stem
            if chave not in chaves_permitidas:
                continue
            payload = _ler_json(arq)
            if payload is None:
                continue
            gerado = _parse_ts(payload.get("gerado_em")) if isinstance(payload, dict) else None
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
                (chave, Jsonb(payload), chave in SO_CEO_CHAVES, chave in CONTEM_RS_CHAVES, gerado),
            )
            total += 1
    return total


def main() -> None:
    ap = argparse.ArgumentParser(description="Migra arquivos JSON legados do Portal MA para o PostgreSQL.")
    ap.add_argument("--usuarios", type=Path, help="Caminho para usuarios.json")
    ap.add_argument("--bancos", type=Path, help="Pasta Portal_MA_bancos contendo projetos.json, parceiros.json, etc.")
    ap.add_argument("--decisoes", type=Path, help="Pasta ~/.mataide-decisoes contendo *.jsonl")
    ap.add_argument("--snapshots", type=Path, action="append", default=[], help="Pasta(s) contendo snapshots JSON (ex.: fonte ou privado)")
    ap.add_argument("--dry-run", action="store_true", help="Simula a migracao e faz rollback no final")
    args = ap.parse_args()

    url = os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("DATABASE_URL nao definida.")

    resumo: dict[str, Any] = {}
    with psycopg.connect(url) as conn:
        if args.usuarios:
            resumo["usuarios_novos"] = _migrar_usuarios(conn, args.usuarios)
        if args.bancos:
            resumo["bancos_novos"] = _migrar_bancos(conn, args.bancos)
        if args.decisoes:
            resumo["decisoes_novas"] = _migrar_decisoes(conn, args.decisoes)
        if args.snapshots:
            resumo["snapshots_atualizados"] = _migrar_snapshots(conn, args.snapshots)

        conn.execute(
            """
            INSERT INTO auditoria (quem_nome, acao, entidade, detalhe, depois)
            VALUES ('migracao_legado', 'migracao_json', 'sistema', %s, %s)
            """,
            ("dry-run" if args.dry_run else "migracao executada", Jsonb(resumo)),
        )
        if args.dry_run:
            conn.rollback()
            print("[DRY-RUN] Nada foi gravado. Resumo da simulacao:")
        else:
            print("Migracao concluida com sucesso:")
    print(json.dumps(resumo, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()