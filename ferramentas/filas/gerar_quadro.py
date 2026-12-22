#!/usr/bin/env python3
"""Quadro dos processos: prazo, número, parte, matéria, fato, responsável, o que falta e o que cobrar.

Entradas: dados/<setor>/*.json (páginas cruas do list_task, as mesmas do gerar_filas.py, mais dados/execucao/),
dados/processos/processos.json (cadastro de processos do Juridiq) e estrategicos.json (curadoria).
Saídas: fonte/quadro.json e publicar/quadro.json (sem valores) e a planilha do Dr. Maximiliano em
05_GESTAO/Quadro_de_processos. A agenda e o rodízio são PROPOSTA: nada muda no Juridiq.
Uso: python3 gerar_quadro.py
"""

import json, re, glob, datetime, collections
from pathlib import Path

AQUI = Path(__file__).resolve().parent
INTRA = AQUI.parent.parent
D = datetime.date
HOJE = D.today()
AGORA = datetime.datetime.now()
NOME = {
    "prazos": "Prazos e Memoriais",
    "execucao": "Execuções",
    "iniciais": "Iniciais",
    "sucesso": "Sucesso do Cliente",
    "acordos": "Acordos",
    "financeiro": "Financeiro",
    "administrativo": "Administrativo",
    "comercial": "Comercial",
    "marketing": "Marketing",
    "calculos": "Cálculos",
    "ceo": "CEO",
}
PROC = {
    p["num"]: p
    for p in json.load(
        open(AQUI / "dados" / "processos" / "processos.json", encoding="utf-8")
    ).values()
    if p.get("num")
}
CNJ = re.compile(r"\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}")
SIND = re.compile(r"\bsind|sintra|fetracom|aplb|sintec|^S\. ?T\. ?N|F\. /\. B", re.I)
VAGO = re.compile(
    r"nulidade de licita|pis/rais|tutela|antecipa|[ôo]nus da prova|liminar|execu[çc][ãa]o provis|recursos admin|obriga[çc][ãa]o de|supervenientes|^concess|^convers|anota[çc]|em esp[ée]cie|^contratuais|liquida[çc][ãa]o /|suspens[ãa]o da exig",
    re.I,
)
MAT = [
    ("insalubr", "Insalubridade"),
    ("periculos", "Periculosidade"),
    (
        "ergonom|doen[çc]a ocup|perito m[ée]dic|laudo m[ée]dic|quesitos m[ée]dic",
        "Doença ocupacional",
    ),
    ("plano de sa[úu]de|odontol", "Plano de saúde"),
    ("auditiva|acidente", "Acidente de trabalho"),
    ("rescis[óo]ri", "Verbas rescisórias"),
    ("multa normativa", "Multa normativa"),
    ("fundef|fundeb", "FUNDEF e FUNDEB"),
    ("piso", "Piso do magistério"),
    ("justa causa", "Justa causa"),
    ("plr|participa[çc][ãa]o nos", "PLR"),
]
CURTO = {
    "Marcus Vinicius Oliveira Neves": "Marcus",
    "Antonio Jorge Viana Marques Júnior": "Antonio Jorge",
    "Maria Laura Cunha Rego": "Maria Laura",
    "Maria Eduarda Venas Silva": "Maria Eduarda",
    "Lucas Vinicius de Jesus Maciel": "Lucas Vinicius",
    "Lucas da Silva Oliveira": "Lucas (Financeiro)",
    "Luiz Fernando Alves Moura": "Luiz Fernando",
    "Ana Clara Santiago da Silva": "Ana Clara",
    "Andrea Lima Sodré": "Andréa",
    "Maximiliano Vieira de Toledo Lisboa Ataíde": "Dr. Maximiliano",
}


def curto(n):
    n = n.strip()
    return CURTO.get(n) or n.split()[0]


def limpa(s):
    """Tira formatação, valores e dado pessoal (CPF, telefone, e-mail)."""
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = s.replace("&nbsp;", " ").replace("&gt;", ">").replace("&amp;", "&")
    s = re.sub(r"R\$\s*[\d\.]+(,\d{2})?", "(valor)", s)
    s = re.sub(r"\d{3}\.\d{3}\.\d{3}-\d{2}", "(CPF)", s)
    s = re.sub(r"\(?\d{2}\)?\s?9?\d{4}-?\d{4}\b(?![\d\.-])", "(telefone)", s)
    s = re.sub(r"[\w\.-]+@[\w\.-]+", "(e-mail)", s)
    s = re.sub(r"https?://\S+", "", s)
    return re.sub(r"\s+", " ", s).strip(' "-–—|')


def corta(s, n=230):
    s = s.strip(' "')
    if len(s) <= n:
        return s
    # nunca corta no meio da frase (CEO, 09/12/2026): fecha na frase inteira mais próxima; sem ponto, mostra tudo
    c = s[:n]
    k = max(c.rfind(". "), c.rfind("; "))
    if k > n * 0.4:
        return c[: k + 1]
    m = re.search(r"[.;](\s|$)", s[n:])
    return s[: n + m.start() + 1] if m and m.start() < 400 else s


def dia(s):
    try:
        return D.fromisoformat((s or "")[:10])
    except Exception:
        return None


def valor(p):
    m = re.search(r"\d[\d\.]*(?:,\d+)?", (p or {}).get("valor") or "")
    try:
        return float(m.group().replace(".", "").replace(",", ".")) if m else 0.0
    except Exception:
        return 0.0


br = lambda d: d.strftime("%d/%m/%Y") if d else "sem data"


def fatal(t, fim):
    m = re.search(r"FATAL\D{0,14}(\d{1,2})/(\d{1,2})", t, re.I)
    if not m:
        return None
    b = fim or HOJE
    c = []
    for y in (b.year - 1, b.year, b.year + 1):
        try:
            c.append(D(y, int(m[2]), int(m[1])))
        except ValueError:
            pass
    return min(c, key=lambda x: abs((x - b).days)) if c else None


def nome(x):
    return (
        re.sub(r"\s+-?\s*\d{2}\.\d{3}\.\d{3}/.*$", "", x)
        .strip()
        .title()
        .replace(" Da ", " da ")
        .replace(" De ", " de ")
        .replace(" Do ", " do ")
        .replace(" Dos ", " dos ")
        .replace(" E ", " e ")[:60]
    )


def partes(t, p, tit):
    L = (p or {}).get("partes") or [
        [x["name"], x.get("personOrigin")] for x in t.get("parts") or []
    ]
    cl = [
        x[0]
        for x in L
        if x[1] == "Cliente" and not re.search("minist[ée]rio p[úu]blico", x[0], re.I)
    ]
    re_ = [
        x[0]
        for x in L
        if x[1] != "Cliente" and not re.search("minist[ée]rio p[úu]blico", x[0], re.I)
    ]
    cl.sort(key=lambda n: not SIND.search(n))
    if not cl and not re_:
        m = re.search(
            r"([A-ZÀ-Ú][\wÀ-ú\.\s]{4,60}?)\s+[xX]\s+([A-ZÀ-Ú][\wÀ-ú\.\s]{2,40})", tit
        )
        if m:
            return f"{nome(m[1])} x {nome(m[2])}", False
        pe = [x.get("name") for x in t.get("persons") or [] if x.get("name")]
        return (nome(pe[0]) if pe else "Parte não ligada ao card"), False
    f = lambda a: (
        nome(a[0]) + (f" e mais {len(a) - 1}" if len(a) > 1 else "")
        if a
        else "a conferir"
    )
    return f"{f(cl)} x {f(re_)}", any(SIND.search(c) for c in cl)


def materia(p, tit, tx, parte):
    m = ((p or {}).get("materia") or "").strip()
    if m and not VAGO.search(m):
        return m[:60]
    for r, l in MAT:
        if re.search(r, tit + " " + tx[:400], re.I):
            return l
    if re.search(r"inss|seguro social", parte, re.I):
        return "Benefício do INSS"
    if re.search(r"conder|desenvolvimento urbano", parte, re.I):
        return "Reajuste de 4% e multa normativa"
    if re.search(r"x (estado da bahia|munic)", parte, re.I):
        return "Servidor público"
    if re.search(r"uni[ãa]o fed", parte, re.I):
        return "Contribuições (União)"
    n = (p or {}).get("num") or ""
    return {"5": "Trabalhista", "8": "Justiça estadual", "4": "Justiça federal"}.get(
        n[16:17], "Processo não ligado"
    ) + " (falta a matéria)"


def acao(tit, parte):
    s = CNJ.sub("", tit)
    s = re.sub(r"\[[^\]]*\]", "", s)
    s = re.sub(r"-?\s*(D-\d\s*)?FATAL.*$", "", s, flags=re.I)
    s = re.sub(r"-?\s*Movimenta[çc][ãa]o do processo.*$", "", s, flags=re.I)
    s = re.sub(
        r"^\s*(PRZ|PRO|EXEC?|INF|CTR|MOV|ANL|AC|AUD|GES|EXE)\s*[-–:]\s*", "", s.strip()
    )
    s = re.sub(r"\s*[-–—]\s*(?=[-–—]|$)", "", s)
    s = re.sub(r"\s+", " ", s).strip(" -–—:")
    tk = {w for w in re.findall(r"\w{5,}", parte.lower())}
    pd = re.split(r"\s+[-–—]\s+", s)
    if len(pd) > 1:
        s = " - ".join(
            [pd[0]]
            + [q for q in pd[1:] if not (tk & set(re.findall(r"\w{5,}", q.lower())))]
        )
    up = sum(c.isupper() for c in s)
    lo = sum(c.islower() for c in s)
    return s[:1].upper() + s[1:].lower() if up > lo * 2 else s


def fato(tit, tx):
    m = re.search(
        r"Publicacao Processo:.*?Orgao: (.*?) Data de disponibilizacao: (\d\d)[-/](\d\d)[-/](\d{4})",
        tx,
    )
    if m:
        return f"Publicação de {m[2]}/{m[3]}/{m[4]}, {m[1]}. O card não diz o que ela decidiu."
    m = re.search(r"Fundamento:\s*(.*?)(?:Origem:|Estimativa|$)", tx)
    if m and len(m[1]) > 15:
        return corta(m[1])
    m = re.search(r"Fase atual: (.*?)(?:\||Provid[êe]ncia:|$)", tx)
    if m:
        return corta(m[1])
    m = re.search(r"Último andamento[: ]*(.*?)(?:\||Provid[êe]ncia:|$)", tx)
    if m:
        return corta("Último andamento: " + m[1])
    z = re.split(r"Provid[êe]ncia:", tx)[0]
    z = re.sub(r"^(Fila|Processo|Objeto\.|Origem):?\s*", "", CNJ.sub("", z)).strip(
        ' "-()—,'
    )
    if len(z) > 25 and not re.search(r"FILA \d|^TRT\d|^ORGAO|^Orgao", z):
        return corta(z)
    i = re.search(r"\bID\s*[:nº]*\s*([0-9a-f]{6,9})", tit, re.I)
    i = f" (ID {i[1]})" if i else ""
    for r, l in [
        ("laudo", "Saiu o laudo pericial"),
        (
            "esclarecimentos do perito|resposta aos quesitos",
            "O perito respondeu aos quesitos",
        ),
        ("defesa|contesta", "A outra parte apresentou a defesa"),
        ("quesitos", "Perícia marcada; faltam os quesitos"),
        ("contrarraz|contraminuta", "A outra parte recorreu"),
        (r"\bro\b|recurso ordin", "Saiu a sentença; parte dos pedidos foi negada"),
        (r"\bed\b|embargos de decl", "Saiu decisão; avaliar omissão"),
        ("memoria", "Recurso no tribunal, perto do julgamento"),
        ("execu[çc][ãa]o provis", "Sentença favorável ainda com recurso"),
        (r"\bata\b", "Audiência feita"),
        (
            "assistente t|ass tec|parecer",
            "A empresa juntou parecer do assistente técnico",
        ),
        ("per[íi]cia", "Perícia marcada"),
    ]:
        if re.search(r, tit, re.I):
            return l + i
    return "O card não conta o fato"


def falta(t, tit, tx, parte, tags):
    if re.search("corre[çc]", t.get("column") or "", re.I) or any(
        re.search("pe[çc]a feita|aguardando corre", g, re.I) for g in tags
    ):
        return "Peça pronta: conferir, corrigir e protocolar"
    if (
        re.search(r"movimenta[çc][ãa]o do processo|movimenta[çc][ãa]o -", tit, re.I)
        and "Publicacao Processo" in tx
    ):
        return (
            "Ler a publicação e dizer a providência ("
            + acao(tit, parte).lower()[:50]
            + ")"
        )
    m = re.search(r"Provid[êe]ncia:\s*(.*)", tx)
    a = (
        corta(
            re.split(
                r"Valor informado|Fundamento:|Minutas na pasta|Origem:",
                re.sub(r"\[VERIFICAR[^\]]*\]", "", m[1]),
            )[0],
            200,
        )
        if m and len(m[1]) > 12
        else acao(tit, parte)
    )
    a = a[:1].upper() + a[1:]
    return ("Terminar: " if "PROGRESSO" in (t.get("column") or "").upper() else "") + a


CUR = {
    c["processo"]: c["fato"]
    for c in json.load(open(AQUI / "estrategicos.json", encoding="utf-8"))["casos"]
}
PRAZO_DIAS_RE = re.compile(
    r"\b(?:prazo\s*(?:de\s*)?)?(15|8|5)\s*(?:dias?(?:\s+[uú]teis)?|d\.?[uú]\.?)\b", re.I
)


def prazo_dias(tit, tx, tags):
    m = PRAZO_DIAS_RE.search(" ".join([tit, tx[:400], " ".join(tags)]))
    return int(m.group(1)) if m else 0


CTX = {}
TODOS = []
out = {"gerado_em": AGORA.strftime("%Y-%m-%dT%H:%M"), "setores": {}}
COL = [
    "Prazo",
    "Processo",
    "Parte",
    "Matéria",
    "Fato",
    "Responsável",
    "O que falta fazer",
    "O que cobrar",
]
APOIO = {"Lara", "Alice", "Dr. Maximiliano", "Marcus", "Lucas (Financeiro)"}
for s in NOME:
    S = {}
    for f in glob.glob(str(AQUI / "dados" / s / "*.json")):
        d = json.load(open(f, encoding="utf-8"))
        d = d.get("data", d)
        d = d.get("data", d) if isinstance(d, dict) else d
        for t in d:
            S[t["id"]] = t
    for t in S.values():  # contexto de todo card (inclusive concluído): processo, partes e matéria, para nenhuma lista mostrar só o título
        tit = limpa(t["title"])
        tx = limpa((t.get("description") or {}).get("text"))
        m = CNJ.search((t.get("processNumber") or "") + " " + tit + " " + tx[:600])
        n = m.group() if m else ""
        p = PROC.get(n)
        parte, _ = partes(t, p, tit)
        CTX[t["id"]] = [n, parte, materia(p, tit, tx, parte)]
    L = []
    for t in S.values():
        if t.get("completedAt") or re.search(
            "conclu|protocolad|declinad", t.get("column") or "", re.I
        ):
            continue
        tit = limpa(t["title"])
        tx = limpa((t.get("description") or {}).get("text"))
        m = CNJ.search((t.get("processNumber") or "") + " " + tit + " " + tx[:600])
        n = m.group() if m else ""
        p = PROC.get(n)
        parte, sind = partes(t, p, tit)
        fim = dia(t.get("finalDate"))
        fat = fatal(tit, fim)
        pz = fat or fim
        rs = [curto(r["name"]) for r in t.get("responsibles") or []]
        ex = [r for r in rs if r not in APOIO] or (
            ["Marcus"]
            if "Marcus" in rs
            else [r for r in rs if r in ("Lara", "Alice")] or rs
        )
        tags = [g.get("name", "") for g in t.get("tag") or []]
        lote = bool(re.search(r"\blote \d|\d+ processos", tit, re.I))
        fa = falta(t, tit, tx, parte, tags)
        at = (HOJE - pz).days if pz else None
        cob = (
            "Definir quem faz"
            if not ex
            else "Definir a data"
            if at is None
            else f"Passou há {at} dia{'s' if at > 1 else ''}. Já foi feito? Se sim, dar baixa. Se não, dizer por quê e a nova data"
            if at > 0
            else "Vence hoje. Já está feito?"
            if at == 0
            else f"Faltam {-at} dia{'s' if at < -1 else ''}. Entrega até quando?"
        )
        v = valor(p)
        ft = fato(tit, tx)
        if ft.startswith("O card não") and n in CUR:
            ft = CUR[n]
        L.append(
            dict(
                id=t["id"],
                s=s,
                tit=tit,
                n=n,
                p=p,
                parte=parte,
                pd=prazo_dias(tit, tx, tags)
                if not lote
                else parte + " (card com vários processos)",
                sind=sind,
                mat=materia(p, tit, tx, parte),
                fato=ft,
                ex=ex,
                falta=fa,
                cob=cob,
                pz=pz,
                fat=bool(fat),
                v=v,
                at=at,
                lin=[
                    (br(pz) + (" · fatal" if fat else "")),
                    n or "sem número",
                    parte + (" (card com vários processos)" if lote else ""),
                    materia(p, tit, tx, parte),
                    ft,
                    ", ".join(ex) or "Sem responsável",
                    fa,
                    cob,
                ],
            )
        )
    L.sort(
        key=lambda x: (
            x["at"] is None,
            0 if x["at"] is not None and x["at"] <= 0 else 1,
            abs(x["at"]) if x["at"] is not None else 0,
        )
    )
    bom = {}
    for x in L:
        if x["n"] and not x["lin"][4].startswith("O card não c"):
            bom.setdefault(x["n"], x["lin"][4])
    for x in L:
        if x["lin"][4].startswith("O card não c"):
            mv = dia((x["p"] or {}).get("mov"))
            x["lin"][4] = bom.get(x["n"]) or (
                f"Último andamento do processo em {br(mv)}. O card não conta o fato."
                if mv and mv <= HOJE
                else "O card não conta o fato"
            )
    TODOS += L
    out["setores"][s] = dict(
        titulo="Quadro de " + NOME[s],
        nota='Primeiro o que vence agora, depois o que passou da data, do mais recente para o mais antigo. "Fatal" é a data escrita no título do card.',
        colunas=COL,
        linhas=[x["lin"] for x in L],
    )
# ---------- feito e não feito ----------
QUEM = {"controladoria": ["Lara Victória da Silva Rosas", "Alice Pires de Souza"]}


def feito():
    f = (
        AQUI / "dados" / "concluidas.json"
    )  # list_task dateMethod=completedAt, do último dia útil até hoje
    if not f.exists():
        return None
    L = json.load(open(f, encoding="utf-8"))
    L = L.get("data", L)
    L = L.get("data", L) if isinstance(L, dict) else L
    ont = HOJE - datetime.timedelta(1)
    while ont.weekday() > 4:
        ont -= datetime.timedelta(1)
    loc = lambda c: (
        datetime.datetime.fromisoformat(c[:19]) - datetime.timedelta(hours=3)
    ).date()
    B = {
        "SETOR - PRAZOS": "prazos",
        "SETOR - EXECUÇÃO": "execucao",
        "SETOR - INICIAIS": "iniciais",
        "SETOR - COMERCIAL": "comercial",
        "SETOR - MARKETING": "marketing",
    }
    R = collections.OrderedDict(
        (k, dict(nome=v, feito=[], nao=[]))
        for k, v in [
            ("controladoria", "Controladoria"),
            ("iniciais", "Iniciais"),
            ("prazos", "Prazos e Memoriais"),
            ("execucao", "Execuções"),
            ("comercial", "Comercial"),
            ("marketing", "Marketing"),
        ]
    )
    CT = re.compile(
        r"^\W*(CTR|MOV|CONTROLADORIA|CONFER[ÊE]NCIA DA ATA|VERIFICAR (SENT|AC[ÓO]RD|DESP)|AUD )|movimenta[çc][ãa]o do processo",
        re.I,
    )
    for t in L:
        if not t.get("completedAt") or loc(t["completedAt"]) != ont:
            continue
        k = next((v for b, v in B.items() if b in (t.get("board") or "").upper()), None)
        if not k:
            continue
        tit = limpa(t["title"])
        k = "controladoria" if k == "prazos" and CT.search(tit) else k
        m = CNJ.search((t.get("processNumber") or "") + " " + tit)
        n = m.group() if m else ""
        pa, _ = partes(t, PROC.get(n), tit)
        ex = [curto(r["name"]) for r in t.get("responsibles") or []]
        ex = [e for e in ex if e not in APOIO] or ex
        R[k]["feito"].append([acao(tit, pa), pa, ", ".join(ex)])
    for x in TODOS:
        if x["pz"] != ont or x["s"] not in (
            "prazos",
            "execucao",
            "iniciais",
            "comercial",
            "marketing",
        ):
            continue
        k = "controladoria" if x["s"] == "prazos" and CT.search(x["tit"]) else x["s"]
        R[k]["nao"].append(
            [x["falta"], x["parte"], ", ".join(x["ex"]) or "Sem responsável"]
        )
    return dict(dia=str(ont), rotulo=br(ont), setores=list(R.values()))


out["feito"] = feito()
# ---------- casos estratégicos ----------
PP = collections.defaultdict(list)
for x in TODOS:
    if x["n"]:
        PP[x["n"]].append(x)
est = []
for c in json.load(open(AQUI / "estrategicos.json", encoding="utf-8"))["casos"]:
    xs = PP.get(c["processo"], [])
    fut = sorted([x["pz"] for x in xs if x["pz"] and x["pz"] >= HOJE])
    ven = [x for x in xs if x["at"] and x["at"] > 0]
    est.append(
        dict(
            c,
            prazo=br(fut[0])
            if fut and ((fut[0] - HOJE).days <= 21 or not ven)
            else ("data passou" if ven else "sem data"),
            tarefas=len(xs),
            vencidas=len(ven),
            valor=valor(PROC.get(c["processo"])),
            aberto=bool(xs),
        )
    )
jah = {c["processo"] for c in est}
ind = [
    x
    for x in TODOS
    if x["v"] >= 9e5
    and not x["sind"]
    and x["n"] not in jah
    and x["s"] in ("prazos", "execucao")
    and x["pz"]
    and -30 <= (x["pz"] - HOJE).days <= 21
    and x["pz"] >= HOJE - datetime.timedelta(30)
]
ind.sort(key=lambda x: (x["at"] > 0, abs(x["at"]), -x["v"]))
out["urgentes"] = [
    dict(
        u,
        prazo=br(dia(u["prazo"])),
        hoje=dia(u["prazo"]) == HOJE,
        passou=dia(u["prazo"]) < HOJE,
    )
    for u in json.load(open(AQUI / "estrategicos.json", encoding="utf-8")).get(
        "urgentes", []
    )
    if dia(u["prazo"]) >= HOJE - datetime.timedelta(3)
]
out["estrategicos"] = [{k: v for k, v in c.items() if k != "valor"} for c in est]
out["maiores"] = dict(
    titulo="Clientes individuais de maior valor",
    nota="Processos com os maiores valores de causa e prazo até 21 dias, ou vencido há menos de 30.",
    colunas=COL,
    linhas=[x["lin"] for x in ind],
)
# ---------- agenda proposta ----------
TIME = {
    "prazos": ["Maria Laura", "Rutielen", "Luana", "Ítalo", "Ana Clara"],
    "execucao": [
        "Matheus",
        "Yasmin",
        "Lucas Vinicius",
        "Luiz Fernando",
        "Antonio Jorge",
    ],
}


def dias():
    d = HOJE
    F = {D(HOJE.year, 12, 8)}  # 08/12: sem expediente forense (Dia da Justiça)
    while (
        d <= D(HOJE.year, 12, 18)
        if HOJE.month == 12 and HOJE.day <= 18
        else d <= HOJE + datetime.timedelta(14)
    ):
        if d.weekday() < 5 and d not in F:
            yield d
        d += datetime.timedelta(1)


DIAS = list(dias())
CAP = 4.0


def peso(x):
    t = x["falta"] + " " + x["tit"]
    if re.search(
        r"ler a publica|avisar|informar|solicitar|balc[ãa]o|e-mail|dilig[êe]ncia|acompanhar|verificar|conferir|juntar|agendar|perguntar|relembrar|ci[êe]ncia",
        t,
        re.I,
    ):
        return 0.4
    if re.search(r"lote \d|\d+ processos|grupos", t, re.I):
        return 2.0
    return 1.3


carga = collections.defaultdict(float)
AG = []
fora = collections.Counter()
semdono = 0
est_n = {c["processo"] for c in est}


def chave(x):
    a = x["at"]
    g = x["n"] in est_n or x["sind"] or x["v"] >= 9e5
    if a is not None and -14 <= a <= 0:
        return (0, -a, 0)
    if a is not None and a > 0 and g:
        return (1, a, 0)
    if a is not None and 0 < a <= 30:
        return (2, a, 0)
    if a is None:
        return (3, not g, 0)
    return (4, a if a > 0 else 999, 0)


for x in sorted([x for x in TODOS if x["s"] in TIME], key=chave):
    tm = TIME[x["s"]]
    q = min(x["ex"], key=lambda p: sum(carga[p, k] for k in DIAS)) if x["ex"] else None
    novo = ""
    if q in ("Dr. Maximiliano",):
        continue
    w = peso(x)
    lim = x["pz"] if x["at"] is not None and x["at"] <= 0 else DIAS[-1]

    def vaga(p):
        for d in DIAS:
            if d > lim and d != DIAS[0]:
                return None
            if carga[p, d] + w <= CAP + 0.01:
                return d

    d = vaga(q) if q else None
    if not d and (not q or q in tm):
        op = [(sum(carga[p, k] for k in DIAS), p) for p in tm if p != q and vaga(p)]
        if op:
            novo = q or "sem responsável"
            q = min(op)[1]
            d = vaga(q)
    if not d:
        fora[q or "Sem responsável"] += 1
        continue
    carga[q, d] += w
    AG.append((d, q, x, novo))
AG.sort(key=lambda a: (a[0], a[1], chave(a[2])))
DS = ["seg", "ter", "qua", "qui", "sex"]
ags = [
    [
        f"{DS[d.weekday()]} {d.strftime('%d/%m')}",
        q + (f" (hoje está com {n})" if n else ""),
        x["lin"][0],
        x["n"] or "sem número",
        x["parte"],
        x["falta"],
    ]
    for d, q, x, n in AG
]
res = collections.defaultdict(lambda: [0, 0])
for d, q, x, n in AG:
    res[q][0] += 1
    res[q][1] += bool(n)
for q, n in fora.items():
    res[q]
out["agenda"] = dict(
    titulo="Agenda proposta até " + DIAS[-1].strftime("%d/%m"),
    nota="Proposta do Claude. Nada foi mudado no Juridiq. Primeiro os fatais, depois sindicatos e casos grandes, depois o resto. Cada pessoa recebe cerca de 3 peças por dia, ou 10 tarefas rápidas.",
    colunas=["Dia", "Quem faz", "Prazo", "Processo", "Parte", "O que fazer"],
    linhas=ags,
)
out["carga"] = dict(
    colunas=[
        "Pessoa",
        "Cabe até " + DIAS[-1].strftime("%d/%m"),
        "Recebe de colega",
        "Fica para janeiro",
    ],
    linhas=sorted(
        [[q, v[0], v[1], fora.get(q, 0)] for q, v in res.items()],
        key=lambda r: -r[1] - r[3],
    ),
)


# ---------- rodízio ----------
def rod(gente, temas, ini):
    L = []
    for k in range(len(temas)):
        d = ini + datetime.timedelta(7 * k)
        L.append(
            [d.strftime("%d/%m/%Y")]
            + [temas[(k + i) % len(temas)] for i in range(len(gente))]
        )
    return L


ini = D(2027, 1, 11)
PZ = ["Maria Laura", "Rutielen", "Luana", "Ítalo"]
TP = [
    "Manifestação ao laudo",
    "Manifestação à defesa",
    "Embargos de declaração",
    "Recurso ordinário",
    "Recurso de revista e AIRR",
    "Memoriais e sustentação",
]
EX = ["Matheus", "Yasmin", "Lucas Vinicius", "Luiz Fernando", "Ana Clara"]
TE = [
    "PJe-Calc e liquidação",
    "Liberação do incontroverso",
    "SISBAJUD e bloqueios",
    "Embargos à execução",
    "Execução individual de sindicato",
    "RPV e precatório",
]
out["rodizio"] = [
    dict(
        titulo="Rodízio de Prazos", colunas=["Semana de"] + PZ, linhas=rod(PZ, TP, ini)
    ),
    dict(
        titulo="Rodízio de Execuções",
        colunas=["Semana de"] + EX,
        linhas=rod(EX, TE, ini),
    ),
]
prazos_map = {}
for x in TODOS:
    if x["n"] and x.get("pd"):
        rad = x["n"][:10]
        if rad not in prazos_map or x["pd"] < prazos_map[rad]:
            prazos_map[rad] = x["pd"]
out["prazos_dias"] = prazos_map
txt = json.dumps(out, ensure_ascii=False)
assert "R$" not in txt
for d in ("fonte", "publicar"):
    (INTRA / d / "quadro.json").write_text(txt, encoding="utf-8")
(AQUI / "contexto.json").write_text(
    json.dumps(CTX, ensure_ascii=False), encoding="utf-8"
)
# ---------- planilha ----------
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as gl

wb = Workbook()
wb.remove(wb.active)
fi = Side(style="thin", color="DDDDDD")


def aba(nm, cols, linhas, larg, nota=""):
    ws = wb.create_sheet(nm)
    ws["A1"] = nm
    ws["A1"].font = Font(name="Arial", size=14, bold=True, color="8B1010")
    ws["A2"] = nota
    ws["A2"].font = Font(name="Arial", size=9, italic=True, color="666666")
    for j, c in enumerate(cols, 1):
        x = ws.cell(4, j, c)
        x.font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
        x.fill = PatternFill("solid", fgColor="8B1010")
        x.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[gl(j)].width = larg[j - 1]
    for i, r in enumerate(linhas, 5):
        for j, c in enumerate(r, 1):
            if isinstance(c, str) and c[:1] in "=+-@":
                c = "'" + c
            x = ws.cell(i, j, c)
            x.font = Font(name="Arial", size=9)
            x.alignment = Alignment(wrap_text=True, vertical="top")
            x.border = Border(bottom=fi)
            if isinstance(c, float):
                x.number_format = "R$ #,##0.00"
        c = ws.cell(i, len(r)).value
        if any(
            isinstance(k, str) and (k.startswith("Vence hoje") or k == "data passou")
            for k in r
        ):
            ws.cell(i, 1).fill = PatternFill("solid", fgColor="F8D7D7")
    ws.freeze_panes = "C5"
    ws.auto_filter.ref = f"A4:{gl(len(cols))}{max(5, 4 + len(linhas))}"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "4:4"


from openpyxl.worksheet.properties import PageSetupProperties

_o = wb.create_sheet


def _c(n):
    w = _o(n)
    w.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    return w


wb.create_sheet = _c
aba(
    "Casos estratégicos",
    [
        "Próximo prazo",
        "Processo",
        "Caso",
        "Matéria",
        "Fato",
        "Proposta",
        "Quem faz",
        "O que precisa do Dr. Max",
        "Valor da causa no cadastro",
    ],
    [
        [
            c["prazo"],
            c["processo"],
            c["caso"],
            c["materia"],
            c["fato"],
            c["proposta"],
            c["dono"],
            c["ceo"],
            c["valor"] or "",
        ]
        for c in est
    ],
    [13, 26, 32, 24, 46, 46, 18, 34, 18],
    "Escrito a partir dos cards do Juridiq. Conferir nos autos antes de agir.",
)
L8 = [17, 26, 36, 22, 46, 18, 46, 40]
aba("Maiores clientes", COL, out["maiores"]["linhas"], L8, out["maiores"]["nota"])
for s in NOME:
    if out["setores"][s]["linhas"]:
        aba(NOME[s], COL, out["setores"][s]["linhas"], L8, out["setores"][s]["nota"])
aba(
    "Agenda proposta",
    out["agenda"]["colunas"],
    ags,
    [11, 30, 17, 26, 40, 60],
    out["agenda"]["nota"],
)
aba(
    "Carga por pessoa",
    out["carga"]["colunas"],
    out["carga"]["linhas"],
    [24, 16, 18, 18],
    "Quantas tarefas cabem até a última data da agenda.",
)
for r in out["rodizio"]:
    aba(
        r["titulo"],
        r["colunas"],
        r["linhas"],
        [14] + [28] * (len(r["colunas"]) - 1),
        "Proposta para janeiro. Meio período por semana, com o colega que já domina o tema.",
    )
P = (
    INTRA.parents[2]
    / "ESCRITORIO MAXIMILIANO ATAIDE"
    / "05_GESTAO"
    / "Quadro_de_processos"
)
P.mkdir(exist_ok=True)
arq = P / f"Quadro de processos ({HOJE.strftime('%d-%m-%Y')}).xlsx"
wb.save(arq)
print(arq)
print(
    {s: len(v["linhas"]) for s, v in out["setores"].items()},
    "agenda",
    len(ags),
    "fora",
    sum(fora.values()),
    "maiores",
    len(ind),
)
print(out["carga"]["linhas"])
