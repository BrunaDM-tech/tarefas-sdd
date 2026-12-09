"""Respostas de erro no formato Problem Details (RFC 9457), centralizadas aqui."""

from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.routing import Match, Route

from tarefas_sdd.dominio import TarefaNaoEncontrada

PROBLEM_JSON = "application/problem+json"

_DETALHES_HTTP = {
    404: "O recurso pedido não existe.",
    405: "Método não permitido para este recurso.",
}

_CORPO_INVALIDO = "O corpo deve ser um objeto JSON."

# Mensagem do HTTPException 400 que o FastAPI levanta quando o corpo nem decodifica como texto.
_FASTAPI_CORPO_ILEGIVEL = "There was an error parsing the body"

# Tradução dos tipos de erro do Pydantic mais comuns (contracts/api.md, "Mensagens").
_MENSAGENS_VALIDACAO = {
    "missing": "Campo obrigatório.",
    "string_type": "Deve ser um texto.",
    "bool_type": "Deve ser verdadeiro (true) ou falso (false).",
    "extra_forbidden": "Campo não aceito nesta operação.",
    "json_invalid": _CORPO_INVALIDO,
    "model_attributes_type": _CORPO_INVALIDO,
    "model_type": _CORPO_INVALIDO,
    "dict_type": _CORPO_INVALIDO,
}


def problema(
    request: Request,
    status: int,
    title: str,
    detail: str,
    type: str = "about:blank",
    **extensoes: Any,
) -> JSONResponse:
    corpo = {
        "type": type,
        "title": title,
        "status": status,
        "detail": detail,
        "instance": request.url.path,
        **extensoes,
    }
    return JSONResponse(corpo, status_code=status, media_type=PROBLEM_JSON)


async def _tarefa_nao_encontrada(request: Request, exc: TarefaNaoEncontrada) -> JSONResponse:
    return problema(
        request,
        status=404,
        title="Tarefa não encontrada",
        detail=str(exc),
        type="/problemas/tarefa-nao-encontrada",
    )


async def _erro_http(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    status = exc.status_code
    if status == 400 and exc.detail == _FASTAPI_CORPO_ILEGIVEL:
        # Corpo que nem decodifica como texto: para o contrato, é só um corpo que não é
        # um objeto JSON (422), igual ao JSON malformado.
        return _dados_invalidos(request, [{"name": "body", "reason": _CORPO_INVALIDO}])
    resposta = problema(
        request,
        status=status,
        title=HTTPStatus(status).phrase,
        detail=_DETALHES_HTTP.get(status, HTTPStatus(status).description),
    )
    if exc.headers:
        resposta.headers.update(exc.headers)
    if status == 405:
        # O Starlette só informa os métodos da primeira rota do caminho; a RFC 9110 pede todos.
        resposta.headers["Allow"] = _metodos_do_caminho(request)
    return resposta


def _metodos_do_caminho(request: Request) -> str:
    metodos: set[str] = set()
    for rota in request.app.router.routes:
        if isinstance(rota, Route) and rota.methods and rota.matches(request.scope)[0] != Match.NONE:
            metodos |= rota.methods
    metodos.discard("HEAD")  # o Starlette acrescenta HEAD junto com GET; a API não o anuncia
    return ", ".join(sorted(metodos))


def _parametro_invalido(erro: dict[str, Any]) -> dict[str, str]:
    textos = [parte for parte in erro.get("loc", ()) if isinstance(parte, str)]
    nome = textos[-1] if textos else "body"

    excecao = (erro.get("ctx") or {}).get("error")
    if isinstance(excecao, ValueError):
        motivo = str(excecao)  # mensagem escrita pelo domínio, em português
    else:
        motivo = _MENSAGENS_VALIDACAO.get(erro.get("type", ""), erro.get("msg", ""))
    return {"name": nome, "reason": motivo}


def _dados_invalidos(request: Request, parametros: list[dict[str, str]]) -> JSONResponse:
    return problema(
        request,
        status=422,
        title="Dados inválidos",
        detail="Um ou mais campos da requisição são inválidos.",
        type="/problemas/dados-invalidos",
        invalidParams=parametros,
    )


async def _erro_validacao(request: Request, exc: RequestValidationError) -> JSONResponse:
    return _dados_invalidos(request, [_parametro_invalido(e) for e in exc.errors()])


async def _erro_interno(request: Request, exc: Exception) -> JSONResponse:
    return problema(
        request,
        status=500,
        title=HTTPStatus(500).phrase,
        detail="Erro interno inesperado.",
    )


def registrar_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, _erro_validacao)
    app.add_exception_handler(TarefaNaoEncontrada, _tarefa_nao_encontrada)
    app.add_exception_handler(StarletteHTTPException, _erro_http)
    app.add_exception_handler(Exception, _erro_interno)
