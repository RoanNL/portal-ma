#!/usr/bin/env python3
"""Início e Gestão de pessoas.
Lê: dados/<setor>/*.json (tarefas do Juridiq), a régua de audiências e pessoas_textos.json (curadoria, pasta só do CEO).
Grava: publicar/inicio.json (agenda, ligações e indicados do mês) e, só na pasta do CEO, pessoas.json.
Uso: python3 gerar_gestao.py"""

import json, re, glob, datetime, collections
from pathlib import Path

AQUI = Path(__file__).resolve().parent
INTRA = AQUI.parent.parent
A = INTRA.parent.parent
D = datetime.date
HOJE = D.today()
CEO = (
    A.parent
    / "ESCRITORIO MAXIMILIANO ATAIDE/05_GESTAO/Perfis_de_desenvolvimento/Painel_do_CEO"
)
CEO.mkdir(exist_ok=True)
TX = json.load(open(CEO / "pessoas_textos.json", encoding="utf-8"))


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


T = {}
for f in glob.glob(str(AQUI / "dados/**/*.json"), recursive=True):
    if "/processos/" in f:
        continue
    for t in ler(json.load(open(f, encoding="utf-8"))):
        if t["id"] not in T or (t.get("updatedAt") or "") >= (
            T[t["id"]].get("updatedAt") or ""
        ):
            T[t["id"]] = t
MESES = []
y, m = HOJE.year, HOJE.month
for _ in range(6):
    m -= 1
    if not m:
        y, m = y - 1, 12
    MESES.insert(0, f"{y}-{m:02d}")
NM = dict(
    zip(
        "01 02 03 04 05 06 07 08 09 10 11 12".split(),
        "jan fev mar abr mai jun jul ago set out nov dez".split(),
    )
)
TIPO = [
    ("Manifestação ao laudo", r"laudo|quesito"),
    ("Manifestação à defesa", r"r[ée]plica|contesta|defesa"),
    ("Recurso ordinário", r"recurso ordin|\bRO\b"),
    ("Contrarrazões", r"contrarraz|contraminuta"),
    ("Recurso de revista e agravos", r"revista|AIRR|agravo"),
    ("Memoriais e sustentação", r"memoria|sustenta"),
    ("Embargos", r"embargos|\bED\b"),
    ("Petição inicial", r"inicial"),
    ("Cálculo e liquidação", r"c[áa]lculo|liquida"),
    ("Execução e liberação de valores", r"execu|alvar|libera|bloque|penhora"),
    ("Audiência e perícia", r"audi[êe]n|per[íi]cia"),
    ("Juntada e diligência", r"junta|dilig"),
    ("Aviso ao cliente", r"\bINF\b|informar|aviso|contato"),
]
ESP = {
    "Prazos e Memoriais": [
        "Manifestação ao laudo",
        "Manifestação à defesa",
        "Embargos",
        "Recurso ordinário",
        "Contrarrazões",
        "Recurso de revista e agravos",
        "Memoriais e sustentação",
    ],
    "Execuções e Cálculos": [
        "Cálculo e liquidação",
        "Execução e liberação de valores",
        "Embargos",
        "Recurso de revista e agravos",
    ],
    "Iniciais": ["Petição inicial"],
}
P = collections.defaultdict(
    lambda: dict(m=collections.Counter(), t=collections.Counter(), ab=0, ven=0)
)
loc = lambda c: (
    datetime.datetime.fromisoformat(c[:19]) - datetime.timedelta(hours=3)
).date()
for t in T.values():
    tp = next((n for n, r in TIPO if re.search(r, t["title"], re.I)), None)
    for r in t.get("responsibles") or []:
        p = P[r["name"].strip()]
        pronto = not t.get("completedAt") and re.search(
            "conclu|protocolad", str(t.get("column") or ""), re.I
        )  # feito sem baixa: conta no mês da data final
        if t.get("completedAt") or (pronto and t.get("finalDate")):
            p["m"][
                loc(t["completedAt"]).isoformat()[:7]
                if t.get("completedAt")
                else t["finalDate"][:7]
            ] += 1
            if tp:
                p["t"][tp] += 1
        elif not t.get("archivedAt") and not re.search(
            "conclu|protocolad|declinad", str(t.get("column") or ""), re.I
        ):
            p["ab"] += 1
            p["ven"] += bool(
                t.get("finalDate") and D.fromisoformat(t["finalDate"][:10]) < HOJE
            )
out = []
for nome, x in TX["pessoas"].items():
    p = P[nome]
    v = [p["m"][k] for k in MESES]
    a, b = sum(v[2:4]) / 2, sum(v[4:]) / 2
    tend = (
        "sem dado"
        if sum(v) < 6
        else "subiu"
        if b > a * 1.2
        else "caiu"
        if b < a * 0.8
        else "estável"
    )
    faz = [n for n, c in p["t"].most_common() if c >= 10][:4]
    falta = [n for n in ESP.get(x["setor"], []) if p["t"][n] < 10]
    fb = x.get("feedback") or (
        [
            f"Hoje você tem {p['ab']} tarefas abertas, e {p['ven']} passaram da data.",
            "Isso deixa o cliente sem resposta e o setor sem saber o que já foi feito.",
            "O que já está pronto e só falta baixar? O que precisa de ajuda? Vamos marcar a data do resto.",
        ]
        if p["ven"] >= 10
        else [
            "Reconheça uma entrega concreta do mês.",
            "Diga o efeito dela para o cliente ou para o setor.",
            "Pergunte qual é o próximo passo que a pessoa quer dar.",
        ]
    )
    out.append(
        dict(
            nome=x.get("curto") or nome.split()[0],
            completo=nome,
            setor=x["setor"],
            meses=[[NM[k[5:]], n] for k, n in zip(MESES, v)],
            tend=tend,
            abertas=p["ab"],
            vencidas=p["ven"],
            tem=x.get("tem", []) + [f"Já fez bastante: {', '.join(faz).lower()}"]
            if faz
            else x.get("tem", []),
            fortalecer=x.get("fortalecer", []),
            desenvolver=x.get("desenvolver", [])
            + ([f"Ainda fez pouco: {', '.join(falta).lower()}"] if falta else []),
            tratar=x.get("tratar") or TX["padrao_tratar"],
            feedback=fb,
            ouvido=bool(x.get("ouvido")),
            obs=x.get("obs", ""),
        )
    )
json.dump(
    dict(gerado_em=datetime.datetime.now().strftime("%Y-%m-%dT%H:%M"), pessoas=out),
    open(CEO / "pessoas.json", "w", encoding="utf-8"),
    ensure_ascii=False,
    indent=1,
)
# ---------- início ----------
AU = A / "07 - ROTINAS/audiencias"
ag = []
for bloco in re.split(
    r"\n(?=## )", (AU / "regua-em-curso.md").read_text(encoding="utf-8")
):
    h = re.match(
        r"## (.+?) · (\S*\d{4}\S*) · (.+?) · (\d\d)/(\d\d)/(\d{4})(?: (\d\d:\d\d))?",
        bloco,
    )
    st = re.search(r"- status: (\w+)", bloco)
    if not h or (st and st.group(1).lower().startswith("encerr")):
        continue
    d = D(int(h[6]), int(h[5]), int(h[4]))
    if HOJE <= d <= HOJE + datetime.timedelta(30):
        ag.append(
            [
                d.isoformat(),
                h[7] or "",
                h[3].capitalize(),
                re.sub(r"\b(D[aeo]s?)\b", lambda m: m[0].lower(), h[1].title()),
                h[2],
            ]
        )
ag.sort()
lig = []
rel = sorted(AU.glob("????-??-?? - regua.md"))
if rel and (HOJE - D.fromisoformat(rel[-1].name[:10])).days <= 1:
    s = re.search(
        r"\n## 0\..*?\n(.*?)(?=\n## )", rel[-1].read_text(encoding="utf-8"), re.S
    )
    R = D.fromisoformat(rel[-1].name[:10])
    dm = lambda n: "em " + (R + datetime.timedelta(n)).strftime("%d/%m")
    fixa = lambda l: re.sub(
        r"\b(hoje|ontem|amanhã)\b",
        lambda m: dm({"hoje": 0, "ontem": -1, "amanhã": 1}[m[0]]),
        re.sub(r"\b(?:hoje|ontem|amanhã), (?:em )?(\d\d/\d\d)", r"em \1", l),
    )
    if s:
        lig = [
            re.sub(r" Card .*$", "", re.sub(r"\*\*", "", l))[3:]
            for l in map(fixa, s[1].splitlines())
            if re.match(r"\d\. ", l)
        ]
ini = dict(
    gerado_em=datetime.datetime.now().strftime("%Y-%m-%dT%H:%M"),
    agenda=ag,
    ligar=lig,
    mes=TX["campeao"]["mes"],
    indicados=TX["campeao"]["indicados"],
    missao=TX["missao"],
    frase=TX["frase"],
)
txt = json.dumps(ini, ensure_ascii=False)
assert "R$" not in txt
for d in ("fonte", "publicar"):
    (INTRA / d / "inicio.json").write_text(txt, encoding="utf-8")
print(
    len(T),
    "tarefas;",
    len(out),
    "pessoas;",
    len(ag),
    "compromissos;",
    len(lig),
    "ligações",
)
print([(o["nome"], o["tend"], [n for _, n in o["meses"]]) for o in out])
# avaliação de cada pessoa, receita e acordos (só o CEO): rodam junto; se um falhar, o resto do painel não para
import subprocess, sys

for _s in ("gerar_avaliacao.py", "gerar_receita_acordos.py"):
    _r = subprocess.run(
        [sys.executable, str(Path(__file__).parent / _s)],
        capture_output=True,
        text=True,
    )
    if _r.returncode:
        print("FALHOU", _s, _r.stderr[-300:])
