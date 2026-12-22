#!/usr/bin/env python3
"""Popula usuarios de desenvolvimento no PostgreSQL (idempotente, nunca usar em producao)."""
import hashlib
import os
import secrets
import sys
from pathlib import Path

from dotenv import load_dotenv
import psycopg

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

ITER = 200_000


def novo_hash(texto: str) -> tuple[str, str, str]:
    sal = secrets.token_bytes(16)
    h = hashlib.pbkdf2_hmac("sha256", texto.encode("utf-8"), sal, ITER).hex()
    return sal.hex(), h, f"pbkdf2_sha256_{ITER}"


DEV_USERS = [
    ("Dev CEO", "dev@mataide.adv.br", "CEO (dev)", "Direcao", "ceo", True, "01012000", "dev12345"),
    ("Lara Dev", "ctr.dev@mataide.adv.br", "Controladoria (dev)", "Controladoria", "ctr", False, "02022000", "dev12345"),
    ("Adv Dev", "adv.dev@mataide.adv.br", "Advogado (dev)", "Prazos", "adv", False, "03032000", "dev12345"),
    ("Estag Dev", "est.dev@mataide.adv.br", "Estagiario (dev)", "Prazos", "est", False, "04042000", None),
]


def main() -> None:
    url = os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("DATABASE_URL nao definida.")
    if "127.0.0.1" not in url and "localhost" not in url:
        sys.exit("seed_dev.py recusado fora de localhost/127.0.0.1.")

    with psycopg.connect(url) as conn:
        for nome, email, funcao, setor, perfil, pode_acessos, nasc, senha in DEV_USERS:
            isal, ihash, ialg = novo_hash(nasc)
            ssal, shash, salg = novo_hash(senha) if senha else (None, None, None)
            conn.execute(
                """
                INSERT INTO usuarios (
                    nome, email, funcao, setor, perfil, pode_acessos,
                    inicial_sal, inicial_hash, inicial_alg,
                    senha_sal, senha_hash, senha_alg
                )
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (email) DO NOTHING
                """,
                (nome, email, funcao, setor, perfil, pode_acessos, isal, ihash, ialg, ssal, shash, salg),
            )
    print("Seed de desenvolvimento concluido (senha padrao: dev12345; est.dev usa 1o acesso: 04042000).")


if __name__ == "__main__":
    main()