"""RepositorioEmMemoria: guarda tarefas, sem regras de negócio."""

from dataclasses import replace
from datetime import date
from uuid import UUID

import pytest

from tarefas_sdd.dominio import Tarefa, TarefaNaoEncontrada
from tarefas_sdd.repositorio import RepositorioEmMemoria


def _tarefa(id: str, nome: str = "Tarefa", dia: date = date(2026, 12, 9)) -> Tarefa:
    return Tarefa(id=id, nome=nome, dia=dia, feita=False)


def test_novo_id_gera_uuid4_diferente_a_cada_chamada() -> None:
    repo = RepositorioEmMemoria()

    ids = {repo.novo_id() for _ in range(100)}

    assert len(ids) == 100
    for id in ids:
        assert UUID(id).version == 4


def test_repositorio_novo_comeca_vazio() -> None:
    assert RepositorioEmMemoria().listar() == []


def test_listar_devolve_na_ordem_de_insercao() -> None:
    repo = RepositorioEmMemoria()
    a, b, c = _tarefa("a"), _tarefa("b"), _tarefa("c")

    repo.adicionar(a)
    repo.adicionar(b)
    repo.adicionar(c)

    assert repo.listar() == [a, b, c]


def test_obter_devolve_a_tarefa_salva() -> None:
    repo = RepositorioEmMemoria()
    a = _tarefa("a")
    repo.adicionar(a)

    assert repo.obter("a") == a


def test_salvar_substitui_mantendo_a_posicao() -> None:
    repo = RepositorioEmMemoria()
    a, b, c = _tarefa("a"), _tarefa("b"), _tarefa("c")
    for t in (a, b, c):
        repo.adicionar(t)

    b_feita = replace(b, feita=True)
    repo.salvar(b_feita)

    assert repo.listar() == [a, b_feita, c]
    assert repo.obter("b").feita is True


@pytest.mark.parametrize("id", ["nao-existe", "abc"])
def test_obter_tarefa_inexistente_levanta_tarefa_nao_encontrada(id: str) -> None:
    repo = RepositorioEmMemoria()
    repo.adicionar(_tarefa("a"))

    with pytest.raises(TarefaNaoEncontrada, match=f"Não existe tarefa com o identificador '{id}'."):
        repo.obter(id)


def test_tarefa_nao_encontrada_e_um_lookup_error() -> None:
    assert issubclass(TarefaNaoEncontrada, LookupError)
