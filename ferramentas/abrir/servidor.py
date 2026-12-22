#!/usr/bin/env python3
"""Abre o Portal MA neste Mac (http://127.0.0.1:8799) e recebe a gravação das reuniões.
Só atende este computador: escuta em 127.0.0.1 e recusa pedido vindo de outro endereço ou site."""

import http.server, os, re, shutil, sys, datetime, webbrowser, socket, json, subprocess, unicodedata
from pathlib import Path
from urllib.parse import urlparse, parse_qs, unquote

PORTA = int(os.environ.get("PORTA", "8799"))
HOSTS = {f"127.0.0.1:{PORTA}", f"localhost:{PORTA}"}
I = Path(__file__).resolve().parent.parent.parent
PUB = I / "publicar"
RAIZ = Path(
    os.environ.get("MA_RAIZ") or I.parent.parent.parent
)  # Meu Drive (MA_RAIZ aponta uma árvore de teste)
GRAV = Path(
    os.environ.get("GRAV")
    or RAIZ / "ESCRITORIO MAXIMILIANO ATAIDE/05_GESTAO/Atas_de_reuniao/_gravacoes"
)
GES = RAIZ / "ESCRITORIO MAXIMILIANO ATAIDE/05_GESTAO"
CEO = (
    GES / "Perfis_de_desenvolvimento/Painel_do_CEO"
)  # só o CEO: nunca copiar para publicar/
MAPAS = GES / "Perfis_de_desenvolvimento"
FOTOS = Path(os.environ.get("FOTOS") or GES / "Fotos_da_equipe")
IMG = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}
TMP = Path(os.environ.get("GRAVTMP") or Path.home() / ".mataide-gravacoes")
DEC = Path(
    os.environ.get("DEC") or Path.home() / ".mataide-decisoes"
)  # decisões do CEO: só neste Mac, fora do Drive
PZ = RAIZ / "ESCRITORIO MAXIMILIANO ATAIDE/02_PRAZOS_E_PROTOCOLO"  # peças: só leitura
REC = Path(os.environ.get("REC") or GES / "Recados_do_CEO")  # áudios das delegações
BAN = Path(
    os.environ.get("BAN") or GES / "Portal_MA_bancos"
)  # v1.0 (14/12/2026): projetos, parceiros, compliance, check-ins e problemas
BANCOS = ("projetos", "parceiros", "compliance", "checkins", "problemas")
# ---------- login (17/12/2026): e-mail + nascimento no 1º acesso, troca obrigatória, sessão por cookie (ver acessos.py) ----------
sys.path.insert(0, str(Path(__file__).resolve().parent))
import acessos

USU = acessos.Banco(
    os.environ.get("MA_USUARIOS") or BAN / "usuarios.json"
)  # nunca servido por rota
ENTRAR = Path(__file__).resolve().parent / "entrar.html"
SO_CEO = {
    "/privado/" + n + ".json"
    for n in (
        "pessoas",
        "mapas",
        "ceo",
        "equipe",
        "avaliacao",
        "acordos",
        "receita",
        "perfil",
        "encaixe",
        "estrategia-sindical",
        "decisoes",
    )
}
SO_CEO_POST = {"/decisao", "/executar", "/mapa", "/recado"}
# ---------- final (17/12/2026): painel de prazos, Plano 2027, Conferido e Registrar protocolo ----------
REL = Path(
    os.environ.get("REL") or GES / "Relatorios_gerais"
)  # painel-prazos.json e plano2027.json (gerados em ferramentas/prazos e ferramentas/plano2027)
PRAZOS_PERFIS = {
    "ceo",
    "coord",
    "ctr",
    "lider",
    "adv",
}  # painel de prazos (tem cliente e processo; nunca R$)
PLANO_PERFIS = {
    "ceo",
    "coord",
    "ctr",
    "cfin",
    "ccom",
    "cmkt",
    "lider",
}  # Plano 2027: CEO vê tudo; os demais só as metas, sem R$


def eh_ctr(u):
    return (
        u.get("perfil") in ("ctr", "coord", "ceo")
        or "controladoria" in str(u.get("setor") or "").lower()
    )


def sem_rs(o):
    """Tira qualquer texto com R$ (segunda trava: o gerador já separa)."""
    if isinstance(o, dict):
        return {
            k: sem_rs(v) for k, v in o.items() if not (isinstance(v, str) and "R$" in v)
        }
    if isinstance(o, list):
        return [sem_rs(v) for v in o if not (isinstance(v, str) and "R$" in v)]
    return o


def tk_de(s):
    for c in (s.headers.get("Cookie") or "").split(";"):
        k, _, v = c.strip().partition("=")
        if k == acessos.COOKIE:
            return v
    return ""


def apelido(u):
    """Nome curto do quadro (o 'Quem é você' antigo) que corresponde à pessoa logada."""
    tk = lambda n: (
        {
            re.sub(r"(.)\1", r"\1", w)
            for w in re.findall(
                r"[a-z]+",
                "".join(
                    c
                    for c in unicodedata.normalize("NFD", n.lower())
                    if not unicodedata.combining(c)
                ),
            )
        }
        - {"de", "da", "do", "dos", "dr", "e"}
    )
    if u.get("perfil") == "ceo":
        return "Dr. Maximiliano"
    if u.get("perfil") == "cfin" and "lucas" in tk(u["nome"]):
        return "Lucas (Financeiro)"
    try:
        Q = json.loads((PUB / "quadro.json").read_text(encoding="utf-8"))
        N = {
            n.strip()
            for S in Q["setores"].values()
            for l in S["linhas"]
            for n in str(l[5] or "").split(",")
            if n.strip()
        }
    except (OSError, ValueError, KeyError):
        N = set()
    c = [n for n in N if tk(n) and tk(n) <= tk(u["nome"]) and "(" not in n]
    return max(c, key=lambda n: len(tk(n))) if c else u["nome"].split()[0]


def sessao_js(u):
    d = {
        "nome": u["nome"],
        "email": u["email"],
        "perfil": u["perfil"],
        "perfil_nome": acessos.PERFIS.get(u["perfil"], u["perfil"]),
        "ceo": u["perfil"] == "ceo",
        "acessos": bool(u.get("acessos")),
        "apelido": apelido(u),
        "controladoria": eh_ctr(u),
        "prazos": u["perfil"] in PRAZOS_PERFIS,
        "plano": u["perfil"] in PLANO_PERFIS,
    }
    j = json.dumps(d, ensure_ascii=False).replace("<", "\\u003c")
    return (
        "<script>window.SESSAO="
        + j
        + ";(function(){try{var L=localStorage,S=window.SESSAO;"
        "if(!S.ceo||L.getItem('sessao_de')!==S.email){L.setItem('perfil',S.perfil);L.setItem('pessoa',JSON.stringify(S.apelido));L.removeItem('menu_aberto')}"
        "L.setItem('sessao_de',S.email)}catch(e){}})();</script>\n"
    ).encode("utf-8")


_LOGO = {}


def logo():
    if "b" not in _LOGO:
        m = re.search(
            rb'class="brandimg big"[^>]*src="data:image/png;base64,([A-Za-z0-9+/=]+)"',
            (PUB / "index.html").read_bytes(),
        )
        import base64

        _LOGO["b"] = base64.b64decode(m.group(1)) if m else b""
    return _LOGO["b"]


def banco(n):
    f = BAN / f"{n}.json"
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def gravar_banco(n, L):
    BAN.mkdir(exist_ok=True)
    t = BAN / f"{n}.tmp"
    t.write_text(json.dumps(L, ensure_ascii=False, indent=1), encoding="utf-8")
    t.replace(BAN / f"{n}.json")


def pecas(num):
    L = []
    if not re.fullmatch(r"\d{7}-\d{2}", num):
        return L
    for r, ds, fs in os.walk(PZ):
        ds[:] = [d for d in ds if not d.startswith(("_", "."))]
        for n in fs:
            f = Path(r) / n
            rel = str(f.relative_to(PZ))
            if (
                f.suffix.lower() in (".docx", ".pdf")
                and not n.startswith(("~", ".", "PARECER DE REVIS"))
                and num in rel
                and not rel.startswith("Paineis")
            ):
                L.append((f.stat().st_mtime, rel))
    o = []
    for t, rel in sorted(L, reverse=True)[:6]:
        x = subprocess.run(
            ["xattr", "-p", "com.google.drivefs.item-id#S", str(PZ / rel)],
            capture_output=True,
            text=True,
        ).stdout.strip()
        o.append(
            {
                "nome": Path(rel).stem,
                "rel": rel,
                "pasta": rel.split("/")[0].replace("_", " "),
                "quando": f"{datetime.datetime.fromtimestamp(t):%d/%m %Hh%M}",
                "link": f"https://drive.google.com/open?id={x}"
                if re.fullmatch(r"[\w-]{20,}", x)
                else "",
            }
        )
    return o


def peca(rel):
    f = (PZ / rel).resolve()
    return (
        f
        if PZ.resolve() in f.parents
        and f.suffix.lower() in (".docx", ".pdf")
        and f.is_file()
        else None
    )


def decisoes():
    d = {}
    for nome in ("fila.jsonl", "resultado.jsonl"):
        f = DEC / nome
        for l in f.read_text(encoding="utf-8").splitlines() if f.exists() else []:
            try:
                x = json.loads(l)
            except ValueError:
                continue
            if nome[0] == "f":
                d[x["id"]] = dict(
                    x, estado="cancelado" if x.get("cancelar") else "enviado"
                )
            elif (
                x.get("id") in d
                and x.get("n") == d[x["id"]]["n"]
                and d[x["id"]]["estado"] != "cancelado"
            ):
                d[x["id"]].update(
                    estado=x.get("estado"),
                    resultado=x.get("resultado", ""),
                    feito_em=x.get("quando", ""),
                )
    return {k: v for k, v in d.items() if v["estado"] != "cancelado"}


# ---------- v2 (16/12/2026): esteira de peças (lista ao vivo, Abrir no Word, Salvar revisão com trava, Devolver) ----------
# Regras: só caminhos dentro de 02_PRAZOS_E_PROTOCOLO, nas 4 pastas da esteira; cria cópia nova, nunca sobrescreve,
# nunca renomeia, move ou apaga (quem move é o giro das 23h do Guardião). Registra quem, quando e o quê em Portal_MA_bancos.
import zipfile, hashlib, threading, time, html as _html

ETAPAS = {
    "Em_confeccao": "rev1",
    "Conferencia_do_dia": "rev2",
    "Devolvido_para_correcao": "devolvida",
    "Para_protocolar": "protocolar",
}
SENIOR = {"adv", "lider", "coord", "ctr", "ceo"}
JURIDICO = SENIOR | {"est"}
TIPOS_P = ("Prazos", "Iniciais")
MODAIS = ("Coletivas", "Individuais")
RADRE = re.compile(r"(?<!\d)(\d{7}-\d{2})(?![\d.])")
SUFX = re.compile(r"(?:[\s._-]+(?:rev\.?\s*[_-]?\s*2|rev|dev|docx?))+[\s._-]*$", re.I)
RANK = {"ia": 0, "rev": 1, "dev": 2, "devrev": 3, "rev2": 4}
SUFIXO = {"rev": "_rev", "dev": "_dev", "devrev": "_dev_rev", "rev2": "_rev2"}
TRAVA = threading.Lock()
_CE = {"t": 0, "d": None}


def quebra(stem):
    """'X_dev_rev' -> ('X','devrev'); 'X.docx - rev.' -> ('X','rev'); sem sufixo -> ('X','ia')."""
    m = SUFX.search(stem)
    rz = stem[: m.start()] if m else stem
    t = (
        [
            re.sub(r"[\s._-]", "", x).lower()
            for x in re.findall(r"rev\.?\s*[_-]?\s*2|rev|dev", m.group(0), re.I)
        ]
        if m
        else []
    )
    if not t:
        return rz.strip(), "ia"
    v = (
        "rev2"
        if t[-1] == "rev2"
        else "dev"
        if t[-1] == "dev"
        else ("devrev" if "dev" in t else "rev")
    )
    return rz.strip(), v


def chave(rz):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", rz)).upper()


def partes_rel(ps):
    """Pastas depois da etapa -> (setor, tipo, modalidade, pessoa)."""
    if not ps:
        return None, None, None, None
    s = ps[0]
    i = 1
    t = m = None
    if s != "Iniciais" and len(ps) > 1 and ps[1] in TIPOS_P:
        t = ps[1]
        i = 2
    if s == "Execucoes" and t == "Iniciais" and len(ps) > 2 and ps[2] in MODAIS:
        m = ps[2]
        i = 3
    pe = ps[i] if len(ps) > i else None
    if pe and (RADRE.search(pe) or re.search(r"\d", pe) or " x " in pe.lower()):
        pe = None
    return s, t, m, pe


def seguro(rel, arquivo=True):
    """Caminho relativo a 02_PRAZOS_E_PROTOCOLO, dentro de uma das 4 pastas da esteira. Nada de '..' nem caminho absoluto."""
    if (
        not isinstance(rel, str)
        or not rel
        or len(rel) > 900
        or "\x00" in rel
        or "\\" in rel
        or rel.startswith(("/", "~"))
    ):
        return None
    ps = Path(rel).parts
    if ".." in ps or "." in ps or ps[0] not in ETAPAS:
        return None
    f = (PZ / rel).resolve()
    b = PZ.resolve()
    if b not in f.parents:
        return None
    if arquivo and (
        f.suffix.lower() != ".docx" or not f.is_file() or f.name.startswith(("~", "."))
    ):
        return None
    return f


def b_ler(n):
    f = BAN / f"{n}.json"
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def b_somar(n, reg):
    with TRAVA:
        L = b_ler(n)
        L.append(reg)
        gravar_banco(n, L)


def devolucoes_por_raiz():
    d = {}
    for x in b_ler("devolucoes"):
        if isinstance(x, dict) and x.get("arquivo"):
            d[chave(quebra(Path(x["arquivo"]).stem)[0])] = x
    return d


def ultimo_por_raiz(n):
    d = {}
    for x in b_ler(n):
        if isinstance(x, dict) and x.get("raiz"):
            d[chave(x["raiz"])] = x
    return d


def situacao_portal():
    """Último registro de cada cópia feita pelo portal: aberta (sem Salvar revisão), barrada (trava) ou ok."""
    d = {}
    for x in b_ler("esteira"):
        if isinstance(x, dict) and x.get("arquivo"):
            d[unicodedata.normalize("NFC", x["arquivo"])] = {
                "criou": "aberta",
                "bloqueou": "barrada",
            }.get(x.get("acao"), "ok")
    return d


def detalhes_portal():
    """Metadados do último evento de cada cópia aberta sem salvar ou barrada pela trava."""
    d = {}
    agora = datetime.datetime.now()
    for x in b_ler("esteira"):
        if not (isinstance(x, dict) and x.get("arquivo")):
            continue
        arq = unicodedata.normalize("NFC", x["arquivo"])
        st = {"criou": "aberta", "bloqueou": "barrada"}.get(x.get("acao"), "ok")
        if st == "ok":
            d.pop(arq, None)
            continue
        horas = None
        try:
            horas = max(
                0,
                int(
                    (
                        agora
                        - datetime.datetime.fromisoformat(
                            str(x.get("quando") or "")[:16]
                        )
                    ).total_seconds()
                    // 3600
                ),
            )
        except ValueError:
            pass
        d[arq] = {
            "status": st,
            "arquivo": arq,
            "sufixo": x.get("sufixo") or "",
            "quem": x.get("quem") or "",
            "quando": x.get("quando") or "",
            "horas": horas,
            "erros": list(x.get("erros") or []),
        }
    return d


def esteira(forcar=False):
    if not forcar and _CE["d"] is not None and time.time() - _CE["t"] < 20:
        return _CE["d"]
    G = {}
    PDF = {}
    pessoas = set()
    b = PZ.resolve()
    for et in ETAPAS:
        for r, ds, fs in os.walk(b / et):
            ds[:] = [d for d in ds if not d.startswith((".", "~")) and d != "_trabalho"]
            rp = Path(r).relative_to(b).parts
            if et == "Em_confeccao":
                pe = partes_rel(list(rp[1:]))[3]
                if pe and not pe.startswith("_"):
                    pessoas.add(unicodedata.normalize("NFC", pe))
            for n in fs:
                if (
                    n.lower().endswith(".pdf")
                    and not n.startswith(("~", "."))
                    and not n.upper().startswith("PARECER")
                ):
                    rz2, v2 = quebra(n[:-4])
                    PDF.setdefault((r, chave(rz2)), {})[v2] = unicodedata.normalize(
                        "NFC", n
                    )
                    continue
                if (
                    n.startswith(("~", "."))
                    or not n.lower().endswith(".docx")
                    or n.upper().startswith("PARECER")
                ):
                    continue
                rz, v = quebra(n[:-5])
                k = (r, chave(rz))
                g = G.setdefault(
                    k,
                    {
                        "etapa": ETAPAS[et],
                        "pasta": unicodedata.normalize("NFC", "/".join(rp)),
                        "raiz": rz,
                        "versoes": [],
                    },
                )
                try:
                    mt = os.path.getmtime(os.path.join(r, n))
                except OSError:
                    continue
                if RANK[v] == 0:
                    g["raiz"] = rz
                g["versoes"].append(
                    {
                        "v": v,
                        "arquivo": unicodedata.normalize("NFC", n),
                        "quando": f"{datetime.datetime.fromtimestamp(mt):%Y-%m-%dT%H:%M}",
                    }
                )
    DV = devolucoes_por_raiz()
    SP = situacao_portal()
    DP = detalhes_portal()
    P = []
    CF = ultimo_por_raiz("conferencias")
    PT = ultimo_por_raiz("protocolos")
    for (r, k), g in G.items():
        V = sorted(g["versoes"], key=lambda x: (RANK[x["v"]], x["quando"]))
        top = V[-1]
        tem = {x["v"] for x in V}
        ps = g["pasta"].split("/")
        s, t, m, pe = partes_rel(ps[1:])
        nomes = [g["raiz"]] + ps[::-1]
        rad = next((RADRE.search(x).group(1) for x in nomes if RADRE.search(x)), "")
        seg = [x.strip() for x in re.split(r"\s+-\s+", g["raiz"])]
        cx = next((x for x in seg if re.search(r"\s[xX×]\s", x)), "")
        if not cx:
            cx = next(
                (
                    x2.strip()
                    for x in ps[::-1]
                    for x2 in re.split(r"\s+-\s+", x)
                    if re.search(r"\s[xX×]\s", x2)
                ),
                "",
            )
        et = g["etapa"]
        if et == "rev1":
            est = (
                "2ª revisão salva: vai ao protocolo às 23h"
                if "rev2" in tem
                else "1ª revisão salva: vai à conferência às 23h"
                if "rev" in tem
                else "aguarda a 1ª revisão"
            )
        elif et == "rev2":
            est = (
                "validada: vai ao protocolo às 23h"
                if "rev2" in tem
                else "devolvida: vai para correção às 23h"
                if top["v"] == "dev"
                else "aguarda a 2ª revisão"
            )
        elif et == "devolvida":
            est = (
                "validada: vai ao protocolo às 23h"
                if "rev2" in tem
                else "corrigida: volta à conferência às 23h"
                if "devrev" in tem
                else "aguarda correção"
            )
        else:
            est = "aguarda protocolo"
        sp = SP.get(top["arquivo"])
        if et != "protocolar" and sp == "aberta":
            est = f"{SUFIXO.get(top['v'], '')} aberta no Word: falta Salvar revisão"
        elif et != "protocolar" and sp == "barrada":
            est = f"{SUFIXO.get(top['v'], '')} barrada pela trava: corrigir e Salvar revisão"
        dv = DV.get(k)
        pend = None
        if et != "protocolar":
            arq_rev2 = next((x["arquivo"] for x in V[::-1] if x["v"] == "rev2"), "")
            pend = DP.get(arq_rev2) or DP.get(top["arquivo"])
        P.append(
            {
                "pendencia": pend,
                "etapa": et,
                "estado": est,
                "peca": seg[0] if len(seg) > 1 else "",
                "raiz": g["raiz"],
                "processo": rad,
                "partes": cx,
                "setor": s or "",
                "tipo": t or "",
                "modalidade": m or "",
                "pessoa": pe or (dv or {}).get("pessoa", ""),
                "pasta": g["pasta"],
                "rel": g["pasta"] + "/" + top["arquivo"],
                "atual": top["v"],
                "versoes": V,
                "quando": top["quando"],
                "motivo": (dv or {}).get("motivo", "")
                if et in ("devolvida", "rev2")
                else "",
                "rev2": next(
                    (
                        g["pasta"] + "/" + x["arquivo"]
                        for x in V[::-1]
                        if x["v"] == "rev2"
                    ),
                    "",
                ),
                "pdfs": [
                    {"v": v, "rel": g["pasta"] + "/" + n}
                    for v, n in sorted(
                        (PDF.get((r, k)) or {}).items(), key=lambda a: RANK.get(a[0], 0)
                    )
                ],
                "conferido": {
                    a: CF[k][a] for a in ("quem", "quando", "obs") if a in CF[k]
                }
                if k in CF
                else None,
                "protocolo": {
                    a: PT[k][a]
                    for a in ("quem", "quando", "data_protocolo", "numero", "obs")
                    if a in PT[k]
                }
                if k in PT
                else None,
            }
        )
    P.sort(key=lambda x: x["quando"], reverse=True)
    alertas = [
        {
            "raiz": x["raiz"],
            "processo": x["processo"],
            "etapa": x["etapa"],
            "rel": x["rel"],
            **x["pendencia"],
        }
        for x in P
        if x.get("pendencia")
    ]
    alertas.sort(
        key=lambda a: (
            0 if a.get("sufixo") == "_rev2" else 1,
            -(a.get("horas") or 0),
            a.get("quando") or "",
        )
    )
    _CE.update(
        t=time.time(),
        d={
            "gerado_em": f"{datetime.datetime.now():%Y-%m-%dT%H:%M}",
            "pecas": P,
            "pessoas": sorted(pessoas, key=str.lower),
            "alertas": alertas,
        },
    )
    return _CE["d"]


def grupo(f):
    """Versões da mesma peça na mesma pasta: {v: Path}."""
    rz, _ = quebra(f.stem)
    k = chave(rz)
    o = {}
    for x in f.parent.iterdir():
        if x.suffix.lower() == ".docx" and not x.name.startswith(("~", ".")):
            r2, v2 = quebra(x.stem)
            if chave(r2) == k and (
                v2 not in o or x.stat().st_mtime > o[v2].stat().st_mtime
            ):
                o[v2] = x
    base = o.get("ia") or min(o.values(), key=lambda x: RANK[quebra(x.stem)[1]])
    return quebra(base.stem)[0], o


def alvo(f, perfil):
    """Qual cópia o perfil salva: (sufixo, origem) ou (None, frase de erro)."""
    et = ETAPAS[f.relative_to(PZ.resolve()).parts[0]]
    rz, o = grupo(f)
    top = max(o, key=lambda v: RANK[v])
    sen = perfil in SENIOR
    if perfil not in JURIDICO:
        return None, "Seu perfil não revisa peças.", rz, o
    if et == "protocolar":
        return None, "Esta peça já está pronta para protocolo. Use Ver.", rz, o
    if et == "rev2" and not sen:
        return None, "Estagiário faz só a 1ª revisão e as correções devolvidas.", rz, o
    if "rev2" in o:
        return (
            ("rev2", None, rz, o)
            if sen
            else (None, "Esta peça já tem a 2ª revisão (_rev2).", rz, o)
        )
    if et == "rev1":
        if sen:
            return "rev2", None, rz, o
        return "rev", None, rz, o
    if et == "rev2":
        if not sen:
            return (
                None,
                "Estagiário faz só a 1ª revisão e as correções devolvidas.",
                rz,
                o,
            )
        if top == "dev":
            return None, "Esta peça foi devolvida. Às 23h ela vai para correção.", rz, o
        return "rev2", None, rz, o
    if "devrev" in o and sen:
        return "rev2", None, rz, o
    if "devrev" in o:
        return "devrev", None, rz, o
    return "devrev", None, rz, o


def abrir_word(f):
    if os.environ.get("ESTEIRA_SEM_WORD"):
        return True
    r = subprocess.run(["open", "-a", "Microsoft Word", str(f)], capture_output=True)
    if r.returncode:
        r = subprocess.run(["open", str(f)], capture_output=True)
    return r.returncode == 0


def copia(o, rz, v):
    """Cria <raiz><sufixo>.docx a partir da versão mais adiantada abaixo dela. Nunca sobrescreve."""
    if v in o:
        return o[v], False
    src = max(
        (x for k, x in o.items() if k != "rev2" and (v == "dev" or RANK[k] < RANK[v])),
        key=lambda x: RANK[quebra(x.stem)[1]],
    )
    d = src.parent / f"{rz}{SUFIXO[v]}.docx"
    with open(src, "rb") as a, open(d, "xb") as b:
        shutil.copyfileobj(a, b)
    return d, True


def h(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def texto_docx(xml):
    ps = re.findall(r"<w:p[ >].*?</w:p>", xml, re.S)
    return [
        _html.unescape("".join(re.findall(r"<w:t(?:\s[^>]*)?>([^<]*)</w:t>", p)))
        for p in ps
    ]


def vermelho(c):
    try:
        r, g, b = int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    except ValueError:
        return False
    return r >= 0xA0 and g < 0x70 and b < 0x70


def trava(f):
    """Trava ao validar (_rev2): só forma. Devolve frases simples; lista vazia = passou."""
    E = []
    if not RADRE.search(f.stem):
        E.append(
            "O nome do arquivo não tem o número do processo (0000000-00). Peça ao responsável para acertar o nome."
        )
    try:
        z = zipfile.ZipFile(f)
        N = z.namelist()
        doc = z.read("word/document.xml").decode("utf-8", "replace")
        notas = "".join(
            z.read(n).decode("utf-8", "replace")
            for n in N
            if n in ("word/footnotes.xml", "word/endnotes.xml")
        )
        com = (
            z.read("word/comments.xml").decode("utf-8", "replace")
            if "word/comments.xml" in N
            else ""
        )
    except (zipfile.BadZipFile, KeyError, OSError):
        return ["Não consegui ler a peça. Salve de novo no Word, em formato .docx."]
    ver = []
    for run in re.findall(r"<w:r(?:\s[^>]*)?>.*?</w:r>", doc, re.S):
        pr = re.search(r"<w:rPr>(.*?)</w:rPr>", run, re.S)
        tx = "".join(re.findall(r"<w:t(?:\s[^>]*)?>([^<]*)</w:t>", run))
        if (
            pr
            and tx.strip()
            and (
                any(
                    vermelho(c)
                    for c in re.findall(
                        r'<w:color w:val="([0-9A-Fa-f]{6})"', pr.group(1)
                    )
                )
                or re.search(r'<w:highlight w:val="(red|darkRed)"', pr.group(1))
            )
        ):
            ver.append(_html.unescape(tx.strip()))
    if ver:
        E.append(
            f'Tem texto em vermelho na peça (ex.: "{ver[0][:60]}"). Tire o vermelho e salve de novo.'
        )
    T = "\n".join(texto_docx(doc) + texto_docx(notas))
    if re.search(r"\[\s*CONFERIR", T, re.I):
        E.append("Ainda tem [CONFERIR] na peça. Resolva e apague a marca.")
    if re.search(r"<w:comment\s", com) or "<w:commentReference" in doc:
        E.append(
            "A peça tem comentários do Word. Apague os comentários e salve de novo."
        )
    m = re.search(r".{0,30}\bIA\b.{0,30}", T) or re.search(
        r".{0,30}(\bclaude\b|intelig[eê]ncia\s+artificial).{0,30}", T, re.I
    )
    if m:
        E.append(
            f'A peça fala em IA, Claude ou inteligência artificial (trecho: "{m.group(0).strip()}"). Tire a menção.'
        )
    return E


def corpo(s, n):
    if not 0 < n <= 20000:
        return None
    try:
        j = json.loads(s.rfile.read(n))
        return j if isinstance(j, dict) else None
    except ValueError:
        return None


def quem_de(j):
    return str(j.get("quem") or "")[:60].strip() or "sem nome", str(
        j.get("perfil") or ""
    )[:10]


def rota_esteira(s, path, n, usr):
    j = corpo(s, n)
    if j is None:
        return s.resp(400, {"erro": "pedido inválido"})
    f = seguro(j.get("rel"))
    if not f:
        return s.resp(404, {"erro": "peça não encontrada na esteira"})
    quem, perfil = usr["nome"], usr["perfil"]
    agora = f"{datetime.datetime.now():%Y-%m-%dT%H:%M}"
    pz = PZ.resolve()
    relp = lambda x: unicodedata.normalize("NFC", str(x.relative_to(pz)))
    if path == "/esteira/abrir":
        v, erro, rz, o = alvo(f, perfil)
        if not v:
            return s.resp(409, {"erro": erro})
        try:
            d, nova = copia(o, rz, v)
        except FileExistsError:
            d, nova = f.parent / f"{rz}{SUFIXO[v]}.docx", False
        except OSError as e:
            return s.resp(500, {"erro": f"não consegui criar a cópia ({e.strerror})"})
        if nova:
            b_somar(
                "esteira",
                {
                    "acao": "criou",
                    "arquivo": unicodedata.normalize("NFC", d.name),
                    "pasta": relp(d.parent),
                    "sufixo": SUFIXO[v],
                    "de": unicodedata.normalize(
                        "NFC",
                        max(o.values(), key=lambda x: RANK[quebra(x.stem)[1]]).name,
                    ),
                    "quem": quem,
                    "perfil": perfil,
                    "quando": agora,
                    "hash": h(d),
                },
            )
        ok = abrir_word(d)
        _CE["t"] = 0
        return s.resp(
            200,
            {
                "ok": True,
                "arquivo": d.name,
                "rel": relp(d),
                "sufixo": SUFIXO[v],
                "nova": nova,
                "word": ok,
                "msg": (
                    f"Criei {d.name} e abri no Word."
                    if nova
                    else f"A cópia {d.name} já existia. Abri a existente."
                )
                + " Revise, salve no Word (Cmd+S) e volte aqui para apertar Salvar revisão.",
            },
        )
    if path == "/esteira/salvar":
        v, erro, rz, o = alvo(f, perfil)
        if not v:
            return s.resp(409, {"erro": erro})
        d = o.get(v)
        if not d:
            return s.resp(
                409,
                {
                    "erro": "Ainda não há cópia de revisão. Aperte Abrir no Word primeiro."
                },
            )
        hd = h(d)
        if any(h(x) == hd for k, x in o.items() if k != v):
            return s.resp(
                409,
                {
                    "erro": f"A cópia {d.name} ainda está igual à anterior. Revise no Word, salve (Cmd+S) e aperte de novo."
                },
            )
        E = trava(d) if v == "rev2" else []
        reg = {
            "arquivo": unicodedata.normalize("NFC", d.name),
            "pasta": relp(d.parent),
            "sufixo": SUFIXO[v],
            "quem": quem,
            "perfil": perfil,
            "quando": agora,
            "hash": hd,
        }
        if E:
            b_somar("esteira", dict(reg, acao="bloqueou", erros=E))
            return s.resp(422, {"erro": "A trava não deixou validar.", "erros": E})
        b_somar("esteira", dict(reg, acao="salvou"))
        _CE["t"] = 0
        para = {
            "rev": "à conferência do dia",
            "devrev": "de volta à conferência",
            "rev2": "para protocolar",
        }[v]
        return s.resp(
            200,
            {
                "ok": True,
                "arquivo": d.name,
                "msg": f"Revisão salva: {d.name}, em {relp(d.parent)}. Às 23h o Guardião leva {para}.",
            },
        )
    if path == "/esteira/devolver":
        if perfil not in SENIOR:
            return s.resp(
                403,
                {
                    "erro": "Só advogado, líder, coordenador ou CEO devolve para correção."
                },
            )
        if f.relative_to(pz).parts[0] != "Conferencia_do_dia":
            return s.resp(
                409,
                {
                    "erro": "Devolver para correção vale para peça na conferência (2ª revisão)."
                },
            )
        pe = unicodedata.normalize("NFC", str(j.get("pessoa") or "").strip())
        mo = re.sub(r"\s+", " ", str(j.get("motivo") or "")).strip()[:300]
        if pe not in esteira()["pessoas"]:
            return s.resp(400, {"erro": "Escolha a pessoa que vai corrigir."})
        if not mo:
            return s.resp(400, {"erro": "Escreva o motivo em uma linha."})
        rz, o = grupo(f)
        if "rev2" in o and situacao_portal().get(
            unicodedata.normalize("NFC", o["rev2"].name)
        ) not in ("aberta", "barrada"):
            return s.resp(
                409,
                {"erro": "Esta peça já foi validada (_rev2). Não dá para devolver."},
            )
        try:
            d, nova = copia(o, rz, "dev")
        except FileExistsError:
            d, nova = f.parent / f"{rz}_dev.docx", False
        except OSError as e:
            return s.resp(500, {"erro": f"não consegui criar a cópia ({e.strerror})"})
        reg = {
            "arquivo": unicodedata.normalize("NFC", d.name),
            "pasta": relp(d.parent),
            "pessoa": pe,
            "motivo": mo,
            "quem": quem,
            "quando": agora,
        }
        b_somar("devolucoes", reg)
        b_somar(
            "esteira",
            dict(reg, acao="devolveu", sufixo="_dev", perfil=perfil, nova=nova),
        )
        ok = abrir_word(d)
        _CE["t"] = 0
        return s.resp(
            200,
            {
                "ok": True,
                "arquivo": d.name,
                "word": ok,
                "msg": f"{'Criei' if nova else 'Já existia'} {d.name} e abri no Word para você marcar. Às 23h vai para {pe} corrigir.",
            },
        )
    if path in ("/esteira/conferido", "/esteira/protocolo"):
        et = f.relative_to(pz).parts[0]
        rz, o = grupo(f)
        obs = re.sub(r"\s+", " ", str(j.get("obs") or "")).strip()[:300]
        base = {
            "raiz": unicodedata.normalize("NFC", rz),
            "pasta": relp(f.parent),
            "processo": (RADRE.search(rz) or RADRE.search(relp(f.parent)) or [""])[0]
            if (RADRE.search(rz) or RADRE.search(relp(f.parent)))
            else "",
            "quem": quem,
            "perfil": perfil,
            "quando": agora,
            "obs": obs,
        }
        if path == "/esteira/conferido":
            if not eh_ctr(usr):
                return s.resp(
                    403,
                    {
                        "erro": "Só a Controladoria (Lara ou Alice), o coordenador ou o CEO marca Conferido."
                    },
                )
            if et not in ("Conferencia_do_dia", "Para_protocolar"):
                return s.resp(
                    409,
                    {
                        "erro": "Conferido vale para peça na conferência ou na fila de protocolo."
                    },
                )
            if "rev2" not in o:
                return s.resp(
                    409,
                    {
                        "erro": "Ainda não há _rev2 desta peça. A conferência é feita sobre o _rev2."
                    },
                )
            a = ultimo_por_raiz("conferencias").get(chave(rz))
            if (
                a
                and a.get("arquivo") == unicodedata.normalize("NFC", o["rev2"].name)
                and a.get("hash") == h(o["rev2"])
            ):
                return s.resp(
                    409,
                    {
                        "erro": f"Já conferida por {a.get('quem')} em {a.get('quando', '').replace('T', ' ')}."
                    },
                )
            E = trava(o["rev2"])
            if E:
                return s.resp(
                    422,
                    {
                        "erro": "A trava achou problema no _rev2. Devolva com motivo ou peça a correção.",
                        "erros": E,
                    },
                )
            b_somar(
                "conferencias",
                dict(
                    base,
                    arquivo=unicodedata.normalize("NFC", o["rev2"].name),
                    hash=h(o["rev2"]),
                ),
            )
            _CE["t"] = 0
            return s.resp(
                200,
                {
                    "ok": True,
                    "msg": f"Conferido registrado: {o['rev2'].name}, por {quem}. A baixa do card continua no Juridiq, por pessoa.",
                },
            )
        if perfil not in SENIOR and not eh_ctr(usr):
            return s.resp(
                403,
                {
                    "erro": "Só quem protocola (advogado, líder, Controladoria, coordenador ou CEO) registra o protocolo."
                },
            )
        if et != "Para_protocolar":
            return s.resp(
                409, {"erro": "Registrar protocolo vale para peça em Para_protocolar."}
            )
        dp = str(j.get("data") or "")[:10] or f"{datetime.date.today():%Y-%m-%d}"
        try:
            dd = datetime.date.fromisoformat(dp)
        except ValueError:
            return s.resp(400, {"erro": "Data do protocolo inválida."})
        if dd > datetime.date.today() or (datetime.date.today() - dd).days > 60:
            return s.resp(
                400,
                {
                    "erro": "A data do protocolo precisa ser de hoje ou dos últimos 60 dias."
                },
            )
        num = re.sub(r"[^\w ./:-]", "", str(j.get("numero") or ""))[:60].strip()
        a = ultimo_por_raiz("protocolos").get(chave(rz))
        if a and a.get("pasta") == base["pasta"]:
            return s.resp(
                409,
                {
                    "erro": f"Protocolo já registrado por {a.get('quem')} em {a.get('quando', '').replace('T', ' ')}."
                },
            )
        top = max(o.values(), key=lambda x: RANK[quebra(x.stem)[1]])
        b_somar(
            "protocolos",
            dict(
                base,
                arquivo=unicodedata.normalize("NFC", top.name),
                data_protocolo=dp,
                numero=num,
            ),
        )
        _CE["t"] = 0
        return s.resp(
            200,
            {
                "ok": True,
                "msg": f"Protocolo registrado no portal ({dp.split('-')[2]}/{dp.split('-')[1]}), por {quem}. Falta anexar o comprovante e dar baixa no card PROT do Juridiq.",
            },
        )
    return s.resp(404, {"erro": "rota desconhecida"})


PRE = b'<!DOCTYPE html>\n<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n'


def guardar(parte, nome):
    GRAV.mkdir(parents=True, exist_ok=True)
    d = GRAV / nome
    n = 2
    while d.exists():
        d = GRAV / f"{Path(nome).stem} ({n}){Path(nome).suffix}"
        n += 1
    shutil.copyfile(parte, d)
    if d.stat().st_size == parte.stat().st_size:
        parte.rename(parte.with_suffix(".salvo"))
    return d.name


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a, **k):
        super().__init__(*a, directory=str(PUB), **k)

    def log_message(s, *a):
        pass

    def end_headers(s):
        s.send_header("Cache-Control", "no-store")
        s.send_header("X-Frame-Options", "DENY")
        super().end_headers()

    def resp(s, c, o):
        b = json.dumps(o, ensure_ascii=False).encode()
        s.send_response(c)
        s.send_header("Content-Type", "application/json; charset=utf-8")
        s.send_header("Content-Length", str(len(b)))
        s.end_headers()
        s.wfile.write(b)

    def vai(s, para):
        s.send_response(302)
        s.send_header("Location", para)
        s.send_header("Content-Length", "0")
        s.end_headers()

    def html(s, b, extra=()):
        s.send_response(200)
        s.send_header("Content-Type", "text/html; charset=utf-8")
        s.send_header("Content-Length", str(len(b)))
        if extra:
            s.send_header(
                "Content-Security-Policy",
                "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; frame-ancestors 'none'",
            )
        s.end_headers()
        s.wfile.write(b)

    def cookie(s, tk, idade):
        s.send_header(
            "Set-Cookie",
            f"{acessos.COOKIE}={tk}; HttpOnly; SameSite=Strict; Path=/; Max-Age={idade}",
        )

    def do_GET(s):
        if s.headers.get("Host") not in HOSTS:
            return s.resp(403, {"erro": "endereço recusado"})
        u = urlparse(s.path).path
        if u == "/saude":
            return s.resp(200, {"ok": True})
        if u == "/entrar":
            return s.html(ENTRAR.read_bytes(), True)
        if u == "/entrar/logo.png":
            b = logo()
            s.send_response(200 if b else 404)
            s.send_header("Content-Type", "image/png")
            s.send_header("Content-Length", str(len(b)))
            s.end_headers()
            s.wfile.write(b)
            return
        usr = USU.sessao(tk_de(s))
        if u == "/sessao.json":
            if not usr:
                return s.resp(401, {"erro": "faça login"})
            return s.resp(
                200,
                {
                    "nome": usr["nome"],
                    "email": usr["email"],
                    "perfil": usr["perfil"],
                    "perfil_nome": acessos.PERFIS.get(usr["perfil"]),
                    "trocar": usr["trocar"],
                },
            )
        if not usr or usr["trocar"]:
            if (
                u in ("/", "/index.html")
                or u.endswith(".html")
                and not u.startswith("/privado/")
            ):
                return s.vai("/entrar")
            return (
                s.resp(401, {"erro": "faça login"})
                if not usr
                else s.resp(403, {"erro": "crie a sua senha antes de abrir o portal"})
            )
        if u in SO_CEO and usr["perfil"] != "ceo":
            return s.resp(403, {"erro": "só o CEO"})
        if u == "/privado/acessos.json":
            return (
                s.resp(200, USU.lista())
                if usr.get("acessos")
                else s.resp(403, {"erro": "só o CEO e o Administrativo"})
            )
        if u in ("/", "/index.html"):
            b = PRE + sessao_js(usr) + (PUB / "index.html").read_bytes()
            s.send_response(200)
            s.send_header("Content-Type", "text/html; charset=utf-8")
            s.send_header("Content-Length", str(len(b)))
            s.end_headers()
            s.wfile.write(b)
            return
        if u in (
            "/privado/pessoas.json",
            "/privado/mapas.json",
            "/privado/ceo.json",
            "/privado/equipe.json",
            "/privado/avaliacao.json",
            "/privado/acordos.json",
            "/privado/receita.json",
            "/privado/pauta.json",
            "/privado/encaixe.json",
            "/privado/perfil.json",
            "/privado/reunioes-dia.json",
            "/privado/eventos.json",
            "/privado/cursos.json",
            "/privado/sindicatos-semana.json",
            "/privado/estrategia-sindical.json",
        ):
            f = CEO / u.split("/")[-1]
            return (
                s.resp(200, json.loads(f.read_text(encoding="utf-8")))
                if f.exists()
                else s.resp(404, {"erro": "sem dado"})
            )
        if u == "/privado/decisoes.json":
            return s.resp(200, decisoes())
        if u.startswith("/privado/banco/") and u[15:].removesuffix(".json") in BANCOS:
            return s.resp(200, banco(u[15:].removesuffix(".json")))
        if u == "/privado/esteira.json":
            return s.resp(
                200, esteira("f" in parse_qs(urlparse(s.path).query))
            )  # v2: peças nas 4 pastas da esteira
        if u in ("/privado/banco/esteira.json", "/privado/banco/devolucoes.json"):
            return s.resp(200, b_ler(u[15:-5]))
        if u in (
            "/privado/banco/protocolos.json",
            "/privado/banco/conferencias.json",
        ):  # final (17/12/2026)
            return (
                s.resp(200, b_ler(u[15:-5]))
                if usr["perfil"] in JURIDICO or eh_ctr(usr)
                else s.resp(403, {"erro": "só a operação jurídica"})
            )
        if u == "/privado/painel-prazos.json":
            if usr["perfil"] not in PRAZOS_PERFIS:
                return s.resp(
                    403,
                    {"erro": "só CEO, coordenação, Controladoria, líderes e advogados"},
                )
            f = REL / "painel-prazos.json"
            return (
                s.resp(200, json.loads(f.read_text(encoding="utf-8")))
                if f.exists()
                else s.resp(
                    404,
                    {
                        "erro": "sem dado: rode ferramentas/prazos/gerar_painel_prazos.py"
                    },
                )
            )
        if u == "/privado/plano2027.json":
            if usr["perfil"] not in PLANO_PERFIS:
                return s.resp(403, {"erro": "só o CEO e as coordenações"})
            f = REL / "plano2027.json"
            if not f.exists():
                return s.resp(
                    404,
                    {"erro": "sem dado: rode ferramentas/plano2027/gerar_plano2027.py"},
                )
            d = json.loads(f.read_text(encoding="utf-8"))
            return s.resp(
                200,
                d
                if usr["perfil"] == "ceo"
                else {
                    "gerado_em": d.get("gerado_em"),
                    "fonte": d.get("fonte"),
                    "metas": sem_rs(d.get("metas") or {}),
                },
            )
        if (
            u == "/privado/relatorios.json"
        ):  # relatórios gerais (execuções, sindicatos): ficam fora de publicar/, nunca vão para o artifact
            f = GES / "Relatorios_gerais/relatorios.json"
            if not f.exists():
                return s.resp(404, {"erro": "sem relatório"})
            d = json.loads(
                f.read_text(encoding="utf-8")
            )  # final (17/12/2026): R$ só para o CEO e o Financeiro
            return s.resp(200, d if usr["perfil"] in ("ceo", "cfin") else sem_rs(d))
        if u in (
            "/privado/relatorio/execucoes.html",
            "/privado/relatorio/sindicatos.html",
        ):
            f = GES / "Relatorios_gerais" / u.split("/")[-1]
            if not f.is_file():
                return s.resp(404, {"erro": "relatório ainda não gerado"})
            b = f.read_bytes()
            s.send_response(200)
            s.send_header("Content-Type", "text/html; charset=utf-8")
            s.send_header("Content-Length", str(len(b)))
            s.end_headers()
            s.wfile.write(b)
            return
        q = {k: v[0] for k, v in parse_qs(urlparse(s.path).query).items()}
        if u == "/privado/pecas.json":
            return s.resp(200, pecas(q.get("p", "")))
        if u == "/privado/peca":
            f = peca(q.get("c", ""))
            if not f:
                return s.resp(404, {"erro": "peça não encontrada"})
            if f.suffix.lower() == ".pdf":
                b, t = f.read_bytes(), "application/pdf"
            else:
                x = subprocess.run(
                    ["textutil", "-convert", "html", "-stdout", str(f)],
                    capture_output=True,
                )
                b, t = x.stdout, "text/html; charset=utf-8"
                if x.returncode or not b:
                    return s.resp(
                        500, {"erro": "não consegui abrir aqui; use Abrir no Word"}
                    )
                b = b.replace(
                    b"</head>",
                    b"<style>body{max-width:820px;margin:30px auto;padding:0 20px;zoom:1.25}</style></head>",
                    1,
                )
            s.send_response(200)
            s.send_header("Content-Type", t)
            s.send_header("Content-Length", str(len(b)))
            if t[0] == "t":
                s.send_header(
                    "Content-Security-Policy",
                    "default-src 'none'; style-src 'unsafe-inline'",
                )
            s.end_headers()
            s.wfile.write(b)
            return
        if u == "/fotos.json":
            L = (
                sorted(
                    [f for f in FOTOS.glob("*") if f.suffix.lower() in IMG],
                    key=lambda f: f.name,
                    reverse=True,
                )
                if FOTOS.exists()
                else []
            )
            return s.resp(200, [f.name for f in L[:60]])
        if u == "/campeao.json":
            f = FOTOS / "campeoes.json"
            return s.resp(
                200, json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
            )
        if u.startswith("/fotos/"):
            n = unquote(u[7:])
            f = FOTOS / n
            if "/" in n or f.suffix.lower() not in IMG or not f.is_file():
                return s.resp(404, {"erro": "foto não encontrada"})
            b = f.read_bytes()
            s.send_response(200)
            s.send_header("Content-Type", IMG[f.suffix.lower()])
            s.send_header("Content-Length", str(len(b)))
            s.end_headers()
            s.wfile.write(b)
            return
        super().do_GET()

    def do_POST(s):
        o = urlparse(s.headers.get("Origin") or "").netloc
        if s.headers.get("Host") not in HOSTS or o not in HOSTS:
            return s.resp(403, {"erro": "origem recusada"})
        u = urlparse(s.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        i = q.get("id", "")
        ext = q.get("ext", "")
        n = int(s.headers.get("Content-Length") or 0)
        tk = tk_de(s)
        if u.path == "/entrar":  # login (17/12/2026)
            j = corpo(s, n) or {}
            t, x = USU.entrar(j.get("email"), j.get("senha"))
            if not t:
                return s.resp(401, {"erro": x})
            b = json.dumps(
                {"ok": True, "trocar": not x.get("senha"), "nome": x["nome"]},
                ensure_ascii=False,
            ).encode()
            s.send_response(200)
            s.send_header("Content-Type", "application/json; charset=utf-8")
            s.send_header("Content-Length", str(len(b)))
            s.cookie(t, acessos.DURACAO)
            s.end_headers()
            s.wfile.write(b)
            return
        if u.path == "/sair":
            USU.sair(tk)
            b = b'{"ok":true}'
            s.send_response(200)
            s.send_header("Content-Type", "application/json")
            s.send_header("Content-Length", str(len(b)))
            s.cookie("", 0)
            s.end_headers()
            s.wfile.write(b)
            return
        usr = USU.sessao(tk)
        if not usr:
            return s.resp(401, {"erro": "faça login"})
        if u.path == "/trocar-senha":
            j = corpo(s, n) or {}
            e = USU.trocar(tk, j.get("atual"), j.get("nova"), j.get("confirma"))
            return (
                s.resp(400, {"erro": e})
                if e
                else s.resp(
                    200, {"ok": True, "msg": "Senha criada. Bem-vindo ao Portal MA."}
                )
            )
        if usr["trocar"]:
            return s.resp(403, {"erro": "crie a sua senha antes de usar o portal"})
        if u.path.startswith("/acessos/"):
            j = corpo(s, n) or {}
            ok, m = USU.acao(usr, u.path[9:], j.get("email"), j.get("perfil"))
            return s.resp(200 if ok else 403, {"ok": ok, "msg" if ok else "erro": m})
        if u.path in SO_CEO_POST and usr["perfil"] != "ceo":
            return s.resp(403, {"erro": "só o CEO"})
        if u.path in (
            "/esteira/abrir",
            "/esteira/salvar",
            "/esteira/devolver",
            "/esteira/conferido",
            "/esteira/protocolo",
        ):
            return rota_esteira(
                s, u.path, n, usr
            )  # v2 (16/12/2026) e final (17/12/2026); perfil da sessão
        if u.path == "/decisao":
            if not 0 < n <= 20000:
                return s.resp(400, {"erro": "pedido inválido"})
            try:
                j = json.loads(s.rfile.read(n))
                x = {
                    k: str(j.get(k) or "")[:1500]
                    for k in (
                        "id",
                        "titulo",
                        "processo",
                        "opcao",
                        "faz",
                        "texto",
                        "para",
                        "peca",
                        "link",
                        "audio",
                    )
                }
            except (ValueError, AttributeError):
                return s.resp(400, {"erro": "pedido inválido"})
            if not x["id"] or not (x["opcao"] or j.get("cancelar")):
                return s.resp(400, {"erro": "pedido inválido"})
            a = decisoes().get(x["id"])
            if a and a["estado"] != "enviado" and a["estado"] != "falta":
                return s.resp(409, {"erro": "o Claude já começou esta"})
            t = datetime.datetime.now()
            x.update(n=f"{t:%Y%m%d%H%M%S%f}", quando=f"{t:%Y-%m-%dT%H:%M}")
            if j.get("cancelar"):
                x["cancelar"] = True
            DEC.mkdir(mode=0o700, exist_ok=True)
            with open(DEC / "fila.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(x, ensure_ascii=False) + "\n")
            return s.resp(200, {"ok": True})
        if (
            u.path == "/executar"
        ):  # o CEO pediu para fazer as decisões agora: a rotina mataide-decisoes-do-painel lê este aviso
            DEC.mkdir(mode=0o700, exist_ok=True)
            (DEC / "agora.txt").write_text(
                f"{datetime.datetime.now():%Y-%m-%dT%H:%M}", encoding="utf-8"
            )
            return s.resp(200, {"ok": True})
        if (
            u.path == "/abrirpasta"
        ):  # abre no Finder a pasta das petições de uma coletiva (lista em Relatorios_gerais/relatorios.json)
            R = GES / "Relatorios_gerais/relatorios.json"
            L = (
                json.loads(R.read_text(encoding="utf-8")).get("peticoes", [])
                if R.exists()
                else []
            )
            x = next((y for y in L if y.get("id") == i), None)
            raiz = RAIZ.resolve()
            if not x:
                return s.resp(404, {"erro": "pasta não encontrada"})
            f = (raiz / x["pasta"]).resolve()
            if raiz not in f.parents or not f.is_dir():
                return s.resp(404, {"erro": "pasta não encontrada"})
            subprocess.run(["open", str(f)])
            return s.resp(200, {"ok": True})
        if u.path == "/abrir":
            f = peca(q.get("c", ""))
            if not f:
                return s.resp(404, {"erro": "peça não encontrada"})
            subprocess.run(["open", str(f)])
            return s.resp(200, {"ok": True})
        if (
            u.path == "/mapa"
        ):  # leitura do mapa: abre o arquivo no Mac, o conteúdo não passa pelo painel
            ch = lambda n: {
                re.sub(
                    r"(.)\1",
                    r"\1",
                    "".join(
                        c
                        for c in unicodedata.normalize("NFD", w.lower())
                        if not unicodedata.combining(c)
                    ),
                )
                for w in n.split()
            }
            P = (
                json.loads((CEO / "avaliacao.json").read_text(encoding="utf-8"))[
                    "pessoas"
                ]
                if (CEO / "avaliacao.json").exists()
                else []
            )
            c = next(
                (ch(p["completo"]) for p in P if p["nome"] == q.get("nome", "")), None
            )
            L = [
                x
                for x in MAPAS.glob("Leitura do mapa (*)/*.html")
                if c and c <= ch(x.stem)
            ]
            if not L:
                return s.resp(404, {"erro": "leitura ainda não feita"})
            subprocess.run(["open", str(max(L, key=lambda x: x.stat().st_mtime))])
            return s.resp(200, {"ok": True})
        if (
            u.path == "/banco"
        ):  # grava um registro num banco do portal (sem apagar: 'arquivar' só marca)
            nm = q.get("nome", "")
            if nm not in BANCOS or not 0 < n <= 20000:
                return s.resp(400, {"erro": "pedido inválido"})
            try:
                j = json.loads(s.rfile.read(n))
                assert isinstance(j, dict)
            except (ValueError, AssertionError):
                return s.resp(400, {"erro": "pedido inválido"})
            j = {
                str(k)[:40]: (
                    v if isinstance(v, (int, float, bool, list)) else str(v)[:3000]
                )
                for k, v in j.items()
            }
            L = banco(nm)
            t = datetime.datetime.now()
            if j.get("id"):
                x = next((y for y in L if y.get("id") == j["id"]), None)
                if not x:
                    return s.resp(404, {"erro": "registro não encontrado"})
                x.update(j)
                x["alterado_em"] = f"{t:%Y-%m-%dT%H:%M}"
            else:
                j["id"] = f"{t:%Y%m%d%H%M%S}{t.microsecond // 1000:03d}"
                j["criado_em"] = f"{t:%Y-%m-%dT%H:%M}"
                L.append(j)
            gravar_banco(nm, L)
            return s.resp(200, {"ok": True, "id": j["id"]})
        if (
            u.path == "/audio"
        ):  # check-in do Scrum ou relato de problema, gravado no portal; a rotina transcreve
            tp = q.get("tipo", "")
            if (
                tp not in ("checkin", "problema")
                or ext not in ("webm", "m4a")
                or not 0 < n <= 30_000_000
            ):
                return s.resp(400, {"erro": "áudio inválido"})
            pe = re.sub(r"[^\w .-]", "", q.get("pessoa", ""))[:40].strip() or "SEM NOME"
            t = datetime.datetime.now()
            d = (
                GRAV
                / ("checkins" if tp == "checkin" else "problemas")
                / f"{t:%Y-%m-%d}"
            )
            d.mkdir(parents=True, exist_ok=True)
            nm = f"{t:%Y-%m-%d %Hh%M%S} - {tp.upper()} - {pe}.{ext}"
            (d / nm).write_bytes(s.rfile.read(n))
            return s.resp(200, {"ok": True, "arquivo": nm})
        if u.path == "/recado":
            if ext not in ("webm", "m4a") or not 0 < n <= 30_000_000:
                return s.resp(400, {"erro": "áudio inválido"})
            REC.mkdir(exist_ok=True)
            t = datetime.datetime.now()
            nm = f"{t:%Y-%m-%d %Hh%M%S}-{t.microsecond // 1000:03d}.{ext}"
            (REC / nm).write_bytes(s.rfile.read(n))
            return s.resp(200, {"ok": True, "arquivo": nm})
        if u.path == "/campeao":
            m, c = q.get("mes", "")[:20], q.get("nome", "")[:60]
            if not m or not c:
                return s.resp(400, {"erro": "pedido inválido"})
            FOTOS.mkdir(exist_ok=True)
            f = FOTOS / "campeoes.json"
            d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
            d[m] = c
            f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
            return s.resp(200, {"ok": True})
        if u.path == "/foto":
            e = q.get("ext", "").lower()
            if (
                e not in ("jpg", "jpeg", "png", "webp", "heic")
                or not 0 < n <= 30_000_000
            ):
                return s.resp(400, {"erro": "use foto JPG, PNG ou HEIC, até 30 MB"})
            FOTOS.mkdir(exist_ok=True)
            TMP.mkdir(mode=0o700, exist_ok=True)
            t = datetime.datetime.now()
            nm = f"{t:%Y-%m-%d %Hh%M%S}-{t.microsecond // 1000:03d}"
            b = s.rfile.read(n)
            if e != "heic":
                (FOTOS / f"{nm}.{e}").write_bytes(b)
                return s.resp(200, {"ok": True})
            o = TMP / f"{nm}.heic"
            o.write_bytes(b)
            r = subprocess.run(
                [
                    "sips",
                    "-s",
                    "format",
                    "jpeg",
                    str(o),
                    "--out",
                    str(FOTOS / f"{nm}.jpg"),
                ],
                capture_output=True,
            )
            return (
                s.resp(200, {"ok": True})
                if r.returncode == 0
                else s.resp(500, {"erro": "não converti a foto do iPhone"})
            )
        if (
            u.path != "/gravar"
            or not re.fullmatch(r"[0-9a-z-]{8,40}", i)
            or ext not in ("webm", "m4a")
        ):
            return s.resp(400, {"erro": "pedido inválido"})
        if n > 50_000_000:
            return s.resp(413, {"erro": "parte grande demais"})
        TMP.mkdir(mode=0o700, exist_ok=True)
        parte = TMP / f"{i}.{ext}"
        with open(parte, "ab") as f:
            f.write(s.rfile.read(n))
        if q.get("fim") != "1":
            return s.resp(200, {"ok": True})
        if not parte.stat().st_size:
            return s.resp(400, {"erro": "gravação vazia"})
        nome = (
            re.sub(r"[^\w .-]", "", q.get("nome", "REUNIAO"))[:60].strip() or "REUNIAO"
        )
        try:
            return s.resp(
                200,
                {
                    "ok": True,
                    "arquivo": guardar(
                        parte,
                        f"{datetime.datetime.now():%Y-%m-%d %Hh%M} - {nome}.{ext}",
                    ),
                },
            )
        except OSError as e:
            return s.resp(
                500,
                {
                    "erro": f"não salvou no Drive; a cópia está em {parte} ({e.strerror})"
                },
            )


if __name__ == "__main__":
    url = f"http://127.0.0.1:{PORTA}/"
    abrir = "--sem-abrir" not in sys.argv
    with socket.socket() as t:
        rodando = t.connect_ex(("127.0.0.1", PORTA)) == 0
    if rodando:
        if abrir:
            webbrowser.open(url)
        sys.exit(0)
    for p in (
        TMP.glob("*.*") if TMP.exists() else []
    ):  # gravação interrompida: recupera o que chegou
        if p.suffix in (".webm", ".m4a") and p.stat().st_size:
            guardar(
                p,
                f"{datetime.datetime.fromtimestamp(p.stat().st_mtime):%Y-%m-%d %Hh%M} - RECUPERADA{p.suffix}",
            )
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORTA), H)
    print(
        "Painel aberto em",
        url,
        "\nDeixe esta janela aberta enquanto usar o painel.",
        flush=True,
    )
    if abrir:
        webbrowser.open(url)
    srv.serve_forever()
