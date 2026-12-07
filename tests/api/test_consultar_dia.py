"""US2 – Ver as tarefas de um dia: GET /tarefas?dia=AAAA-MM-DD (contracts/api.md)."""

import time
from datetime import date, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from tarefas_sdd.dominio import nova_tarefa

PROBLEM_JSON = "application/problem+json"


def _registrar(cliente: TestClient, nome: str, dia: str) -> dict[str, Any]:
    resposta = cliente.post("/tarefas", json={"nome": nome, "dia": dia})
    assert resposta.status_code == 201
    return resposta.json()


def test_devolve_o_dia_com_so_as_tarefas_dele_na_ordem_de_registro(cliente: TestClient) -> None:
    """Cenário 1."""
    a = _registrar(cliente, "A", "2026-12-09")
    _registrar(cliente, "B", "2026-12-10")
    c = _registrar(cliente, "C", "2026-12-09")

    resposta = cliente.get("/tarefas", params={"dia": "2026-12-09"})

    assert resposta.status_code == 200
    assert resposta.headers["content-type"].startswith("application/json")
    assert resposta.json() == {"dia": "2026-12-09", "tarefas": [a, c]}


def test_dia_sem_tarefas_devolve_o_dia_com_lista_vazia(cliente: TestClient) -> None:
    """Cenário 2: o dia continua existindo na agenda."""
    _registrar(cliente, "A", "2026-12-09")

    resposta = cliente.get("/tarefas", params={"dia": "2026-12-11"})

    assert resposta.status_code == 200
    assert resposta.json() == {"dia": "2026-12-11", "tarefas": []}


def test_agenda_vazia_tambem_devolve_o_dia(cliente: TestClient) -> None:
    resposta = cliente.get("/tarefas", params={"dia": "2026-12-09"})

    assert resposta.status_code == 200
    assert resposta.json() == {"dia": "2026-12-09", "tarefas": []}


@pytest.mark.parametrize(
    ("params", "motivo"),
    [
        ({}, "Campo obrigatório."),
        ({"dia": "amanhã"}, "O dia deve ser uma data válida no formato AAAA-MM-DD."),
        ({"dia": "2026-02-30"}, "O dia deve ser uma data válida no formato AAAA-MM-DD."),
        ({"dia": "2026-12-09T00:00:00"}, "O dia deve ser uma data válida no formato AAAA-MM-DD."),
    ],
    ids=["sem dia", "por extenso", "inexistente", "com horário"],
)
def test_consulta_sem_dia_ou_com_dia_invalido_e_recusada(
    cliente: TestClient, params: dict[str, str], motivo: str
) -> None:
    """Cenário 3."""
    resposta = cliente.get("/tarefas", params=params)

    assert resposta.status_code == 422
    assert resposta.headers["content-type"].startswith(PROBLEM_JSON)
    corpo = resposta.json()
    assert corpo["type"] == "/problemas/dados-invalidos"
    assert corpo["instance"] == "/tarefas"
    assert corpo["invalidParams"] == [{"name": "dia", "reason": motivo}]


def test_consulta_de_um_dia_com_1000_tarefas_leva_menos_de_1_segundo(
    cliente: TestClient,
) -> None:
    """SC-006."""
    repo = cliente.app.state.repositorio
    inicio = date(2026, 12, 1)
    for i in range(1000):
        repo.adicionar(nova_tarefa(repo.novo_id(), f"Tarefa {i}", inicio + timedelta(days=i % 10)))

    comeco = time.perf_counter()
    resposta = cliente.get("/tarefas", params={"dia": "2026-12-05"})
    duracao = time.perf_counter() - comeco

    assert resposta.status_code == 200
    assert len(resposta.json()["tarefas"]) == 100
    assert duracao < 1.0
