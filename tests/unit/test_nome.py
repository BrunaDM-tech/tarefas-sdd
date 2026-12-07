"""normalizar_nome: FR-003 e FR-004."""

import pytest

from tarefas_sdd.dominio import NomeInvalido, normalizar_nome

MSG_EM_BRANCO = "O nome é obrigatório e não pode ficar em branco."
MSG_LONGO = "O nome pode ter no máximo 200 caracteres."


def test_nome_valido_volta_igual() -> None:
    assert normalizar_nome("Ir ao dentista") == "Ir ao dentista"


def test_remove_espacos_das_pontas() -> None:
    assert normalizar_nome("  Ir ao dentista  ") == "Ir ao dentista"


@pytest.mark.parametrize("nome", ["", "   ", "\t\n"])
def test_nome_vazio_ou_so_espacos_e_recusado(nome: str) -> None:
    with pytest.raises(NomeInvalido, match=MSG_EM_BRANCO):
        normalizar_nome(nome)


def test_nome_com_200_caracteres_e_aceito() -> None:
    nome = "a" * 200
    assert normalizar_nome(nome) == nome


def test_nome_com_201_caracteres_e_recusado() -> None:
    with pytest.raises(NomeInvalido, match=MSG_LONGO):
        normalizar_nome("a" * 201)


def test_limite_conta_depois_de_remover_espacos() -> None:
    assert normalizar_nome("  " + "a" * 200 + "  ") == "a" * 200


def test_nome_invalido_e_um_value_error() -> None:
    assert issubclass(NomeInvalido, ValueError)
