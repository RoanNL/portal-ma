#!/usr/bin/env python3
"""Cria ou atualiza um usuario no PostgreSQL (uso em homologacao/producao)."""
import argparse
import getpass
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
import psycopg

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

load_dotenv(ROOT / ".env")

from backend.app.auth import PERFIS, norm_email, novo_hash  # noqa: E402
from backend.app.db import registrar_auditoria  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description="Cria ou atualiza um usuario no Portal MA.")
    ap.add_argument("--nome", required=True, help="Nome completo")
    ap.add_argument("--email", required=True, help="E-mail de login")
    ap.add_argument("--perfil", default="ceo", choices=sorted(PERFIS.keys()), help="Perfil RBAC")
    ap.add_argument("--setor", default="Direcao", help="Setor")
    ap.add_argument("--funcao", default="", help="Funcao/cargo")
    ap.add_argument("--acessos", action="store_true", help="Permite gerir acessos e senhas")
    ap.add_argument("--senha", default="", help="Senha (se omitida, usa ADMIN_SENHA ou pede no terminal)")
    args = ap.parse_args()

    url = os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("DATABASE_URL nao definida.")

    senha = args.senha or os.environ.get("ADMIN_SENHA") or getpass.getpass("Senha (minimo 8 caracteres): ")
    if len(senha) < 8:
        sys.exit("A senha precisa ter pelo menos 8 caracteres.")

    email = norm_email(args.email)
    sal, hsh, alg = novo_hash(senha)
    pode_acessos = bool(args.acessos or args.perfil == "ceo")

    with psycopg.connect(url) as conn:
        row = conn.execute(
            """
            INSERT INTO usuarios (
                nome, email, funcao, setor, perfil, pode_acessos,
                senha_sal, senha_hash, senha_alg, trocou_em, bloqueado, erros
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), FALSE, 0)
            ON CONFLICT (email) DO UPDATE SET
                nome = EXCLUDED.nome,
                funcao = EXCLUDED.funcao,
                setor = EXCLUDED.setor,
                perfil = EXCLUDED.perfil,
                pode_acessos = EXCLUDED.pode_acessos,
                senha_sal = EXCLUDED.senha_sal,
                senha_hash = EXCLUDED.senha_hash,
                senha_alg = EXCLUDED.senha_alg,
                trocou_em = NOW(),
                bloqueado = FALSE,
                erros = 0,
                atualizado_em = NOW()
            RETURNING id
            """,
            (args.nome.strip(), email, args.funcao.strip(), args.setor.strip(), args.perfil, pode_acessos, sal, hsh, alg),
        ).fetchone()

        registrar_auditoria(
            conn,
            usuario_id=row[0],
            quem_nome="cli:criar_usuario",
            acao="bootstrap usuario",
            entidade="usuarios",
            entidade_id=str(row[0]),
            alvo=email,
            detalhe=f"perfil={args.perfil} acessos={pode_acessos}",
        )

    print(f"Usuario pronto: {args.nome} <{email}> ({args.perfil})")


if __name__ == "__main__":
    main()