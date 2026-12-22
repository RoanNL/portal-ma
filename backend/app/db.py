from contextlib import contextmanager
from typing import Any, Iterator

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from .config import settings


@contextmanager
def get_conn() -> Iterator[psycopg.Connection]:
    with psycopg.connect(settings.database_url, row_factory=dict_row) as conn:
        yield conn


def registrar_auditoria(
    conn: psycopg.Connection,
    *,
    quem_nome: str,
    acao: str,
    usuario_id: int | None = None,
    entidade: str = "",
    entidade_id: str = "",
    alvo: str = "",
    detalhe: str = "",
    antes: Any = None,
    depois: Any = None,
) -> None:
    conn.execute(
        """
        INSERT INTO auditoria (
            usuario_id, quem_nome, acao, entidade, entidade_id, alvo, detalhe, antes, depois
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            usuario_id,
            quem_nome,
            acao,
            entidade,
            str(entidade_id),
            alvo,
            detalhe,
            Jsonb(antes) if antes is not None else None,
            Jsonb(depois) if depois is not None else None,
        ),
    )