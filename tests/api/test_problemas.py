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


def _metodos_permitidos(resposta) -> set[str]:  # type: ignore[no-untyped-def]
    return {m.strip() for m in resposta.headers["allow"].split(",")}


def test_405_anuncia_todos_os_metodos_de_tarefas(cliente: TestClient) -> None:
    """T045: /tarefas aceita GET e POST; o Allow do 405 deve listar os dois (RFC 9110)."""
    resposta = cliente.delete("/tarefas")

    assert resposta.status_code == 405
    assert _metodos_permitidos(resposta) == {"GET", "POST"}


def test_405_anuncia_os_metodos_de_uma_tarefa(cliente: TestClient) -> None:
    resposta = cliente.put("/tarefas/abc", json={"feita": True})

    assert resposta.status_code == 405
    assert _metodos_permitidos(resposta) == {"PATCH"}


# Mensagens da tabela "Mensagens" de contracts/api.md que vêm da tradução de erros do Pydantic.
MENSAGENS_DO_CONTRATO = {
    "Campo obrigatório.",
    "Deve ser um texto.",
    "Deve ser verdadeiro (true) ou falso (false).",
    "Campo não aceito nesta operação.",
    "O corpo deve ser um objeto JSON.",
}


def test_traducoes_de_validacao_so_usam_mensagens_do_contrato() -> None:
    """T046: a tabela de tradução não deve ter mensagens fora do contrato."""
    from tarefas_sdd.problemas import _MENSAGENS_VALIDACAO

    assert set(_MENSAGENS_VALIDACAO.values()) <= MENSAGENS_DO_CONTRATO


def test_corpo_que_nem_e_texto_valido_devolve_422_corpo_invalido(cliente: TestClient) -> None:
    """Achado do Schemathesis: bytes que não decodificam como texto davam 400 sem documentação.

    O contrato (contracts/api.md) diz que corpo que não é um objeto JSON responde 422.
    """
    corpo_binario = b"\x00" * 13  # não decodifica em UTF-8/16/32: o FastAPI levantava 400

    for metodo, caminho in (("POST", "/tarefas"), ("PATCH", "/tarefas/qualquer")):
        resposta = cliente.request(
            metodo, caminho, content=corpo_binario, headers={"Content-Type": "application/json"}
        )

        assert resposta.status_code == 422, metodo
        assert resposta.headers["content-type"].startswith(PROBLEM_JSON)
        corpo = resposta.json()
        assert corpo["type"] == "/problemas/dados-invalidos"
        assert corpo["invalidParams"] == [
            {"name": "body", "reason": "O corpo deve ser um objeto JSON."}
        ]
