import pytest

import servidor


def test_rotas_publicas_e_bloqueio_sem_sessao(novo_cliente):
    c = novo_cliente()
    assert c.get("/saude").status == 200
    assert c.get("/entrar").status == 200

    r_home = c.get("/")
    assert r_home.status == 302
    assert r_home.headers.get("Location") == "/entrar"

    assert c.get("/sessao.json").status == 401
    assert c.get("/privado/ceo.json").status == 401
    assert c.get("/privado/esteira.json").status == 401
    assert c.get("/privado/painel-prazos.json").status == 401
    assert c.get("/privado/plano2027.json").status == 401
    assert c.post("/esteira/abrir", {"rel": "Em_confeccao/x.docx"}).status == 401
    assert c.post("/banco?nome=projetos", {"titulo": "x"}).status == 401


def test_rejeita_host_e_origin_externos(novo_cliente):
    c = novo_cliente()
    assert c.get("/saude", host="evil.com").status == 403
    assert c.post("/entrar", {"email": "ceo@teste.adv.br", "senha": "x"}, origin="http://evil.com").status == 403
    assert c.post("/entrar", {"email": "ceo@teste.adv.br", "senha": "x"}, origin=None).status == 403


def test_primeiro_acesso_trava_portal_ate_trocar_senha(novo_cliente):
    c = novo_cliente()
    r = c.entrar("novo@teste.adv.br", "13081999")
    assert r.status == 200
    assert r.json()["trocar"] is True
    assert c.get("/").status == 302
    assert c.get("/privado/esteira.json").status == 403
    assert c.post("/trocar-senha", {"atual": "", "nova": "NovaSenha@123", "confirma": "NovaSenha@123"}).status == 200
    assert c.get("/").status == 200


def test_rbac_ceo_e_corte_de_reais(novo_cliente):
    ceo = novo_cliente()
    assert ceo.entrar("ceo@teste.adv.br", "SenhaCeo@2026").status == 200

    cfin = novo_cliente()
    assert cfin.entrar("cfin@teste.adv.br", "SenhaFin@2026").status == 200

    adv = novo_cliente()
    assert adv.entrar("adv@teste.adv.br", "SenhaAdv@2026").status == 200

    est = novo_cliente()
    assert est.entrar("est@teste.adv.br", "SenhaEst@2026").status == 200

    colab = novo_cliente()
    assert colab.entrar("colab@teste.adv.br", "SenhaColab@2026").status == 200

    # Dados exclusivos do CEO
    assert ceo.get("/privado/ceo.json").status == 200
    assert adv.get("/privado/ceo.json").status == 403
    assert cfin.get("/privado/ceo.json").status == 403
    assert adv.post("/decisao", {"id": "1", "opcao": "ok"}).status == 403

    # Acessos: CEO e Financeiro (Lucas) sim, Advogado não
    assert ceo.get("/privado/acessos.json").status == 200
    assert cfin.get("/privado/acessos.json").status == 200
    assert adv.get("/privado/acessos.json").status == 403

    # Painel de prazos: adv sim, cfin/est/colab não
    assert adv.get("/privado/painel-prazos.json").status == 200
    assert cfin.get("/privado/painel-prazos.json").status == 403
    assert est.get("/privado/painel-prazos.json").status == 403
    assert colab.get("/privado/painel-prazos.json").status == 403

    # Plano 2027: CEO vê tudo com R$; cfin vê só metas sem R$; adv/est/colab levam 403
    r_ceo = ceo.get("/privado/plano2027.json")
    assert r_ceo.status == 200 and "ceo" in r_ceo.json() and "R$" in r_ceo.texto

    r_fin = cfin.get("/privado/plano2027.json")
    assert r_fin.status == 200 and "ceo" not in r_fin.json() and "R$" not in r_fin.texto

    assert adv.get("/privado/plano2027.json").status == 403
    assert est.get("/privado/plano2027.json").status == 403
    assert colab.get("/privado/plano2027.json").status == 403

    # Relatórios: CEO e Financeiro mantêm R$; advogado não vê R$
    assert "R$" in ceo.get("/privado/relatorios.json").texto
    assert "R$" in cfin.get("/privado/relatorios.json").texto
    assert "R$" not in adv.get("/privado/relatorios.json").texto

    # Protocolos/conferências: est/adv sim, colab/cfin não
    assert est.get("/privado/banco/protocolos.json").status == 200
    assert colab.get("/privado/banco/protocolos.json").status == 403
    assert cfin.get("/privado/banco/conferencias.json").status == 403

    # usuarios.json nunca é servido
    assert ceo.get("/privado/banco/usuarios.json").status == 404


@pytest.mark.parametrize(
    "caminho",
    [
        "../usuarios.json",
        "Em_confeccao/../../usuarios.json",
        "Em_confeccao\\Prazos\\peca.docx",
        "/etc/passwd",
        "C:/Windows/win.ini",
        "Protocolado/Prazos/peca.docx",
        "Em_confeccao/Prazos/peca.txt",
        "Em_confeccao/Prazos/peca.docx\x00.docx",
    ],
)
def test_seguro_bloqueia_path_traversal_e_extensoes(ambiente, caminho):
    assert servidor.seguro(caminho) is None


def test_banco_aceita_valido_e_recusa_desconhecido(novo_cliente):
    c = novo_cliente()
    c.entrar("adv@teste.adv.br", "SenhaAdv@2026")
    assert c.post("/banco?nome=projetos", {"titulo": "Projeto Teste"}).status == 200
    assert len(c.get("/privado/banco/projetos.json").json()) == 1
    assert c.post("/banco?nome=usuarios", {"titulo": "Ataque"}).status == 400