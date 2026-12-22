#!/usr/bin/env python3
"""Avaliação de cada pessoa: o proposto da semana x o entregue, e o que as reuniões gravadas mostraram.
Lê: dados/<setor>/*.json (Juridiq), pessoas_textos.json e a última Leitura comportamental. Nada de astrologia entra aqui.
Grava só na pasta do CEO: avaliacao.json. Não dá nota: as notas são dos avaliadores.
Uso: python3 gerar_avaliacao.py"""

import json, re, glob, datetime, collections, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
A = AQUI.parent.parent.parent.parent
D = datetime.date
HOJE = D.today()
TD = datetime.timedelta
PF = A.parent / "ESCRITORIO MAXIMILIANO ATAIDE/05_GESTAO/Perfis_de_desenvolvimento"
CEO = PF / "Painel_do_CEO"
TX = json.load(open(CEO / "pessoas_textos.json", encoding="utf-8"))["pessoas"]


def norm(s):
    return [
        w
        for w in re.sub("[^a-z ]", "", unicodedata.normalize("NFD", s.lower())).split()
        if w not in ("de", "da", "do", "dos")
    ]


def achar(nome, L):
    a = norm(nome)
    m = [
        (len(set(a) & set(norm(x))), x)
        for x in L
        if norm(x) and norm(x)[0][:5] == a[0][:5]
    ]
    m.sort(reverse=True)
    return m[0][1] if m and m[0][0] >= 2 else None


def ler(o):
    if isinstance(o, list):
        for x in o:
            yield from ler(x)
    elif isinstance(o, dict):
        if "title" in o and "id" in o and "finalDate" in o:
            yield o
        else:
            for v in o.values():
                yield from ler(v)


CTX = (
    json.load(open(AQUI / "contexto.json", encoding="utf-8"))
    if (AQUI / "contexto.json").exists()
    else {}
)
T = {}
for f in glob.glob(str(AQUI / "dados/**/*.json"), recursive=True):
    if "/processos/" in f:
        continue
    for t in ler(json.load(open(f, encoding="utf-8"))):
        if t["id"] not in T or (t.get("updatedAt") or "") >= (
            T[t["id"]].get("updatedAt") or ""
        ):
            T[t["id"]] = t
loc = lambda c: (datetime.datetime.fromisoformat(c[:19]) - TD(hours=3)).date()
seg = HOJE - TD(HOJE.weekday())
SEM = [seg - TD(7 * k) for k in range(4, -1, -1)]
W = collections.defaultdict(
    lambda: [dict(prop=0, ent=0, prazo=0, tot=0, falta=[]) for _ in SEM]
)
for t in T.values():
    c = loc(t["completedAt"]) if t.get("completedAt") else None
    f = D.fromisoformat(t["finalDate"][:10]) if t.get("finalDate") else None
    feito = c or re.search("conclu|protocolad", str(t.get("column") or ""), re.I)
    if not feito and (
        t.get("archivedAt") or re.search("declinad", str(t.get("column") or ""), re.I)
    ):
        continue
    for r in t.get("responsibles") or []:
        for k, s in enumerate(SEM):
            w = W[r["name"].strip()][k]
            fim = s + TD(6)
            if c and s <= c <= fim:
                w["tot"] += 1
            if f and s <= f <= fim:
                w["prop"] += 1
                if feito:
                    w["ent"] += 1
                    w["prazo"] += bool(c and c <= f)
                elif k == len(SEM) - 1:
                    w["falta"].append(
                        [f.isoformat(), t["title"][:150]]
                        + CTX.get(t["id"], ["", "", ""])
                    )
# ---------- reuniões ----------
fs = sorted((PF / "Leituras").glob("????-?? - Leitura comportamental.md"))
S = fs[-1].read_text(encoding="utf-8") if fs else ""
sec = {}
res = {}
cit = {}
lim = lambda x: re.sub(r"\*\*", "", x).strip()
for b in re.split(
    r"\n(?=### )", (re.search(r"\n## 3\..*?\n(.*?)(?=\n## 4\.)", S, re.S) or [0, ""])[1]
):
    h = re.match(r"\s*### [\d.]+ (.+?)(?: ·| \(|\n)", b)
    if not h:
        continue
    d = {}
    for p in re.split(r"\n(?=\*\*[A-Z])", b)[1:]:
        m = re.match(r"\*\*([^*]+?)\.?\*\*\s*(.*)", p, re.S)
        if not m or m[1].startswith("Perfil"):
            continue
        d[re.sub(r"\s*\(.*", "", m[1])] = [
            lim(re.sub(r"^(- |\d+\. )", "", l))
            for l in m[2].splitlines()
            if l.strip() and not l.startswith(("---", "#"))
        ]
    sec[h[1]] = d


def tab(n):
    for l in (re.search(rf"\n## {n}\..*?\n(.*?)(?=\n## )", S, re.S) or [0, ""])[
        1
    ].splitlines():
        c = [lim(x) for x in l.strip().strip("|").split("|")]
        if (
            l.startswith("|")
            and len(c) > 2
            and c[0] not in ("Pessoa",)
            and not c[0].startswith("--")
        ):
            yield c


for c in tab(2):
    res[c[0]] = c
for c in tab(4):
    cit[c[0]] = c[2]
out = []
for nome, x in TX.items():
    w = W.get(nome) or W[achar(nome, list(W)) or nome]
    q = achar(nome, list(sec))
    r = achar(nome, list(res))
    k = achar(nome, list(cit))
    R = res.get(r) or []
    out.append(
        dict(
            nome=x.get("curto") or nome.split()[0],
            completo=nome,
            setor=x["setor"],
            semanas=[
                dict(
                    ini=s.strftime("%d/%m"),
                    **{a: v for a, v in z.items() if a != "falta"},
                )
                for s, z in zip(SEM, w)
            ],
            falta=sorted(w[-1]["falta"])[:40],
            reuniao=dict(
                presenca=R[2],
                fala=R[3],
                compromissos=R[4],
                propostas=R[5],
                solucao=R[6],
                reconhecimento=R[7],
                atencao=R[9],
            )
            if len(R) > 9
            else None,
            blocos=sec.get(q) or {},
            citado=cit.get(k, ""),
        )
    )
json.dump(
    dict(
        gerado_em=datetime.datetime.now().strftime("%Y-%m-%dT%H:%M"),
        mes=fs[-1].name[:7] if fs else "",
        pessoas=out,
    ),
    open(CEO / "avaliacao.json", "w", encoding="utf-8"),
    ensure_ascii=False,
    indent=1,
)
for o in out:
    s = o["semanas"][-2:]
    print(
        o["nome"],
        [(z["prop"], z["ent"], z["prazo"], z["tot"]) for z in s],
        bool(o["reuniao"]),
        list(o["blocos"])[:9],
        o["citado"][:40],
    )
