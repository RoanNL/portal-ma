#!/usr/bin/env python3
"""Página "Plano 2027" do Portal MA (17/12/2026). Só leitura dos arquivos do plano.

Lê a versão mais nova de 05_GESTAO/Planejamento_estrategico/Plano 2027 - v<N> (<data>)/:
  resumo.md (números do mês), numeros.md (metas de ação com dono) e o .html do plano
  (seções 07 cascata, 09 frentes, 14 indicadores do 1º trimestre, 15 quem faz o quê, 16 acompanhamento).
Grava 05_GESTAO/Relatorios_gerais/plano2027.json (fora de publicar/), com duas partes:
  - "metas": sem nenhum valor em R$ (a coordenação vê);
  - "ceo": os números em R$ (o servidor só entrega esta parte ao perfil CEO).
Correção do CEO (17/12/2026): o dono de Execuções é o Antônio Jorge (líder), não o Matheus.
Uso: python3 ferramentas/plano2027/gerar_plano2027.py
"""

import html, json, os, re, sys, datetime, glob
from pathlib import Path

I = Path(__file__).resolve().parents[2]
RAIZ = Path(os.environ.get("MA_RAIZ") or I.parents[2])
GES = RAIZ / "ESCRITORIO MAXIMILIANO ATAIDE/05_GESTAO"
SAIDA = Path(os.environ.get("SAIDA") or GES / "Relatorios_gerais/plano2027.json")
RS = re.compile(r"R\$")
DONO_EXEC = "Antônio Jorge (líder)"


def pasta():
    L = [
        Path(p)
        for p in glob.glob(str(GES / "Planejamento_estrategico/Plano 2027 - v*"))
    ]
    L = [p for p in L if p.is_dir() and re.search(r" - v(\d+)", p.name)]
    if not L:
        sys.exit("Não achei a pasta do Plano 2027.")
    return max(L, key=lambda p: int(re.search(r" - v(\d+)", p.name).group(1)))


def linhas_html(f):
    t = f.read_text(encoding="utf-8")
    t = re.sub(r"<style.*?</style>|<script.*?</script>", "", t, flags=re.S)
    x = html.unescape(re.sub(r"<[^>]+>", "\n", t))
    return [l.strip() for l in x.split("\n") if l.strip()]


def depois(L, marca, ini=0):
    for i in range(ini, len(L)):
        if L[i] == marca:
            return i + 1
    return None


def ate_rodape(L, i):
    o = []
    while i < len(L) and not L[i].startswith("Maximiliano Ataíde Advocacia"):
        o.append(L[i])
        i += 1
    return o


def exec_dono(frente, dono):
    return (
        f"{DONO_EXEC}, com Matheus"
        if re.search(r"execu", frente, re.I)
        and "Matheus" in dono
        and "Antonio" not in dono
        and "Antônio" not in dono
        else re.sub(r"Matheus e Antonio Jorge", f"{DONO_EXEC}, com Matheus", dono)
    )


def main():
    P = pasta()
    H = next(iter(sorted(P.glob("*.html"))), None)
    if not H:
        sys.exit("Falta o .html do plano em " + str(P))
    L = linhas_html(H)
    avisos = []
    # 09 · frentes
    frentes = []
    i = depois(L, "Cada frente com dono e ação")
    if i:
        B = ate_rodape(L, i)
        k = 0
        while k < len(B):
            if k + 1 < len(B) and "Dono:" in B[k + 1 :]:
                j = B.index("Dono:", k)
                bloco = B[k:j]
                dono = B[j + 1] if j + 1 < len(B) else ""
                if len(bloco) >= 2:
                    frentes.append(
                        {
                            "frente": bloco[0],
                            "meta": bloco[1],
                            "acoes": bloco[2:],
                            "dono": exec_dono(bloco[0], dono),
                        }
                    )
                k = j + 2
            else:
                break
    else:
        avisos.append("seção 09 (frentes) não encontrada no .html")
    # 14 · indicadores do 1º trimestre
    ind = []
    i = depois(L, "Se ficar abaixo")
    if i:
        B = ate_rodape(L, i)
        for k in range(0, len(B) - 4, 5):
            ind.append(
                {
                    "indicador": B[k],
                    "jan": B[k + 1],
                    "fev": B[k + 2],
                    "mar": B[k + 3],
                    "se_abaixo": B[k + 4],
                }
            )
    else:
        avisos.append("seção 14 (indicadores do 1º trimestre) não encontrada")
    # 15 · quem faz o quê no 1º trimestre
    tri = []
    i = depois(L, "Março")
    if i and L[i - 4 : i - 1] == ["Frente e dono", "Janeiro", "Fevereiro"]:
        B = ate_rodape(L, i)
        for k in range(0, len(B) - 4, 5):
            tri.append(
                {
                    "frente": B[k],
                    "dono": DONO_EXEC if re.search(r"execu", B[k], re.I) else B[k + 1],
                    "jan": B[k + 2],
                    "fev": B[k + 3],
                    "mar": B[k + 4],
                }
            )
    else:
        avisos.append("seção 15 (quem faz o quê) não encontrada")
    # 16 · acompanhamento
    acomp = {"mes": [], "trimestre": "", "quem": ""}
    i = depois(L, "Todo mês")
    if i:
        B = ate_rodape(L, i)
        if "Todo trimestre" in B:
            t = B.index("Todo trimestre")
            acomp["mes"] = B[:t]
            acomp["trimestre"] = B[t + 1] if t + 1 < len(B) else ""
        if "Quem cuida" in B:
            acomp["quem"] = B[B.index("Quem cuida") + 1]
    else:
        avisos.append("seção 16 (acompanhamento) não encontrada")
    prio = []
    i = depois(L, "Começa em janeiro")
    if i:
        B = ate_rodape(L, i)
        prio = [B[k + 1] for k in range(0, len(B) - 1, 2) if B[k].isdigit()]
    # 07 · cascata (R$: só CEO)
    casc = []
    i = depois(L, "Anual, semestral, trimestral")
    if i:
        casc = ate_rodape(L, i)
    # numeros.md: metas de ação com dono
    metas = []
    N = (
        (P / "numeros.md").read_text(encoding="utf-8")
        if (P / "numeros.md").exists()
        else ""
    )
    for m in re.finditer(
        r"^\| `([^`]+)` \| ([^|]+) \| ([^|]+) \| dono: ([^|]+) \| meta de ação \|",
        N,
        re.M,
    ):
        dono = m[4].strip()
        if m[1] == "n.meta_vencidas_exec" and "Matheus" in dono:
            dono = DONO_EXEC
        metas.append(
            {"chave": m[1], "valor": m[2].strip(), "o_que": m[3].strip(), "dono": dono}
        )
    # resumo.md (R$: só CEO)
    R = (
        (P / "resumo.md").read_text(encoding="utf-8")
        if (P / "resumo.md").exists()
        else ""
    )
    meses = [
        dict(
            zip(
                [
                    "mes",
                    "faturamento",
                    "custo",
                    "resultado",
                    "contratos",
                    "caixa",
                    "distribuicao",
                ],
                [c.strip() for c in l.strip("|").split("|")],
            )
        )
        for l in R.splitlines()
        if re.match(r"^\| (jan|fev|mar|abr|mai|jun|jul|ago|set|out|nov|dez) \|", l)
    ]
    cab = [l for l in R.splitlines()[1:4] if l.strip() and not l.startswith("|")]
    linhas_rec = (
        [
            l[2:]
            for l in R.split("Por linha de receita")[-1].split("##")[0].splitlines()
            if l.startswith("- ")
        ]
        if "Por linha de receita" in R
        else []
    )
    sec = lambda t: [
        l[2:]
        for l in (R.split(t)[1].split("\n## ")[0].splitlines() if t in R else [])
        if l.startswith("- ")
    ]
    sem_rs = lambda s: not RS.search(json.dumps(s, ensure_ascii=False))
    out = {
        "gerado_em": f"{datetime.datetime.now():%Y-%m-%dT%H:%M}",
        "fonte": f"05_GESTAO/Planejamento_estrategico/{P.name}",
        "avisos": avisos,
        "metas": {
            "versao": P.name,
            "prioridades": prio,
            "frentes": [f for f in frentes if sem_rs(f)]
            + [
                {
                    "frente": f["frente"],
                    "meta": "meta em valores: só o CEO vê",
                    "acoes": [a for a in f["acoes"] if not RS.search(a)],
                    "dono": f["dono"],
                }
                for f in frentes
                if not sem_rs(f)
            ],
            "trimestre1": [t for t in tri if sem_rs(t)],
            "indicadores_tri1": [x for x in ind if sem_rs(x)],
            "metas_acao": [m for m in metas if sem_rs(m)],
            "acompanhamento": {
                "mes": [x for x in acomp["mes"] if not RS.search(x)],
                "trimestre": acomp["trimestre"],
                "quem": acomp["quem"],
            },
            "correcoes": [
                "Dono de Execuções: Antônio Jorge (líder), com o Matheus. Correção do CEO de 17/12/2026; o .html da v4 ainda diz Matheus."
            ],
        },
        "ceo": {
            "cabecalho": cab,
            "meses": meses,
            "linhas_receita": linhas_rec,
            "gestao": sec("## O que os dados dizem (gestão)"),
            "notas": sec("## Notas"),
            "cascata": casc,
            "indicadores_tri1": ind,
            "metas_acao": metas,
        },
    }
    if RS.search(json.dumps(out["metas"], ensure_ascii=False)):
        sys.exit('A parte "metas" ficou com R$: nada gravado.')
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    t = SAIDA.with_suffix(".tmp")
    t.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    t.replace(SAIDA)
    print(
        json.dumps(
            {
                "gravado": str(SAIDA),
                "versao": P.name,
                "frentes": len(frentes),
                "trimestre1": len(tri),
                "indicadores": len(ind),
                "metas_acao": len(metas),
                "meses": len(meses),
                "avisos": avisos,
            },
            ensure_ascii=False,
            indent=1,
        )
    )


if __name__ == "__main__":
    main()
