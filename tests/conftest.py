import http.client
import json
import os
import sys
import threading
import zipfile
from http.cookies import SimpleCookie
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

PORTAL_ROOT = Path(__file__).resolve().parents[1]
ABRIR_DIR = PORTAL_ROOT / "ferramentas" / "abrir"
for pasta in (PORTAL_ROOT, ABRIR_DIR):
    if str(pasta) not in sys.path:
        sys.path.insert(0, str(pasta))

os.environ["ESTEIRA_SEM_WORD"] = "1"

import acessos  # noqa: E402
import servidor  # noqa: E402


def criar_docx(
    caminho: Path,
    texto: str = "Petição inicial de teste.",
    cor_hex: str | None = None,
    highlight: str | None = None,
    comentario: str | None = None,
) -> Path:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    rpr = ""
    if cor_hex or highlight:
        partes = []
        if cor_hex:
            partes.append(f'<w:color w:val="{cor_hex}"/>')
        if highlight:
            partes.append(f'<w:highlight w:val="{highlight}"/>')
        rpr = f"<w:rPr>{''.join(partes)}</w:rPr>"
    com_ref = '<w:commentReference w:id="0"/>' if comentario else ""
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body><w:p><w:r>{rpr}<w:t>{texto}</w:t></w:r>{com_ref}</w:p></w:body>"
        "</w:document>"
    )
    with zipfile.ZipFile(caminho, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("word/document.xml", doc_xml)
        if comentario:
            com_xml = (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<w:comments xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                f'<w:comment w:id="0" w:author="Revisor">'
                f"<w:p><w:r><w:t>{comentario}</w:t></w:r></w:p>"
                "</w:comment></w:comments>"
            )
            z.writestr("word/comments.xml", com_xml)
    return caminho


def _usuario(nome, email, perfil, nasc="13081990", setor="", adm=False, senha=None):
    return {
        "nome": nome,
        "email": email,
        "funcao": perfil,
        "setor": setor,
        "perfil": perfil,
        "conferir": "",
        "acessos": adm,
        "inicial": acessos.novo_hash(nasc) if nasc else None,
        "senha": acessos.novo_hash(senha) if senha else None,
        "bloqueado": False,
        "erros": 0,
        "ultimo_acesso": "",
        "criado_em": acessos.agora(),
    }


@pytest.fixture
def ambiente(tmp_path, monkeypatch):
    monkeypatch.setattr(acessos, "ITER", 1000)
    acessos._SESS.clear()

    raiz = tmp_path / "drive"
    esc = raiz / "ESCRITORIO MAXIMILIANO ATAIDE"
    ges = esc / "05_GESTAO"
    ban = ges / "Portal_MA_bancos"
    ceo = ges / "Perfis_de_desenvolvimento" / "Painel_do_CEO"
    rel = ges / "Relatorios_gerais"
    pz = esc / "02_PRAZOS_E_PROTOCOLO"
    pub = tmp_path / "publicar"
    dec = tmp_path / "decisoes"
    grav = tmp_path / "gravacoes"
    tmp_grav = tmp_path / "grav_tmp"
    fotos = ges / "Fotos_da_equipe"
    rec = ges / "Recados_do_CEO"

    for pasta in (ban, ceo, rel, pz, pub, dec, grav, tmp_grav, fotos, rec):
        pasta.mkdir(parents=True, exist_ok=True)

    # Pasta da estagiária em Em_confeccao para aparecer na lista de devoluções
    (pz / "Em_confeccao" / "Prazos" / "Prazos" / "Maria Laura").mkdir(parents=True)
    (pz / "Conferencia_do_dia" / "Prazos" / "Prazos").mkdir(parents=True)
    (pz / "Devolvido_para_correcao" / "Prazos" / "Prazos").mkdir(parents=True)
    (pz / "Para_protocolar" / "Prazos").mkdir(parents=True)

    # Arquivos mínimos de suporte
    (pub / "index.html").write_text("<html><body>Portal MA Teste</body></html>", encoding="utf-8")
    (pub / "quadro.json").write_text(json.dumps({"gerado_em": "2026-12-22T09:00", "setores": {}}), encoding="utf-8")
    (ceo / "ceo.json").write_text(json.dumps({"segredo": "so-ceo"}), encoding="utf-8")
    (rel / "painel-prazos.json").write_text(json.dumps({"secoes": []}), encoding="utf-8")
    (rel / "plano2027.json").write_text(
        json.dumps(
            {
                "gerado_em": "2026-12-22T09:00",
                "fonte": "teste",
                "metas": {
                    "frentes": ["Meta operacional", "Meta confidencial R$ 50 mil"],
                    "resumo": "Texto com R$ 10 mil",
                },
                "ceo": {"faturamento": "R$ 100 mil"},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (rel / "relatorios.json").write_text(
        json.dumps(
            {
                "execucoes": {
                    "titulo": "Execuções",
                    "resumo": ["40 processos", "Depósito de R$ 200 mil"],
                }
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    usu_file = ban / "usuarios.json"
    usuarios = [
        _usuario("Dr Max", "ceo@teste.adv.br", "ceo", nasc="01011980", adm=True, senha="SenhaCeo@2026"),
        _usuario("Lucas Adm", "cfin@teste.adv.br", "cfin", nasc="02021990", adm=True, senha="SenhaFin@2026"),
        _usuario("Lara Ctr", "ctr@teste.adv.br", "ctr", nasc="03031992", setor="Controladoria", senha="SenhaCtr@2026"),
        _usuario("Adv Teste", "adv@teste.adv.br", "adv", nasc="04041991", setor="Prazos", senha="SenhaAdv@2026"),
        _usuario("Maria Laura", "est@teste.adv.br", "est", nasc="13081999", setor="Prazos", senha="SenhaEst@2026"),
        _usuario("Colab Teste", "colab@teste.adv.br", "colab", nasc="05051995", senha="SenhaColab@2026"),
        _usuario("Novo Acesso", "novo@teste.adv.br", "est", nasc="13081999", setor="Iniciais", senha=None),
    ]
    usu_file.write_text(json.dumps({"usuarios": usuarios, "registro": []}, ensure_ascii=False), encoding="utf-8")
    banco = acessos.Banco(usu_file)

    monkeypatch.setattr(servidor, "RAIZ", raiz)
    monkeypatch.setattr(servidor, "GES", ges)
    monkeypatch.setattr(servidor, "CEO", ceo)
    monkeypatch.setattr(servidor, "BAN", ban)
    monkeypatch.setattr(servidor, "REL", rel)
    monkeypatch.setattr(servidor, "PZ", pz)
    monkeypatch.setattr(servidor, "PUB", pub)
    monkeypatch.setattr(servidor, "DEC", dec)
    monkeypatch.setattr(servidor, "GRAV", grav)
    monkeypatch.setattr(servidor, "TMP", tmp_grav)
    monkeypatch.setattr(servidor, "FOTOS", fotos)
    monkeypatch.setattr(servidor, "REC", rec)
    monkeypatch.setattr(servidor, "USU", banco)
    monkeypatch.setattr(servidor, "_CE", {"t": 0, "d": None})

    yield {
        "banco": banco,
        "pz": pz,
        "ban": ban,
        "pub": pub,
        "criar_docx": criar_docx,
    }
    acessos._SESS.clear()


class Resposta:
    def __init__(self, status: int, headers, body: bytes):
        self.status = status
        self.headers = headers
        self.body = body

    @property
    def texto(self) -> str:
        return self.body.decode("utf-8", errors="replace")

    def json(self) -> dict:
        return json.loads(self.texto)


class ClientePortal:
    def __init__(self, port: int):
        self.port = port
        self.cookie: str | None = None

    def request(
        self,
        method: str,
        path: str,
        body=None,
        origin: str | None = "__auto__",
        host: str | None = None,
    ) -> Resposta:
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        headers = {"Host": host or f"127.0.0.1:{self.port}"}
        if self.cookie:
            headers["Cookie"] = f"{acessos.COOKIE}={self.cookie}"
        payload = None
        if body is not None:
            payload = json.dumps(body).encode("utf-8") if isinstance(body, (dict, list)) else body
            headers["Content-Type"] = "application/json"
            headers["Content-Length"] = str(len(payload))
        elif method == "POST":
            payload = b""
            headers["Content-Length"] = "0"
        if method == "POST" and origin == "__auto__":
            headers["Origin"] = f"http://127.0.0.1:{self.port}"
        elif origin and origin != "__auto__":
            headers["Origin"] = origin

        conn.request(method, path, body=payload, headers=headers)
        r = conn.getresponse()
        data = r.read()
        sc = r.getheader("Set-Cookie")
        if sc:
            c = SimpleCookie()
            c.load(sc)
            if acessos.COOKIE in c:
                val = c[acessos.COOKIE].value
                self.cookie = val or None
        conn.close()
        return Resposta(r.status, r.headers, data)

    def get(self, path: str, **kw) -> Resposta:
        return self.request("GET", path, **kw)

    def post(self, path: str, body=None, **kw) -> Resposta:
        return self.request("POST", path, body=body, **kw)

    def entrar(self, email: str, senha: str) -> Resposta:
        return self.post("/entrar", {"email": email, "senha": senha})


@pytest.fixture
def servidor_http(ambiente, monkeypatch):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), servidor.H)
    port = srv.server_address[1]
    monkeypatch.setattr(servidor, "HOSTS", {f"127.0.0.1:{port}", f"localhost:{port}"})
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        yield port, ambiente
    finally:
        srv.shutdown()
        srv.server_close()
        thread.join(timeout=2)


@pytest.fixture
def novo_cliente(servidor_http):
    port, _ = servidor_http
    return lambda: ClientePortal(port)