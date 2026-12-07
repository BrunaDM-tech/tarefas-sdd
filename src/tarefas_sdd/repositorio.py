"""Armazenamento em memória das tarefas (sem regras de negócio)."""

from uuid import uuid4

from tarefas_sdd.dominio import Tarefa, TarefaNaoEncontrada


class RepositorioEmMemoria:
    def __init__(self) -> None:
        self._tarefas: dict[str, Tarefa] = {}

    def novo_id(self) -> str:
        return str(uuid4())

    def adicionar(self, tarefa: Tarefa) -> None:
        self._tarefas[tarefa.id] = tarefa

    def obter(self, id: str) -> Tarefa:
        try:
            return self._tarefas[id]
        except KeyError:
            raise TarefaNaoEncontrada(id) from None

    def salvar(self, tarefa: Tarefa) -> None:
        self._tarefas[tarefa.id] = tarefa

    def listar(self) -> list[Tarefa]:
        return list(self._tarefas.values())
