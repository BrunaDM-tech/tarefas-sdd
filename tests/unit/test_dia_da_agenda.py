"""dia_da_agenda: FR-007 e FR-008 (função pura)."""

from datetime import date

from tarefas_sdd.dominio import DiaDaAgenda, Tarefa, dia_da_agenda

DIA_09 = date(2026, 12, 9)
DIA_10 = date(2026, 12, 10)
DIA_11 = date(2026, 12, 11)

A = Tarefa(id="a", nome="A", dia=DIA_09, feita=False)
B = Tarefa(id="b", nome="B", dia=DIA_10, feita=False)
C = Tarefa(id="c", nome="C", dia=DIA_09, feita=True)


def test_devolve_o_dia_com_so_as_tarefas_dele_na_mesma_ordem() -> None:
    assert dia_da_agenda([A, B, C], DIA_09) == DiaDaAgenda(dia=DIA_09, tarefas=(A, C))


def test_dia_sem_tarefas_continua_existindo_com_lista_vazia() -> None:
    assert dia_da_agenda([A, B, C], DIA_11) == DiaDaAgenda(dia=DIA_11, tarefas=())


def test_sem_nenhuma_tarefa_devolve_o_dia_vazio() -> None:
    assert dia_da_agenda([], DIA_09) == DiaDaAgenda(dia=DIA_09, tarefas=())


def test_inclui_tarefas_feitas_e_nao_feitas() -> None:
    tarefas = dia_da_agenda([A, C], DIA_09).tarefas

    assert [t.feita for t in tarefas] == [False, True]


def test_nao_altera_a_sequencia_recebida() -> None:
    entrada = [A, B, C]

    dia_da_agenda(entrada, DIA_09)

    assert entrada == [A, B, C]
