"""Login do Portal MA (decisão do CEO de 17/12/2026).

- Entrada com o e-mail de cadastro (o do Juridiq). No 1º acesso, a senha é a data de nascimento
  (ddmmaaaa ou dd/mm/aaaa). Antes de abrir qualquer página, a pessoa cria a senha dela
  (mínimo 8 caracteres, diferente do nascimento).
- Nada em texto: o nascimento e a senha ficam só como hash (pbkdf2_hmac sha256, sal por pessoa,
  200 mil iterações). Nenhum CPF.
- 5 tentativas erradas bloqueiam. Sessão por cookie HttpOnly, SameSite=Strict, 12 horas.
- Banco: 05_GESTAO/Portal_MA_bancos/usuarios.json (ou a variável MA_USUARIOS, para teste).
  Fica fora de publicar/ e nunca é servido por rota.
"""

import hashlib, hmac, json, os, re, secrets, threading, time, datetime
from pathlib import Path

ITER = 200_000
MAX_ERROS = 5
DURACAO = 12 * 3600
COOKIE = "ma_sessao"
PERFIS = {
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
TRAVA = threading.RLock()
_SESS = {}  # token -> {'email', 'criada', 'trocar'} (só na memória: reiniciar o servidor encerra as sessões)


def agora():
    return f"{datetime.datetime.now():%Y-%m-%dT%H:%M:%S}"


def norm_email(e):
    return str(e or "").strip().lower()[:120]


def _h(s, sal):
    return hashlib.pbkdf2_hmac("sha256", s.encode("utf-8"), sal, ITER).hex()


def novo_hash(s):
    sal = secrets.token_bytes(16)
    return {"sal": sal.hex(), "hash": _h(s, sal), "alg": f"pbkdf2_sha256_{ITER}"}


def confere(s, reg):
    if not reg or not s:
        return False
    return hmac.compare_digest(_h(s, bytes.fromhex(reg["sal"])), reg["hash"])


def nasc_digitos(s):
    """'13/08/1984', '13-08-1984' ou '13081984' -> '13081984'; outra coisa volta igual."""
    s = str(s or "").strip()
    return (
        re.sub(r"\D", "", s)
        if re.fullmatch(r"\d{2}[/.\- ]?\d{2}[/.\- ]?\d{4}", s)
        else s
    )


class Banco:
    def __init__(s, arquivo):
        s.f = Path(arquivo)

    def ler(s):
        try:
            d = json.loads(s.f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            d = {}
        d.setdefault("usuarios", [])
        d.setdefault("registro", [])
        return d

    def gravar(s, d):
        d["registro"] = d["registro"][-3000:]
        s.f.parent.mkdir(parents=True, exist_ok=True)
        t = s.f.with_suffix(".tmp")
        t.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        try:
            os.chmod(t, 0o600)
        except OSError:
            pass
        t.replace(s.f)

    def achar(s, d, email):
        e = norm_email(email)
        return next(
            (u for u in d["usuarios"] if e and norm_email(u.get("email")) == e), None
        )

    def registrar(s, d, quem, acao, alvo="", detalhe=""):
        d["registro"].append(
            {
                "quando": agora(),
                "quem": quem,
                "acao": acao,
                "alvo": alvo,
                "detalhe": detalhe,
            }
        )

    # ---------- entrada ----------
    def entrar(s, email, senha):
        """(token, usuario) ou (None, frase de erro)."""
        ERRO = "E-mail ou senha não conferem. Depois de 5 erros, o acesso é bloqueado."
        with TRAVA:
            d = s.ler()
            u = s.achar(d, email)
            if not u:
                return None, ERRO
            if u.get("bloqueado"):
                return (
                    None,
                    "Acesso bloqueado. Fale com o Administrativo (Lucas) para desbloquear.",
                )
            if u.get("senha"):
                ok = confere(str(senha or ""), u["senha"])
            else:
                ok = confere(nasc_digitos(senha), u.get("inicial"))
            if not ok:
                u["erros"] = int(u.get("erros") or 0) + 1
                if u["erros"] >= MAX_ERROS:
                    u["bloqueado"] = True
                    s.registrar(
                        d,
                        u["nome"],
                        "bloqueio automático",
                        u["email"],
                        f"{MAX_ERROS} senhas erradas",
                    )
                    s.gravar(d)
                    return (
                        None,
                        "Acesso bloqueado depois de 5 senhas erradas. Fale com o Administrativo (Lucas).",
                    )
                s.registrar(
                    d,
                    u["nome"],
                    "senha errada",
                    u["email"],
                    f"tentativa {u['erros']} de {MAX_ERROS}",
                )
                s.gravar(d)
                return None, ERRO
            u["erros"] = 0
            u["ultimo_acesso"] = agora()
            s.registrar(
                d,
                u["nome"],
                "entrou",
                u["email"],
                "1º acesso: falta criar a senha" if not u.get("senha") else "",
            )
            s.gravar(d)
            tk = secrets.token_urlsafe(32)
            _SESS[tk] = {
                "email": norm_email(u["email"]),
                "criada": time.time(),
                "trocar": not u.get("senha"),
            }
            return tk, u

    def sessao(s, tk):
        """Usuário da sessão (com 'trocar' True se ainda falta criar a senha) ou None."""
        if not tk:
            return None
        with TRAVA:
            x = _SESS.get(tk)
            if not x:
                return None
            if time.time() - x["criada"] > DURACAO:
                _SESS.pop(tk, None)
                return None
            u = s.achar(s.ler(), x["email"])
            if not u or u.get("bloqueado"):
                _SESS.pop(tk, None)
                return None
            u = dict(u)
            u["trocar"] = x["trocar"] or not u.get("senha")
            return u

    def sair(s, tk):
        with TRAVA:
            x = _SESS.pop(tk, None)
            if x:
                d = s.ler()
                u = s.achar(d, x["email"])
                if u:
                    s.registrar(d, u["nome"], "saiu", u["email"])
                    s.gravar(d)

    def encerrar_de(s, email):
        e = norm_email(email)
        for k in [k for k, v in _SESS.items() if v["email"] == e]:
            _SESS.pop(k, None)

    def trocar(s, tk, atual, nova, confirma):
        with TRAVA:
            x = _SESS.get(tk)
            d = s.ler()
            u = s.achar(d, x["email"]) if x else None
            if not u:
                return "Sessão encerrada. Entre de novo."
            nova = str(nova or "")
            if u.get("senha") and not confere(str(atual or ""), u["senha"]):
                return "A senha atual não confere."
            if len(nova) < 8:
                return "A senha nova precisa ter pelo menos 8 caracteres."
            if nova != str(confirma or ""):
                return "As duas senhas novas não são iguais."
            if u.get("inicial") and (
                confere(nasc_digitos(nova), u["inicial"])
                or confere(re.sub(r"\D", "", nova), u["inicial"])
            ):
                return "A senha nova não pode ser a sua data de nascimento."
            if u.get("senha") and confere(nova, u["senha"]):
                return "A senha nova precisa ser diferente da atual."
            u["senha"] = novo_hash(nova)
            u["trocou_em"] = agora()
            u["erros"] = 0
            s.registrar(
                d,
                u["nome"],
                "criou a senha" if x["trocar"] else "trocou a senha",
                u["email"],
            )
            s.gravar(d)
            for v in _SESS.values():
                if v["email"] == norm_email(u["email"]):
                    v["trocar"] = False
            return None

    # ---------- aba "Acessos e senhas" ----------
    def lista(s):
        d = s.ler()
        L = []
        for u in d["usuarios"]:
            L.append(
                {
                    "nome": u["nome"],
                    "email": u.get("email") or "",
                    "funcao": u.get("funcao") or "",
                    "setor": u.get("setor") or "",
                    "perfil": u.get("perfil"),
                    "perfil_nome": PERFIS.get(u.get("perfil"), u.get("perfil")),
                    "conferir": u.get("conferir") or "",
                    "acessos": bool(u.get("acessos")),
                    "ultimo_acesso": u.get("ultimo_acesso") or "",
                    "trocou": bool(u.get("senha")),
                    "bloqueado": bool(u.get("bloqueado")),
                    "erros": int(u.get("erros") or 0),
                    "tem_nascimento": bool(u.get("inicial")),
                    "sem_email": not u.get("email"),
                }
            )
        L.sort(key=lambda x: (x["sem_email"], x["nome"].lower()))
        return {"usuarios": L, "registro": d["registro"][-400:][::-1], "perfis": PERFIS}

    def acao(s, quem, acao, email, perfil=None):
        """quem = usuário da sessão (precisa de 'acessos'). Devolve (ok, frase)."""
        if not quem.get("acessos"):
            return False, "Só o CEO e o Administrativo (Lucas) mexem nos acessos."
        with TRAVA:
            d = s.ler()
            u = s.achar(d, email)
            if not u:
                return False, "Pessoa não encontrada (ou sem e-mail de cadastro)."
            eu_ceo = quem.get("perfil") == "ceo"
            if (
                u.get("perfil") == "ceo"
                and not eu_ceo
                and norm_email(u["email"]) != norm_email(quem["email"])
            ):
                return False, "O acesso do CEO só o próprio CEO altera."
            if acao == "redefinir":
                if not u.get("inicial"):
                    return (
                        False,
                        "Sem data de nascimento cadastrada: não dá para voltar ao 1º acesso.",
                    )
                u["senha"] = None
                u["erros"] = 0
                s.encerrar_de(u["email"])
                msg = f"Senha de {u['nome']} redefinida: entra com a data de nascimento e cria a senha nova."
            elif acao == "bloquear":
                if norm_email(u["email"]) == norm_email(quem["email"]):
                    return False, "Você não pode bloquear o seu próprio acesso."
                u["bloqueado"] = True
                s.encerrar_de(u["email"])
                msg = f"Acesso de {u['nome']} bloqueado."
            elif acao == "desbloquear":
                u["bloqueado"] = False
                u["erros"] = 0
                msg = f"Acesso de {u['nome']} desbloqueado."
            elif acao == "perfil":
                if perfil not in PERFIS:
                    return False, "Perfil inválido."
                if perfil == "ceo" and not eu_ceo:
                    return False, "Só o CEO dá o perfil de CEO."
                if norm_email(u["email"]) == norm_email(quem["email"]) and not eu_ceo:
                    return False, "Você não pode trocar o seu próprio perfil."
                antes = u.get("perfil")
                u["perfil"] = perfil
                u["conferir"] = ""
                msg = f"Perfil de {u['nome']}: {PERFIS.get(antes, antes)} → {PERFIS[perfil]}."
            else:
                return False, "Ação desconhecida."
            s.registrar(d, quem["nome"], acao, u["email"], msg)
            s.gravar(d)
            return True, msg
