#!/usr/bin/env python3
"""Painel de cada colega. Cada um entra com o e-mail do trabalho e vê só o que é seu.
Quem confere o e-mail é o porteiro (Cloudflare Access): manda um código para o e-mail. Aqui não há senha.
Sem o porteiro configurado, este programa recusa todo mundo.
  Teste neste Mac:  python3 servidor_equipe.py --ver Marcus      (http://127.0.0.1:8802, só neste computador)
  Valendo:          MA_EQUIPE=<time>.cloudflareaccess.com MA_AUD=<código do aplicativo> python3 servidor_equipe.py
Não mostra valores, avaliação, leitura do mapa, receita nem acordos."""

import http.server, os, sys, json, re, html, datetime
from pathlib import Path

I = Path(__file__).resolve().parents[2]
G = I.parents[2] / "ESCRITORIO MAXIMILIANO ATAIDE/05_GESTAO"
EQ = Path(
    os.environ.get("MA_LISTA")
    or G / "Perfis_de_desenvolvimento/Painel_do_CEO/equipe.json"
)
DEC = Path(os.environ.get("DEC") or Path.home() / ".mataide-decisoes")
VER = sys.argv[sys.argv.index("--ver") + 1] if "--ver" in sys.argv else None
TIME, AUD = os.environ.get("MA_EQUIPE", ""), os.environ.get("MA_AUD", "")
PORTA = int(os.environ.get("PORTA") or (8802 if VER else 8801))
e = lambda s: html.escape(
    re.sub(r"R\$\s?[\d.,]+(?:\s?(?:mil|milh\w+))?", "[valor]", str(s or ""))
)
lj = lambda f: json.loads(Path(f).read_text(encoding="utf-8"))
AL = {"Lucas": "Lucas (Financeiro)", "Ana Emília": "Ana"}
CH = None


def email(h):
    """devolve o e-mail que o porteiro confirmou, ou None"""
    global CH
    t = h.get("Cf-Access-Jwt-Assertion")
    if not (t and TIME and AUD):
        return None
    import jwt

    CH = CH or jwt.PyJWKClient(
        os.environ.get("MA_CHAVES") or f"https://{TIME}/cdn-cgi/access/certs"
    )
    try:
        return (
            jwt.decode(
                t,
                CH.get_signing_key_from_jwt(t).key,
                algorithms=["RS256"],
                audience=AUD,
                issuer=f"https://{TIME}",
                options={"require": ["exp", "iat"]},
            )
            .get("email", "")
            .strip()
            .lower()
            or None
        )
    except jwt.PyJWTError:
        return None


def pessoa(m):
    """só e-mail do escritório entra"""
    return next(
        (x for x in lj(EQ) if m and x["email"].lower() == m and x.get("institucional")),
        None,
    )


def pedidos(n):
    d = {}
    for nome in ("fila.jsonl", "resultado.jsonl"):
        f = DEC / nome
        for l in f.read_text(encoding="utf-8").splitlines() if f.exists() else []:
            try:
                x = json.loads(l)
            except ValueError:
                continue
            if nome[0] == "f":
                d[x["id"]] = None if x.get("cancelar") else dict(x)
            elif d.get(x.get("id")) and x.get("n") == d[x["id"]].get("n"):
                d[x["id"]]["estado"] = x.get("estado")
    return [
        x for i, x in d.items() if x and i.startswith("del:") and x.get("para") == n
    ]


def dados(n):
    Q, P = lj(I / "publicar/quadro.json"), lj(I / "publicar/painel.json")
    H = datetime.date.today()
    cita = lambda t: bool(
        re.search(
            r"(?<!\w)"
            + re.escape(n)
            + r"(?!\w)"
            + (r"(?! Vinicius)" if n == "Lucas" else ""),
            t or "",
        )
    )

    def dias(s):
        m = re.search(r"(\d\d)/(\d\d)/(\d{4})", s or "")
        return (datetime.date(int(m[3]), int(m[2]), int(m[1])) - H).days if m else None

    L = [
        l
        for s in Q["setores"].values()
        for l in s["linhas"]
        if AL.get(n, n) in (l[5] or "").split(", ")
    ]
    T = [
        (u["parte"], u["prazo"], u["pedido"])
        for u in Q.get("urgentes", [])
        if cita(u["dono"])
    ]
    T += [
        (i["t"], "", i.get("d", ""))
        for s in P["setores"]
        for i in s["hoje"]["itens"]
        if cita(i.get("quem")) and i.get("nivel") != "info"
    ]
    T += [
        (c["caso"], c["prazo"], c["proposta"])
        for c in Q.get("estrategicos", [])
        if cita(c["dono"]) and not c.get("ceo")
    ]
    return dict(
        L=[(dias(l[0]), l) for l in L],
        T=T,
        P=pedidos(n),
        quando=Q["gerado_em"][:16].replace("T", " às "),
    )


CSS = """body{margin:0;font:16px/1.5 system-ui,sans-serif;color:#161213;background:#fff}header{background:#141012;color:#fff;padding:16px 20px;font-size:20px;font-weight:700}header span{color:#ff6b6b}main{max-width:1000px;margin:auto;padding:20px}h1{font-size:28px;margin:8px 0 16px}h2{font-size:19px;margin:0 0 10px}.g{display:flex;gap:12px;flex-wrap:wrap}.g div{flex:1;min-width:130px;background:#f7f5f5;border-radius:10px;padding:12px 16px}.g b{display:block;font-size:30px}section{border:1px solid #e4dddd;border-radius:10px;padding:16px;margin-top:16px;overflow-x:auto}table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:8px;border-bottom:1px solid #e4dddd;vertical-align:top}small{color:#6b6264}.h{color:#b3121b;font-weight:700}li{margin-bottom:8px}"""


def pagina(n):
    d = dados(n)
    L = sorted(
        d["L"],
        key=lambda x: (x[0] is None, x[0] < 0 if x[0] is not None else 0, x[0] or 0),
    )
    c = lambda f: sum(1 for a, _ in L if a is not None and f(a))
    ul = lambda X, v: "<ul>" + "".join(X) + "</ul>" if X else f"<p>{v}</p>"
    return f"""<!DOCTYPE html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Portal MA</title><style>{CSS}</style><header>Mataide <span>Gestão</span></header><main><h1>Bom trabalho, {e(n)}</h1>
<div class="g"><div><b>{c(lambda a: a == 0)}</b>vencem hoje</div><div><b>{c(lambda a: 0 < a <= 7)}</b>vencem em até 7 dias</div><div><b>{c(lambda a: a < 0)}</b>com data passada</div><div><b>{len(d["P"])}</b>pedidos do Dr. Max</div></div>
<section><h2>O que o Dr. Max pediu</h2>{ul([f"<li><b>{e(p.get('titulo') or 'Tarefa')}</b><br>{e(p.get('texto') or 'Recado em áudio, no card do Juridiq')}</li>" for p in d["P"]], "Nenhum pedido novo.")}</section>
<section><h2>Temas da sua reunião</h2>{ul([f"<li><b>{e(a)}</b> <small>{e(b)}</small><br>{e(x)}</li>" for a, b, x in d["T"]], "Nenhum tema separado para hoje.")}</section>
<section><h2>O que você tem para fazer</h2><table><tr><th>Prazo</th><th>Parte e processo</th><th>O que falta</th></tr>{"".join(f'<tr><td class="{"h" if a == 0 else ""}">{e(l[0])}</td><td>{e(l[2])}<br><small>{e(l[1])} · {e(l[3])}</small></td><td>{e(l[6])}</td></tr>' for a, l in L)}</table></section>
<p><small>Vem do Juridiq. Atualizado em {e(d["quando"])}. Concluiu? Dê baixa no card.</small></p></main></html>"""


class H(http.server.BaseHTTPRequestHandler):
    server_version = "MA"
    sys_version = ""

    def log_message(s, *a):
        pass

    def resp(s, c, b):
        b = b.encode()
        s.send_response(c)
        for k, v in {
            "Content-Type": "text/html; charset=utf-8",
            "Content-Length": str(len(b)),
            "Cache-Control": "no-store",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "no-referrer",
            "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'",
        }.items():
            s.send_header(k, v)
        s.end_headers()
        s.wfile.write(b)

    def do_GET(s):
        if s.path.split("?")[0] != "/":
            return s.resp(404, "Página não encontrada")
        if VER:  # teste: só neste computador, nunca por trás do porteiro
            if s.headers.get("Host") != f"127.0.0.1:{PORTA}" or any(
                k.lower().startswith(("cf-", "x-forwarded")) for k in s.headers
            ):
                return s.resp(403, "Acesso recusado")
            p = next((x for x in lj(EQ) if x["nome"] == VER), None)
        else:
            p = pessoa(email(s.headers))
        if not p:
            return s.resp(
                403,
                "Acesso recusado. Entre com o e-mail do escritório ou fale com a gestão.",
            )
        try:
            s.resp(200, pagina(p["nome"]))
        except (OSError, ValueError, KeyError):
            s.resp(500, "O painel está atualizando. Tente de novo em um minuto.")


if __name__ == "__main__":
    if not VER and not (TIME and AUD):
        sys.exit(
            "Falta configurar o porteiro (MA_EQUIPE e MA_AUD). Sem isso ninguém entra."
        )
    if not VER:
        import jwt  # avisa já se faltar a biblioteca
    print(f"http://127.0.0.1:{PORTA}", flush=True)
    http.server.ThreadingHTTPServer(("127.0.0.1", PORTA), H).serve_forever()
