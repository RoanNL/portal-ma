#!/usr/bin/env python3
"""Painel de prazos do Portal MA (pedido do CEO, 17/12/2026). Só leitura: não mexe no Juridiq.

Lê:
  - 02_PRAZOS_E_PROTOCOLO/Paineis_e_relatorios/Juridiq - tarefas vencidas todos os quadros - levantamento (<data>).csv
    (o mais novo; colunas id8;quadro;coluna;categoria;tipo;prefixo;titulo;processo;data_inicial;data_final;
     fatal_no_titulo;concluida_em;precisa_validacao;validada;responsaveis;prioridade;criada_em;alertas)
  - Prazos vencidos - conferencia PJe (<data>).csv, na mesma pasta, se existir (id8 + coluna situacao)
  - intranet/publicar/quadro.json (cards abertos de hoje em diante) e ferramentas/filas/dados/concluidas.json
    (cards concluídos nas últimas leituras), os mesmos dados que o portal já usa.
Grava: 05_GESTAO/Relatorios_gerais/painel-prazos.json (fora de publicar/; servido só pela rota
       /privado/painel-prazos.json do servidor, para CEO, coordenação, Controladoria, líderes e advogados).

Regras:
  - Prazo de referência (ordem do painel): com fatal e data interna, 60% do fatal + 40% da data interna,
    em dias úteis a partir de hoje; só um dos dois, ele mesmo. Dia útil = segunda a sexta (feriados não
    entram: a conferir no calendário do tribunal).
  - Matriz de Eisenhower: urgente = referência em até 2 dias úteis (ou passada); importante = prazo
    processual (PRZ/FATAL), audiência ou perícia, prioridade Alta ou fatal no título.
  - Faixa de alerta: concluídos de 2 a 5 dias úteis depois da data interna.
  - Nada de valores em R$ nem CPF.
Uso: python3 ferramentas/prazos/gerar_painel_prazos.py   (MA_RAIZ aponta outra raiz, para teste)
"""

import csv, json, os, re, sys, datetime, glob
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calendario

I = Path(__file__).resolve().parents[2]  # .../intranet
RAIZ = Path(os.environ.get("MA_RAIZ") or I.parents[2])  # Meu Drive
ESC = RAIZ / "ESCRITORIO MAXIMILIANO ATAIDE"
PAI = ESC / "02_PRAZOS_E_PROTOCOLO/Paineis_e_relatorios"
SAIDA = Path(
    os.environ.get("SAIDA") or ESC / "05_GESTAO/Relatorios_gerais/painel-prazos.json"
)
HOJE = datetime.date.today()
CPF = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")
RS = re.compile(r"R\$\s?[\d.,]+(?:\s?(?:mil|milh\w+))?", re.I)


def data(s):
    try:
        return datetime.date.fromisoformat(str(s or "")[:10])
    except ValueError:
        return None


def du(d):
    """Dias úteis de hoje até d (negativo se já passou), descontando feriados e recesso."""
    return calendario.dias_uteis_entre(HOJE, d)


def du_entre(a, b):
    """Dias úteis de a até b (b depois de a = positivo), descontando feriados e recesso."""
    return calendario.dias_uteis_entre(a, b)


def dm(d):
    return "" if not d else f"{d:%d/%m}" if d.year == HOJE.year else f"{d:%d/%m/%y}"


PARTES = {}  # processo -> 'CLIENTE x PARTE' (do quadro.json e dos concluídos), para card sem ' x ' no título


def limpa(t):
    return CPF.sub("[CPF omitido]", RS.sub("[valor]", str(t or ""))).strip()


def partes_de(t):
    seg = [x.strip() for x in re.split(r"\s+[-–—]\s+", t)]
    x = next((s for s in seg if re.search(r"\s[xX×]\s", s)), "")
    return x


def ref(fatal, interno):
    a, b = du(fatal), du(interno)
    if a is not None and b is not None:
        return round(0.6 * a + 0.4 * b, 1)
    return a if a is not None else b


def quadrante(urg, imp):
    return "Q1" if urg and imp else "Q2" if imp else "Q3" if urg else "Q4"


QUAD = {
    "Q1": "Fazer agora (urgente e importante)",
    "Q2": "Agendar (importante, não urgente)",
    "Q3": "Delegar (urgente, pouco importante)",
    "Q4": "Baixar ou descartar (nem urgente nem importante)",
}
SECOES = [
    (
        "vencidos",
        "Vencidos reais a conferir",
        "Card pendente com a data passada e sem fatal futuro. Conferir no PJe se o prazo venceu mesmo.",
    ),
    (
        "validar",
        "Para validar (Alice)",
        "Card que pede validação e ainda não foi validado. A baixa só conta depois da validação da Controladoria.",
    ),
    (
        "antes_fatal",
        "Data antes do fatal",
        "A data do card está antes do fatal do título, ou a data é suspeita: aparece vencido sem o fatal ter passado.",
    ),
    (
        "ciencia",
        "Ciência ou movimentação sem prazo",
        "Card de ciência ou movimentação com data passada, sem prazo processual.",
    ),
    (
        "concluidos_atraso",
        "Concluídos de 2 a 5 dias úteis depois da data interna",
        "Faixa de alerta: entregou, mas depois do prazo interno.",
    ),
    (
        "proximos",
        "Próximos 10 dias úteis (cards abertos)",
        "Cards abertos do quadro de hoje, na ordem do prazo.",
    ),
]


def mais_novo(pad):
    L = sorted(glob.glob(str(PAI / pad)), key=os.path.getmtime)
    return Path(L[-1]) if L else None


def ler_pje():
    f = mais_novo("Prazos vencidos - conferencia PJe (*).csv")
    if not f:
        return None, {}
    with open(f, encoding="utf-8-sig") as h:
        txt = h.read()
    dl = ";" if txt.count(";") >= txt.count(",") else ","
    R = list(csv.DictReader(txt.splitlines(), delimiter=dl))
    m = {}
    for r in R:
        k = (r.get("id8") or r.get("id") or "").strip()[:8]
        if k:
            m[k] = limpa(r.get("situacao") or r.get("situação") or "")
    return f.name, m


CONTA = {"concluido_por_coluna": 0}


def item_csv(r, pje):
    fatal, interno, ini = (
        data(r["fatal_no_titulo"]),
        data(r["data_final"]),
        data(r["data_inicial"]),
    )
    t = limpa(r["titulo"])
    cat = r["categoria"]
    imp = (
        r["tipo"] in ("PRAZO (PRZ/FATAL)", "AUDIENCIA/PERICIA")
        or r["prioridade"] == "Alta"
        or bool(fatal)
    )
    k = ref(fatal, interno)
    urg = k is not None and k <= 2
    sv = r["precisa_validacao"] == "sim" and r["validada"] != "sim"
    conc = data(r["concluida_em"])
    flags = []
    if fatal and interno and interno < fatal:
        flags.append("data antes do fatal")
    if r["alertas"]:
        flags.append(limpa(r["alertas"]))
    if sv:
        flags.append("falta validar")
    col = r["coluna"].strip()
    # seção principal (uma só); as outras marcas ficam em "flags"
    if cat.startswith("Z"):
        atraso = du_entre(interno, conc)
        if atraso is None or not 2 <= atraso <= 5:
            return None
        sec = "concluidos_atraso"
        prob = f"Concluído em {dm(conc)}, {atraso} dias úteis depois da data interna ({dm(interno)})."
        ver = "Entender o atraso na daily: faltou tempo, peça ou documento? Ajustar a distribuição."
    elif cat.startswith("C-fim"):
        # Regra do CEO (18/12/2026): card em PROTOCOLADO, Protocoladas ou Declinados conta como CONCLUÍDO,
        # mesmo sem a data de conclusão do Juridiq. Não entra em nenhuma lista de pendência.
        CONTA["concluido_por_coluna"] += 1
        return None
    elif sv:
        sec = "validar"
        prob = f"Pede validação e não foi validado (coluna {col})."
        ver = "Alice confere a peça e o protocolo no PJe e valida no Juridiq. Sem validação, a baixa não conta."
    elif (fatal and fatal >= HOJE) or cat.startswith("F"):
        sec = "antes_fatal"
        if fatal and fatal >= HOJE:
            prob = (
                f"A data do card ({dm(interno)}) já passou, mas o fatal do título é {dm(fatal)}: ainda não venceu."
                if interno
                else f"Sem data no card; o fatal do título é {dm(fatal)}."
            )
            ver = "Conferir o fatal no PJe e acertar a data final do card pela cadência (fatal menos 2 dias úteis, no mínimo)."
        else:
            prob = (
                "Data do card suspeita: "
                + (limpa(r["alertas"]) or "final antes do início")
                + "."
            )
            ver = "Conferir as datas no card e o prazo no PJe. Corrigir a data final ou concluir, se já foi feito."
    elif cat.startswith("E"):
        sec = "ciencia"
        prob = (
            f"Ciência ou movimentação com data passada ({dm(interno)}), sem prazo."
            if interno
            else "Ciência ou movimentação sem data."
        )
        ver = "Abrir a movimentação no PJe: se não abriu prazo, concluir o card; se abriu, criar o card de prazo com o fatal."
    else:
        sec = "vencidos"
        n = -du(interno) if interno else None
        onde = "em andamento ou espera" if cat.startswith("C ") else "pendente"
        prob = (
            f'Card {onde} vencido há {n} dia(s) útil(eis) (data {dm(interno)}), coluna "{col}".'
            if n is not None
            else f'Card {onde} sem data, coluna "{col}".'
        )
        if fatal:
            prob += f" Fatal do título: {dm(fatal)}."
        ver = (
            "Abrir o processo no PJe: o prazo venceu mesmo? Se a peça foi protocolada, dar baixa. Se não, fazer hoje e avisar o coordenador."
            if imp
            else "Confirmar com o responsável: já foi feito? Se sim, concluir; se não, nova data com o coordenador."
        )
    if pje.get(r["id8"]):
        flags.append("PJe: " + pje[r["id8"]])
    return sec, {
        "id": r["id8"],
        "quadro": r["quadro"],
        "coluna": col,
        "tipo": r["tipo"],
        "titulo": t,
        "processo": r["processo"],
        "partes": partes_de(t) or PARTES.get(r["processo"], ""),
        "interno": r["data_final"],
        "fatal": r["fatal_no_titulo"],
        "concluida": r["concluida_em"],
        "du_interno": du(interno),
        "du_fatal": du(fatal),
        "ref": k,
        "quadrante": quadrante(urg, imp),
        "responsaveis": r["responsaveis"],
        "prioridade": r["prioridade"],
        "problema": prob,
        "verificar": ver,
        "situacao_pje": pje.get(r["id8"], ""),
        "flags": flags,
    }


def item_quadro(k, l):
    m = re.search(r"(\d\d)/(\d\d)/(\d{4})", l[0] or "")
    if not m:
        return None
    d = datetime.date(int(m[3]), int(m[2]), int(m[1]))
    n = du(d)
    if n is None or n < 0 or n > 10:
        return None
    fatal = "fatal" in (l[0] or "").lower()
    fm = re.search(
        r"FATAL\s*(\d\d)/(\d\d)(?:/(\d{2,4}))?", " ".join(str(x or "") for x in l), re.I
    )
    fd = d if fatal else None
    if fm and not fd:
        a = int(fm[3]) if fm[3] else HOJE.year
        a = a + 2000 if a < 100 else a
        try:
            fd = datetime.date(a, int(fm[2]), int(fm[1]))
        except ValueError:
            fd = None
    imp = bool(fd) or bool(
        re.search(
            r"\bPRZ\b|prazo|audi[eê]ncia|per[ií]cia",
            " ".join(str(x or "") for x in l),
            re.I,
        )
    )
    kk = ref(fd, d)
    urg = kk is not None and kk <= 2
    return {
        "id": "",
        "quadro": k,
        "coluna": "",
        "tipo": "",
        "titulo": limpa(l[6] or l[4]),
        "processo": "" if l[1] == "sem número" else l[1],
        "partes": "" if "não ligada" in (l[2] or "") else limpa(l[2]),
        "interno": d.isoformat(),
        "fatal": fd.isoformat() if fd else "",
        "concluida": "",
        "du_interno": n,
        "du_fatal": du(fd),
        "ref": kk,
        "quadrante": quadrante(urg, imp),
        "responsaveis": l[5] or "",
        "prioridade": "",
        "problema": limpa(l[7] or "Card aberto."),
        "verificar": "Fazer na cadência: REV1, REV2, conferência e protocolo até 2 dias úteis antes do fatal."
        if fd
        else "Fazer até a data do card.",
        "situacao_pje": "",
        "flags": [],
    }


def concluidos_json(ja):
    f = I / "ferramentas/filas/dados/concluidas.json"
    try:
        L = json.loads(f.read_text(encoding="utf-8"))["data"]["data"]
    except (OSError, ValueError, KeyError, TypeError):
        return []
    o = []
    for x in L:
        if (x.get("id") or "")[:8] in ja:
            continue
        fim, conc = data(x.get("finalDate")), data(x.get("completedAt"))
        a = du_entre(fim, conc)
        if a is None or not 2 <= a <= 5:
            continue
        cli = [
            p["name"].strip()
            for p in x.get("parts") or []
            if p.get("personOrigin") == "Cliente"
        ]
        rq = [
            p["name"].strip()
            for p in x.get("parts") or []
            if p.get("personOrigin") != "Cliente"
        ]
        t = limpa(x.get("title"))
        o.append(
            {
                "id": x["id"][:8],
                "quadro": x.get("board", ""),
                "coluna": x.get("column", ""),
                "tipo": "",
                "titulo": t,
                "processo": x.get("processNumber") or "",
                "partes": limpa(f"{cli[0]} x {rq[0]}") if cli and rq else partes_de(t),
                "interno": x.get("finalDate") or "",
                "fatal": "",
                "concluida": (x.get("completedAt") or "")[:10],
                "du_interno": du(fim),
                "du_fatal": None,
                "ref": du(fim),
                "quadrante": "Q4",
                "responsaveis": ", ".join(
                    r["name"] for r in x.get("responsibles") or []
                ),
                "prioridade": x.get("priority") or "",
                "problema": f"Concluído em {dm(conc)}, {a} dias úteis depois da data interna ({dm(fim)}).",
                "verificar": "Entender o atraso na daily: faltou tempo, peça ou documento? Ajustar a distribuição.",
                "situacao_pje": "",
                "flags": [],
            }
        )
    return o


def main():
    f = mais_novo("Juridiq - tarefas vencidas todos os quadros - levantamento (*).csv")
    if not f:
        sys.exit("Não achei o levantamento do Juridiq em " + str(PAI))
    pje_nome, pje = ler_pje()
    try:
        for s_ in json.loads((I / "publicar/quadro.json").read_text(encoding="utf-8"))[
            "setores"
        ].values():
            for l in s_["linhas"]:
                if l[1] and l[1] != "sem número" and " x " in (l[2] or ""):
                    PARTES.setdefault(l[1], limpa(l[2]))
    except (OSError, ValueError, KeyError):
        pass
    with open(f, encoding="utf-8-sig") as h:
        R = list(csv.DictReader(h, delimiter=";"))
    S = {k: [] for k, _, _ in SECOES}
    for r in R:
        x = item_csv(r, pje)
        if x:
            S[x[0]].append(x[1])
    S["concluidos_atraso"] += concluidos_json({x["id"] for x in S["concluidos_atraso"]})
    try:
        Q = json.loads((I / "publicar/quadro.json").read_text(encoding="utf-8"))
        qg = Q.get("gerado_em", "")
        for k, s in Q["setores"].items():
            for l in s["linhas"]:
                x = item_quadro(k, l)
                if x:
                    S["proximos"].append(x)
    except (OSError, ValueError, KeyError):
        qg = ""
    for k in S:
        S[k].sort(
            key=lambda x: (
                x["ref"] if x["ref"] is not None else 9999,
                x["interno"] or "9",
            )
        )
    todos = [x for k in S for x in S[k] if k not in ("concluidos_atraso",)]
    out = {
        "gerado_em": f"{datetime.datetime.now():%Y-%m-%dT%H:%M}",
        "hoje": HOJE.isoformat(),
        "fonte": f.name,
        "quadro_lido": qg,
        "conferencia_pje": pje_nome or "",
        "conferencia_pje_falta": '' 
        if pje_nome 
        else 'Ainda não há "Prazos vencidos - conferencia PJe (<data>).csv" em Paineis_e_relatorios (colunas esperadas: id8;situacao). Quando existir, a situação no PJe entra em cada card.',
        "regra": {
            "referencia": "60% do fatal do título e 40% da data interna, em dias úteis; com um só, ele mesmo.",
            "urgente": "referência em até 2 dias úteis ou já passada",
            "importante": "prazo processual, audiência ou perícia, prioridade Alta ou fatal no título",
            "dia_util": "segunda a sexta, descontando feriados nacionais, da Bahia, de Feira de Santana, forenses (Lei 5.010/66) e suspensão de 20/12 a 20/01 (conferir portarias locais do tribunal)",
        },
        "concluido_por_coluna": CONTA["concluido_por_coluna"],
        "regra_protocolado": "Regra do CEO (18/12/2026): card em PROTOCOLADO, Protocoladas ou Declinados conta como concluído, mesmo sem a data de conclusão no Juridiq.",
        "quadrantes": QUAD,
        "matriz": {q: sum(1 for x in todos if x["quadrante"] == q) for q in QUAD},
        "secoes": [
            {"id": k, "titulo": t, "explica": e, "total": len(S[k]), "itens": S[k]}
            for k, t, e in SECOES
        ],
    }
    j = json.dumps(out, ensure_ascii=False)
    if CPF.search(j):
        sys.exit("Achei CPF no resultado: nada gravado.")
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    t = SAIDA.with_suffix(".tmp")
    t.write_text(j, encoding="utf-8")
    t.replace(SAIDA)
    print(
        json.dumps(
            {
                "gravado": str(SAIDA),
                "fonte": f.name,
                "pje": pje_nome,
                **{s["id"]: s["total"] for s in out["secoes"]},
                "matriz": out["matriz"],
            },
            ensure_ascii=False,
            indent=1,
        )
    )


if __name__ == "__main__":
    main()
