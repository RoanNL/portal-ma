import datetime
import json
import sys
from pathlib import Path

PRAZOS_DIR = Path(__file__).resolve().parents[1] / "ferramentas" / "prazos"
if str(PRAZOS_DIR) not in sys.path:
    sys.path.insert(0, str(PRAZOS_DIR))

import calendario  # noqa: E402
import gerar_painel_prazos as gpp  # noqa: E402


def test_pascoa_e_feriados_moveis():
    assert calendario.pascoa(2026) == datetime.date(2026, 4, 5)
    assert calendario.pascoa(2027) == datetime.date(2027, 3, 28)

    f26 = calendario.feriados_ano(2026)
    assert datetime.date(2026, 2, 16) in f26  # Carnaval seg
    assert datetime.date(2026, 2, 17) in f26  # Carnaval ter
    assert datetime.date(2026, 4, 2) in f26   # Quinta-feira Santa
    assert datetime.date(2026, 4, 3) in f26   # Sexta-feira Santa
    assert datetime.date(2026, 6, 4) in f26   # Corpus Christi


def test_feriados_locais_forenses_e_recesso():
    f26 = calendario.feriados_ano(2026)
    assert datetime.date(2026, 6, 24) in f26  # São João (Feira de Santana)
    assert datetime.date(2026, 7, 2) in f26   # Independência da Bahia
    assert datetime.date(2026, 7, 26) in f26  # Senhora Sant'Ana
    assert datetime.date(2026, 8, 11) in f26  # Dia do Advogado (forense)
    assert datetime.date(2026, 11, 20) in f26 # Consciência Negra
    assert datetime.date(2026, 12, 8) in f26  # Dia da Justiça (forense)
    assert datetime.date(2026, 12, 20) in f26 # Início da suspensão
    assert datetime.date(2026, 1, 20) in f26  # Fim da suspensão
    assert datetime.date(2026, 1, 21) not in f26


def test_dias_uteis_pula_feriado_e_recesso():
    # Quinta 01/04/2026? Não: 01/04/2026 é quarta, 02/04 Quinta Santa, 03/04 Sexta Santa, 04-05 fds, 06/04 segunda
    assert calendario.dias_uteis_entre(datetime.date(2026, 4, 1), datetime.date(2026, 4, 6), extras={}) == 1
    assert calendario.dias_uteis_entre(datetime.date(2026, 4, 6), datetime.date(2026, 4, 1), extras={}) == -1

    # Entre 18/12/2026 (sexta) e 21/01/2027 (quinta): só 21/01 conta como dia útil
    assert calendario.dias_uteis_entre(datetime.date(2026, 12, 18), datetime.date(2027, 1, 21), extras={}) == 1

    # Subtrair 2 dias úteis de segunda 06/04/2026 pula Sexta e Quinta Santa -> terça 31/03/2026
    assert calendario.subtrair_dias_uteis(datetime.date(2026, 4, 6), 2, extras={}) == datetime.date(2026, 3, 31)


def test_portaria_extra_desconta_dia_util():
    extra = {datetime.date(2026, 3, 18): "Portaria TRT5 - suspensão de prazos"}
    assert not calendario.eh_dia_util(datetime.date(2026, 3, 18), extras=extra)
    assert calendario.dias_uteis_entre(datetime.date(2026, 3, 17), datetime.date(2026, 3, 19), extras=extra) == 1


def test_exportar_json_e_gerar_painel_usam_calendario(tmp_path, monkeypatch):
    out = calendario.exportar_json(destino=tmp_path / "feriados.json", anos=(2026, 2027))
    dados = json.loads(out.read_text(encoding="utf-8"))
    assert "2026-07-02" in dados["datas"]
    assert "2027-01-20" in dados["datas"]

    monkeypatch.setattr(gpp, "HOJE", datetime.date(2026, 4, 1))
    assert gpp.du(datetime.date(2026, 4, 6)) == 1
    assert gpp.du_entre(datetime.date(2026, 4, 1), datetime.date(2026, 4, 6)) == 1