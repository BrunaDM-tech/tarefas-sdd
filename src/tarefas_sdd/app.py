"""Aplicação FastAPI: as rotas só traduzem HTTP para o domínio e de volta."""

from typing import Annotated

from fastapi import Depends, FastAPI, Request, Response

from tarefas_sdd.dominio import nova_tarefa
from tarefas_sdd.esquemas import TarefaCriar, TarefaResposta
from tarefas_sdd.problemas import registrar_handlers
from tarefas_sdd.repositorio import RepositorioEmMemoria


def obter_repositorio(request: Request) -> RepositorioEmMemoria:
    return request.app.state.repositorio


Repositorio = Annotated[RepositorioEmMemoria, Depends(obter_repositorio)]


def criar_app() -> FastAPI:
    app = FastAPI(title="API de Tarefas")
    app.state.repositorio = RepositorioEmMemoria()
    registrar_handlers(app)

    @app.post("/tarefas", status_code=201, response_model=TarefaResposta)
    async def registrar_tarefa(
        dados: TarefaCriar, response: Response, repo: Repositorio
    ) -> TarefaResposta:
        tarefa = nova_tarefa(repo.novo_id(), dados.nome, dados.dia)
        repo.adicionar(tarefa)
        response.headers["Location"] = f"/tarefas/{tarefa.id}"
        return TarefaResposta.de_tarefa(tarefa)

    return app


app = criar_app()
