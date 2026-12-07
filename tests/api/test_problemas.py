"""Formato Problem Details (RFC 9457) para erros genéricos de HTTP e erros internos."""

from pathlib import Path

from fastapi.testclient import TestClient

PROBLEM_JSON = "application/problem+json"


def test_rota_inexistente_devolve_problem_details_404(cliente: TestClient) -> None:
    resposta = cliente.get("/rota-inexistente")

    assert resposta.status_code == 404
    assert resposta.headers["content-type"].startswith(PROBLEM_JSON)
    corpo = resposta.json()
    assert corpo["type"] == "about:blank"
    assert corpo["title"] == "Not Found"
    assert corpo["status"] == 404
    assert corpo["detail"]
    assert corpo["instance"] == "/rota-inexistente"


def test_erro_interno_devolve_500_sem_vazar_detalhes(cliente: TestClient) -> None:
    app = cliente.app

    async def explode() -> None:
        raise RuntimeError("segredo")

    app.add_api_route("/explode", explode, methods=["GET"])
    cliente_sem_excecoes = TestClient(app, raise_server_exceptions=False)

    resposta = cliente_sem_excecoes.get("/explode")

    assert resposta.status_code == 500
    assert resposta.headers["content-type"].startswith(PROBLEM_JSON)
    corpo = resposta.json()
    assert corpo["type"] == "about:blank"
    assert corpo["status"] == 500
    assert "segredo" not in resposta.text


def test_metodo_nao_permitido_devolve_problem_details_405(cliente: TestClient) -> None:
    app = cliente.app

    async def so_get() -> dict[str, str]:
        return {"ok": "sim"}

    app.add_api_route("/so-get", so_get, methods=["GET"])

    resposta = cliente.post("/so-get")

    assert resposta.status_code == 405
    assert resposta.headers["content-type"].startswith(PROBLEM_JSON)
    corpo = resposta.json()
    assert corpo["type"] == "about:blank"
    assert corpo["title"] == "Method Not Allowed"
    assert corpo["status"] == 405
    assert corpo["detail"] == "Método não permitido para este recurso."
    assert corpo["instance"] == "/so-get"


def test_rotas_reais_tambem_devolvem_405_em_problem_details(cliente: TestClient) -> None:
    """Regressão: com as rotas de negócio registradas, o 405 continua em Problem Details."""
    resposta = cliente.delete("/tarefas")

    assert resposta.status_code == 405
    assert resposta.headers["content-type"].startswith(PROBLEM_JSON)
    corpo = resposta.json()
    assert corpo["type"] == "about:blank"
    assert corpo["title"] == "Method Not Allowed"


def test_dominio_nao_importa_fastapi_nem_pydantic() -> None:
    """Princípio IV: regras de negócio ficam em funções puras, sem dependência da camada HTTP."""
    import tarefas_sdd.dominio as dominio

    codigo = Path(dominio.__file__).read_text(encoding="utf-8")

    for proibido in ("import fastapi", "from fastapi", "import pydantic", "from pydantic"):
        assert proibido not in codigo
