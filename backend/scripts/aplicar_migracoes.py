#!/usr/bin/env python3
"""Aplica as migrações SQL em backend/sql/ em ordem alfabética (idempotente)."""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
import psycopg

ROOT = Path(__file__).resolve().parents[2]
SQL_DIR = ROOT / "backend" / "sql"
load_dotenv(ROOT / ".env")


def main() -> None:
    url = os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("DATABASE_URL nao definida. Copie .env.example para .env.")

    arquivos = sorted(SQL_DIR.glob("*.sql"))
    if not arquivos:
        sys.exit(f"Nenhum arquivo .sql encontrado em {SQL_DIR}")

    with psycopg.connect(url) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                versao TEXT PRIMARY KEY,
                aplicada_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            """
        )
        ja = {r[0] for r in conn.execute("SELECT versao FROM schema_migrations").fetchall()}

        aplicadas = []
        for arq in arquivos:
            if arq.name in ja:
                continue
            sql = arq.read_text(encoding="utf-8")
            conn.execute(sql)
            conn.execute("INSERT INTO schema_migrations (versao) VALUES (%s)", (arq.name,))
            aplicadas.append(arq.name)

    if aplicadas:
        print("Migracoes aplicadas:", ", ".join(aplicadas))
    else:
        print("Banco ja esta atualizado.")


if __name__ == "__main__":
    main()#!/usr/bin/env python3
"""Aplica as migrações SQL em backend/sql/ em ordem alfabética (idempotente)."""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
import psycopg

ROOT = Path(__file__).resolve().parents[2]
SQL_DIR = ROOT / "backend" / "sql"
load_dotenv(ROOT / ".env")


def main() -> None:
    url = os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("DATABASE_URL nao definida. Copie .env.example para .env.")

    arquivos = sorted(SQL_DIR.glob("*.sql"))
    if not arquivos:
        sys.exit(f"Nenhum arquivo .sql encontrado em {SQL_DIR}")

    with psycopg.connect(url) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                versao TEXT PRIMARY KEY,
                aplicada_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            """
        )
        ja = {r[0] for r in conn.execute("SELECT versao FROM schema_migrations").fetchall()}

        aplicadas = []
        for arq in arquivos:
            if arq.name in ja:
                continue
            sql = arq.read_text(encoding="utf-8")
            conn.execute(sql)
            conn.execute("INSERT INTO schema_migrations (versao) VALUES (%s)", (arq.name,))
            aplicadas.append(arq.name)

    if aplicadas:
        print("Migracoes aplicadas:", ", ".join(aplicadas))
    else:
        print("Banco ja esta atualizado.")


if __name__ == "__main__":
    main()