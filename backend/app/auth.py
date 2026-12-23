import datetime
import hashlib
import hmac
import re
import secrets
from typing import Any

from fastapi import Cookie, Header, HTTPException, status
import psycopg

from .config import settings
from .db import get_conn
from .security import validar_api_key

ITER = 200_000
MAX_ERROS = 5
COOKIE_NAME = "ma_sessao"

PERFIS: dict[str, str] = {
    "ceo": "CEO",
    "coord": "Coordenador geral",
    "ctr": "Coordenação de Controladoria e Sucesso",
    "cfin": "Coordenação Administrativo-Financeira",
    "ccom": "Coordenação Comercial",
    "cmkt": "Coordenação de Marketing",
    "lider": "Líder de setor",
    "adv": "Advogado",
    "est": "Estagiário",
    "colab": "Colaborador",
}

SENIOR = {"adv", "lider", "coord", "ctr", "ceo"}
JURIDICO = SENIOR | {"est"}
PRAZOS_PERFIS = {"ceo", "coord", "ctr", "lider", "adv"}
PLANO_PERFIS = {"ceo", "coord", "ctr", "cfin", "ccom", "cmkt", "lider"}


def norm_email(email: str | None) -> str:
    return str(email or "").strip().lower()[:120]


def nasc_digitos(valor: str | None) -> str:
    s = str(valor or "").strip()
    return re.sub(r"\D", "", s) if re.fullmatch(r"\d{2}[/.\- ]?\d{2}[/.\- ]?\d{4}", s) else s


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _pbkdf2(segredo: str, sal_hex: str, iters: int = ITER) -> str:
    return hashlib.pbkdf2_hmac("sha256", segredo.encode("utf-8"), bytes.fromhex(sal_hex), iters).hex()


def novo_hash(segredo: str) -> tuple[str, str, str]:
    sal = secrets.token_bytes(16).hex()
    return sal, _pbkdf2(segredo, sal, ITER), f"pbkdf2_sha256_{ITER}"


def confere_hash(segredo: str | None, sal_hex: str | None, esperado_hex: str | None, alg: str | None = None) -> bool:
    if not segredo or not sal_hex or not esperado_hex:
        return False
    iters = ITER
    if alg and alg.startswith("pbkdf2_sha256_"):
        try:
            iters = int(alg.rsplit("_", 1)[-1])
        except ValueError:
            iters = ITER
    return hmac.compare_digest(_pbkdf2(segredo, sal_hex, iters), esperado_hex)


def eh_ctr(u: dict[str, Any]) -> bool:
    return u.get("perfil") in ("ctr", "coord", "ceo") or "controladoria" in str(u.get("setor") or "").lower()


def sem_rs(obj: Any) -> Any:
    """Remove qualquer string contendo 'R$' (trava de confidencialidade financeira)."""
    if isinstance(obj, dict):
        return {k: sem_rs(v) for k, v in obj.items() if not (isinstance(v, str) and "R$" in v)}
    if isinstance(obj, list):
        return [sem_rs(v) for v in obj if not (isinstance(v, str) and "R$" in v)]
    return obj


def criar_sessao(conn: psycopg.Connection, usuario_id: int, precisa_trocar: bool) -> str:
    token = secrets.token_urlsafe(32)
    expira = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=settings.session_hours)
    conn.execute(
        """
        INSERT INTO sessoes (token_hash, usuario_id, precisa_trocar, expira_em)
        VALUES (%s, %s, %s, %s)
        """,
        (hash_token(token), usuario_id, precisa_trocar, expira),
    )
    return token


def revogar_sessoes_usuario(conn: psycopg.Connection, usuario_id: int) -> None:
    conn.execute(
        "UPDATE sessoes SET revogada_em = NOW() WHERE usuario_id = %s AND revogada_em IS NULL",
        (usuario_id,),
    )


def buscar_sessao(token: str | None) -> dict[str, Any] | None:
    if not token:
        return None
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT s.id AS sessao_id, s.precisa_trocar, s.expira_em, s.revogada_em,
                   u.id, u.nome, u.email, u.funcao, u.setor, u.perfil, u.conferir,
                   u.pode_acessos, u.bloqueado, u.senha_hash IS NOT NULL AS tem_senha
            FROM sessoes s
            JOIN usuarios u ON u.id = s.usuario_id
            WHERE s.token_hash = %s
            """,
            (hash_token(token),),
        ).fetchone()
    if not row or row["revogada_em"] is not None or row["bloqueado"]:
        return None
    if row["expira_em"] <= datetime.datetime.now(datetime.timezone.utc):
        return None
    row["trocar"] = bool(row["precisa_trocar"] or not row["tem_senha"])
    row["acessos"] = bool(row["pode_acessos"])
    return row


def usuario_opcional(ma_sessao: str | None = Cookie(default=None, alias=COOKIE_NAME)) -> dict[str, Any] | None:
    return buscar_sessao(ma_sessao)


def exigir_sessao_qualquer(ma_sessao: str | None = Cookie(default=None, alias=COOKIE_NAME)) -> dict[str, Any]:
    u = buscar_sessao(ma_sessao)
    if not u:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="faça login")
    return u


def exigir_usuario(ma_sessao: str | None = Cookie(default=None, alias=COOKIE_NAME)) -> dict[str, Any]:
    u = exigir_sessao_qualquer(ma_sessao)
    if u["trocar"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="crie a sua senha antes de usar o portal",
        )
    return u


def exigir_ceo(ma_sessao: str | None = Cookie(default=None, alias=COOKIE_NAME)) -> dict[str, Any]:
    u = exigir_usuario(ma_sessao)
    if u["perfil"] != "ceo":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="só o CEO")
    return u


def exigir_acessos(ma_sessao: str | None = Cookie(default=None, alias=COOKIE_NAME)) -> dict[str, Any]:
    u = exigir_usuario(ma_sessao)
    if not u["acessos"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="só o CEO e o Administrativo")
    return u

def exigir_ceo_ou_automacao(
    ma_sessao: str | None = Cookie(default=None, alias=COOKIE_NAME),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> dict[str, Any]:
    if x_api_key is not None:
        if validar_api_key(x_api_key, settings.automation_api_key):
            return {
                "id": None,
                "nome": "Automação (API Key)",
                "email": "automacao@sistema.local",
                "perfil": "ceo",
                "setor": "",
                "acessos": False,
                "trocar": False,
                "automacao": True,
            }
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="X-API-Key inválida")
    return exigir_ceo(ma_sessao)