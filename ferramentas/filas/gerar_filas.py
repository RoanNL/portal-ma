#!/usr/bin/env python3
"""Filas do escritório: regrava fonte/filas.json (sem nome de cliente, sem valores).

Entradas: dados/<setor>/*.json = páginas cruas do conector do Juridiq (list_task com boardId, limit 100,
isArchived false), uma pasta por setor (iniciais, prazos, calculos, financeiro, sucesso, acordos, comercial,
marketing, administrativo, ceo). A ROTINA regrava essas páginas antes de rodar (apague só os arquivos p*.json
da pasta do setor que você acabou de reler). Execução vem de ../mapa-execucoes/dados/juridiq_tarefas.json.
Uso: python3 gerar_filas.py
"""

import json, re, glob, os, datetime, collections
from pathlib import Path

AQUI = Path(__file__).resolve().parent
INTRA = AQUI.parent.parent
FONTE = INTRA / "fonte"
PUB = INTRA / "publicar"
AGORA = datetime.datetime.now()
HOJE = AGORA.date()
NOME = {
    "iniciais": "Iniciais",
    "prazos": "Prazos e Memoriais",
    "execucao": "Execuções",
    "calculos": "Cálculos",
    "financeiro": "Financeiro",
    "sucesso": "Sucesso do Cliente",
    "acordos": "Acordos",
    "comercial": "Comercial",
    "marketing": "Marketing",
    "administrativo": "Administrativo (CAT e INSS)",
    "ceo": "CEO: atividades estratégicas",
}
FORA = re.compile(r"conclu|protocolad|declinad", re.I)
INST = re.compile(
    r"INSS|UNI[ÃA]O|ESTADO|MUNIC|BANCO|CAIXA|LTDA|S\.?A\.?\b|EMPRESA|SINDICATO|CONDER|COELBA|EMBASA|PREFEITURA|FAZENDA|CORREIOS",
    re.I,
)


def seguro(t):
    """Desde 04/12/2026 (Dr. Maximiliano): o painel é de uso interno, então o título vai inteiro, com cliente e processo. Só os valores em reais saem."""
    t = re.sub(r"R\$\s*[\d\.]+(,\d{2})?", "(valor)", t or "")
    return re.sub(r"\s+", " ", t).strip()[:160]


def dia(s):
    try:
        return datetime.date.fromisoformat((s or "")[:10])
    except Exception:
        return None


br = lambda d: d.strftime("%d/%m/%Y") if d else "sem data"


def ler(setor):
    L = []
    vistos = set()
    for f in sorted(glob.glob(str(AQUI / "dados" / setor / "*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        d = d.get("data", d)
        d = d.get("data", d) if isinstance(d, dict) else d
        for t in d:
            if t.get("id") in vistos:
                continue  # a mesma tarefa pode vir em duas páginas
            vistos.add(t.get("id"))
            L.append(
                dict(
                    titulo=t.get("title"),
                    coluna=t.get("column") or "sem coluna",
                    resp=[r.get("name") for r in (t.get("responsibles") or [])],
                    fim=dia(t.get("finalDate")),
                    criado=dia(t.get("createdAt")),
                    feito=bool(t.get("completedAt")),
                    concl=dia(t.get("completedAt")),
                    prio=t.get("priority") or "",
                    tags=[g.get("name", "").strip() for g in (t.get("tag") or [])],
                    lido=os.path.getmtime(f),
                )
            )
    return L


def execucao():
    f = AQUI.parent / "mapa-execucoes" / "dados" / "juridiq_tarefas.json"
    if not f.exists():
        return []
    return [
        dict(
            titulo=t.get("titulo"),
            coluna=t.get("coluna") or "sem coluna",
            resp=t.get("responsaveis") or [],
            fim=dia(t.get("data_final")),
            criado=dia(t.get("criado_em")),
            feito=False,
            concl=None,
            prio=t.get("prioridade") or "",
            tags=[],
            lido=os.path.getmtime(f),
        )
        for t in json.load(open(f, encoding="utf-8"))
    ]


out = {"gerado_em": AGORA.strftime("%Y-%m-%dT%H:%M"), "setores": []}
for s in NOME:
    L = execucao() if s == "execucao" else ler(s)
    arq = glob.glob(str(AQUI / "dados" / s / "*.json"))
    if not L and not arq:
        out["setores"].append(dict(id=s, nome=NOME[s], lido=None))
        continue
    Q = [t for t in L if not t["feito"] and not FORA.search(t["coluna"])]
    Q.sort(
        key=lambda t: (
            t["fim"] or datetime.date(2999, 1, 1),
            t["criado"] or datetime.date(2999, 1, 1),
        )
    )
    venc = sum(1 for t in Q if t["fim"] and t["fim"] < HOJE)
    semd = sum(1 for t in Q if not t["resp"])
    idade = [(HOJE - t["criado"]).days for t in Q if t["criado"]]
    ms = []
    y, m = HOJE.year, HOJE.month
    for _ in range(12):
        ms.append(f"{y}-{m:02d}")
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    ms.reverse()
    tem = s != "execucao"
    meses = [
        [
            k,
            sum(1 for t in L if t["criado"] and t["criado"].strftime("%Y-%m") == k),
            (
                sum(1 for t in L if t["concl"] and t["concl"].strftime("%Y-%m") == k)
                if tem
                else None
            ),
        ]
        for k in ms
    ]
    out["setores"].append(
        dict(
            id=s,
            nome=NOME[s],
            lido=datetime.datetime.fromtimestamp(
                max([t["lido"] for t in L] or [os.path.getmtime(f) for f in arq])
            ).strftime("%Y-%m-%dT%H:%M"),
            meses=meses,
            total=len(Q),
            vencidas=venc,
            sem_dono=semd,
            mais_antiga=max(idade) if idade else None,
            colunas=[
                [c, n]
                for c, n in collections.Counter(t["coluna"] for t in Q).most_common()
            ],
            pessoas=[
                [p, n]
                for p, n in collections.Counter(
                    r for t in Q for r in (t["resp"] or ["Sem responsável"])
                ).most_common(12)
            ],
            fila={
                "titulo": "Fila de " + NOME[s],
                "nota": "Ordem: data final mais próxima primeiro. Uso interno: cliente e processo inteiros, sem valores.",
                "colunas": [
                    "Nº",
                    "Tarefa",
                    "Coluna",
                    "Responsável",
                    "Entrou em",
                    "Data final",
                    "Dias na fila",
                    "Prioridade",
                ],
                "linhas": [
                    [
                        str(i + 1),
                        seguro(t["titulo"]),
                        t["coluna"],
                        ", ".join(t["resp"]) or "Sem responsável",
                        br(t["criado"]),
                        br(t["fim"])
                        + (" (vencida)" if t["fim"] and t["fim"] < HOJE else ""),
                        str((HOJE - t["criado"]).days) if t["criado"] else "",
                        t["prio"],
                    ]
                    for i, t in enumerate(Q[:2000])
                ],
            },
        )
    )
# histórico: um ponto por dia, para as curvas de evolução
hf = FONTE / "historico.json"
try:
    H = json.load(open(hf, encoding="utf-8"))
except Exception:
    H = []
H = [h for h in H if h["data"] != str(HOJE)] + [
    {
        "data": str(HOJE),
        "setores": {
            x["id"]: [x["total"], x["vencidas"]]
            for x in out["setores"]
            if x.get("lido")
        },
    }
]
H = sorted(H, key=lambda h: h["data"])[-180:]
hf.write_text(json.dumps(H, ensure_ascii=False), encoding="utf-8")
if PUB.exists():
    (PUB / "historico.json").write_text(
        json.dumps(H, ensure_ascii=False), encoding="utf-8"
    )
txt = json.dumps(out, ensure_ascii=False)
assert "R$" not in txt
(FONTE / "filas.json").write_text(txt, encoding="utf-8")
if PUB.exists():
    (PUB / "filas.json").write_text(txt, encoding="utf-8")
print(
    json.dumps(
        [
            [x["nome"], x.get("total"), x.get("vencidas"), x.get("sem_dono")]
            for x in out["setores"]
        ],
        ensure_ascii=False,
    )
)
