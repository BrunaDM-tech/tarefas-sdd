"""Regras de negócio da agenda de tarefas.

Somente funções puras e tipos de domínio: este módulo não importa FastAPI nem Pydantic
e não acessa o armazenamento (constituição, Princípio IV).
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import date

LIMITE_NOME = 200

_FORMATO_DIA = re.compile(r"\d{4}-\d{2}-\d{2}")


class NomeInvalido(ValueError):
    """O nome da tarefa não atende às regras (FR-003, FR-004)."""


class DiaInvalido(ValueError):
    """O dia não é uma data de calendário válida no formato AAAA-MM-DD (FR-005)."""


class TarefaNaoEncontrada(LookupError):
    """Não existe tarefa com o identificador pedido (FR-011)."""

    def __init__(self, id: str) -> None:
        super().__init__(f"Não existe tarefa com o identificador '{id}'.")
        self.id = id


@dataclass(frozen=True)
class Tarefa:
    id: str
    nome: str
    dia: date
    feita: bool


@dataclass(frozen=True)
class DiaDaAgenda:
    """Um dia do calendário e as tarefas dele; existe mesmo sem tarefas (FR-008)."""

    dia: date
    tarefas: tuple[Tarefa, ...]


def normalizar_nome(nome: str) -> str:
    """Remove espaços das pontas e exige de 1 a 200 caracteres."""
    limpo = nome.strip()
    if not limpo:
        raise NomeInvalido("O nome é obrigatório e não pode ficar em branco.")
    if len(limpo) > LIMITE_NOME:
        raise NomeInvalido(f"O nome pode ter no máximo {LIMITE_NOME} caracteres.")
    return limpo


def interpretar_dia(texto: str) -> date:
    """Converte 'AAAA-MM-DD' numa data; qualquer outro formato ou data inexistente é recusado."""
    if not _FORMATO_DIA.fullmatch(texto):
        raise DiaInvalido("O dia deve ser uma data válida no formato AAAA-MM-DD.")
    try:
        return date.fromisoformat(texto)
    except ValueError:
        raise DiaInvalido("O dia deve ser uma data válida no formato AAAA-MM-DD.") from None


def nova_tarefa(id: str, nome: str, dia: date) -> Tarefa:
    """Cria uma tarefa válida; toda tarefa nasce "não feita" (FR-002)."""
    return Tarefa(id=id, nome=normalizar_nome(nome), dia=dia, feita=False)


def dia_da_agenda(tarefas: Iterable[Tarefa], dia: date) -> DiaDaAgenda:
    """Monta o dia pedido com só as tarefas dele, na ordem recebida (FR-007, FR-008)."""
    return DiaDaAgenda(dia=dia, tarefas=tuple(t for t in tarefas if t.dia == dia))


def marcar_feita(tarefa: Tarefa) -> Tarefa:
    """Marca como feita; marcar uma tarefa já feita não muda nada (FR-009, FR-010)."""
    return replace(tarefa, feita=True)


def desmarcar(tarefa: Tarefa) -> Tarefa:
    """Volta para "não feita"; desmarcar uma já não feita não muda nada (FR-009, FR-010)."""
    return replace(tarefa, feita=False)
