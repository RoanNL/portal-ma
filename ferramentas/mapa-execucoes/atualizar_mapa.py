#!/usr/bin/env python3
"""Mapa das execuções: regrava fonte/execucoes.json (sem nome de cliente e SEM valores em reais)
e a planilha completa (com valores) na pasta do escritório.

Entradas, na pasta dados/ ao lado deste arquivo:
  xlsx.json             linhas das planilhas de controle (unificada de 15/09/2026, ELFE, Floripark)
  gsheets/*.json        planilhas Google do setor ({abas:[{cabecalho,linhas}],modificado_em})
  juridiq_tarefas.json  tarefas abertas do Juridiq. A ROTINA regrava este arquivo antes de rodar.
     Formato de cada tarefa: {id, id_full, titulo, quadro, coluna, responsaveis:[nomes],
     data_final:"AAAA-MM-DD", criado_em, processo:"CNJ", prioridade}

Uso:  python3 atualizar_mapa.py            (grava fonte/ e publicar/ e a planilha do dia)
      python3 atualizar_mapa.py --sem-planilha
"""

import json, re, os, glob, collections, datetime, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
S = AQUI / "dados"
INTRA = AQUI.parent.parent
FONTE = INTRA / "fonte"
PUB = INTRA / "publicar"
MEUDRIVE = INTRA.parent.parent.parent
PLAN = (
    MEUDRIVE
    / "ESCRITORIO MAXIMILIANO ATAIDE/02_PRAZOS_E_PROTOCOLO/Paineis_e_relatorios/03. PLANILHAS DE EXECUÇÕES"
)
AGORA = datetime.datetime.now()
HOJE = AGORA.date()
CNJ = re.compile(r"\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}")


def fase(t):
    t = (t or "").lower()
    R = [
        (
            "Pagamento e alvará",
            r"alvar|pagamento|levantamento|liberaç|quitaç|depósito judicial|deposito judicial|transfer",
        ),
        ("Precatório ou RPV", r"precat|rpv|requisit"),
        (
            "Penhora e busca de bens",
            r"penhora|sisbajud|bacen|bloqueio|renajud|infojud|constri|leil|hasta|desconsidera|idpj",
        ),
        ("Impugnação e embargos", r"impugn|embargos|agravo de peti|exceç"),
        (
            "Cálculos e liquidação",
            r"cálcul|calcul|liquida|homolog|pje-?calc|perito|contador|planilha",
        ),
        ("Acordo", r"acordo|concilia|cejusc"),
        ("Recurso pendente", r"recurso|acórd|tst|trt|remess|sobrest|suspens"),
        ("Arquivado ou parado", r"arquiv|físico|fisico|sem acesso|decorrido"),
        (
            "Início da execução",
            r"distribu|despacho inicial|citaç|intima|cumprimento|redistribu|antecipaç|reconsidera|despacho|decisão|juntada|certid",
        ),
    ]
    if re.fullmatch(r"\s*verificado\.?\s*", t):
        return "Sem dado"
    if re.search(r"audiência inicial", t):
        return "Fora da execução (conhecimento)"
    if re.search(r"protocolad|protocoload", t):
        return "Início da execução"
    if re.search(r"conclus|pauta|julgamento|aguardando", t):
        return "Aguardando o juízo"
    for n, r in R:
        if re.search(r, t):
            return n
    return "Sem dado" if not t.strip() else "Outras"


ramo = lambda p: {
    "5.05": "TRT5",
    "5.20": "TRT20",
    "8.05": "TJBA",
    "4.01": "TRF1",
    "5.10": "TRT10",
    "6.05": "TRE-BA",
}.get(p[16:20], p[16:20])
dbr = lambda s: (
    (s[8:10] + "/" + s[5:7] + "/" + s[:4])
    if s and re.match(r"\d{4}-\d{2}-\d{2}", s)
    else (s or "sem dado")
)


def titulo_seguro(t):
    # desde 04/12/2026: painel interno, título inteiro (cliente e processo); nenhum valor em reais vai para o painel
    t = re.sub(r"R\$\s*[\d\.]+(,\d{2})?", "(valor na planilha)", t or "")
    return re.sub(r"\s+", " ", t).strip()[:160]


# ---------- processos
L = []
for o in json.load(open(S / "xlsx.json", encoding="utf-8")):
    if o["origem"].startswith("Unificada"):
        if o["aba"] == "DEMAIS PROCESSOS":
            continue
        grupo = (
            "Individuais em execução"
            if o["aba"] == "EXECUÇÕES"
            else "Individuais com potencial financeiro"
        )
        tipo = "Individual"
        bloco = ""
    elif o["origem"].startswith("ELFE"):
        grupo = "ELFE (Aracaju)"
        tipo = "Coletiva"
        bloco = o["nome"]
    else:
        grupo = "Floripark"
        tipo = "Coletiva"
        bloco = o["nome"]
    L.append(
        dict(
            grupo=grupo,
            tipo=tipo,
            bloco=bloco,
            nsub=o["nsub"],
            proc=o["proc"],
            vara=o["vara"],
            comarca=o["comarca"],
            sit=o["sit"],
            valor=o["valor"],
            ult=o["ult"],
            fonte=o["origem"],
        )
    )
NOME = {
    "floripark": "Floripark",
    "tpl": "TPL (Jacobina)",
    "conder": "CONDER",
    "aplb_matheus": "APLB (título judicial)",
}
for f in sorted(glob.glob(str(S / "gsheets" / "*.json"))):
    k = os.path.basename(f)[:-5]
    if "sindicatos" in k or "dinamo" in k:
        continue  # iniciais e planilhas sem número de processo
    try:
        d = json.load(open(f, encoding="utf-8"))
    except Exception as e:
        print("falhou", f, e)
        continue
    for ab in d.get("abas", []):
        h = [str(c or "").upper().strip() for c in ab.get("cabecalho", [])]

        def col(*ks):
            for i, c in enumerate(
                h
            ):  # primeira coluna que casa (há planilha com duas "SITUAÇÃO")
                if any(c.startswith(q) or q in c for q in ks):
                    return i
            return None

        isit = col("SITUAÇÃO", "SITUACAO", "STATUS")
        iv = col("VALOR DA CAUSA", "VALOR")
        iu = col("DATA DA ÚLTIMA", "ÚLTIMA MOV")
        inome = col("NOME")
        isub = col("SUBSTITU")
        ivara = col("VARA")
        icom = col("COMARCA", "LOCALIDADE")
        for r in ab.get("linhas", []):
            g = lambda i: r[i] if i is not None and i < len(r) else None
            m = CNJ.search(" ".join(str(c) for c in r if c is not None))
            if not m:
                continue
            v = g(iv)
            v = float(v) if isinstance(v, (int, float)) else None
            ns = g(isub)
            ns = int(ns) if isinstance(ns, (int, float)) else 0
            nm = str(g(inome) or "")
            nm = (
                nm
                if re.match(r"(?i)^(bl|parte|g\d|grupo|lote|seq)", nm.strip())
                else ""
            )
            L.append(
                dict(
                    grupo=NOME.get(k, k),
                    tipo="Coletiva",
                    bloco=nm[:40],
                    nsub=ns,
                    proc=m.group(0),
                    vara=str(g(ivara) or "")[:40],
                    comarca=str(g(icom) or "")[:30],
                    sit=str(g(isit) or "")[:300],
                    valor=v,
                    ult=str(g(iu) or "")[:10] or None,
                    fonte="Planilha Google "
                    + k
                    + " ("
                    + str(d.get("modificado_em", ""))[:10]
                    + ")",
                )
            )
vistos = {}
for o in L:
    k = o["proc"]
    if k not in vistos or (
        o["fonte"].startswith("Planilha Google")
        and not vistos[k]["fonte"].startswith("Planilha Google")
    ):
        vistos[k] = o
L = list(vistos.values())
for o in L:
    o["fase"] = fase(o["sit"])
# ---------- tarefas
arqT = S / "juridiq_tarefas.json"
T = json.load(open(arqT, encoding="utf-8")) if arqT.exists() else []
lidoT = (
    datetime.datetime.fromtimestamp(arqT.stat().st_mtime).strftime("%d/%m/%Y às %H:%M")
    if arqT.exists()
    else "sem dado"
)


def venc(t):
    try:
        return datetime.date.fromisoformat((t.get("data_final") or "")[:10]) < HOJE
    except Exception:
        return False


C = collections.OrderedDict()
for o in L:
    c = C.setdefault(
        o["grupo"],
        dict(
            n=0,
            valor=0.0,
            nsub=0,
            fases=collections.Counter(),
            tipo=o["tipo"],
            fonte=set(),
        ),
    )
    c["n"] += 1
    c["valor"] += o["valor"] or 0
    c["nsub"] += o["nsub"]
    c["fases"][o["fase"]] += 1
    c["fonte"].add(o["fonte"])
cart = sorted(C.items(), key=lambda z: -z[1]["n"])
R = collections.defaultdict(lambda: [0, 0, 0])
for t in T:
    for r in t.get("responsaveis") or ["Sem responsável"]:
        a = R[r]
        a[0] += 1
        a[1] += 1 if venc(t) else 0
        a[2] += 1 if not t.get("data_final") else 0
resp = sorted(R.items(), key=lambda z: -z[1][0])
porcol = collections.Counter(
    (t.get("quadro", "").replace("SETOR - ", ""), t.get("coluna")) for t in T
)
ant = {}
try:
    ant = json.load(open(FONTE / "execucoes.json", encoding="utf-8"))
except Exception:
    pass
out = {
    "gerado_em": AGORA.strftime("%Y-%m-%dT%H:%M"),
    "aviso": f'Junta as planilhas de controle do setor e as tarefas abertas do Juridiq (lidas em {lidoT}). As planilhas têm datas diferentes e algumas estão antigas: a fase vem do texto da coluna "situação" de cada planilha, não de leitura nova do processo. Os valores ficam fora desta página, por decisão do CEO; estão só na planilha do mapa. Conferir antes de decidir.',
    "tiles": [
        [str(len(L)), "processos de execução mapeados"],
        [
            str(sum(1 for o in L if o["fase"] == "Aguardando o juízo")),
            "processos aguardando o juízo",
        ],
        [
            str(len(T)),
            "tarefas abertas no Juridiq (Execução, provisórias e alvarás a sacar)",
        ],
        [str(sum(1 for t in T if venc(t))), "tarefas com data final vencida"],
    ],
    "carteiras": {
        "titulo": "Carteiras",
        "nota": "Cada execução coletiva é uma carteira. As individuais vêm da planilha unificada de 15/09/2026.",
        "colunas": [
            "Carteira",
            "Tipo",
            "Processos",
            "Substituídos",
            "Onde estão (fases)",
            "Fonte",
        ],
        "linhas": [
            [
                k,
                c["tipo"],
                str(c["n"]),
                str(c["nsub"]) if c["nsub"] else "sem dado",
                "; ".join(f"{f}: {n}" for f, n in c["fases"].most_common(4)),
                "; ".join(sorted(c["fonte"])),
            ]
            for k, c in cart
        ],
    },
    "sem_planilha": ant.get(
        "sem_planilha",
        {
            "titulo": "Coletivas sem relação de processos na planilha",
            "nota": "",
            "colunas": [
                "Carteira",
                "Processo de origem",
                "O que se sabe",
                "O que falta",
            ],
            "linhas": [],
        },
    ),
    "checklist": ant.get(
        "checklist"
    ),  # preenchido pela rotina semanal mataide-execucoes-semanal
    "fases": [
        [f, n] for f, n in collections.Counter(o["fase"] for o in L).most_common()
    ],
    "responsaveis": {
        "titulo": "Tarefas abertas por responsável",
        "nota": "Quadros de execução do Juridiq, colunas abertas. Tarefa com dois responsáveis conta para os dois.",
        "colunas": ["Responsável", "Abertas", "Vencidas", "Sem data final"],
        "linhas": [[k, str(v[0]), str(v[1]), str(v[2])] for k, v in resp],
    },
    "colunas_juridiq": [[q, c, n] for (q, c), n in porcol.most_common()],
    "processos": {
        "titulo": "Todos os processos do mapa",
        "nota": "Processo pelo número inteiro. Uso interno: não publicar em link aberto. O texto da situação de cada um está na planilha do mapa. Use a busca para filtrar por carteira, fase ou comarca.",
        "colunas": [
            "Processo",
            "Tribunal",
            "Carteira",
            "Bloco",
            "Vara e comarca",
            "Fase",
            "Última movimentação",
            "Fonte",
        ],
        "linhas": [
            [
                o["proc"],
                ramo(o["proc"]),
                o["grupo"],
                o["bloco"] if o["tipo"] == "Coletiva" else "",
                (o["vara"] + " " + o["comarca"]).strip() or "sem dado",
                o["fase"],
                dbr(o["ult"]),
                o["fonte"],
            ]
            for o in sorted(L, key=lambda o: (o["grupo"], o["proc"]))
        ],
    },
    "tarefas": {
        "titulo": "Tarefas abertas do setor",
        "nota": "Título inteiro, com cliente e processo. Uso interno. A lista completa está na planilha do mapa.",
        "colunas": [
            "Tarefa",
            "Processo",
            "Coluna",
            "Responsável",
            "Data final",
            "Prioridade",
        ],
        "linhas": [
            [
                titulo_seguro(t.get("titulo")),
                (t.get("processo") or "") or "sem dado",
                (
                    t.get("quadro", "").replace("SETOR - ", "")
                    + " · "
                    + str(t.get("coluna"))
                ),
                ", ".join(t.get("responsaveis") or ["Sem responsável"]),
                dbr((t.get("data_final") or "")[:10]),
                t.get("prioridade") or "",
            ]
            for t in sorted(T, key=lambda t: t.get("data_final") or "9999")
        ],
    },
}
if not out["checklist"]:
    del out["checklist"]
txt = json.dumps(out, ensure_ascii=False)
assert "R$" not in txt, "valor em reais no execucoes.json: não gravar"
(FONTE / "execucoes.json").write_text(txt, encoding="utf-8")
if PUB.exists():
    (PUB / "execucoes.json").write_text(txt, encoding="utf-8")
if "--sem-planilha" not in sys.argv and PLAN.exists():
    import openpyxl
    from openpyxl.styles import Font

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Resumo"
    ws.append([f"Mapa das execuções · {HOJE:%d/%m/%Y}"])
    ws["A1"].font = Font(bold=True, size=14)
    ws.append([out["aviso"]])
    ws.append([])
    for n, l in out["tiles"]:
        ws.append([l, n])
    ws.append([])
    ws.append(
        ["Carteira", "Tipo", "Processos", "Substituídos", "Valor da causa (soma)"]
    )
    for k, c in cart:
        ws.append([k, c["tipo"], c["n"], c["nsub"] or None, c["valor"] or None])
    ws.append([])
    ws.append(["Fase", "Processos"])
    for r in out["fases"]:
        ws.append(r)

    def aba(nome, cols, rows):
        w = wb.create_sheet(nome)
        w.append(cols)
        for c in w[1]:
            c.font = Font(bold=True)
        for r in rows:
            w.append(r)
        w.freeze_panes = "A2"

    aba(
        "Processos",
        [
            "Processo",
            "Tribunal",
            "Carteira",
            "Tipo",
            "Bloco",
            "Substituídos",
            "Vara",
            "Comarca",
            "Fase",
            "Situação na planilha",
            "Valor da causa",
            "Última movimentação",
            "Fonte",
        ],
        [
            [
                o["proc"],
                ramo(o["proc"]),
                o["grupo"],
                o["tipo"],
                o["bloco"],
                o["nsub"] or None,
                o["vara"],
                o["comarca"],
                o["fase"],
                o["sit"],
                o["valor"],
                o["ult"],
                o["fonte"],
            ]
            for o in sorted(L, key=lambda o: (o["grupo"], o["proc"]))
        ],
    )
    aba(
        "Acima de 50 mil",
        [
            "Processo",
            "Carteira",
            "Bloco",
            "Fase",
            "Valor da causa",
            "Última movimentação",
        ],
        [
            [o["proc"], o["grupo"], o["bloco"], o["fase"], o["valor"], o["ult"]]
            for o in sorted(
                [o for o in L if (o["valor"] or 0) >= 50000], key=lambda o: -o["valor"]
            )
        ],
    )
    aba(
        "Tarefas Juridiq",
        [
            "Card",
            "Tarefa",
            "Processo",
            "Quadro",
            "Coluna",
            "Responsáveis",
            "Data final",
            "Vencida",
            "Prioridade",
            "Criada em",
        ],
        [
            [
                t.get("id"),
                t.get("titulo"),
                t.get("processo"),
                t.get("quadro"),
                t.get("coluna"),
                ", ".join(t.get("responsaveis") or []),
                (t.get("data_final") or "")[:10],
                "sim" if venc(t) else "",
                t.get("prioridade"),
                (t.get("criado_em") or "")[:10],
            ]
            for t in T
        ],
    )
    aba(
        "Coletivas sem planilha",
        out["sem_planilha"]["colunas"],
        out["sem_planilha"]["linhas"],
    )
    aba(
        "Por responsável",
        out["responsaveis"]["colunas"],
        [[k, v[0], v[1], v[2]] for k, v in resp],
    )
    wb.save(PLAN / f"Mapa das execucoes ({HOJE:%d-%m-%Y}).xlsx")
print(
    json.dumps(
        {
            "gerado_em": out["gerado_em"],
            "tiles": out["tiles"],
            "tarefas_lidas_em": lidoT,
        },
        ensure_ascii=False,
    )
)
