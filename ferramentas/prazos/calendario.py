#!/usr/bin/env python3
"""Calendário forense e dias úteis do Portal MA (Feira de Santana / BA).

Considera:
- Feriados nacionais fixos (inclui 20/11 - Consciência Negra, Lei 14.759/2023)
- Feriados móveis pela Páscoa (Carnaval seg/ter, Quinta e Sexta-feira Santa, Corpus Christi)
- Feriado estadual da Bahia (02/07)
- Feriados municipais de Feira de Santana (24/06 São João, 26/07 Senhora Sant'Ana)
- Feriados forenses da Lei 5.010/66 (11/08, 01/11, 08/12)
- Suspensão de prazos processuais: 20/12 a 20/01 (CPC art. 220 / CLT art. 775-A)
- Portarias/feriados extras opcionais em fonte/feriados_extras.json ({"AAAA-MM-DD": "Motivo"})

Uso para gerar/atualizar fonte/feriados.json (consumido pelo v2.js):
  python ferramentas/prazos/calendario.py
"""

import datetime
import json
from functools import lru_cache
from pathlib import Path

PORTAL_ROOT = Path(__file__).resolve().parents[2]
FONTE_FERIADOS = PORTAL_ROOT / "fonte" / "feriados.json"
EXTRAS_FILE = PORTAL_ROOT / "fonte" / "feriados_extras.json"


def pascoa(ano: int) -> datetime.date:
    """Algoritmo gregoriano (Meeus/Jones/Butcher) para o domingo de Páscoa."""
    a = ano % 19
    b = ano // 100
    c = ano % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    dia = ((h + l - 7 * m + 114) % 31) + 1
    return datetime.date(ano, mes, dia)


def ler_extras(caminho: Path | None = None) -> dict[datetime.date, str]:
    arq = caminho or EXTRAS_FILE
    if not arq.exists():
        return {}
    try:
        bruto = json.loads(arq.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    out: dict[datetime.date, str] = {}
    if isinstance(bruto, dict):
        for k, v in bruto.items():
            try:
                out[datetime.date.fromisoformat(str(k)[:10])] = str(v)
            except ValueError:
                continue
    return out


@lru_cache(maxsize=16)
def feriados_ano(ano: int, incluir_recesso: bool = True) -> dict[datetime.date, str]:
    D = datetime.date
    td = datetime.timedelta
    p = pascoa(ano)

    datas: dict[datetime.date, str] = {
        # Nacionais fixos
        D(ano, 1, 1): "Confraternização Universal",
        D(ano, 4, 21): "Tiradentes",
        D(ano, 5, 1): "Dia do Trabalho",
        D(ano, 9, 7): "Independência do Brasil",
        D(ano, 10, 12): "Nossa Senhora Aparecida",
        D(ano, 11, 2): "Finados",
        D(ano, 11, 15): "Proclamação da República",
        D(ano, 11, 20): "Dia Nacional de Zumbi e da Consciência Negra",
        D(ano, 12, 25): "Natal",
        # Móveis (nacionais e forenses Lei 5.010/66)
        p - td(days=48): "Carnaval (segunda-feira, forense)",
        p - td(days=47): "Carnaval (terça-feira, forense)",
        p - td(days=3): "Quinta-feira Santa (forense)",
        p - td(days=2): "Sexta-feira Santa",
        p + td(days=60): "Corpus Christi",
        # Estadual (Bahia) e Municipais (Feira de Santana)
        D(ano, 6, 24): "São João (Feira de Santana)",
        D(ano, 7, 2): "Independência da Bahia",
        D(ano, 7, 26): "Senhora Sant'Ana (Feira de Santana)",
        # Forenses fixos (Lei 5.010/66)
        D(ano, 8, 11): "Dia do Advogado / Criação dos Cursos Jurídicos (forense)",
        D(ano, 11, 1): "Todos os Santos (forense)",
        D(ano, 12, 8): "Dia da Justiça (forense)",
    }

    if incluir_recesso:
        for dia in range(1, 21):
            datas.setdefault(
                D(ano, 1, dia), "Suspensão de prazos (CPC art. 220 / CLT art. 775-A)"
            )
        for dia in range(20, 32):
            datas.setdefault(
                D(ano, 12, dia), "Suspensão de prazos (CPC art. 220 / CLT art. 775-A)"
            )

    return datas


def eh_dia_util(
    d: datetime.date,
    incluir_recesso: bool = True,
    extras: dict[datetime.date, str] | None = None,
) -> bool:
    if d.weekday() >= 5:
        return False
    if d in feriados_ano(d.year, incluir_recesso=incluir_recesso):
        return False
    ex = ler_extras() if extras is None else extras
    return d not in ex


def dias_uteis_entre(
    a: datetime.date | None,
    b: datetime.date | None,
    incluir_recesso: bool = True,
    extras: dict[datetime.date, str] | None = None,
) -> int | None:
    """Dias úteis de a até b (b depois de a = positivo; antes = negativo)."""
    if not a or not b:
        return None
    if a == b:
        return 0
    ex = ler_extras() if extras is None else extras
    sinal = 1 if b > a else -1
    x, y = (a, b) if sinal > 0 else (b, a)
    n = 0
    while x < y:
        x += datetime.timedelta(days=1)
        if eh_dia_util(x, incluir_recesso=incluir_recesso, extras=ex):
            n += 1
    return n * sinal


def subtrair_dias_uteis(
    d: datetime.date,
    n: int,
    incluir_recesso: bool = True,
    extras: dict[datetime.date, str] | None = None,
) -> datetime.date:
    """Retorna a data correspondente a n dias úteis antes de d."""
    ex = ler_extras() if extras is None else extras
    atual = d
    cont = 0
    while cont < n:
        atual -= datetime.timedelta(days=1)
        if eh_dia_util(atual, incluir_recesso=incluir_recesso, extras=ex):
            cont += 1
    return atual


def exportar_json(
    destino: Path | None = None,
    anos: tuple[int, ...] | None = None,
    incluir_recesso: bool = True,
) -> Path:
    hoje = datetime.date.today()
    lista_anos = anos or (hoje.year - 1, hoje.year, hoje.year + 1)
    todas: dict[str, str] = {}
    for ano in lista_anos:
        for dt, desc in sorted(
            feriados_ano(ano, incluir_recesso=incluir_recesso).items()
        ):
            todas[dt.isoformat()] = desc
    for dt, desc in sorted(ler_extras().items()):
        todas[dt.isoformat()] = desc

    payload = {
        "gerado_em": f"{datetime.datetime.now():%Y-%m-%dT%H:%M}",
        "anos": list(lista_anos),
        "recesso_incluido": incluir_recesso,
        "regra": "Nacionais, móveis, BA, Feira de Santana, forenses (Lei 5.010/66) e suspensão 20/12 a 20/01.",
        "datas": dict(sorted(todas.items())),
    }
    alvo = destino or FONTE_FERIADOS
    alvo.parent.mkdir(parents=True, exist_ok=True)
    alvo.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    return alvo


if __name__ == "__main__":
    arq = exportar_json()
    print(f"Feriados exportados em {arq}")
