"""Criação e mudanças de situação da Tarefa (funções puras)."""

from datetime import date

import pytest

from tarefas_sdd.dominio import NomeInvalido, Tarefa, desmarcar, marcar_feita, nova_tarefa


def test_nova_tarefa_nasce_nao_feita_com_id_e_dia_recebidos() -> None:
    t = nova_tarefa("id-1", "Comprar pão", date(2026, 12, 9))

    assert t == Tarefa(id="id-1", nome="Comprar pão", dia=date(2026, 12, 9), feita=False)


def test_nova_tarefa_normaliza_o_nome() -> None:
    assert nova_tarefa("id-1", "  Pão ", date(2026, 12, 9)).nome == "Pão"


def test_nova_tarefa_com_nome_invalido_e_recusada() -> None:
    with pytest.raises(NomeInvalido):
        nova_tarefa("id-1", "   ", date(2026, 12, 9))


# --- Marcar e desmarcar (FR-009, FR-010) --------------------------------------

NAO_FEITA = Tarefa(id="id-1", nome="Pão", dia=date(2026, 12, 9), feita=False)
FEITA = Tarefa(id="id-1", nome="Pão", dia=date(2026, 12, 9), feita=True)


def test_marcar_feita_muda_para_feita() -> None:
    assert marcar_feita(NAO_FEITA) == FEITA


def test_desmarcar_volta_para_nao_feita() -> None:
    assert desmarcar(FEITA) == NAO_FEITA


def test_marcar_uma_tarefa_ja_feita_nao_muda_nada() -> None:
    assert marcar_feita(FEITA) == FEITA


def test_desmarcar_uma_tarefa_ja_nao_feita_nao_muda_nada() -> None:
    assert desmarcar(NAO_FEITA) == NAO_FEITA


def test_marcar_e_desmarcar_nao_alteram_id_nome_nem_dia() -> None:
    for resultado in (marcar_feita(NAO_FEITA), desmarcar(FEITA)):
        assert (resultado.id, resultado.nome, resultado.dia) == ("id-1", "Pão", date(2026, 12, 9))


def test_marcar_nao_altera_a_tarefa_original() -> None:
    marcar_feita(NAO_FEITA)

    assert NAO_FEITA.feita is False


def test_tarefa_de_dia_futuro_pode_ser_marcada() -> None:
    futura = Tarefa(id="id-2", nome="Viajar", dia=date(2099, 1, 1), feita=False)

    assert marcar_feita(futura).feita is True
