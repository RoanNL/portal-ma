#!/usr/bin/env python3
"""Mapa astral de cada pessoa para a Gestão de pessoas (só o CEO), pedido do Dr. Maximiliano em 14/12/2026.
Lê os perfis já calculados pela skill mataide-perfil-astrologico (scripts/mapa.py) em 05_GESTAO/Perfis_de_desenvolvimento
e grava Painel_do_CEO/mapas.json (servido só em /privado; nunca vai para publicar/).
Leva: posições, equilíbrio, aspectos, leitura para a gestão e como lidar. NÃO leva data, hora nem local de nascimento.
Só entra quem está em _adesoes.md sem revogação."""

import json, re, unicodedata
from pathlib import Path

I = Path(__file__).resolve().parents[2]
G = I.parents[2] / "ESCRITORIO MAXIMILIANO ATAIDE/05_GESTAO/Perfis_de_desenvolvimento"
C = G / "Painel_do_CEO"
tk = lambda s: {
    w
    for w in unicodedata.normalize("NFD", s.lower())
    .encode("ascii", "ignore")
    .decode()
    .replace("-", " ")
    .split()
    if len(w) > 2 and w not in ("dos", "das", "de", "da", "do")
}
ad = G / "_adesoes.md"
ativos = []
for l in ad.read_text(encoding="utf-8").splitlines():
    c = [x.strip() for x in l.strip("|").split("|")]
    if (
        len(c) >= 5
        and c[0]
        and not c[0].startswith(("Nome", "---"))
        and c[2].lower().startswith("sim")
        and not c[4]
    ):
        ativos.append(c[0])
perfis = {}
for f in sorted(
    list(G.glob("Equipe */Perfil - *.md"))
    + list(G.glob("Perfil - *.md"))
    + list(G.glob("Dossies/Perfil - *.md")),
    key=lambda f: f.stat().st_mtime,
):
    n = re.sub(r" \(\d.*$", "", f.stem.replace("Perfil - ", ""))
    perfis[n] = f  # o mais novo fica


def sec(t, tit):
    m = re.search(r"^## " + tit + r"[^\n]*\n(.*?)(?=^## |\Z)", t, re.S | re.M)
    return m.group(1).strip() if m else ""


def bul(s):
    return [
        re.sub(r"\*\*(.+?)\*\*", r"\1", x[2:]).strip()
        for x in s.splitlines()
        if x.startswith("- ")
    ]


av = json.loads((C / "avaliacao.json").read_text(encoding="utf-8"))["pessoas"]
out = {}
for p in av:
    t = tk(p["completo"])
    pn = tk(p["completo"].split()[0])
    f = next(
        (
            perfis[n]
            for n in perfis
            if pn <= tk(n)
            and len(t & tk(n)) >= 2
            and any(pn <= tk(a) and len(tk(n) & tk(a)) >= 2 for a in ativos)
        ),
        None,
    )
    if not f:
        out[p["nome"]] = {
            "falta": "Sem mapa: falta o termo de adesão ou os dados de nascimento."
        }
        continue
    x = f.read_text(encoding="utf-8")
    m = sec(x, "Mapa")
    pos = [
        [a.strip(), b.strip()]
        for a, b in re.findall(r"^\|\s*([^|]+?)\s*\|\s*(\d+°[^|]+?)\s*\|", m, re.M)
    ]
    eq = re.search(r"Equilíbrio[^\n]*", m)
    asp = re.search(r"Aspectos[^\n]*", m)
    out[p["nome"]] = {
        "perfil": f.name,
        "posicoes": pos,
        "equilibrio": eq.group(0) if eq else "",
        "aspectos": asp.group(0) if asp else "",
        "leitura": bul(sec(x, "Leitura para a gestão")),
        "lidar": bul(sec(x, "Como lidar")),
    }
(C / "mapas.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
print(
    {
        k: (len(v.get("posicoes", [])) if "posicoes" in v else v["falta"])
        for k, v in out.items()
    }
)

# Papel de cada pessoa para a bonificação dos projetos (decisão do CEO, 14/12/2026):
# advogado R$ 500, colaborador R$ 200, estagiário R$ 100, pagos só na conclusão do projeto com o nível atingido.
# O papel sai da função registrada no encaixe; vai para fonte/papeis.json (sem dado sensível).
enc = {
    e["nome"]: e.get("funcao_atual", "")
    for e in json.loads((C / "encaixe.json").read_text(encoding="utf-8"))["pessoas"]
}
pap = {}
for p in av:
    t = tk(p["completo"])
    f = next((v for k, v in enc.items() if len(t & tk(k)) >= 2), "")
    fl = f.lower()
    pap[p["nome"]] = (
        "estagiario"
        if "estagi" in fl
        else "advogado"
        if "advogad" in fl
        else "colaborador"
    )
    pap[p["nome"] + "|setor"] = p["setor"]
(I / "fonte/papeis.json").write_text(
    json.dumps(
        {
            "gerado_em": __import__("datetime")
            .datetime.now()
            .isoformat(timespec="minutes"),
            "bonus": {"advogado": 500, "colaborador": 200, "estagiario": 100},
            "papel": {k: v for k, v in pap.items() if "|" not in k},
            "setor": {k.split("|")[0]: v for k, v in pap.items() if "|" in k},
        },
        ensure_ascii=False,
    ),
    encoding="utf-8",
)
print({k: v for k, v in pap.items() if "|" not in k})
