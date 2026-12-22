#!/usr/bin/env python3
"""Últimas informações do tribunal para cada peça da fila de protocolo (Para_protocolar).
Roda na atualização noturna do portal (22h30), sem gastar tokens: chama o Jurisync direto
(mesmo cliente da mataide-controladoria, só leitura, nunca dá ciência) e grava um resumo enxuto em
ferramentas/filas/dados/protocolo/tribunal.json, que o gerar_v1.py junta à esteira.
Uso: python3 dados_tribunal.py [--max 80]"""

import json, re, sys, os, datetime, argparse
from pathlib import Path

I = Path(__file__).resolve().parents[2]
sys.path.insert(0, os.path.expanduser("~/.claude/skills/mataide-controladoria/scripts"))
from jurisync_resumo import Conector, BASE

OUT = I / "ferramentas/filas/dados/protocolo/tribunal.json"
TR = {
    "5.05": "trt5",
    "5.10": "trt10",
    "5.20": "trt20",
    "5.01": "trt1",
    "8.05": "tjba",
    "4.01": "trf1",
    "4.05": "trf5",
    "5.00": "tst",
}


def fila():
    v = json.loads((I / "fonte/v1.json").read_text(encoding="utf-8"))
    procs = json.loads(
        (I / "ferramentas/filas/dados/processos/processos.json").read_text(
            encoding="utf-8"
        )
    ).values()
    idx = {}
    for p in procs:
        m = re.match(r"(\d{7}-\d{2})", p.get("num") or "")
        if m:
            idx.setdefault(m.group(1), p)
    out = {}
    for x in v["esteira"]:
        if x["etapa"] != "protocolar":
            continue
        m = re.search(r"\d{7}-\d{2}", x["nome"] + " " + x["rel"])
        if m and m.group() in idx:
            out[idx[m.group()]["num"]] = idx[m.group()]
    return out


def portal(num, p):
    m = re.search(r"\.(\d)\.(\d{2})\.(\d{4})$", num)
    if not m:
        return None
    t = TR.get(f"{m.group(1)}.{m.group(2)}")
    if not t:
        return None
    if t == "tst":
        return "tst"
    return t + ("-2g" if m.group(3) == "0000" or p.get("inst") == 2 else "-1g")


def resumo(d):
    md = d.get("metadata", {})
    mov = [x for b in d.get("timeline", [])[:1] for x in b.get("movements", [])]
    data = (d.get("timeline") or [{}])[0].get("date")
    vistos = []
    for x in mov:
        if x.get("movement") and x["movement"] not in vistos:
            vistos.append(x["movement"])
    docs = [x for x in d.get("documentInventory", []) if not x.get("attachmentOf")][:4]
    ativos = {
        p["name"].strip() for p in d.get("parties", []) if p.get("pole") == "active"
    }
    abertos = [
        e
        for e in d.get("expedientes", {}).get("abertos", [])
        if e.get("parte", "").strip() in ativos
    ]
    cl = md.get("judicialClass")
    cl = cl.get("name") if isinstance(cl, dict) else cl
    return {
        "classe": cl,
        "orgao": md.get("judicialBody"),
        "fase": md.get("phase"),
        "situacao": md.get("status"),
        "ultimo": {"data": data, "textos": vistos[:3]},
        "docs": [
            " · ".join(
                y
                for y in (
                    x.get("date"),
                    (x.get("title") or "")[:80],
                    f"ID {x['idUnico']}" if x.get("idUnico") else "",
                )
                if y
            )
            for x in docs
        ],
        "prazos": [
            {
                "parte": e["parte"].strip()[:60],
                "ato": e.get("tipo"),
                "expedido": e.get("expedidoEm"),
                "dias": e.get("prazoDias"),
                "limite": e.get("limite"),
                "ciencia": (e.get("cienciaDada") or {}).get("em"),
            }
            for e in abertos
        ][:4],
    }


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--max", type=int, default=80)
    a = a.parse_args()
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    res = {
        "gerado_em": f"{datetime.datetime.now():%Y-%m-%dT%H:%M}",
        "processos": {},
        "falhas": [],
    }
    alvo = list(fila().items())[: a.max]
    conn = {}
    for num, p in alvo:
        pt = portal(num, p)
        if not pt:
            res["falhas"].append(f"{num}: tribunal não reconhecido")
            continue
        srv = "pje"
        if srv not in conn:
            conn[srv] = Conector(
                srv,
                os.path.join(
                    BASE,
                    "07 - ROTINAS/jurisync/brutos",
                    datetime.date.today().isoformat(),
                ),
            )
        try:
            r = conn[srv].chamar(
                "pje_get_process",
                {"portal": pt, "processNumber": num, "scope": "latest", "maxPages": 1},
            )
        except Exception as e:
            r = {"erro": str(e)[:200]}
        if r.get("erro") or not r.get("dados"):
            res["falhas"].append(f"{num} ({pt}): {str(r.get('erro'))[:120]}")
            if num in old.get("processos", {}):
                res["processos"][num] = dict(old["processos"][num], antigo=True)
            continue
        res["processos"][num] = dict(
            resumo(r["dados"]), portal=pt, lido_em=res["gerado_em"]
        )
    for c in conn.values():
        c.fechar()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(
        json.dumps(
            {"lidos": len(res["processos"]), "falhas": len(res["falhas"])},
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
