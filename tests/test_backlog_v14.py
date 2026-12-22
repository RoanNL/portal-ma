import json
import sys
from pathlib import Path

PRAZOS_DIR = Path(__file__).resolve().parents[1] / "ferramentas" / "prazos"
if str(PRAZOS_DIR) not in sys.path:
    sys.path.insert(0, str(PRAZOS_DIR))

import gerar_painel_prazos as gpp  # noqa: E402
import servidor  # noqa: E402


def test_alerta_rev2_aberta_barrada_e_limpeza_ao_salvar(novo_cliente, servidor_http):
    _, amb = servidor_http
    base = "Recurso - Autor x Re - 0000999-11"
    rel = f"Conferencia_do_dia/Prazos/Prazos/{base}_rev.docx"
    amb["criar_docx"](amb["pz"] / rel, texto="Versão _rev.")

    adv = novo_cliente()
    adv.entrar("adv@teste.adv.br", "SenhaAdv@2026")

    # 1. Abre _rev2 -> deve aparecer em alertas como 'aberta'
    assert adv.post("/esteira/abrir", {"rel": rel}).status == 200
    est = adv.get("/privado/esteira.json?f=1").json()
    assert len(est["alertas"]) == 1
    assert est["alertas"][0]["status"] == "aberta"
    assert est["alertas"][0]["sufixo"] == "_rev2"
    assert est["alertas"][0]["quem"] == "Adv Teste"

    # 2. Edita com vermelho e tenta salvar -> barrada (422) e alerta vira 'barrada' com lista de erros
    rev2 = amb["pz"] / f"Conferencia_do_dia/Prazos/Prazos/{base}_rev2.docx"
    amb["criar_docx"](rev2, texto="Trecho em vermelho", cor_hex="CC1414")
    assert adv.post("/esteira/salvar", {"rel": rel}).status == 422
    est2 = adv.get("/privado/esteira.json?f=1").json()
    assert len(est2["alertas"]) == 1
    assert est2["alertas"][0]["status"] == "barrada"
    assert any("vermelho" in e for e in est2["alertas"][0]["erros"])

    # 3. Corrige e salva -> alerta some
    amb["criar_docx"](rev2, texto="Peça revisada e limpa.", cor_hex="000000")
    assert adv.post("/esteira/salvar", {"rel": rel}).status == 200
    est3 = adv.get("/privado/esteira.json?f=1").json()
    assert est3["alertas"] == []


def test_ler_pje_aceita_ponto_e_virgula_e_virgula(tmp_path, monkeypatch):
    monkeypatch.setattr(gpp, "PAI", tmp_path)

    # Sem arquivo
    nome, mapa = gpp.ler_pje()
    assert nome is None and mapa == {}

    # Com ponto e vírgula e acento em situação
    csv_pje = tmp_path / "Prazos vencidos - conferencia PJe (2026-12-22).csv"
    csv_pje.write_text("id8;situação\nabcd1234;Protocolado em 20/12\n", encoding="utf-8-sig")
    nome, mapa = gpp.ler_pje()
    assert nome == csv_pje.name
    assert mapa == {"abcd1234": "Protocolado em 20/12"}


def test_gerar_painel_prazos_integra_conferencia_pje(tmp_path, monkeypatch):
    pai = tmp_path / "paineis"
    pai.mkdir()
    lev = pai / "Juridiq - tarefas vencidas todos os quadros - levantamento (2026-12-22).csv"
    lev.write_text(
        "id8;quadro;coluna;categoria;tipo;prefixo;titulo;processo;data_inicial;data_final;"
        "fatal_no_titulo;concluida_em;precisa_validacao;validada;responsaveis;prioridade;criada_em;alertas\n"
        "12345678;SETOR - PRAZOS;A FAZER;A;PRAZO (PRZ/FATAL);PRZ;PRZ - Autor x Re;0000123-45.2026.5.05.0191;"
        "2026-12-01;2026-12-10;2026-12-15;;nao;nao;Adv Teste;Alta;2026-12-01;\n",
        encoding="utf-8-sig",
    )
    pje = pai / "Prazos vencidos - conferencia PJe (2026-12-22).csv"
    pje.write_text("id8;situacao\n12345678;Prazo em curso no PJe\n", encoding="utf-8-sig")

    saida = tmp_path / "painel-prazos.json"
    monkeypatch.setattr(gpp, "PAI", pai)
    monkeypatch.setattr(gpp, "SAIDA", saida)
    monkeypatch.setattr(gpp, "I", tmp_path)

    gpp.main()
    dados = json.loads(saida.read_text(encoding="utf-8"))
    assert dados["conferencia_pje"] == pje.name
    assert dados["conferencia_pje_falta"] == ""
    vencidos = next(s for s in dados["secoes"] if s["id"] == "vencidos")
    assert len(vencidos["itens"]) == 1
    assert vencidos["itens"][0]["situacao_pje"] == "Prazo em curso no PJe"