"""Aplicação FastAPI: as rotas só traduzem HTTP para o domínio e de volta."""

from datetime import date
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Query, Request, Response
from fastapi.openapi.utils import get_openapi
from pydantic import AfterValidator

from tarefas_sdd.dominio import (
    desmarcar,
    dia_da_agenda,
    interpretar_dia,
    marcar_feita,
    nova_tarefa,
)
from tarefas_sdd.esquemas import (
    DiaDaAgendaResposta,
    Problema,
    SituacaoAtualizar,
    TarefaCriar,
    TarefaResposta,
)
from tarefas_sdd.problemas import PROBLEM_JSON, registrar_handlers
from tarefas_sdd.repositorio import RepositorioEmMemoria


def obter_repositorio(request: Request) -> RepositorioEmMemoria:
    return request.app.state.repositorio


Repositorio = Annotated[RepositorioEmMemoria, Depends(obter_repositorio)]


# --- Documentação dos erros (T044) ---------------------------------------------


def _erro(descricao: str) -> dict[str, Any]:
    return {
        "description": descricao,
        "content": {PROBLEM_JSON: {"schema": {"$ref": "#/components/schemas/Problema"}}},
    }


# Declarar o 422 aqui também impede o FastAPI de documentar o HTTPValidationError padrão.
ERRO_422 = {422: _erro("Dados inválidos (Problem Details com invalidParams).")}
ERRO_404 = {404: _erro("Tarefa não encontrada (Problem Details).")}


def _openapi_com_problema(app: FastAPI) -> dict[str, Any]:
    if app.openapi_schema is None:
        esquema = get_openapi(
            title=app.title,
            version=app.version,
            description=app.description,
            servers=app.servers,
            tags=app.openapi_tags,
            routes=app.routes,
        )
        problema = Problema.model_json_schema(
            by_alias=True, ref_template="#/components/schemas/{model}"
        )
        componentes = esquema.setdefault("components", {}).setdefault("schemas", {})
        componentes.update(problema.pop("$defs", {}))
        componentes["Problema"] = problema
        app.openapi_schema = esquema
    return app.openapi_schema


# --- Aplicação -------------------------------------------------------------------


def criar_app() -> FastAPI:
    app = FastAPI(
        title="API de Tarefas",
        description=(
            "Agenda de tarefas por dia: registrar tarefas, consultar as tarefas "
            "de um dia e marcar ou desmarcar como feitas. Dados em memória."
        ),
        servers=[{"url": "http://127.0.0.1:8000", "description": "Servidor local"}],
        openapi_tags=[
            {"name": "Tarefas", "description": "Registrar, consultar e marcar tarefas."}
        ],
    )
    app.state.repositorio = RepositorioEmMemoria()
    registrar_handlers(app)
    app.openapi = lambda: _openapi_com_problema(app)  # type: ignore[method-assign]

    @app.post(
        "/tarefas",
        status_code=201,
        response_model=TarefaResposta,
        responses=ERRO_422,
        tags=["Tarefas"],
    )
    async def registrar_tarefa(
        dados: TarefaCriar, response: Response, repo: Repositorio
    ) -> TarefaResposta:
        """Registra uma tarefa num dia (passado, hoje ou futuro); ela nasce não feita.

        Responde 201 com a tarefa criada e o cabeçalho Location.
        """
        tarefa = nova_tarefa(repo.novo_id(), dados.nome, dados.dia)
        repo.adicionar(tarefa)
        response.headers["Location"] = f"/tarefas/{tarefa.id}"
        return TarefaResposta.de_tarefa(tarefa)

    @app.get(
        "/tarefas",
        response_model=DiaDaAgendaResposta,
        responses=ERRO_422,
        tags=["Tarefas"],
    )
    async def consultar_dia(
        dia: Annotated[str, Query(), AfterValidator(interpretar_dia)], repo: Repositorio
    ) -> DiaDaAgendaResposta:
        """Lista as tarefas de um dia (AAAA-MM-DD), na ordem de registro.

        Um dia sem tarefas responde 200 com a lista vazia.
        """
        # O validador do domínio já converteu o texto em `date` (research R1).
        dia_pedido: date = dia  # type: ignore[assignment]
        return DiaDaAgendaResposta.de_dia(dia_da_agenda(repo.listar(), dia_pedido))

    @app.patch(
        "/tarefas/{id}",
        response_model=TarefaResposta,
        responses={**ERRO_404, **ERRO_422},
        tags=["Tarefas"],
    )
    async def atualizar_situacao(
        id: str, dados: SituacaoAtualizar, repo: Repositorio
    ) -> TarefaResposta:
        """Marca (feita: true) ou desmarca (feita: false) uma tarefa.

        A operação é idempotente: repetir o mesmo pedido não muda o resultado.
        """
        tarefa = repo.obter(id)  # TarefaNaoEncontrada vira 404 em problemas.py
        atualizada = marcar_feita(tarefa) if dados.feita else desmarcar(tarefa)
        repo.salvar(atualizada)
        return TarefaResposta.de_tarefa(atualizada)

    return app


app = criar_app()
