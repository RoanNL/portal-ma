import hmac
import json
import re
import secrets
from typing import Any
import urllib.error
import urllib.parse
import urllib.request

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

from ..auth import (
    COOKIE_NAME,
    MAX_ERROS,
    PERFIS,
    PLANO_PERFIS,
    PRAZOS_PERFIS,
    confere_hash,
    criar_sessao,
    eh_ctr,
    exigir_acessos,
    exigir_sessao_qualquer,
    hash_token,
    nasc_digitos,
    norm_email,
    novo_hash,
    revogar_sessoes_usuario,
)
from ..config import settings
from ..db import get_conn, registrar_auditoria
from ..security import extrair_ip_cliente, limiter_login, limiter_troca_senha

OAUTH_STATE_COOKIE = "ma_oauth_state"
GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"
router = APIRouter(tags=["auth"])


class LoginIn(BaseModel):
    email: str
    senha: str


class TrocarSenhaIn(BaseModel):
    atual: str = ""
    nova: str
    confirma: str


class AcaoAcessoIn(BaseModel):
    email: str
    perfil: str | None = None

def _checar_rate_limit(limiter: Any, request: Request, prefixo: str) -> None:
    ip = extrair_ip_cliente(request)
    permitido, retry_after = limiter.verificar(f"{prefixo}:{ip}")
    if not permitido:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Muitas tentativas seguidas. Aguarde {retry_after} segundos e tente novamente.",
            headers={"Retry-After": str(retry_after)},
        )


def _google_sso_ativo() -> bool:
    return bool(
        settings.auth_google_enabled
        and settings.google_client_id.strip()
        and settings.google_client_secret.strip()
    )


@router.get("/auth/config")
def auth_config() -> dict[str, Any]:
    return {
        "google_sso": _google_sso_ativo(),
        "dominios_permitidos": settings.google_domains_list,
    }


@router.post("/entrar")
def entrar(body: LoginIn, request: Request, response: Response) -> dict[str, Any]:
    _checar_rate_limit(limiter_login, request, "login")
    erro_padrao = "E-mail ou senha não conferem. Depois de 5 erros, o acesso é bloqueado."
    email = norm_email(body.email)

    with get_conn() as conn:
        u = conn.execute("SELECT * FROM usuarios WHERE LOWER(email) = %s FOR UPDATE", (email,)).fetchone()
        if not u:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=erro_padrao)
        if u["bloqueado"]:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Acesso bloqueado. Fale com o Administrativo (Lucas) para desbloquear.",
            )

        if u["senha_hash"]:
            ok = confere_hash(body.senha, u["senha_sal"], u["senha_hash"], u["senha_alg"])
        else:
            ok = confere_hash(nasc_digitos(body.senha), u["inicial_sal"], u["inicial_hash"], u["inicial_alg"])

        if not ok:
            erros = int(u["erros"] or 0) + 1
            bloqueou = erros >= MAX_ERROS
            conn.execute(
                "UPDATE usuarios SET erros = %s, bloqueado = %s, atualizado_em = NOW() WHERE id = %s",
                (erros, bloqueou, u["id"]),
            )
            registrar_auditoria(
                conn,
                usuario_id=u["id"],
                quem_nome=u["nome"],
                acao="bloqueio automático" if bloqueou else "senha errada",
                entidade="usuarios",
                entidade_id=str(u["id"]),
                alvo=u["email"],
                detalhe=f"{MAX_ERROS} senhas erradas" if bloqueou else f"tentativa {erros} de {MAX_ERROS}",
            )
            msg = (
                "Acesso bloqueado depois de 5 senhas erradas. Fale com o Administrativo (Lucas)."
                if bloqueou
                else erro_padrao
            )
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=msg)

        precisa_trocar = not bool(u["senha_hash"])
        conn.execute(
            "UPDATE usuarios SET erros = 0, ultimo_acesso = NOW(), atualizado_em = NOW() WHERE id = %s",
            (u["id"],),
        )
        token = criar_sessao(conn, u["id"], precisa_trocar)
        registrar_auditoria(
            conn,
            usuario_id=u["id"],
            quem_nome=u["nome"],
            acao="entrou",
            entidade="usuarios",
            entidade_id=str(u["id"]),
            alvo=u["email"],
            detalhe="1º acesso: falta criar a senha" if precisa_trocar else "",
        )

    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="strict",
        secure=settings.cookie_secure,
        path="/",
        max_age=settings.session_hours * 3600,
    )
    return {"ok": True, "trocar": precisa_trocar, "nome": u["nome"]}


@router.post("/sair")
def sair(
    response: Response,
    ma_sessao: str | None = Cookie(default=None, alias=COOKIE_NAME),
) -> dict[str, Any]:
    if ma_sessao:
        with get_conn() as conn:
            row = conn.execute(
                """
                UPDATE sessoes SET revogada_em = NOW()
                WHERE token_hash = %s AND revogada_em IS NULL
                RETURNING usuario_id
                """,
                (hash_token(ma_sessao),),
            ).fetchone()
            if row:
                u = conn.execute("SELECT id, nome, email FROM usuarios WHERE id = %s", (row["usuario_id"],)).fetchone()
                if u:
                    registrar_auditoria(
                        conn,
                        usuario_id=u["id"],
                        quem_nome=u["nome"],
                        acao="saiu",
                        entidade="usuarios",
                        entidade_id=str(u["id"]),
                        alvo=u["email"] or "",
                    )
    response.delete_cookie(key=COOKIE_NAME, path="/")
    return {"ok": True}


@router.get("/sessao.json")
def sessao_atual(u: dict[str, Any] = Depends(exigir_sessao_qualquer)) -> dict[str, Any]:
    return {
        "nome": u["nome"],
        "email": u["email"],
        "perfil": u["perfil"],
        "perfil_nome": PERFIS.get(u["perfil"], u["perfil"]),
        "ceo": u["perfil"] == "ceo",
        "acessos": u["acessos"],
        "controladoria": eh_ctr(u),
        "prazos": u["perfil"] in PRAZOS_PERFIS,
        "plano": u["perfil"] in PLANO_PERFIS,
        "trocar": u["trocar"],
    }


@router.post("/trocar-senha")
def trocar_senha(
    body: TrocarSenhaIn,
    request: Request,
    u: dict[str, Any] = Depends(exigir_sessao_qualquer),
) -> dict[str, Any]:
    _checar_rate_limit(limiter_troca_senha, request, "senha")
    with get_conn() as conn:
        db_u = conn.execute("SELECT * FROM usuarios WHERE id = %s FOR UPDATE", (u["id"],)).fetchone()
        if not db_u:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Sessão encerrada. Entre de novo.")

        if db_u["senha_hash"] and not confere_hash(body.atual, db_u["senha_sal"], db_u["senha_hash"], db_u["senha_alg"]):
            raise HTTPException(status_code=400, detail="A senha atual não confere.")
        if len(body.nova) < 8:
            raise HTTPException(status_code=400, detail="A senha nova precisa ter pelo menos 8 caracteres.")
        if body.nova != body.confirma:
            raise HTTPException(status_code=400, detail="As duas senhas novas não são iguais.")
        if db_u["inicial_hash"] and (
            confere_hash(nasc_digitos(body.nova), db_u["inicial_sal"], db_u["inicial_hash"], db_u["inicial_alg"])
            or confere_hash(re.sub(r"\D", "", body.nova), db_u["inicial_sal"], db_u["inicial_hash"], db_u["inicial_alg"])
        ):
            raise HTTPException(status_code=400, detail="A senha nova não pode ser a sua data de nascimento.")
        if db_u["senha_hash"] and confere_hash(body.nova, db_u["senha_sal"], db_u["senha_hash"], db_u["senha_alg"]):
            raise HTTPException(status_code=400, detail="A senha nova precisa ser diferente da atual.")

        sal, hsh, alg = novo_hash(body.nova)
        conn.execute(
            """
            UPDATE usuarios
            SET senha_sal = %s, senha_hash = %s, senha_alg = %s,
                trocou_em = NOW(), erros = 0, atualizado_em = NOW()
            WHERE id = %s
            """,
            (sal, hsh, alg, db_u["id"]),
        )
        conn.execute("UPDATE sessoes SET precisa_trocar = FALSE WHERE usuario_id = %s", (db_u["id"],))
        registrar_auditoria(
            conn,
            usuario_id=db_u["id"],
            quem_nome=db_u["nome"],
            acao="criou a senha" if u["trocar"] else "trocou a senha",
            entidade="usuarios",
            entidade_id=str(db_u["id"]),
            alvo=db_u["email"] or "",
        )

    return {"ok": True, "msg": "Senha salva. Bem-vindo ao Portal MA."}


@router.get("/privado/acessos.json")
def listar_acessos(_: dict[str, Any] = Depends(exigir_acessos)) -> dict[str, Any]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT nome, COALESCE(email, '') AS email, funcao, setor, perfil, conferir,
                   pode_acessos AS acessos, ultimo_acesso,
                   senha_hash IS NOT NULL AS trocou, bloqueado, erros,
                   inicial_hash IS NOT NULL AS tem_nascimento,
                   email IS NULL OR email = '' AS sem_email
            FROM usuarios
            ORDER BY (email IS NULL OR email = '') ASC, LOWER(nome) ASC
            """
        ).fetchall()
        reg = conn.execute(
            """
            SELECT quando, quem_nome AS quem, acao, alvo, detalhe
            FROM auditoria
            WHERE entidade = 'usuarios'
            ORDER BY quando DESC
            LIMIT 400
            """
        ).fetchall()

    usuarios = [
        {
            **r,
            "perfil_nome": PERFIS.get(r["perfil"], r["perfil"]),
            "ultimo_acesso": r["ultimo_acesso"].strftime("%Y-%m-%dT%H:%M:%S") if r["ultimo_acesso"] else "",
        }
        for r in rows
    ]
    registro = [
        {**r, "quando": r["quando"].strftime("%Y-%m-%dT%H:%M:%S")}
        for r in reg
    ]
    return {"usuarios": usuarios, "registro": registro, "perfis": PERFIS}


@router.post("/acessos/{acao}")
def gerir_acesso(
    acao: str,
    body: AcaoAcessoIn,
    quem: dict[str, Any] = Depends(exigir_acessos),
) -> dict[str, Any]:
    alvo_email = norm_email(body.email)
    eu_ceo = quem["perfil"] == "ceo"

    with get_conn() as conn:
        u = conn.execute("SELECT * FROM usuarios WHERE LOWER(email) = %s FOR UPDATE", (alvo_email,)).fetchone()
        if not u:
            raise HTTPException(status_code=403, detail="Pessoa não encontrada (ou sem e-mail de cadastro).")
        if u["perfil"] == "ceo" and not eu_ceo and norm_email(u["email"]) != norm_email(quem["email"]):
            raise HTTPException(status_code=403, detail="O acesso do CEO só o próprio CEO altera.")

        antes = {"perfil": u["perfil"], "bloqueado": u["bloqueado"], "tem_senha": bool(u["senha_hash"])}
        if acao == "redefinir":
            if not u["inicial_hash"]:
                raise HTTPException(status_code=403, detail="Sem data de nascimento cadastrada: não dá para voltar ao 1º acesso.")
            conn.execute(
                "UPDATE usuarios SET senha_sal = NULL, senha_hash = NULL, senha_alg = NULL, erros = 0, atualizado_em = NOW() WHERE id = %s",
                (u["id"],),
            )
            revogar_sessoes_usuario(conn, u["id"])
            msg = f"Senha de {u['nome']} redefinida: entra com a data de nascimento e cria a senha nova."
            depois = {**antes, "tem_senha": False}
        elif acao == "bloquear":
            if norm_email(u["email"]) == norm_email(quem["email"]):
                raise HTTPException(status_code=403, detail="Você não pode bloquear o seu próprio acesso.")
            conn.execute("UPDATE usuarios SET bloqueado = TRUE, atualizado_em = NOW() WHERE id = %s", (u["id"],))
            revogar_sessoes_usuario(conn, u["id"])
            msg = f"Acesso de {u['nome']} bloqueado."
            depois = {**antes, "bloqueado": True}
        elif acao == "desbloquear":
            conn.execute("UPDATE usuarios SET bloqueado = FALSE, erros = 0, atualizado_em = NOW() WHERE id = %s", (u["id"],))
            msg = f"Acesso de {u['nome']} desbloqueado."
            depois = {**antes, "bloqueado": False}
        elif acao == "perfil":
            if body.perfil not in PERFIS:
                raise HTTPException(status_code=403, detail="Perfil inválido.")
            if body.perfil == "ceo" and not eu_ceo:
                raise HTTPException(status_code=403, detail="Só o CEO dá o perfil de CEO.")
            if norm_email(u["email"]) == norm_email(quem["email"]) and not eu_ceo:
                raise HTTPException(status_code=403, detail="Você não pode trocar o seu próprio perfil.")
            conn.execute(
                "UPDATE usuarios SET perfil = %s, conferir = '', atualizado_em = NOW() WHERE id = %s",
                (body.perfil, u["id"]),
            )
            msg = f"Perfil de {u['nome']}: {PERFIS.get(u['perfil'], u['perfil'])} → {PERFIS[body.perfil]}."
            depois = {**antes, "perfil": body.perfil}
        else:
            raise HTTPException(status_code=403, detail="Ação desconhecida.")

        registrar_auditoria(
            conn,
            usuario_id=quem["id"],
            quem_nome=quem["nome"],
            acao=acao,
            entidade="usuarios",
            entidade_id=str(u["id"]),
            alvo=u["email"],
            detalhe=msg,
            antes=antes,
            depois=depois,
        )

    return {"ok": True, "msg": msg}

def _montar_redirect_uri(request: Request) -> str:
    if settings.google_redirect_uri.strip():
        return settings.google_redirect_uri.strip()
    proto = (request.headers.get("x-forwarded-proto") or request.url.scheme or "https").split(",")[0].strip()
    host = (request.headers.get("x-forwarded-host") or request.headers.get("host") or request.url.netloc).split(",")[0].strip()
    return f"{proto}://{host}/auth/google/callback"


def _trocar_codigo_google(code: str, redirect_uri: str) -> dict[str, Any]:
    form = urllib.parse.urlencode(
        {
            "code": code,
            "client_id": settings.google_client_id.strip(),
            "client_secret": settings.google_client_secret.strip(),
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        }
    ).encode("utf-8")
    req_token = urllib.request.Request(
        GOOGLE_TOKEN_URL,
        data=form,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urllib.request.urlopen(req_token, timeout=10) as resp:
        tokens = json.loads(resp.read().decode("utf-8"))

    access_token = tokens.get("access_token")
    if not access_token:
        raise ValueError("token_ausente")

    req_info = urllib.request.Request(
        GOOGLE_USERINFO_URL,
        headers={"Authorization": f"Bearer {access_token}"},
        method="GET",
    )
    with urllib.request.urlopen(req_info, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def validar_identidade_google(info: dict[str, Any], dominios_permitidos: list[str]) -> str:
    """Valida e-mail verificado e dominio corporativo do Google Workspace."""
    if info.get("email_verified") is not True:
        raise ValueError("email_nao_verificado")
    email = norm_email(info.get("email"))
    if "@" not in email:
        raise ValueError("email_invalido")
    dominio = email.rsplit("@", 1)[1]
    permitidos = {d.strip().lower() for d in dominios_permitidos if d.strip()}
    if permitidos and dominio not in permitidos:
        raise ValueError("dominio_nao_permitido")
    return email


def _redirecionar_erro_sso(codigo: str) -> RedirectResponse:
    resp = RedirectResponse(url=f"/?erro_sso={urllib.parse.quote(codigo)}", status_code=302)
    resp.delete_cookie(key=OAUTH_STATE_COOKIE, path="/auth/google")
    return resp


@router.get("/auth/google/login")
def google_login(request: Request) -> RedirectResponse:
    if not _google_sso_ativo():
        raise HTTPException(status_code=503, detail="Login com Google não está ativado neste ambiente.")

    state = secrets.token_urlsafe(32)
    params = urllib.parse.urlencode(
        {
            "client_id": settings.google_client_id.strip(),
            "redirect_uri": _montar_redirect_uri(request),
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "prompt": "select_account",
        }
    )
    resp = RedirectResponse(url=f"{GOOGLE_AUTH_URL}?{params}", status_code=302)
    resp.set_cookie(
        key=OAUTH_STATE_COOKIE,
        value=state,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path="/auth/google",
        max_age=600,
    )
    return resp


@router.get("/auth/google/callback")
def google_callback(
    request: Request,
    code: str = "",
    state: str = "",
    error: str = "",
    oauth_state: str | None = Cookie(default=None, alias=OAUTH_STATE_COOKIE),
) -> RedirectResponse:
    if not _google_sso_ativo():
        raise HTTPException(status_code=503, detail="Login com Google não está ativado neste ambiente.")
    if error or not code or not state or not oauth_state:
        return _redirecionar_erro_sso("estado_invalido")
    if not hmac.compare_digest(state, oauth_state):
        return _redirecionar_erro_sso("estado_invalido")

    try:
        info = _trocar_codigo_google(code, _montar_redirect_uri(request))
        email = validar_identidade_google(info, settings.google_domains_list)
    except ValueError as exc:
        return _redirecionar_erro_sso(str(exc))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return _redirecionar_erro_sso("falha_google")

    with get_conn() as conn:
        u = conn.execute("SELECT * FROM usuarios WHERE LOWER(email) = %s FOR UPDATE", (email,)).fetchone()
        if not u:
            return _redirecionar_erro_sso("nao_cadastrado")
        if u["bloqueado"]:
            return _redirecionar_erro_sso("bloqueado")

        conn.execute(
            "UPDATE usuarios SET erros = 0, ultimo_acesso = NOW(), atualizado_em = NOW() WHERE id = %s",
            (u["id"],),
        )
        token = criar_sessao(conn, u["id"], precisa_trocar=False)
        registrar_auditoria(
            conn,
            usuario_id=u["id"],
            quem_nome=u["nome"],
            acao="entrou via Google SSO",
            entidade="usuarios",
            entidade_id=str(u["id"]),
            alvo=u["email"],
            detalhe=f"domínio {email.rsplit('@', 1)[1]}",
        )

    resp = RedirectResponse(url="/", status_code=302)
    resp.delete_cookie(key=OAUTH_STATE_COOKIE, path="/auth/google")
    resp.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="strict",
        secure=settings.cookie_secure,
        path="/",
        max_age=settings.session_hours * 3600,
    )
    return resp