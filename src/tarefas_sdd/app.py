"""Aplicação FastAPI: as rotas só traduzem HTTP para o domínio e de volta."""

from typing import Annotated

from datetime import date

from fastapi import Depends, FastAPI, Query, Request, Response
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
    SituacaoAtualizar,
    TarefaCriar,
    TarefaResposta,
)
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

    @app.get("/tarefas", response_model=DiaDaAgendaResposta)
    async def consultar_dia(
        dia: Annotated[str, Query(), AfterValidator(interpretar_dia)], repo: Repositorio
    ) -> DiaDaAgendaResposta:
        # O validador do domínio já converteu o texto em `date` (research R1).
        dia_pedido: date = dia  # type: ignore[assignment]
        return DiaDaAgendaResposta.de_dia(dia_da_agenda(repo.listar(), dia_pedido))

    @app.patch("/tarefas/{id}", response_model=TarefaResposta)
    async def atualizar_situacao(
        id: str, dados: SituacaoAtualizar, repo: Repositorio
    ) -> TarefaResposta:
        tarefa = repo.obter(id)  # TarefaNaoEncontrada vira 404 em problemas.py
        atualizada = marcar_feita(tarefa) if dados.feita else desmarcar(tarefa)
        repo.salvar(atualizada)
        return TarefaResposta.de_tarefa(atualizada)

    return app


app = criar_app()
