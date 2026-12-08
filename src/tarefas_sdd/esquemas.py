"""Modelos de entrada e saída da API (JSON em camelCase via alias)."""

from datetime import date
from typing import Annotated, Self

from pydantic import AfterValidator, BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from tarefas_sdd.dominio import DiaDaAgenda, Tarefa, interpretar_dia, normalizar_nome


class ModeloBase(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class TarefaCriar(ModeloBase):
    model_config = ConfigDict(extra="forbid")

    nome: Annotated[str, AfterValidator(normalizar_nome)]
    # Entra como texto; o validador do domínio devolve `date`. O tipo `date` do Pydantic
    # não é usado porque aceita horário e timestamp (research R1).
    dia: Annotated[str, AfterValidator(interpretar_dia)]



class SituacaoAtualizar(ModeloBase):
    model_config = ConfigDict(extra="forbid")

    # Estrito: só `true`/`false` do JSON; "true", "sim" ou 1 são recusados.
    feita: Annotated[bool, Field(strict=True, alias="concluida")]


class TarefaResposta(ModeloBase):
    id: str
    nome: str
    dia: date
    feita: bool = Field(alias="concluida")

    @classmethod
    def de_tarefa(cls, t: Tarefa) -> Self:
        return cls(id=t.id, nome=t.nome, dia=t.dia, feita=t.feita)


class DiaDaAgendaResposta(ModeloBase):
    dia: date
    tarefas: list[TarefaResposta]

    @classmethod
    def de_dia(cls, d: DiaDaAgenda) -> Self:
        return cls(dia=d.dia, tarefas=[TarefaResposta.de_tarefa(t) for t in d.tarefas])


# --- Documentação dos erros no OpenAPI (T044) ----------------------------------
# Só descrevem o formato já produzido por problemas.py; não são usados para montar respostas.


class ParametroInvalido(ModeloBase):
    name: str
    reason: str


class Problema(ModeloBase):
    """Problem Details (RFC 9457), como em contracts/api.md."""

    type: str
    title: str
    status: int
    detail: str
    instance: str
    invalid_params: list[ParametroInvalido] | None = None
