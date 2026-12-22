#!/usr/bin/env python3
"""Monta (ou completa) o banco de acessos do Portal MA: 05_GESTAO/Portal_MA_bancos/usuarios.json.

Lê a lista da equipe do Juridiq (equipe_juridiq_*.json, sem CPF) e, quando falta o nascimento, a linha
"Nascimento:" do Perfil de desenvolvimento da pessoa. Guarda o nascimento SÓ como hash (senha do 1º acesso).
Nunca regrava quem já está no banco (não mexe em senha, bloqueio ou perfil já trocado pela aba): só acrescenta
quem falta. Uso:
  python3 ferramentas/abrir/gerar_usuarios.py            (banco real)
  MA_USUARIOS=/caminho/teste.json python3 ...            (banco de teste)
"""

import json, os, re, sys, unicodedata, glob
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acessos

I = Path(__file__).resolve().parent.parent.parent
RAIZ = Path(os.environ.get("MA_RAIZ") or I.parent.parent.parent)
GES = RAIZ / "ESCRITORIO MAXIMILIANO ATAIDE/05_GESTAO"
BAN = GES / "Portal_MA_bancos"
DESTINO = Path(os.environ.get("MA_USUARIOS") or BAN / "usuarios.json")
PERF = GES / "Perfis_de_desenvolvimento/Equipe 2026-11"

# Perfil do portal: pela função, setor e pela tabela "Quem vê o quê" (proposta v4, §1) e decisões até 17/12/2026.
# 'conferir' = deduzido com dúvida; aparece na aba "Acessos e senhas" até alguém trocar o perfil.
PERFIL = {  # chave: e-mail (minúsculo) ou nome, para quem não tem e-mail
    "mataide@mataide.adv.br": ("ceo", "CEO", ""),
    "advprazo1@mataidejuridico.adv.br": ("coord", "Coordenação geral e jurídica", ""),
    "controller1@mataidejuridico.adv.br": (
        "ctr",
        "Controladoria e Sucesso do Cliente",
        "",
    ),
    "financeiro@mataide.adv.br": ("cfin", "Administrativo-Financeiro", ""),
    "secretaria@mataide.adv.br": (
        "colab",
        "Secretaria (apoio ao Administrativo, Sucesso do Cliente e Financeiro)",
        "",
    ),
    "comercial@mataide.adv.br": ("ccom", "Comercial", ""),
    "marketing1@mataidejuridico.adv.br": ("cmkt", "Marketing", ""),
    "advexecucao2@mataidejuridico.adv.br": ("lider", "Execuções", ""),
    "controller2@mataidejuridico.adv.br": (
        "lider",
        "Iniciais",
        "diretora de Iniciais (líder) na proposta v4; no Juridiq é Controller",
    ),
    "advexecucao1@mataidejuridico.adv.br": ("adv", "Execuções", ""),
    "controller3@mataidejuridico.adv.br": ("adv", "Controladoria", ""),
    "[e-mail pessoal retirado]": ("adv", "Execuções", ""),
    "[e-mail pessoal retirado]": ("est", "Iniciais", ""),
    "[e-mail pessoal retirado]": (
        "est",
        "Iniciais",
        "sem função no Juridiq; setor Iniciais no placar",
    ),
    "comercial3@mataidejuridico.adv.br": ("colab", "Comercial", ""),
    "comercial1@mataidejuridico.adv.br": ("colab", "Comercial e INSS", ""),
    "estagexecucao1@mataidejuridico.adv.br": ("est", "Execuções", ""),
    "estagexecucao2@mataidejuridico.adv.br": ("est", "Execuções", ""),
    "estagprazo1@mataidejuridico.adv.br": ("est", "Prazos", ""),
    "estagprazo3@mataidejuridico.adv.br": ("est", "Prazos", ""),
    "estagprazo4@mataidejuridico.adv.br": ("est", "Prazos", ""),
    "estagprazo5@mataidejuridico.adv.br": ("est", "Prazos", ""),
    "[e-mail pessoal retirado]": ("est", "Prazos", ""),
    "estaginicial1@mataidejuridico.adv.br": ("est", "Iniciais", ""),
    "Carina Oliveira da Silva": (
        "colab",
        "",
        "sem e-mail de cadastro no Juridiq; função não cadastrada",
    ),
    "Nicoly Queiroz Amaral": (
        "colab",
        "",
        "sem e-mail de cadastro no Juridiq; função não cadastrada",
    ),
}
ACESSOS = {
    "mataide@mataide.adv.br",
    "financeiro@mataide.adv.br",
}  # CEO e Lucas (Administrativo-Financeiro), decisão de 17/12/2026
SEM_EMAIL = ("Carina Oliveira da Silva", "Nicoly Queiroz Amaral")


def toks(n):
    n = "".join(
        c
        for c in unicodedata.normalize("NFD", n.lower())
        if not unicodedata.combining(c)
    )
    return {
        re.sub(r"(.)\1", r"\1", w)
        for w in re.findall(r"[a-z]+", n)
        if w not in ("de", "da", "do", "dos", "das", "e")
    }


def nasc_perfis():
    o = {}
    for f in glob.glob(str(PERF / "Perfil - *.md")):
        nome = re.sub(r"^Perfil - | \(\d\d-\d\d-\d{4}\)$", "", Path(f).stem)
        m = re.search(
            r"Nascimento:\s*(\d{2})/(\d{2})/(\d{4})",
            Path(f).read_text(encoding="utf-8"),
        )
        if m:
            o[nome] = m.group(1) + m.group(2) + m.group(3)
    return o


def main():
    eq = sorted(BAN.glob("equipe_juridiq_*.json"))
    if not eq:
        sys.exit("Lista da equipe não encontrada em " + str(BAN))
    E = json.loads(eq[-1].read_text(encoding="utf-8"))["pessoas"]
    NP = nasc_perfis()

    def do_perfil(nome):
        t = toks(nome)
        c = [k for k in NP if t <= toks(k)]
        return NP[c[0]] if len(c) == 1 else ""

    banco = acessos.Banco(DESTINO)
    d = banco.ler()
    novos, sem_nasc, conferir = [], [], []
    pessoas = [dict(p, email=acessos.norm_email(p["email"])) for p in E] + [
        {"nome": n, "email": "", "funcao": "", "nascimento": ""} for n in SEM_EMAIL
    ]
    for p in pessoas:
        ja = (
            banco.achar(d, p["email"])
            if p["email"]
            else next(
                (
                    u
                    for u in d["usuarios"]
                    if not u.get("email") and u["nome"] == p["nome"]
                ),
                None,
            )
        )
        if ja:
            continue
        n = p.get("nascimento") or ""
        dig = (
            f"{n[8:10]}{n[5:7]}{n[0:4]}"
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", n)
            else do_perfil(p["nome"])
        )
        pf, setor, cf = PERFIL.get(
            p["email"] or p["nome"], ("colab", "", "perfil não deduzido")
        )
        u = {
            "nome": p["nome"],
            "email": p["email"],
            "funcao": p.get("funcao") or "",
            "setor": setor,
            "perfil": pf,
            "conferir": cf,
            "acessos": p["email"] in ACESSOS,
            "inicial": acessos.novo_hash(dig) if dig else None,
            "senha": None,
            "bloqueado": False,
            "erros": 0,
            "ultimo_acesso": "",
            "criado_em": acessos.agora(),
        }
        d["usuarios"].append(u)
        novos.append(p["nome"])
        if not dig:
            sem_nasc.append(p["nome"])
        if cf:
            conferir.append(f"{p['nome']}: {acessos.PERFIS[pf]} ({cf})")
    if novos:
        banco.registrar(
            d,
            "gerar_usuarios.py",
            "cadastrou",
            "",
            f"{len(novos)} pessoa(s) a partir de {eq[-1].name}",
        )
        banco.gravar(d)
    print(
        json.dumps(
            {
                "banco": str(DESTINO),
                "novos": novos,
                "sem_nascimento": sem_nasc,
                "sem_email": [u["nome"] for u in d["usuarios"] if not u.get("email")],
                "conferir": conferir,
            },
            ensure_ascii=False,
            indent=1,
        )
    )


if __name__ == "__main__":
    main()
