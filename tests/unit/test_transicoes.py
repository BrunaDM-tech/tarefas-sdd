"""Criação e mudanças de situação da Tarefa (funções puras)."""

from datetime import date

import pytest

from tarefas_sdd.dominio import NomeInvalido, Tarefa, nova_tarefa


def test_nova_tarefa_nasce_nao_feita_com_id_e_dia_recebidos() -> None:
    t = nova_tarefa("id-1", "Comprar pão", date(2026, 12, 9))

    assert t == Tarefa(id="id-1", nome="Comprar pão", dia=date(2026, 12, 9), feita=False)


def test_nova_tarefa_normaliza_o_nome() -> None:
    assert nova_tarefa("id-1", "  Pão ", date(2026, 12, 9)).nome == "Pão"


def test_nova_tarefa_com_nome_invalido_e_recusada() -> None:
    with pytest.raises(NomeInvalido):
        nova_tarefa("id-1", "   ", date(2026, 12, 9))
