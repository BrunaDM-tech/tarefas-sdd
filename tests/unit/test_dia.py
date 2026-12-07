"""interpretar_dia: FR-005 (research R1)."""

from datetime import date

import pytest

from tarefas_sdd.dominio import DiaInvalido, interpretar_dia

MSG_DIA = "O dia deve ser uma data válida no formato AAAA-MM-DD."


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("2026-12-09", date(2026, 12, 9)),
        ("2024-02-29", date(2024, 2, 29)),
        ("2020-01-01", date(2020, 1, 1)),  # passado
        ("2099-12-31", date(2099, 12, 31)),  # futuro
    ],
)
def test_datas_validas_sao_aceitas(texto: str, esperado: date) -> None:
    assert interpretar_dia(texto) == esperado


@pytest.mark.parametrize(
    "texto",
    [
        "2026-02-30",
        "2025-02-29",
        "amanhã",
        "",
        "20261209",
        "2026-12-9",
        "09/12/2026",
        "2026-12-09T00:00:00",
        "2026-12-09T00:00:00Z",
        " 2026-12-09",
        "2026-W50-3",
    ],
)
def test_textos_que_nao_sao_data_valida_sao_recusados(texto: str) -> None:
    with pytest.raises(DiaInvalido, match=MSG_DIA):
        interpretar_dia(texto)


def test_dia_invalido_e_um_value_error() -> None:
    assert issubclass(DiaInvalido, ValueError)
