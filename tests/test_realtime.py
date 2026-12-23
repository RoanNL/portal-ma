import asyncio

from backend.app.realtime import RealTimeBroker, montar_evento


def test_broker_entrega_para_todos_quando_nao_restrito():
    b = RealTimeBroker()
    ceo = b.assinar("ceo")
    coord = b.assinar("coord", setor="Prazos")

    ev = montar_evento("snapshot", "painel-estrategico", restrito_ceo=False)
    entregues = b.publicar(ev)

    assert entregues == 2
    assert ceo.queue.get_nowait()["chave"] == "painel-estrategico"
    assert coord.queue.get_nowait()["chave"] == "painel-estrategico"


def test_broker_filtra_evento_restrito_apenas_para_ceo():
    b = RealTimeBroker()
    ceo = b.assinar("ceo")
    coord = b.assinar("coord")
    lider = b.assinar("lider", setor="Execuções")

    ev = montar_evento("snapshot", "ceo", restrito_ceo=True)
    entregues = b.publicar(ev)

    assert entregues == 1
    assert ceo.queue.get_nowait()["chave"] == "ceo"
    assert coord.queue.empty()
    assert lider.queue.empty()


def test_broker_descarta_evento_mais_antigo_quando_fila_lota():
    b = RealTimeBroker(max_fila=2)
    sub = b.assinar("ceo")

    b.publicar(montar_evento("snapshot", "a"))
    b.publicar(montar_evento("snapshot", "b"))
    b.publicar(montar_evento("snapshot", "c"))

    assert sub.queue.get_nowait()["chave"] == "b"
    assert sub.queue.get_nowait()["chave"] == "c"


def test_broker_cancelar_remove_assinante():
    b = RealTimeBroker()
    sub = b.assinar("adv")
    assert b.total_conectados == 1
    b.cancelar(sub)
    assert b.total_conectados == 0
    assert b.publicar(montar_evento("esteira", "peca")) == 0