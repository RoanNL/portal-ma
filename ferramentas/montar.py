#!/usr/bin/env python3
"""Monta a Plataforma MA (intranet) para publicação.

Lê:   intranet/fonte/index.html            (a página do portal)
      intranet/fonte/frente-sindical.json  (catálogo da seção Estratégias da Frente Sindical)
      09 - PLATAFORMA MA/05 - Manual da Plataforma MA*.md (o manual, versão mais recente)
Grava: intranet/publicar/ (index.html, frente-sindical/..., manual/manual.json)

Uso:  uv run --with markdown --with openpyxl python "intranet/ferramentas/montar.py"
Depois: publicar o artifact "Plataforma MA" (URL no LEIA-ME.md) com file_path = publicar/index.html,
        root = publicar e files = todos os arquivos de publicar/ (o script imprime a lista).
"""

import json, re, sys, shutil, glob, datetime, html, unicodedata
from pathlib import Path
import markdown
from openpyxl import load_workbook

AQUI = Path(__file__).resolve().parent.parent  # .../09 - PLATAFORMA MA/intranet
PLAT = AQUI.parent  # .../09 - PLATAFORMA MA
MEUDRIVE = PLAT.parent.parent  # .../Meu Drive
FONTE = AQUI / "fonte"
OUT = AQUI / "publicar"

cat = json.load(open(FONTE / "frente-sindical.json", encoding="utf-8"))
BASE = MEUDRIVE / cat["base_drive"].replace("Meu Drive/", "", 1)


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")[:60] or "x"


def md_para_html(texto):
    # {centro} vira parágrafo centralizado; [CONFERIR ...] fica destacado em vermelho
    linhas = []
    for l in texto.splitlines():
        m = re.match(r"^\{centro\}\s*(.*)$", l)
        if m:
            linhas.append(m.group(1))
            linhas.append("{: .centro }")
            linhas.append("")
        else:
            linhas.append(l)
    texto = "\n".join(linhas)
    md = markdown.Markdown(
        extensions=["tables", "sane_lists", "attr_list", "toc"],
        extension_configs={"toc": {"slugify": lambda v, sep: "s-" + slug(v)}},
    )
    h = md.convert(texto)
    h = re.sub(
        r"\[(CONFERIR[^\]]*|VERIFICAR[^\]]*)\]",
        lambda m: f'<mark class="conf">[{m.group(1)}]</mark>',
        h,
    )
    h = re.sub(r"<table>", '<div class="tw"><table>', h)
    h = re.sub(r"</table>", "</table></div>", h)
    toc = []

    def walk(tokens):
        for t in tokens:
            if t["level"] in (2, 3):
                toc.append(
                    {
                        "id": t["id"],
                        "nivel": t["level"],
                        "titulo": html.unescape(re.sub("<[^>]+>", "", t["name"])),
                    }
                )
            walk(t.get("children", []))

    walk(md.toc_tokens)
    return h, toc


INSTIT = re.compile(
    r"UNI[ÃA]O|UNIVERSIDADE|INSTITUTO|ESTADO|MUNIC|FUNDA[ÇC][ÃA]O|INSS|FAZENDA|BANCO|CAIXA|SINDICATO|ASSOCIA|EMPRESA|S\.?A\b|LTDA|DISTRITO|AG[ÊE]NCIA|DEPARTAMENTO|CONSELHO|FUNASA|INCRA|IBAMA|DNIT|DNOCS|\bIF[A-Z]{1,4}\b|\bUF[A-Z]{1,4}\b|MINIST|SECRETARIA|SERVI[ÇC]O|COMPANHIA|CENTRO|AUTARQUIA|POL[ÍI]CIA|PROCURADORIA|TRIBUNAL|EBSERH|CEFET|PREVI|CORREIOS|PETROBRAS|^-$|^$",
    re.I,
)
COLS_FORA = {"trecho do objeto", "trecho", "amostra", "partes"}
COLS_MASCARA = {"réu / polo passivo"}


def celula(v):
    if v is None:
        return ""
    if isinstance(v, (datetime.date, datetime.datetime)):
        return v.strftime("%d/%m/%Y")
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def planilha_para_json(arq, prefixo):
    wb = load_workbook(arq, read_only=True, data_only=True)
    abas = []
    for i, ws in enumerate(wb.worksheets):
        rows = [[celula(c) for c in r] for r in ws.iter_rows(values_only=True)]
        rows = [r for r in rows]
        hi = None
        for k, r in enumerate(rows[:8]):
            if sum(1 for c in r if c) >= 3:
                hi = k
                break
        titulo = rows[0][0] if rows and rows[0] and hi and hi > 0 else ws.title
        nota = rows[1][0] if hi and hi > 1 and len(rows) > 1 and rows[1] else ""
        if hi is None:  # aba de texto (ex.: Leia-me)
            linhas = [" ".join(c for c in r if c) for r in rows if any(r)]
            d = {
                "aba": ws.title,
                "titulo": ws.title,
                "nota": "",
                "colunas": ["Conteúdo"],
                "linhas": [[l] for l in linhas],
            }
        else:
            cab = rows[hi]
            n = max((j for j, c in enumerate(cab) if c), default=-1) + 1
            cab = cab[:n]
            manter = [
                j for j, c in enumerate(cab) if c.strip().lower() not in COLS_FORA
            ]
            masc = [j for j, c in enumerate(cab) if c.strip().lower() in COLS_MASCARA]
            linhas = []
            for r in rows[hi + 1 :]:
                r = (r + [""] * n)[:n]
                if not any(r):
                    continue
                for j in masc:
                    if r[j] and not INSTIT.search(r[j]):
                        r[j] = "(nome omitido)"
                    else:
                        r[j] = re.sub(r"\s+(Vistos|DECIS|SENTEN|DESPACHO).*$", "", r[j])
                linhas.append([r[j] for j in manter])
            d = {
                "aba": ws.title,
                "titulo": titulo,
                "nota": nota,
                "colunas": [cab[j] for j in manter],
                "linhas": linhas,
            }
        nome = f"{prefixo}--{i + 1}-{slug(ws.title)}.json"
        (OUT / "frente-sindical" / "tabelas" / nome).write_text(
            json.dumps(d, ensure_ascii=False), encoding="utf-8"
        )
        abas.append(
            {
                "aba": ws.title,
                "titulo": d["titulo"],
                "linhas": len(d["linhas"]),
                "arquivo": "frente-sindical/tabelas/" + nome,
            }
        )
    return abas


def main():
    if OUT.exists():
        for p in ["frente-sindical", "manual"]:
            if (OUT / p).exists():
                shutil.rmtree(OUT / p)
    for p in [
        "frente-sindical/textos",
        "frente-sindical/tabelas",
        "frente-sindical/imagens",
        "manual",
    ]:
        (OUT / p).mkdir(parents=True, exist_ok=True)
    pub = {
        "secao": cat["secao"],
        "gerado_em": datetime.datetime.now().strftime("%Y-%m-%dT%H:%M"),
        "categorias": cat["categorias"],
        "documentos": [],
    }
    faltando = []
    for d in cat["documentos"]:
        e = {k: v for k, v in d.items() if k not in ("textos", "planilhas", "imagens")}
        e["textos"], e["planilhas"], e["imagens"] = [], [], []
        for t in d.get("textos", []):
            src = BASE / t["arquivo"]
            if not src.exists():
                faltando.append(str(src))
                continue
            h, toc = md_para_html(src.read_text(encoding="utf-8"))
            nome = f"{d['id']}--{slug(t['rotulo'])}.json"
            (OUT / "frente-sindical" / "textos" / nome).write_text(
                json.dumps(
                    {"rotulo": t["rotulo"], "html": h, "toc": toc}, ensure_ascii=False
                ),
                encoding="utf-8",
            )
            e["textos"].append(
                {
                    "rotulo": t["rotulo"],
                    "arquivo": "frente-sindical/textos/" + nome,
                    "origem": t["arquivo"],
                }
            )
        for p in d.get("planilhas", []):
            src = BASE / p["arquivo"]
            if not src.exists():
                faltando.append(str(src))
                continue
            e["planilhas"].append(
                {
                    "rotulo": p["rotulo"],
                    "origem": p["arquivo"],
                    "abas": planilha_para_json(src, d["id"]),
                }
            )
        for im in d.get("imagens", []):
            src = BASE / im["arquivo"]
            if not src.exists():
                faltando.append(str(src))
                continue
            nome = f"{d['id']}--{slug(im['rotulo'])}{src.suffix.lower()}"
            shutil.copy(src, OUT / "frente-sindical" / "imagens" / nome)
            e["imagens"].append(
                {
                    "rotulo": im["rotulo"],
                    "arquivo": "frente-sindical/imagens/" + nome,
                    "origem": im["arquivo"],
                }
            )
        e["arquivos"] = [cat["base_drive"] + "/" + a for a in d.get("arquivos", [])]
        pub["documentos"].append(e)
    pub["documentos"].sort(key=lambda x: x["data"], reverse=True)
    (OUT / "frente-sindical" / "catalogo.json").write_text(
        json.dumps(pub, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    manuais = sorted(glob.glob(str(PLAT / "05 - Manual da Plataforma MA*.md")))
    if manuais:
        h, toc = md_para_html(Path(manuais[-1]).read_text(encoding="utf-8"))
        (OUT / "manual" / "manual.json").write_text(
            json.dumps(
                {"origem": Path(manuais[-1]).name, "html": h, "toc": toc},
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
    shutil.copy(FONTE / "index.html", OUT / "index.html")
    if (FONTE / "painel.json").exists():
        shutil.copy(FONTE / "painel.json", OUT / "painel.json")
    if (FONTE / "sindicatos.json").exists():
        shutil.copy(FONTE / "sindicatos.json", OUT / "sindicatos.json")
    if (FONTE / "execucoes.json").exists():
        shutil.copy(FONTE / "execucoes.json", OUT / "execucoes.json")
    if (FONTE / "cursos.json").exists():
        shutil.copy(FONTE / "cursos.json", OUT / "cursos.json")
    if (FONTE / "filas.json").exists():
        shutil.copy(FONTE / "filas.json", OUT / "filas.json")
    if (FONTE / "historico.json").exists():
        shutil.copy(FONTE / "historico.json", OUT / "historico.json")
    if (FONTE / "manuais.json").exists():
        shutil.copy(FONTE / "manuais.json", OUT / "manuais.json")
    for n in ("quadro.json", "inicio.json"):
        if (FONTE / n).exists():
            shutil.copy(FONTE / n, OUT / n)
    if (FONTE / "apresentacao.html").exists():
        shutil.copy(FONTE / "apresentacao.html", OUT / "apresentacao.html")
    for n in (
        "v1.js",
        "v1.json",
        "papeis.json",
    ):  # v1.0 (14/12/2026): páginas novas, busca, check-in
        if (FONTE / n).exists():
            shutil.copy(FONTE / n, OUT / n)
    if (FONTE / "v2.js").exists():
        shutil.copy(
            FONTE / "v2.js", OUT / "v2.js"
        )  # v2 (16/12/2026): menu em acordeão e esteira de peças
    if (FONTE / "login.js").exists():
        shutil.copy(
            FONTE / "login.js", OUT / "login.js"
        )  # login (17/12/2026); usuarios.json NUNCA vem para publicar/
    for n in (
        "final.js",
        "comercial-kommo.json",
        "feriados.json",
    ):  # final (17/12/2026) + feriados (Fase 1.3)
        if (FONTE / n).exists():
            shutil.copy(FONTE / n, OUT / n)
    # conferência de dados pessoais: CPF e sequências longas de nomes próprios fora de instituições
    alerta = []
    for f in OUT.rglob("*.json"):
        t = f.read_text(encoding="utf-8")
        if re.search(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b", t):
            alerta.append(f"CPF em {f.name}")
    arquivos = sorted(
        str(p.relative_to(OUT))
        for p in OUT.rglob("*")
        if p.is_file() and p.name != "index.html"
    )
    tam = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    print(
        json.dumps(
            {
                "publicar": str(OUT),
                "arquivos": arquivos,
                "total_bytes": tam,
                "faltando": faltando,
                "alertas": alerta,
            },
            ensure_ascii=False,
            indent=1,
        )
    )


if __name__ == "__main__":
    main()
