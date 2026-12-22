#!/usr/bin/env python3
"""Leitor do Kommo, SÓ CONSULTA (decisão do Dr. Maximiliano de 16/12/2026).

A chave fica no Keychain do Mac (serviço "kommo-mataide", conta "leitura"); nunca em arquivo nem em conversa.
Só faz GET na API v4 de https://mataide.kommo.com. Não cria, não altera, não envia mensagem.

Uso:
  python3 kommo_leitor.py teste      # confere a chave e lista os funis
  python3 kommo_leitor.py resumo     # grava fonte/comercial-kommo.json para o portal (sem valores em R$)
"""

import json, subprocess, sys, time, datetime, urllib.request, urllib.error, pathlib

SUB = "mataide"
BASE = f"https://{SUB}.kommo.com/api/v4"
AQUI = pathlib.Path(__file__).resolve().parent
SAIDA = AQUI.parent.parent / "fonte" / "comercial-kommo.json"


def chave():
    r = subprocess.run(
        [
            "security",
            "find-generic-password",
            "-s",
            "kommo-mataide",
            "-a",
            "leitura",
            "-w",
        ],
        capture_output=True,
        text=True,
    )
    if r.returncode != 0 or not r.stdout.strip():
        sys.exit(
            "Chave não encontrada no Keychain (serviço kommo-mataide, conta leitura)."
        )
    return r.stdout.strip()


def get(caminho, tok, params=""):
    req = urllib.request.Request(
        f"{BASE}{caminho}{params}", headers={"Authorization": f"Bearer {tok}"}
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            corpo = r.read()
            return json.loads(corpo) if corpo else {}
    except urllib.error.HTTPError as e:
        if e.code == 204:
            return {}
        if e.code == 401:
            sys.exit(
                "A chave foi recusada pelo Kommo (401). Gere outra e grave de novo no Keychain."
            )
        raise


def todas(caminho, tok, chave_lista, extra=""):
    out, pag = [], 1
    while True:
        d = get(caminho, tok, f"?limit=250&page={pag}{extra}")
        itens = (d.get("_embedded") or {}).get(chave_lista, [])
        out += itens
        if len(itens) < 250 or pag >= 40:
            break
        pag += 1
        time.sleep(0.2)
    return out


def funis(tok):
    ps = (get("/leads/pipelines", tok).get("_embedded") or {}).get("pipelines", [])
    return [
        {
            "id": p["id"],
            "nome": p["name"],
            "etapas": [
                {"id": s["id"], "nome": s["name"]}
                for s in (p.get("_embedded") or {}).get("statuses", [])
            ],
        }
        for p in ps
    ]


def resumo(tok):
    agora = int(time.time())
    hoje0 = int(
        datetime.datetime.combine(datetime.date.today(), datetime.time()).timestamp()
    )
    fs = funis(tok)
    nome_etapa = {(p["id"], s["id"]): s["nome"] for p in fs for s in p["etapas"]}
    leads = todas(
        "/leads", tok, "leads", f"&filter[updated_at][from]={agora - 90 * 86400}"
    )
    por = {}
    for l in leads:
        k = (l.get("pipeline_id"), l.get("status_id"))
        por[k] = por.get(k, 0) + 1
    tarefas = todas("/tasks", tok, "tasks", "&filter[is_completed]=0")
    atrasadas = [t for t in tarefas if (t.get("complete_till") or agora) < agora]
    hoje = [
        t for t in tarefas if hoje0 <= (t.get("complete_till") or 0) < hoje0 + 86400
    ]
    return {
        "atualizado": datetime.datetime.now().strftime("%Y-%m-%dT%H:%M"),
        "fonte": f"Kommo {SUB} (API v4, só leitura)",
        "leads_novos_hoje": sum(
            1 for l in leads if (l.get("created_at") or 0) >= hoje0
        ),
        "leads_novos_7d": sum(
            1 for l in leads if (l.get("created_at") or 0) >= agora - 7 * 86400
        ),
        "funis": [
            {
                "nome": p["nome"],
                "etapas": [
                    {"nome": s["nome"], "leads": por.get((p["id"], s["id"]), 0)}
                    for s in p["etapas"]
                ],
            }
            for p in fs
        ],
        "retornos_atrasados": len(atrasadas),
        "retornos_hoje": len(hoje),
        "obs": "Leads atualizados nos últimos 90 dias. Sem valores em R$ (regra do portal).",
    }


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "teste"
    tok = chave()
    if cmd == "teste":
        for p in funis(tok):
            print(p["nome"], "·", " > ".join(s["nome"] for s in p["etapas"]))
    elif cmd == "resumo":
        r = resumo(tok)
        SAIDA.write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
        print(
            json.dumps(
                {
                    k: r[k]
                    for k in (
                        "atualizado",
                        "leads_novos_hoje",
                        "leads_novos_7d",
                        "retornos_atrasados",
                        "retornos_hoje",
                    )
                },
                ensure_ascii=False,
            )
        )
