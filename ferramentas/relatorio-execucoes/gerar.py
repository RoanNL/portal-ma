#!/usr/bin/env python3
"""Relatório geral das execuções do Portal MA.
Lê dados/base.json (mantido pela rotina noturna mataide-relatorios-noturnos, 23h) e grava
05_GESTAO/Relatorios_gerais/execucoes.html e relatorios.json, que o servidor do portal entrega em
/privado/relatorio/execucoes.html. Fica FORA de publicar/: tem cliente e valores, nunca vai para o artifact.
Uso: python3 gerar.py"""

import base64, html, json, datetime
from pathlib import Path

T = Path(__file__).resolve().parent
I = T.parent.parent
GES = I.parent.parent.parent / "ESCRITORIO MAXIMILIANO ATAIDE/05_GESTAO"
OUT = GES / "Relatorios_gerais"
B = json.loads((T / "dados/base.json").read_text(encoding="utf-8"))
logo = base64.b64encode((T / "dados/logo.png").read_bytes()).decode()
e = html.escape


def tab(cab, linhas, cls=""):
    h = (
        f'<div class="tw"><table class="{cls}"><thead><tr>'
        + "".join(f"<th>{c}</th>" for c in cab)
        + "</tr></thead><tbody>"
    )
    for l in linhas:
        h += "<tr>" + "".join(f"<td>{c}</td>" for c in l) + "</tr>"
    return h + "</tbody></table></div>"


def tag(t, c="r"):
    return f'<span class="tag {c}">{t}</span>'


hoje = datetime.date.today()


def atras(q):
    import re

    m = re.search(r"(\d{2})/(\d{2})", q)
    if not m:
        return False
    try:
        d = datetime.date(hoje.year, int(m[2]), int(m[1]))
    except ValueError:
        return False
    return d < hoje


pend = [a for a in B["agenda"] if a.get("status") != "feito"]
feit = [a for a in B["agenda"] if a.get("status") == "feito"] + B.get("feitos", [])
agenda = [
    [
        e(a["quando"]) + (" " + tag("ATRASADO") if atras(a["quando"]) else ""),
        a["processo"],
        a["fazer"]
        + (f'<br><span class="w">{e(a["obs"])}</span>' if a.get("obs") else ""),
        e(a["quem"]),
    ]
    for a in pend
]
feitos = [
    [
        e(a.get("quando", "")),
        a.get("processo", ""),
        e(a.get("obs") or a.get("fazer", "")),
        e(a.get("quem", "")),
    ]
    for a in feit
]
colet, alvara, deposito, fixado = (
    B["coletivas"],
    B["alvara"],
    B["deposito"],
    B["fixado"],
)
transito_semdep, sem_exec, com_prov, filas, parados = (
    B["transito_semdep"],
    B["sem_exec"],
    B["com_prov"],
    B["filas"],
    B["parados"],
)
kpis = B["kpis"]
at = datetime.datetime.fromisoformat(B["atualizado_em"])
lp = B.get("leitura_pje", {})
kh = "".join(
    f'<div class="kpi"><div class="kv">{a}</div><div class="kl">{b}</div><div class="ks">{c}</div></div>'
    for a, b, c in kpis
)

H = f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Relatório geral das execuções</title>
<style>
:root{{--r:#CC1414;--k:#111;--g:#555;--l:#e6e6e6;--bg:#fff;--soft:#faf6f6}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--k);font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}}
h1,h2,h3{{font-family:Calluna,"Iowan Old Style",Georgia,serif;font-weight:700;letter-spacing:-.01em}}
.wrap{{max-width:1180px;margin:0 auto;padding:0 28px}}
header{{border-bottom:6px solid var(--r);padding:28px 0 22px;position:relative;overflow:hidden}}
header .wm{{position:absolute;right:-40px;top:-30px;width:420px;opacity:.06;pointer-events:none}}
.top{{display:flex;align-items:center;gap:28px}}
.top img{{width:150px}}
h1{{font-size:40px;margin:0;line-height:1.1}}
.sub{{color:var(--g);margin-top:6px}}
nav{{display:flex;flex-wrap:wrap;gap:8px 18px;margin:18px 0 0;font-size:13px}}
nav a{{color:var(--k);text-decoration:none;border-bottom:2px solid var(--r)}}
section{{padding:30px 0 8px}}
h2{{font-size:27px;margin:0 0 4px;display:flex;align-items:baseline;gap:12px}}
h2 .n{{color:var(--r);font-size:34px}}
h3{{font-size:19px;margin:22px 0 6px}}
.lead{{color:var(--g);margin:0 0 14px;max-width:820px}}
.concl{{background:var(--k);color:#fff;padding:22px 26px;border-left:8px solid var(--r);font-size:17px}}
.concl b{{color:#ffb3b3}}
.concl ol{{margin:8px 0 0 18px;padding:0}} .concl li{{margin:4px 0}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:18px 0 4px}}
.kpi{{border:1px solid var(--l);border-top:4px solid var(--r);padding:14px 14px 12px}}
.kv{{font-family:Calluna,Georgia,serif;font-size:28px;font-weight:700;line-height:1.1}}
.kl{{font-weight:600;margin-top:4px}} .ks{{color:var(--g);font-size:12.5px}}
.tw{{overflow-x:auto;margin:6px 0 10px}}
table{{border-collapse:collapse;width:100%;font-size:13.5px}}
th{{text-align:left;background:var(--k);color:#fff;font-weight:600;padding:8px 10px;white-space:nowrap}}
td{{padding:8px 10px;border-bottom:1px solid var(--l);vertical-align:top}}
tbody tr:nth-child(even) td{{background:var(--soft)}}
td:first-child{{white-space:nowrap;font-variant-numeric:tabular-nums}}
.num td:nth-child(5){{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}}
.ag td:first-child{{font-weight:700;color:var(--r)}}
.tag{{display:inline-block;font-size:11px;font-weight:700;padding:1px 7px;border-radius:2px}}
.tag.r{{background:var(--r);color:#fff}}
.w{{color:var(--g);font-size:12.5px}} code{{font-size:12px;word-break:break-all}}
.note{{font-size:13px;color:var(--g);border-left:3px solid var(--l);padding:6px 12px;margin:8px 0}}
.cols{{display:grid;grid-template-columns:1fr 1fr;gap:24px}}
@media(max-width:820px){{.cols{{grid-template-columns:1fr}}h1{{font-size:30px}}.top img{{width:110px}}}}
footer{{margin-top:40px;background:var(--k);color:#ddd;padding:26px 0;font-size:13px}}
footer b{{color:#fff}} footer .fx{{display:flex;flex-wrap:wrap;gap:12px 40px;align-items:flex-start}}
footer img{{width:110px;background:#fff;padding:8px}}
@media print{{nav{{display:none}}section{{break-inside:avoid-page}}}}
</style></head><body>
<header><img class="wm" src="data:image/png;base64,{logo}" alt="">
<div class="wrap"><div class="top"><img src="data:image/png;base64,{logo}" alt="Maximiliano Ataíde Advocacia">
<div><h1>Relatório geral das execuções</h1><div class="sub">Atualizado em {at:%d/%m/%Y às %Hh%M} · uso interno, não compartilhar em link aberto</div></div></div>
<nav><a href="#s1">1. Conclusão</a><a href="#s2">2. Até {B["prazo_meta"][:5]}</a><a href="#s2b">2B. Petições</a><a href="#s3">3. Coletivas</a><a href="#s4">4. Dinheiro</a><a href="#s5">5. Individuais</a><a href="#s6">6. Filas</a><a href="#s7">7. Parados</a><a href="#s8">8. Fontes</a></nav></div></header>
<main class="wrap">
<section id="s1"><h2><span class="n">1</span>Conclusão</h2>
<div class="concl">O gargalo não é decisão favorável: é <b>protocolar e pedir o dinheiro</b>. Três frentes resolvem quase tudo até o fim do ano:
<ol>{"".join("<li>" + c + "</li>" for c in B["conclusao"])}</ol><!-- Dínamo 965/202/122 (558 grupos, 2.774 pessoas, R$ 32,07 mi) e os 170 comissionados da CONDER (R$ 4,46 mi). Nada disso foi protocolado.</li>
<li><b>Pedir alvará do que já está depositado:</b> cerca de R$ 4,4 mi em processos lidos no PJe, mais R$ 1,58 mi garantidos no 0000156-23 e os bloqueios da Floripark e da ELFE.</li>
<li><b>Fazer os cálculos que a Vara cobra:</b> 65 grupos da TPL Jacobina (R$ 19,37 mi) e a fila F4-A (140 liquidações).</li></ol>--></div>
<div class="kpis">{kh}</div></section>

<section id="s2"><h2><span class="n">2</span>O que fazer até {B["prazo_meta"][:5]}</h2><p class="lead">Só o que ainda está pendente. O que teve baixa no Juridiq ou entrou no PJe sai daqui e vai para “Feito”. {len(pend)} pendentes, {len(feit)} feitos.</p>
{tab(["Quando", "Processo / frente", "O que fazer", "Quem"], agenda, "ag")}{("<h3>Feito</h3>" + tab(["Quando", "Processo / frente", "O que foi feito", "Quem"], feitos)) if feitos else ""}</section>

<section id="s2b"><h2><span class="n">2B</span>Petições prontas para validar</h2><p class="lead">Onde estão e o que conferir antes de protocolar. No portal, cada uma tem os botões Aprovar, Revisar e Delegar.</p>
{tab(["Ação", "Grupos", "Valor", "Onde está (Meu Drive)", "Conferir antes"], [[f"<b>{e(p['acao'])}</b><br><span class='w'>{e(p['processo'])}</span>", e(p["grupos"]), e(p["valor"]), f"<code>{e(p['pasta'])}</code><br><span class='w'>{e(p['dentro'])}</span>", "<ul style='margin:0;padding-left:16px'>" + "".join(f"<li>{e(x)}</li>" for x in p["alertas"]) + "</ul>"] for p in B.get("peticoes", [])])}</section>

<section id="s3"><h2><span class="n">3</span>Ações coletivas grandes</h2><p class="lead">Quem já entrou, quem falta, quanto e em que pé está.</p>
{tab(["Ação", "Substituídos", "Ajuizado", "Falta ajuizar", "Valor", "Situação", "Próximo passo"], colet)}
<p class="note">Total que falta ajuizar nas coletivas: Dínamo 558 grupos (2.774 pessoas, R$ 32.070.537,54) + CONDER comissionados 170 pessoas (R$ 4.458.921,26) + 4 ELFE extintas a reajuizar + 6 Floripark a protocolar.</p></section>

<section id="s4"><h2><span class="n">4</span>Dinheiro para sair</h2>
<h3>A. Alvará já expedido — confirmar o repasse ao cliente</h3>
{tab(["Processo", "Partes", "Alvará"], alvara)}
<h3>B. Depositado e sem alvará — pedir a liberação {tag("URGENTE")}</h3>
<p class="lead">Depósito encontrado no PJe hoje e nenhum alvará depois dele. O valor é o de referência do processo (causa ou nosso cálculo), não o saldo da conta.</p>
{tab(["Processo", "Partes", "Tipo", "Depósito", "Valor de referência", "Quem"], deposito, "num")}
<p class="note">Há ainda depósitos sem alvará em oito processos sindicais de valor pequeno (0001165-81, 0002643-94, 0001829-10, 0011128-62, 0000346-46, 0000478-31, 0000310-58, 0001832-62) e o 0001728-71 (depósito de 2021).</p>
<h3>C. Valor fixado ou garantido, ainda sem dinheiro na mão</h3>
{tab(["Processo", "Partes", "Valor", "Próximo passo"], fixado)}</section>

<section id="s5"><h2><span class="n">5</span>Individuais com sentença ou acórdão favorável</h2>
<h3>A. Já têm execução provisória com depósito</h3>
<p class="lead">Odiney x Belgo, Danilo, Marcelo, Tarcio, Adilson e Alex x Pirelli (seção 4-B) e Jacksuel e Rafael x Pirelli, já com alvará (seção 4-A).</p>
<h3>B. Transitados em julgado e ainda sem depósito</h3>
{tab(["Processo", "Partes", "Trânsito", "Valor de referência", "Fase"], transito_semdep, "num")}
<h3>C. Favoráveis e ainda sem execução</h3>
<p class="lead">Sentença mantida ou acórdão favorável, sem cumprimento de sentença aberto. Candidatos à provisória.</p>
{tab(["Processo", "Partes", "Situação", "O que fazer"], sem_exec)}
<h3>D. Provisória aberta, mas travada</h3>
{tab(["Processo", "Partes", "Problema"], com_prov)}
<h3>E. Provisórias da força-tarefa que ainda não saíram</h3>
<p>A fila 4-B tem 66 processos (R$ 11,82 mi). As 66 minutas estão em Downloads, pasta “04 - FILA 4B”. No Juridiq seguem abertos 8 lotes com 43 processos (prazos de 24/11 a 01/12, todos vencidos), além de TRF PROV (7) e TJ PROV (2). Parte dessa fila já mudou de fase desde 19/10: conferir cada um antes de protocolar.</p></section>

<section id="s6"><h2><span class="n">6</span>Filas da força-tarefa (19/10)</h2>
<p class="lead">Retrato da planilha-mãe de 19/10: 799 processos. O valor é o da causa ou o nosso cálculo.</p>
{tab(["Fila", "Processos", "Valor de referência"], filas)}</section>

<section id="s7"><h2><span class="n">7</span>Parados — diligência urgente</h2>
{tab(["Processo", "Partes", "Parado há", "Por quê"], parados)}</section>

<section id="s8"><h2><span class="n">8</span>Fontes e ressalvas</h2>
<ul>
<li>Painel Mataide Gestão e planilha “Mapa das execuções” de 10/12; checklist semanal de 07/12; relatórios da CONDER (07/12) e Floripark/ELFE/Porto Fino (04/12); força-tarefa de 15/10 e 19/10; planilhas de controle do Setor de Execuções (Dínamo, TPL, CONDER); quadro de Prazos e tarefas do Juridiq.</li>
<li>Leitura do PJe pelo conector, só leitura: {lp.get("lidos", "?")} processos lidos. {e(lp.get("obs", ""))}</li>
<li>Valores: são da causa ou do nosso cálculo, não dinheiro garantido, exceto onde está escrito “depositado”, “bloqueio” ou “garantido”.</li>
<li>Nenhuma ciência foi dada e nada foi protocolado ou alterado no Juridiq.</li>
</ul></section>
</main>
<footer><div class="wrap fx"><img src="data:image/png;base64,{logo}" alt="">
<div><b>Maximiliano Ataíde Advocacia</b><br>Rua Aloísio Rezende, 143, Queimadinha, Ed. Jorge Leal Trade Center, sala 604 — Feira de Santana-BA</div>
<div><b>Comercial (clientes novos)</b> +55 75 98166-2442<br><b>Relacionamento, suporte e sucesso do cliente</b> +55 75 99293-1308</div>
<div>secretaria@mataide.adv.br<br>mataide@mataide.adv.br<br>documentos@mataide.adv.br</div></div></footer>
</body></html>"""

OUT.mkdir(parents=True, exist_ok=True)
(OUT / "execucoes.html").write_text(H, encoding="utf-8")
R = OUT / "relatorios.json"
r = json.loads(R.read_text(encoding="utf-8")) if R.exists() else {}
r["peticoes"] = B.get("peticoes", [])
r["execucoes"] = {
    "titulo": "Relatório geral das execuções",
    "atualizado": B["atualizado_em"],
    "pendentes": len(pend),
    "feitos": len(feit),
    "resumo": [k[0] + " " + k[1] for k in kpis[:4]],
}
R.write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
print(
    json.dumps(
        {
            "ok": True,
            "arquivo": str(OUT / "execucoes.html"),
            "pendentes": len(pend),
            "feitos": len(feit),
        },
        ensure_ascii=False,
    )
)
