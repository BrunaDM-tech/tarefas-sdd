"""US1 – Registrar uma tarefa num dia: POST /tarefas (contracts/api.md)."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

PROBLEM_JSON = "application/problem+json"
MSG_NOME_EM_BRANCO = "O nome é obrigatório e não pode ficar em branco."
MSG_NOME_LONGO = "O nome pode ter no máximo 200 caracteres."
MSG_DIA = "O dia deve ser uma data válida no formato AAAA-MM-DD."


# --- Sucesso -----------------------------------------------------------------


def test_registra_tarefa_com_nome_e_dia(cliente: TestClient) -> None:
    """Cenário 1: tarefa guardada com id único, nome, dia e "não feita"."""
    resposta = cliente.post("/tarefas", json={"nome": "Ir ao dentista", "dia": "2026-12-09"})

    assert resposta.status_code == 201
    assert resposta.headers["content-type"].startswith("application/json")
    corpo = resposta.json()
    assert set(corpo) == {"id", "nome", "dia", "concluida"}
    assert corpo["nome"] == "Ir ao dentista"
    assert corpo["dia"] == "2026-12-09"
    assert corpo["concluida"] is False
    assert corpo["id"]
    assert resposta.headers["location"] == f"/tarefas/{corpo['id']}"


def test_tarefa_registrada_hoje_nasce_nao_feita(cliente: TestClient) -> None:
    """Cenário 2: mesmo que já tenha sido cumprida, nasce "não feita"."""
    resposta = cliente.post("/tarefas", json={"nome": "Caminhar 30 minutos", "dia": "2026-12-07"})

    assert resposta.status_code == 201
    assert resposta.json()["concluida"] is False


def test_nome_volta_sem_espacos_nas_pontas(cliente: TestClient) -> None:
    resposta = cliente.post("/tarefas", json={"nome": "  Ir ao dentista  ", "dia": "2026-12-09"})

    assert resposta.status_code == 201
    assert resposta.json()["nome"] == "Ir ao dentista"


def test_dia_no_passado_e_aceito(cliente: TestClient) -> None:
    resposta = cliente.post("/tarefas", json={"nome": "Algo esquecido", "dia": "2020-01-01"})

    assert resposta.status_code == 201
    assert resposta.json()["dia"] == "2020-01-01"


def test_registros_iguais_geram_ids_diferentes(cliente: TestClient) -> None:
    dados = {"nome": "Comprar pão", "dia": "2026-12-09"}

    primeira = cliente.post("/tarefas", json=dados).json()
    segunda = cliente.post("/tarefas", json=dados).json()

    assert primeira["id"] != segunda["id"]
    assert len(cliente.app.state.repositorio.listar()) == 2


# --- Recusas (cenários 3 e 4) --------------------------------------------------


CASOS_INVALIDOS: list[tuple[str, dict[str, Any], str, str]] = [
    ("sem nome", {"dia": "2026-12-09"}, "nome", "Campo obrigatório."),
    ("nome vazio", {"nome": "", "dia": "2026-12-09"}, "nome", MSG_NOME_EM_BRANCO),
    ("nome só espaços", {"nome": "   ", "dia": "2026-12-09"}, "nome", MSG_NOME_EM_BRANCO),
    ("nome número", {"nome": 123, "dia": "2026-12-09"}, "nome", "Deve ser um texto."),
    ("nome longo", {"nome": "a" * 201, "dia": "2026-12-09"}, "nome", MSG_NOME_LONGO),
    ("sem dia", {"nome": "Pão"}, "dia", "Campo obrigatório."),
    ("dia inexistente", {"nome": "Pão", "dia": "2026-02-30"}, "dia", MSG_DIA),
    ("dia por extenso", {"nome": "Pão", "dia": "amanhã"}, "dia", MSG_DIA),
    ("dia com horário", {"nome": "Pão", "dia": "2026-12-09T00:00:00Z"}, "dia", MSG_DIA),
    ("dia numérico", {"nome": "Pão", "dia": 1765238400}, "dia", "Deve ser um texto."),
    (
        "feita no registro",
        {"nome": "Pão", "dia": "2026-12-09", "concluida": True},
        "concluida",
        "Campo não aceito nesta operação.",
    ),
]


def _confere_problema_dados_invalidos(resposta: Any, campo: str, motivo: str) -> None:
    assert resposta.status_code == 422
    assert resposta.headers["content-type"].startswith(PROBLEM_JSON)
    corpo = resposta.json()
    assert corpo["type"] == "/problemas/dados-invalidos"
    assert corpo["title"] == "Dados inválidos"
    assert corpo["status"] == 422
    assert corpo["detail"]
    assert corpo["instance"] == "/tarefas"
    assert {"name": campo, "reason": motivo} in corpo["invalidParams"]


@pytest.mark.parametrize(
    ("dados", "campo", "motivo"),
    [caso[1:] for caso in CASOS_INVALIDOS],
    ids=[caso[0] for caso in CASOS_INVALIDOS],
)
def test_registro_invalido_e_recusado_sem_guardar_nada(
    cliente: TestClient, dados: dict[str, Any], campo: str, motivo: str
) -> None:
    resposta = cliente.post("/tarefas", json=dados)

    _confere_problema_dados_invalidos(resposta, campo, motivo)
    assert cliente.app.state.repositorio.listar() == []


def test_corpo_que_nao_e_objeto_e_recusado(cliente: TestClient) -> None:
    resposta = cliente.post("/tarefas", json=[])

    _confere_problema_dados_invalidos(resposta, "body", "O corpo deve ser um objeto JSON.")
    assert cliente.app.state.repositorio.listar() == []


def test_json_com_sintaxe_invalida_e_recusado(cliente: TestClient) -> None:
    resposta = cliente.post(
        "/tarefas", content="{bad", headers={"Content-Type": "application/json"}
    )

    _confere_problema_dados_invalidos(resposta, "body", "O corpo deve ser um objeto JSON.")
    assert cliente.app.state.repositorio.listar() == []
