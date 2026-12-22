import datetime

import pytest

import servidor


@pytest.mark.parametrize(
    "stem,esperado",
    [
        ("Peca - Autor x Re - 0000123-45", ("Peca - Autor x Re - 0000123-45", "ia")),
        ("Peca - Autor x Re - 0000123-45_rev", ("Peca - Autor x Re - 0000123-45", "rev")),
        ("Peca - Autor x Re - 0000123-45_dev", ("Peca - Autor x Re - 0000123-45", "dev")),
        ("Peca - Autor x Re - 0000123-45_dev_rev", ("Peca - Autor x Re - 0000123-45", "devrev")),
        ("Peca - Autor x Re - 0000123-45_rev2", ("Peca - Autor x Re - 0000123-45", "rev2")),
        ("Peca - Autor x Re - 0000123-45.docx - rev.", ("Peca - Autor x Re - 0000123-45", "rev")),
    ],
)
def test_quebra_sufixos(stem, esperado):
    assert servidor.quebra(stem) == esperado


def test_trava_rev2(tmp_path, ambiente):
    mk = ambiente["criar_docx"]

    limpa = mk(tmp_path / "Manifestacao - 0000123-45_rev2.docx", texto="O autor ia ao trabalho de ônibus.", cor_hex="000000")
    assert servidor.trava(limpa) == []

    sem_num = mk(tmp_path / "Manifestacao_rev2.docx", texto="Texto limpo.")
    assert any("número do processo" in e for e in servidor.trava(sem_num))

    vermelha = mk(tmp_path / "Manifestacao - 0000123-45_rev2.docx", texto="Revisar.", cor_hex="CC1414")
    assert any("vermelho" in e for e in servidor.trava(vermelha))

    marca_red = mk(tmp_path / "Manifestacao - 0000123-45_rev2.docx", texto="Revisar.", highlight="red")
    assert any("vermelho" in e for e in servidor.trava(marca_red))

    conferir = mk(tmp_path / "Manifestacao - 0000123-45_rev2.docx", texto="Valor [CONFERIR valor] pendente.")
    assert any("CONFERIR" in e for e in servidor.trava(conferir))

    com_comentario = mk(tmp_path / "Manifestacao - 0000123-45_rev2.docx", texto="Texto.", comentario="Corrigir item 2")
    assert any("comentários" in e for e in servidor.trava(com_comentario))

    mencao_ia = mk(tmp_path / "Manifestacao - 0000123-45_rev2.docx", texto="Rascunho gerado por IA.")
    assert any("IA" in e for e in servidor.trava(mencao_ia))

    mencao_claude = mk(tmp_path / "Manifestacao - 0000123-45_rev2.docx", texto="Feito com Claude.")
    assert any("Claude" in e or "IA" in e for e in servidor.trava(mencao_claude))

    corrompido = tmp_path / "Corrompido - 0000123-45_rev2.docx"
    corrompido.write_bytes(b"nao-eh-um-zip")
    assert any("Não consegui ler" in e for e in servidor.trava(corrompido))


def test_estagiario_nao_forja_perfil_na_esteira(novo_cliente, servidor_http):
    _, amb = servidor_http
    nome = "Manifestacao - Autor x Re - 0000123-45.docx"
    rel = f"Em_confeccao/Prazos/Prazos/Maria Laura/{nome}"
    amb["criar_docx"](amb["pz"] / rel, texto="Minuta original.")

    est = novo_cliente()
    est.entrar("est@teste.adv.br", "SenhaEst@2026")

    # Mesmo mandando perfil=ceo no JSON, o servidor deve usar a sessão (est -> _rev)
    r = est.post("/esteira/abrir", {"rel": rel, "perfil": "ceo", "quem": "Dr Max Fake"})
    assert r.status == 200
    assert r.json()["sufixo"] == "_rev"

    # Salvar sem editar recusa (hash igual ao da versão anterior)
    assert est.post("/esteira/salvar", {"rel": rel, "perfil": "ceo"}).status == 409

    # Depois de editar, salva com sucesso
    rev = amb["pz"] / f"Em_confeccao/Prazos/Prazos/Maria Laura/Manifestacao - Autor x Re - 0000123-45_rev.docx"
    amb["criar_docx"](rev, texto="Minuta revisada pelo estagiário.")
    assert est.post("/esteira/salvar", {"rel": rel}).status == 200

    # Estagiário não devolve peça
    assert est.post("/esteira/devolver", {"rel": rel, "pessoa": "Maria Laura", "motivo": "Teste"}).status == 403


def test_devolucao_trava_e_conferencia(novo_cliente, servidor_http):
    _, amb = servidor_http
    base = "Replica - Autor x Re - 0000456-78"
    rel = f"Conferencia_do_dia/Prazos/Prazos/{base}_rev.docx"
    amb["criar_docx"](amb["pz"] / rel, texto="Versão _rev.")

    adv = novo_cliente()
    adv.entrar("adv@teste.adv.br", "SenhaAdv@2026")
    ctr = novo_cliente()
    ctr.entrar("ctr@teste.adv.br", "SenhaCtr@2026")

    # Devolução exige pessoa existente e motivo
    assert adv.post("/esteira/devolver", {"rel": rel, "pessoa": "Fantasma", "motivo": "Ajustar"}).status == 400
    assert adv.post("/esteira/devolver", {"rel": rel, "pessoa": "Maria Laura", "motivo": " "}).status == 400
    assert adv.post("/esteira/devolver", {"rel": rel, "pessoa": "Maria Laura", "motivo": "Impugnar ID"}).status == 200
    assert (amb["pz"] / f"Conferencia_do_dia/Prazos/Prazos/{base}_dev.docx").exists()

    # Nova peça limpa na conferência para testar _rev2 + trava + Conferido
    base2 = "Embargos - Autor x Re - 0000789-01"
    rel2 = f"Conferencia_do_dia/Prazos/Prazos/{base2}_rev.docx"
    amb["criar_docx"](amb["pz"] / rel2, texto="Versão _rev pronta.")

    r_ab = adv.post("/esteira/abrir", {"rel": rel2})
    assert r_ab.status == 200 and r_ab.json()["sufixo"] == "_rev2"

    # Salvar _rev2 com vermelho -> bloqueada (422)
    rev2_path = amb["pz"] / f"Conferencia_do_dia/Prazos/Prazos/{base2}_rev2.docx"
    amb["criar_docx"](rev2_path, texto="Trecho em vermelho", cor_hex="CC1414")
    assert adv.post("/esteira/salvar", {"rel": rel2}).status == 422
    assert ctr.post("/esteira/conferido", {"rel": rel2}).status == 422

    # Corrigida -> salva (200), advogado comum não confere (403), Controladoria confere (200), repetida (409)
    amb["criar_docx"](rev2_path, texto="Versão final limpa.", cor_hex="000000")
    assert adv.post("/esteira/salvar", {"rel": rel2}).status == 200
    assert adv.post("/esteira/conferido", {"rel": rel2}).status == 403
    assert ctr.post("/esteira/conferido", {"rel": rel2}).status == 200
    assert ctr.post("/esteira/conferido", {"rel": rel2}).status == 409


def test_registrar_protocolo_validacoes(novo_cliente, servidor_http):
    _, amb = servidor_http
    rel = "Para_protocolar/Prazos/Recurso - Autor x Re - 0000321-54_rev2.docx"
    amb["criar_docx"](amb["pz"] / rel, texto="Peça pronta para protocolar.")

    est = novo_cliente()
    est.entrar("est@teste.adv.br", "SenhaEst@2026")
    colab = novo_cliente()
    colab.entrar("colab@teste.adv.br", "SenhaColab@2026")
    adv = novo_cliente()
    adv.entrar("adv@teste.adv.br", "SenhaAdv@2026")

    hoje = datetime.date.today()
    amanha = (hoje + datetime.timedelta(days=1)).isoformat()
    antiga = (hoje - datetime.timedelta(days=90)).isoformat()

    assert est.post("/esteira/protocolo", {"rel": rel, "data": hoje.isoformat()}).status == 403
    assert colab.post("/esteira/protocolo", {"rel": rel, "data": hoje.isoformat()}).status == 403
    assert adv.post("/esteira/protocolo", {"rel": rel, "data": amanha}).status == 400
    assert adv.post("/esteira/protocolo", {"rel": rel, "data": antiga}).status == 400
    assert adv.post("/esteira/protocolo", {"rel": rel, "data": hoje.isoformat(), "numero": "REC-1"}).status == 200
    assert adv.post("/esteira/protocolo", {"rel": rel, "data": hoje.isoformat(), "numero": "REC-2"}).status == 409