#!/usr/bin/env python3
"""Portal MA v1.0 (14/12/2026): dados das páginas novas.
Lê (só leitura): esteira de peças (02_PRAZOS_E_PROTOCOLO), relatórios de precedentes (08 - PRECEDENTES),
relatório da Controladoria (02 - PUBLICACOES), atas (05_GESTAO/Atas_de_reuniao) e quadro.json (compromissos).
Grava: intranet/fonte/v1.json (o montar.py copia para publicar/). Sem valores em reais.
Rodar: uv run --with markdown python ferramentas/v1/gerar_v1.py"""

import json, re, os, datetime
from pathlib import Path
import markdown

I = Path(__file__).resolve().parents[2]
MD = I.parents[2]
ESC = MD / "ESCRITORIO MAXIMILIANO ATAIDE"
AUT = MD / "CLAUDE - mataide - AUTOMACAO"
PZ = ESC / "02_PRAZOS_E_PROTOCOLO"
HOJE = datetime.datetime.now()
VAL = re.compile(r"R\$\s?[\d.,]+(?:\s?(?:mil|milh\w+))?")


def html(t):
    return VAL.sub("[valor]", markdown.markdown(t, extensions=["tables", "sane_lists"]))


def quando(f):
    return datetime.datetime.fromtimestamp(f.stat().st_mtime)


def base(n):
    n = re.sub(r"\.docx?$", "", n, flags=re.I)
    n = re.sub(r"(\.docx)?(_rev|\s*-\s*REV\.?|\s*-\s*rev\.?)+$", "", n, flags=re.I)
    return re.sub(r"\s+", " ", n).strip().upper()


# 1. esteira de peças
est = []
dono = {}
lim = HOJE - datetime.timedelta(days=120)
for f in (PZ / "Em_confeccao").rglob("*.doc*"):
    if f.name.startswith(("~", ".")) or not f.is_file():
        continue
    p = f.relative_to(PZ / "Em_confeccao").parts
    setor = p[0] if len(p) > 2 else ""
    pessoa = p[1] if len(p) > 2 and not p[1].startswith("_") else ""
    q = quando(f)
    if pessoa:
        dono.setdefault(base(f.name), (pessoa, setor))
    if q < lim:
        continue
    parecer = f.name.upper().startswith("PARECER")
    est.append(
        {
            "nome": f.stem,
            "etapa": "parecer"
            if parecer
            else (
                "revisada" if re.search(r"_rev|- ?rev", f.name, re.I) else "elaborada"
            ),
            "setor": setor.replace("_", " "),
            "pessoa": pessoa,
            "quando": f"{q:%Y-%m-%dT%H:%M}",
            "rel": str(f.relative_to(PZ)),
        }
    )
for pasta, etapa in (
    ("Devolvido_para_correcao", "correcao"),
    ("Para_protocolar", "protocolar"),
    ("Protocolado", "protocolado"),
    ("Conferencia_do_dia", "conferencia"),
):
    for f in (PZ / pasta).rglob("*.doc*") if (PZ / pasta).exists() else []:
        if f.name.startswith(("~", ".")):
            continue
        q = quando(f)
        if q < lim and etapa != "correcao":
            continue
        pe, se = dono.get(base(f.name), ("", ""))
        fila = (
            f.relative_to(PZ / pasta).parts[0]
            if len(f.relative_to(PZ / pasta).parts) > 1
            else ""
        )
        est.append(
            {
                "nome": f.stem,
                "etapa": etapa,
                "setor": se.replace("_", " "),
                "pessoa": pe,
                "fila": fila.replace("_", " "),
                "quando": f"{q:%Y-%m-%dT%H:%M}",
                "rel": str(f.relative_to(PZ)),
            }
        )
est.sort(key=lambda x: x["quando"], reverse=True)
# 1b. últimas informações do tribunal para a fila de protocolo (dados_tribunal.py, 22h30)
try:
    TRB = json.loads(
        (I / "ferramentas/filas/dados/protocolo/tribunal.json").read_text(
            encoding="utf-8"
        )
    )
    PRC = {}
    for p in json.loads(
        (I / "ferramentas/filas/dados/processos/processos.json").read_text(
            encoding="utf-8"
        )
    ).values():
        m = re.match(r"(\d{7}-\d{2})", p.get("num") or "")
        if m:
            PRC.setdefault(m.group(1), p["num"])
    for x in est:
        if x["etapa"] != "protocolar":
            continue
        m = re.search(r"\d{7}-\d{2}", x["nome"] + " " + x["rel"])
        n = PRC.get(m.group()) if m else None
        if n:
            x["proc"] = n
            x["trib"] = TRB["processos"].get(n)
        x["trib_lido"] = TRB.get("gerado_em", "")
except (OSError, ValueError, KeyError):
    pass
# 2. precedentes
pre = []
for f in sorted(
    (AUT / "08 - PRECEDENTES").glob("*/relatorio-precedentes-*.md"), reverse=True
)[:8]:
    t = f.read_text(encoding="utf-8")
    pre.append(
        {
            "data": f.parent.name,
            "titulo": (re.search(r"^#\s+(.+)$", t, re.M) or [None, f.stem])[1],
            "html": html(t),
        }
    )
# 3. controladoria (último relatório)
ctr = None
for d in sorted((AUT / "02 - PUBLICACOES").glob("20??-??-??"), reverse=True):
    m = sorted(d.glob("relatorio-controladoria-*.md"))
    if m:
        t = m[-1].read_text(encoding="utf-8")
        ctr = {"data": d.name, "html": html(t[:60000])}
        dm = sorted(d.glob("demandas-*.md"))
        if dm:
            ctr["demandas"] = html(dm[-1].read_text(encoding="utf-8")[:40000])
        break
# 4. atas recentes
atas = []
for f in sorted(
    (ESC / "05_GESTAO/Atas_de_reuniao").rglob("20??-??-?? - *.md"),
    key=lambda x: x.name,
    reverse=True,
)[:25]:
    if "_transcricoes" in f.parts:
        continue
    t = f.read_text(encoding="utf-8")
    atas.append({"nome": f.stem, "data": f.name[:10], "html": html(t[:30000])})
# 5. compromissos (lidos do quadro.json, que vem do Juridiq)
TIPOS = [
    ("Audiência", r"audi[eê]ncia"),
    ("Perícia", r"per[ií]cia"),
    ("Sustentação oral", r"sustenta"),
    ("Memorial", r"memoria"),
    ("Liminar e tutela", r"liminar|tutela"),
    ("Despacho com o relator", r"despacho"),
    ("Diligência", r"dilig[eê]ncia"),
    ("Cumprimento de decisão", r"cumprimento|reintegra|implanta"),
]
com = []
try:
    Q = json.loads((I / "fonte/quadro.json").read_text(encoding="utf-8"))
except (OSError, ValueError):
    Q = {"setores": {}}
for k, S in Q.get("setores", {}).items():
    for l in S.get("linhas", []):
        tp = next((n for n, r in TIPOS if re.search(r, str(l[6]), re.I)), None) or next(
            (n for n, r in TIPOS[:3] if re.search(r, str(l[4]), re.I)), None
        )
        if tp:
            com.append(
                {
                    "tipo": tp,
                    "setor": k,
                    "prazo": l[0],
                    "processo": l[1],
                    "parte": l[2],
                    "materia": l[3],
                    "fato": VAL.sub("[valor]", str(l[4])),
                    "quem": l[5],
                    "falta": VAL.sub("[valor]", str(l[6])),
                    "cobrar": VAL.sub("[valor]", str(l[7])),
                }
            )
# 6. aprendizado das revisões (pedido do CEO, 14/12/2026): histórico semanal, relatórios e as lições gravadas em cada skill
apr = {"historico": "", "relatorios": [], "licoes": []}
AR = AUT / "07 - ROTINAS/aprender-revisao"
h = AR / "historico.md"
if h.exists():
    apr["historico"] = html(VAL.sub("[valor]", h.read_text(encoding="utf-8")))
for d in sorted(AR.glob("20??-??-??"), reverse=True)[:8]:
    for r in sorted(d.glob("*.md")):
        if "comparacao" in r.name:
            continue
        apr["relatorios"].append(
            {
                "data": d.name,
                "nome": r.stem,
                "html": html(VAL.sub("[valor]", r.read_text(encoding="utf-8")[:50000])),
            }
        )
for sk in sorted(Path.home().glob(".claude/skills/*/SKILL.md")):
    t = sk.read_text(encoding="utf-8")
    m = re.search(r"^## Lições[^\n]*\n(.*?)(?=^## |\Z)", t, re.S | re.M)
    if not m:
        continue
    L = [x[2:].strip() for x in m.group(1).splitlines() if x.startswith("- ")]
    if L:
        apr["licoes"].append(
            {
                "skill": sk.parent.name,
                "n": len(L),
                "ultimas": [VAL.sub("[valor]", x) for x in L[-12:]],
            }
        )
out = {
    "gerado_em": f"{HOJE:%Y-%m-%dT%H:%M}",
    "quadro_lido": Q.get("gerado_em", ""),
    "esteira": est,
    "precedentes": pre,
    "controladoria": ctr,
    "atas": atas,
    "compromissos": com,
    "aprendizado": apr,
}
(I / "fonte/v1.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
print(
    json.dumps(
        {
            "esteira": len(est),
            "etapas": {
                e: sum(1 for x in est if x["etapa"] == e)
                for e in {x["etapa"] for x in est}
            },
            "sem_dono": sum(1 for x in est if not x["pessoa"]),
            "precedentes": len(pre),
            "controladoria": ctr and ctr["data"],
            "atas": len(atas),
            "compromissos": len(com),
        },
        ensure_ascii=False,
    )
)
