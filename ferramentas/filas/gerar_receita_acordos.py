#!/usr/bin/env python3
"""Páginas Acordos e Receita do CEO. Só leitura dos extratos e do registro de acordos.
Grava em Painel_do_CEO (fora de publicar/). O Lucas confirma a área em 05 - FINANCEIRO/areas-dos-creditos.csv."""

import csv, json, re, datetime, collections
from pathlib import Path
import openpyxl

A = Path(__file__).resolve().parents[4]
CEO = (
    A.parent
    / "ESCRITORIO MAXIMILIANO ATAIDE/05_GESTAO/Perfis_de_desenvolvimento/Painel_do_CEO"
)
FI = A / "05 - FINANCEIRO"
HOJE = datetime.date.today()
AG = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M")
num = lambda s: float(re.sub(r"[^\d,\-]", "", str(s)).replace(",", "."))
DE = lambda s: datetime.datetime.strptime(s, "%d/%m/%Y").date()
# ---- receita ----
FORA = ("RESGATE", "ADIANTAMENTO", "DEVOLUCAO", "DESBLOQ", "APLICACAO", "ESTORNO")
REG = [
    (
        "TRIBUNAL DE JUSTICA",
        "INSS e acidentário",
        "pago pelo TJBA; pode ser também ação contra o Estado ou Município",
    ),
    ("BORRACHAS VIPAL", "Trabalhista individual", "a empresa pagou direto"),
    ("BELGO", "Trabalhista individual", "a empresa pagou direto"),
    ("DEPOSITO CHEQUE", "Sindical e coletivo", "cheque mensal da APLB Feira"),
]
cred = collections.Counter()
for f in sorted((FI / "EXTRATOS").glob("????-??/*.xlsx")):
    c = collections.Counter()
    try:
        ws = openpyxl.load_workbook(f, data_only=True).worksheets[0]
    except Exception:
        continue  # o extrato da Cora é CSV e só tem dinheiro vindo da Caixa
    for r in ws.iter_rows(values_only=True):
        if not re.fullmatch(r"\d\d/\d\d/\d{4}", str(r[0] or "")):
            continue
        v = num(r[4])
        if (
            v <= 0
            or str(r[2]).startswith(FORA)
            or "MAXIMILIANO" in str(r[7] or "").upper()
        ):
            continue
        c[(r[0], f"{v:.2f}", f"{r[2]} {r[7] or ''}".strip())] += 1
    cred |= c  # extratos que se repetem não contam duas vezes
arq = FI / "areas-dos-creditos.csv"
CAB = [
    "data",
    "valor",
    "descricao",
    "area_provavel",
    "motivo",
    "area_confirmada",
    "parte_do_escritorio",
    "cliente",
    "processo",
]
ant = collections.defaultdict(list)
if arq.exists():
    b = arq.read_bytes()
    try:
        tx = b.decode("utf-8-sig")
    except UnicodeDecodeError:
        tx = b.decode("cp1252")  # salvo pelo Excel
    for x in csv.DictReader(tx.splitlines(), delimiter=";"):
        ant[(x["data"], round(num(x["valor"]), 2), x["descricao"])].append(x)
L = []
for k, q in sorted(cred.items(), key=lambda i: (DE(i[0][0]), i[0])):
    a, m = next(
        ((a, m) for p, a, m in REG if p in k[2].upper()), ("Não identificado", "")
    )
    for n in range(q):
        chave = (k[0], k[1].replace(".", ","), k[2])
        ka = (k[0], round(float(k[1]), 2), k[2])
        velho = ant[ka].pop(0) if ant[ka] else {}
        L.append(
            {
                **dict(zip(CAB, (*chave, a, m, "", "", "", ""))),
                **{c: velho.get(c) or "" for c in CAB[5:]},
            }
        )
L += [x for v in ant.values() for x in v]  # nada que o Lucas escreveu se perde
novo = (
    "﻿"
    + "\n".join(
        [";".join(CAB)]
        + [";".join(str(x[c] or "").replace(";", ",") for c in CAB) for x in L]
    )
    + "\n"
)
nb = novo.encode("utf-8")
if not arq.exists() or arq.read_bytes() != nb:
    arq.write_bytes(nb)
MES = sorted({x["data"][6:] + "-" + x["data"][3:5] for x in L})
T = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
parte = collections.Counter()
conf = 0
for x in L:
    m = x["data"][6:] + "-" + x["data"][3:5]
    ar = x["area_confirmada"].strip() or x["area_provavel"]
    t = T[ar][m]
    t[0] += num(x["valor"])
    t[1] += 1
    conf += bool(x["area_confirmada"].strip())
    if x["parte_do_escritorio"].strip():
        parte[ar] += num(x["parte_do_escritorio"])
    elif "DEPOSITO CHEQUE" in x["descricao"]:
        parte[ar] += num(x["valor"])
areas = sorted(
    (
        [a, {m: v for m, v in d.items()}, sum(v[0] for v in d.values()), parte[a]]
        for a, d in T.items()
    ),
    key=lambda a: (a[0] == "Não identificado", -a[2]),
)
(CEO / "receita.json").write_text(
    json.dumps(
        dict(
            gerado_em=AG,
            meses=MES,
            areas=areas,
            creditos=len(L),
            confirmados=conf,
            ultimo=max(DE(x["data"]) for x in L).strftime("%d/%m/%Y"),
        ),
        ensure_ascii=False,
    ),
    encoding="utf-8",
)
# ---- acordos ----
R = []
reg = (A / "07 - ROTINAS/acordos/acordos-em-curso.md").read_text(encoding="utf-8")
for l in reg.splitlines():
    c = [x.strip() for x in l.strip().strip("|").split("|")]
    if (
        not l.startswith("|")
        or len(c) != 13
        or c[0] in ("thread_id", "")
        or set(c[0]) <= {"-"}
    ):
        continue
    sit = c[12].lower()
    cat = c[5][:1]
    g = (
        "Fechados"
        if re.search(r"fechad|homologad|aceit|pago", sit)
        else "Não entraram"
        if "encerrad" in sit
        else "Falta a nossa resposta"
        if cat in "ABE"
        else "A empresa não respondeu"
        if cat == "D"
        else "Em andamento"
    )
    m = re.match(r"\d\d/\d\d/\d{4}", c[8])
    dl = DE(m[0]) if m else None
    R.append(
        dict(
            g=g,
            empresa=c[2].split("/")[0].strip(),
            com=c[2].split("/")[-1].strip(),
            processo=c[3],
            cliente=c[4],
            valor=c[6],
            parado=c[9],
            passo=c[10],
            urgente="URGENTE" in c[12],
            semana=bool(dl and 0 <= (HOJE - dl).days < 7),
        )
    )
ult = re.search(r"Última atualização: (\d\d/\d\d/\d{4})", reg)
emp = [
    [x["data"], x["descricao"].split(" ", 2)[-1].title()]
    for x in L
    if re.search("VIPAL|BELGO|FONTES DA SERRA", x["descricao"])
]
(CEO / "acordos.json").write_text(
    json.dumps(
        dict(lido_em=ult[1] if ult else "", acordos=R, pagos=emp), ensure_ascii=False
    ),
    encoding="utf-8",
)
print(len(L), "créditos;", len(R), "acordos", collections.Counter(x["g"] for x in R))
[
    print(a[0], {m: round(v[0]) for m, v in a[1].items()}, round(a[2]), a[3])
    for a in areas
]
