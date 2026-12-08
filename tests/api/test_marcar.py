"""US3 – Marcar e desmarcar uma tarefa como feita: PATCH /tarefas/{id} (contracts/api.md)."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

PROBLEM_JSON = "application/problem+json"


def _registrar(cliente: TestClient, nome: str = "Ir ao dentista", dia: str = "2026-12-09") -> dict[str, Any]:
    resposta = cliente.post("/tarefas", json={"nome": nome, "dia": dia})
    assert resposta.status_code == 201
    return resposta.json()


def _marcar(cliente: TestClient, id: str, feita: Any) -> Any:
    return cliente.patch(f"/tarefas/{id}", json={"concluida": feita})


# --- Sucesso -----------------------------------------------------------------


def test_marcar_como_feita_devolve_a_tarefa_atualizada(cliente: TestClient) -> None:
    """Cenário 1."""
    tarefa = _registrar(cliente)

    resposta = _marcar(cliente, tarefa["id"], True)

    assert resposta.status_code == 200
    assert resposta.headers["content-type"].startswith("application/json")
    assert resposta.json() == {**tarefa, "concluida": True}


def test_desmarcar_volta_para_nao_feita(cliente: TestClient) -> None:
    """Cenário 2."""
    tarefa = _registrar(cliente)
    _marcar(cliente, tarefa["id"], True)

    resposta = _marcar(cliente, tarefa["id"], False)

    assert resposta.status_code == 200
    assert resposta.json() == {**tarefa, "concluida": False}


@pytest.mark.parametrize("feita", [True, False], ids=["marcar de novo", "desmarcar de novo"])
def test_repetir_a_mesma_acao_e_aceito_sem_mudanca(cliente: TestClient, feita: bool) -> None:
    """Cenário 3 (FR-010)."""
    tarefa = _registrar(cliente)
    primeira = _marcar(cliente, tarefa["id"], feita)

    segunda = _marcar(cliente, tarefa["id"], feita)

    assert segunda.status_code == 200
    assert segunda.json() == primeira.json() == {**tarefa, "concluida": feita}


def test_tarefa_de_dia_futuro_pode_ser_marcada(cliente: TestClient) -> None:
    """Cenário 5."""
    tarefa = _registrar(cliente, dia="2099-01-01")

    resposta = _marcar(cliente, tarefa["id"], True)

    assert resposta.status_code == 200
    assert resposta.json()["concluida"] is True


def test_mudanca_aparece_na_proxima_consulta_do_dia(cliente: TestClient) -> None:
    """SC-005 e SC-002 (registrar e depois marcar)."""
    tarefa = _registrar(cliente, nome="Caminhar 30 minutos", dia="2026-12-07")

    _marcar(cliente, tarefa["id"], True)
    consulta = cliente.get("/tarefas", params={"dia": "2026-12-07"})

    assert consulta.json() == {"dia": "2026-12-07", "tarefas": [{**tarefa, "concluida": True}]}


# --- Tarefa não encontrada (cenário 4) -----------------------------------------


@pytest.mark.parametrize(
    "id", ["3f2b8c1e-6a4d-4f0e-9a7b-2c1d5e8f9a01", "abc"], ids=["inexistente", "malformado"]
)
@pytest.mark.parametrize("feita", [True, False], ids=["marcar", "desmarcar"])
def test_tarefa_inexistente_devolve_404(cliente: TestClient, id: str, feita: bool) -> None:
    _registrar(cliente)

    resposta = _marcar(cliente, id, feita)

    assert resposta.status_code == 404
    assert resposta.headers["content-type"].startswith(PROBLEM_JSON)
    corpo = resposta.json()
    assert corpo["type"] == "/problemas/tarefa-nao-encontrada"
    assert corpo["title"] == "Tarefa não encontrada"
    assert corpo["status"] == 404
    assert corpo["detail"] == f"Não existe tarefa com o identificador '{id}'."
    assert corpo["instance"] == f"/tarefas/{id}"


# --- Corpo inválido ------------------------------------------------------------

MSG_BOOL = "Deve ser verdadeiro (true) ou falso (false)."


@pytest.mark.parametrize(
    ("corpo", "campo", "motivo"),
    [
        ({}, "concluida", "Campo obrigatório."),
        ({"concluida": "sim"}, "concluida", MSG_BOOL),
        ({"concluida": 1}, "concluida", MSG_BOOL),
        ({"concluida": "true"}, "concluida", MSG_BOOL),
        ({"concluida": True, "nome": "x"}, "nome", "Campo não aceito nesta operação."),
        ({"concluida": True, "dia": "2026-12-10"}, "dia", "Campo não aceito nesta operação."),
    ],
    ids=["sem feita", "texto", "número", "texto true", "com nome", "com dia"],
)
def test_corpo_invalido_e_recusado_sem_alterar_a_tarefa(
    cliente: TestClient, corpo: dict[str, Any], campo: str, motivo: str
) -> None:
    tarefa = _registrar(cliente)

    resposta = cliente.patch(f"/tarefas/{tarefa['id']}", json=corpo)

    assert resposta.status_code == 422
    assert resposta.headers["content-type"].startswith(PROBLEM_JSON)
    problema = resposta.json()
    assert problema["type"] == "/problemas/dados-invalidos"
    assert problema["instance"] == f"/tarefas/{tarefa['id']}"
    assert {"name": campo, "reason": motivo} in problema["invalidParams"]
    consulta = cliente.get("/tarefas", params={"dia": tarefa["dia"]})
    assert consulta.json()["tarefas"] == [tarefa]


def test_corpo_invalido_tem_prioridade_sobre_tarefa_inexistente(cliente: TestClient) -> None:
    """Validação do corpo acontece antes de buscar a tarefa (contracts/api.md)."""
    resposta = cliente.patch("/tarefas/nao-existe", json={"concluida": "sim"})

    assert resposta.status_code == 422
