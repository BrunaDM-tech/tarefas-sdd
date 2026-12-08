"""T044: o OpenAPI documenta os erros reais (Problem Details), não o HTTPValidationError padrão."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

REF_PROBLEMA = {"$ref": "#/components/schemas/Problema"}

ERROS_DOCUMENTADOS = [
    ("/tarefas", "post", "422"),
    ("/tarefas", "get", "422"),
    ("/tarefas/{id}", "patch", "404"),
    ("/tarefas/{id}", "patch", "422"),
]


@pytest.fixture
def openapi(cliente: TestClient) -> dict[str, Any]:
    resposta = cliente.get("/openapi.json")
    assert resposta.status_code == 200
    return resposta.json()


@pytest.mark.parametrize(
    ("caminho", "metodo", "status"),
    ERROS_DOCUMENTADOS,
    ids=[f"{m.upper()} {c} {s}" for c, m, s in ERROS_DOCUMENTADOS],
)
def test_erro_documentado_como_problem_json(
    openapi: dict[str, Any], caminho: str, metodo: str, status: str
) -> None:
    respostas = openapi["paths"][caminho][metodo]["responses"]

    assert status in respostas
    assert respostas[status]["description"]
    assert respostas[status]["content"] == {"application/problem+json": {"schema": REF_PROBLEMA}}


def test_modelo_problema_tem_os_campos_do_contrato(openapi: dict[str, Any]) -> None:
    schemas = openapi["components"]["schemas"]
    problema = schemas["Problema"]

    assert set(problema["properties"]) == {"type", "title", "status", "detail", "instance", "invalidParams"}
    assert set(problema["required"]) == {"type", "title", "status", "detail", "instance"}

    parametro = schemas["ParametroInvalido"]
    assert set(parametro["properties"]) == {"name", "reason"}
    assert set(parametro["required"]) == {"name", "reason"}


def test_modelos_de_erro_padrao_do_fastapi_nao_aparecem(openapi: dict[str, Any]) -> None:
    schemas = openapi["components"]["schemas"]

    assert "HTTPValidationError" not in schemas
    assert "ValidationError" not in schemas


# --- Documentação geral (avisos do Spectral, regras spectral:oas) -------------------

OPERACOES = [("/tarefas", "post"), ("/tarefas", "get"), ("/tarefas/{id}", "patch")]


def test_api_tem_descricao_e_servidor(openapi: dict[str, Any]) -> None:
    assert openapi["info"].get("description")
    assert openapi.get("servers"), "o contrato deve declarar ao menos um servidor"
    assert all(servidor.get("url") for servidor in openapi["servers"])


@pytest.mark.parametrize(
    ("caminho", "metodo"), OPERACOES, ids=[f"{m.upper()} {c}" for c, m in OPERACOES]
)
def test_operacao_tem_descricao_e_tag(
    openapi: dict[str, Any], caminho: str, metodo: str
) -> None:
    operacao = openapi["paths"][caminho][metodo]

    assert operacao.get("description")
    assert operacao.get("tags") == ["Tarefas"]


def test_tag_tarefas_declarada_com_descricao(openapi: dict[str, Any]) -> None:
    tags = {tag["name"]: tag for tag in openapi.get("tags", [])}

    assert "Tarefas" in tags
    assert tags["Tarefas"].get("description")
