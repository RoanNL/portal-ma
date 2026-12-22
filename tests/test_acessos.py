import time

import acessos


def test_nasc_digitos_aceita_formatos_comuns():
    assert acessos.nasc_digitos("13/08/1984") == "13081984"
    assert acessos.nasc_digitos("13-08-1984") == "13081984"
    assert acessos.nasc_digitos("13.08.1984") == "13081984"
    assert acessos.nasc_digitos("13 08 1984") == "13081984"
    assert acessos.nasc_digitos("13081984") == "13081984"
    assert acessos.nasc_digitos("abc") == "abc"


def test_primeiro_acesso_e_troca_obrigatoria(ambiente):
    banco = ambiente["banco"]

    tk, u = banco.entrar("novo@teste.adv.br", "13/08/1999")
    assert tk is not None
    assert u["email"] == "novo@teste.adv.br"
    assert banco.sessao(tk)["trocar"] is True

    # Validações de troca de senha
    assert "8 caracteres" in banco.trocar(tk, "", "curta", "curta")
    assert "data de nascimento" in banco.trocar(tk, "", "13081999", "13081999")
    assert "data de nascimento" in banco.trocar(tk, "", "13/08/1999", "13/08/1999")
    assert "não são iguais" in banco.trocar(tk, "", "SenhaNova1", "SenhaNova2")

    # Troca válida libera a sessão
    assert banco.trocar(tk, "", "SenhaNova@2026", "SenhaNova@2026") is None
    assert banco.sessao(tk)["trocar"] is False

    # Troca subsequente exige senha atual e diferente
    assert "atual não confere" in banco.trocar(tk, "errada", "OutraSenha@2026", "OutraSenha@2026")
    assert "diferente da atual" in banco.trocar(tk, "SenhaNova@2026", "SenhaNova@2026", "SenhaNova@2026")


def test_bloqueio_apos_cinco_erros(ambiente):
    banco = ambiente["banco"]
    for _ in range(acessos.MAX_ERROS - 1):
        tk, msg = banco.entrar("adv@teste.adv.br", "errada")
        assert tk is None
        assert "5 erros" in msg

    tk, msg = banco.entrar("adv@teste.adv.br", "errada")
    assert tk is None
    assert "bloqueado depois de 5" in msg

    # Mesmo com a senha certa, segue bloqueado até desbloqueio manual
    tk, msg = banco.entrar("adv@teste.adv.br", "SenhaAdv@2026")
    assert tk is None
    assert "bloqueado" in msg.lower()


def test_sessao_expira_e_sair_encerra(ambiente):
    banco = ambiente["banco"]
    tk, _ = banco.entrar("adv@teste.adv.br", "SenhaAdv@2026")
    assert banco.sessao(tk) is not None

    acessos._SESS[tk]["criada"] = time.time() - acessos.DURACAO - 5
    assert banco.sessao(tk) is None

    tk2, _ = banco.entrar("adv@teste.adv.br", "SenhaAdv@2026")
    banco.sair(tk2)
    assert banco.sessao(tk2) is None


def test_lista_nao_expoe_hashes(ambiente):
    lista = ambiente["banco"].lista()
    assert len(lista["usuarios"]) > 0
    for u in lista["usuarios"]:
        assert "senha" not in u
        assert "inicial" not in u
        assert "hash" not in u
        assert "sal" not in u


def test_regras_administrativas_acessos(ambiente):
    banco = ambiente["banco"]
    tk_ceo, ceo = banco.entrar("ceo@teste.adv.br", "SenhaCeo@2026")
    tk_fin, fin = banco.entrar("cfin@teste.adv.br", "SenhaFin@2026")
    tk_adv, adv = banco.entrar("adv@teste.adv.br", "SenhaAdv@2026")
    tk_est, est = banco.entrar("est@teste.adv.br", "SenhaEst@2026")

    # Advogado não mexe em acessos
    ok, _ = banco.acao(adv, "bloquear", est["email"])
    assert not ok

    # Financeiro (Lucas) não altera CEO, não se bloqueia, não vira CEO e não troca o próprio perfil
    assert not banco.acao(fin, "bloquear", ceo["email"])[0]
    assert not banco.acao(fin, "bloquear", fin["email"])[0]
    assert not banco.acao(fin, "perfil", adv["email"], "ceo")[0]
    assert not banco.acao(fin, "perfil", fin["email"], "adv")[0]

    # CEO redefine senha de estagiária e encerra a sessão ativa dela
    ok, _ = banco.acao(ceo, "redefinir", est["email"])
    assert ok
    assert banco.sessao(tk_est) is None
    tk_novo, u_novo = banco.entrar("est@teste.adv.br", "13081999")
    assert tk_novo is not None
    assert u_novo["senha"] is None
    assert banco.sessao(tk_novo)["trocar"] is True
    assert banco.sessao(tk_ceo) is not None
    assert banco.sessao(tk_fin) is not None