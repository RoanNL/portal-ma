#!/usr/bin/env python3
"""Regrava fonte/manuais.json (página Manuais do painel): links do Drive para os manuais em vigor e a nota técnica.
Uso: python3 ferramentas/manuais/gerar_manuais.py [--nota]   (--nota cria o Word da nota técnica, se ainda não existir)
Versão nova de um manual: troque o caminho na lista G e rode de novo. Tutorial individual de pessoa não entra aqui."""

import json, subprocess, sys, time, shutil
from pathlib import Path

AQUI = Path(__file__).resolve().parent
I = AQUI.parent.parent
DRIVE = I.parent.parent.parent
E = DRIVE / "ESCRITORIO MAXIMILIANO ATAIDE"
A = DRIVE / "CLAUDE - mataide - AUTOMACAO"
P = E / "05_GESTAO/POPs_e_fluxogramas"
NOTA = (
    E
    / "05_GESTAO/Notas_tecnicas/NOTA TECNICA - Como nao quebrar a automacao (04-12-2026).docx"
)
N = json.loads((AQUI / "nota.json").read_text(encoding="utf-8"))


def word():
    from docx import Document
    from docx.shared import Pt, RGBColor, Cm
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    d = Document(
        str(A / "00 - ESCRITORIO/timbrado-HD/TIMBRADO MA - HD (17-11-2026).docx")
    )
    for x in list(d.element.body):
        if x.tag != qn("w:sectPr"):
            d.element.body.remove(x)

    def par(t, tam=11, b=False, cor=None, ap=6):
        p = d.add_paragraph()
        r = p.add_run(t)
        r.font.name = "Cambria"
        r.font.size = Pt(tam)
        r.bold = b
        if cor:
            r.font.color.rgb = RGBColor.from_string(cor)
        p.paragraph_format.space_after = Pt(ap)
        return p

    par("NOTA TÉCNICA", 10, True, "CC1414", 0)
    par(N["titulo"], 18, True, None, 4)
    par(
        "Para toda a equipe · 04/12/2026 · Reúne as regras já em vigor (trava da rotina, padrão do _rev e manual da nova rotina).",
        9.5,
        False,
        "555555",
        10,
    )
    s = d.sections[0]
    larg = s.page_width - s.left_margin - s.right_margin
    t = d.add_table(rows=1, cols=4)
    t.autofit = False
    pr = t._tbl.tblPr
    bd = OxmlElement("w:tblBorders")
    for k in ("top", "bottom", "insideH"):
        e = OxmlElement("w:" + k)
        for a, v in (("val", "single"), ("sz", "4"), ("color", "BBBBBB")):
            e.set(qn("w:" + a), v)
        bd.append(e)
    pr.append(bd)
    W = [0.17, 0.28, 0.27, 0.28]

    def cel(c, tx, b=False, cor=None):
        p = c.paragraphs[0]
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.space_before = Pt(2)
        r = p.add_run(tx)
        r.font.name = "Cambria"
        r.font.size = Pt(9)
        r.bold = b
        if cor:
            r.font.color.rgb = RGBColor.from_string(cor)

    for i, h in enumerate(["Assunto", "Faça", "Não faça", "O que acontece"]):
        cel(t.rows[0].cells[i], h, True, "CC1414")
    h = OxmlElement("w:tblHeader")
    t.rows[0]._tr.get_or_add_trPr().append(h)
    for l in N["linhas"]:
        r = t.add_row()
        r._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for i, x in enumerate(l):
            cel(r.cells[i], x, i == 0)
    for r in t.rows:
        for i, c in enumerate(r.cells):
            c.width = int(larg * W[i])
    par("", 6, ap=0)
    par("Se a automação falhar", 13, True, None, 4)
    for i, x in enumerate(N["erro"], 1):
        par(f"{i}. {x}", 11, ap=3)
    d.save(str(NOTA))


if "--nota" in sys.argv and not NOTA.exists():
    word()
V3 = P / "MANUAIS v3 (2026-11-30)"
PO = P / "POPs_v2026-11_NOVA_ROTINA"
OF = P / "NOVA ROTINA - v2 OFICIAL (16-11-2026)"
pop = lambda n, f: (n, PO / f)
G = [
    (
        "Notas técnicas",
        "Como fazer e o que não fazer",
        [
            ("Como não quebrar a automação", NOTA),
            (
                "Padrão do _rev e caminho da peça",
                P / "Padrao do _rev e da esteira de pecas (26-11-2026).md",
            ),
            (
                "Cadastro no PJe, passo a passo",
                P / "GUIA DO CADASTRO NO PJE (v1 17-11-2026).md",
            ),
            (
                "Como anexar arquivo no card do Juridiq",
                A / "00 - ESCRITORIO/juridiq-anexar-no-card.md",
            ),
            (
                "Como alimentar o painel",
                A / "09 - PLATAFORMA MA/06 - Como alimentar o painel (04-12-2026).md",
            ),
            (
                "Saque de precatório e RPV na Justiça Federal",
                E
                / "05_GESTAO/Notas_tecnicas/AGENDAMENTO SAQUE DE PRECATÓRIO E RPV JUSTIÇA FEDERAL.pdf",
            ),
            (
                "E-Doc: peticionamento eletrônico",
                E / "05_GESTAO/Notas_tecnicas/E-Doc 2 - Peticionamento Eletrônico.pdf",
            ),
            ("Pasta de notas técnicas", E / "05_GESTAO/Notas_tecnicas"),
        ],
    ),
    (
        "Manuais em vigor",
        "Nova rotina, v2 oficial",
        [
            (
                "Manual geral da nova rotina",
                OF / "1 - MANUAL GERAL DA NOVA ROTINA (v2 16-11-2026).pdf",
            ),
            (
                "Manual geral de novos procedimentos",
                OF / "2 - MANUAL GERAL DE NOVOS PROCEDIMENTOS (v2 16-11-2026).pdf",
            ),
            (
                "Apresentação da nova rotina",
                OF / "3 - APRESENTACAO DA NOVA ROTINA (v2 16-11-2026).pdf",
            ),
        ],
    ),
    (
        "POPs por setor",
        "Como cada setor trabalha",
        [
            pop("Leia primeiro", "00_LEIA-PRIMEIRO_POPs_NOVA_ROTINA_NOV2026.docx"),
            pop("Controladoria", "POP-CTR_Setor_Controladoria_v9_NOV2026.docx"),
            pop("Iniciais", "POP-INI_Setor_Iniciais_v5_NOV2026.docx"),
            pop("Prazos", "POP-PRZ_Setor_Prazos_v8_NOV2026.docx"),
            pop("Execuções", "POP-EXE_Setor_Execucoes_v14_NOV2026.docx"),
            pop("Audiências", "POP-AUD_Setor_Audiencias_v7_NOV2026.docx"),
            pop(
                "Memoriais e sustentações",
                "POP-SOM_Memoriais_Sustentacoes_v3_NOV2026.docx",
            ),
            pop("Acordos", "POP-ACO_Setor_Acordos_v4_NOV2026.docx"),
            pop("Sucesso do Cliente", "POP-SUC_SucessoCliente_v8_NOV2026.docx"),
            pop("Comercial", "POP-COM_Setor_Comercial_v13_NOV2026.docx"),
            pop("Marketing", "POP-MKT_Setor_Marketing_v5_NOV2026.docx"),
            pop(
                "Administrativo e financeiro",
                "POP-ADM_AdmFinanceiro_Pessoas_v6_NOV2026.docx",
            ),
            pop("Gestão e rituais", "POP-GOV_Gestao_Rituais_v6_NOV2026.docx"),
            pop("Direção (CEO)", "POP-CEO_Direcao_Escritorio_v5_NOV2026.docx"),
        ],
    ),
    (
        "Manuais v3: aguardando o seu ok",
        "Minutas de 30/11/2026",
        [
            (
                "Manual de rotinas e POPs, geral",
                V3
                / "02 - Manual de POPs e Cultura/Manual de Rotinas e POPs - GERAL (v3).docx",
            ),
            (
                "Manual de cultura e conduta",
                V3
                / "02 - Manual de POPs e Cultura/Manual de Cultura e Conduta (v3 2026-11).docx",
            ),
            (
                "Guia do Scrum: reuniões, gravação e atas",
                V3
                / "01 - Tutoriais de rotina/00 - Guia do Scrum MA - reuniões, gravação e atas.docx",
            ),
            ("Todos os POPs v3", V3 / "02 - Manual de POPs e Cultura"),
        ],
    ),
    (
        "Checklists e materiais",
        "Para conferir a peça",
        [
            ("Baremas e checklists das peças", E / "05_GESTAO/Baremas_e_checklists"),
            (
                "Documentos por tipo de ação (a aprovar)",
                A / "00 - ESCRITORIO/manual-de-documentos.md",
            ),
            (
                "Manual da marca",
                E
                / "03_MODELOS_DE_PECAS/Timbrados/max_arquivos_marca (1)/max_manual.pdf",
            ),
        ],
    ),
]


def link(p):
    assert p.exists(), f"não achei {p}"
    for _ in range(45):
        i = subprocess.run(
            ["xattr", "-p", "com.google.drivefs.item-id#S", str(p)],
            capture_output=True,
            text=True,
        ).stdout.strip()
        if i and not i.startswith("local"):
            break
        time.sleep(2)
    else:
        raise SystemExit(f"ainda sem link do Drive: {p.name}")
    return (
        "https://drive.google.com/drive/folders/"
        if p.is_dir()
        else "https://drive.google.com/open?id="
    ) + i


out = {
    "nota": N,
    "grupos": [
        [
            g,
            s,
            [
                [
                    n,
                    link(p),
                    "pasta"
                    if p.is_dir()
                    else p.suffix[1:]
                    .upper()
                    .replace("MD", "texto")
                    .replace("DOCX", "Word"),
                ]
                for n, p in L
            ],
        ]
        for g, s, L in G
    ],
}
t = json.dumps(out, ensure_ascii=False, indent=1)
(I / "fonte/manuais.json").write_text(t, encoding="utf-8")
(I / "publicar/manuais.json").write_text(t, encoding="utf-8")
print(sum(len(g[2]) for g in out["grupos"]), "links")
