"""Modelos de entrada e saída da API (JSON em camelCase via alias)."""

import sys
from datetime import date
from typing import Annotated, Any, Self

from pydantic import AfterValidator, BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from tarefas_sdd.dominio import (
    LIMITE_NOME,
    DiaDaAgenda,
    Tarefa,
    interpretar_dia,
    normalizar_nome,
)

# Regras de nome e dia escritas no contrato (OpenAPI). Só documentam: quem valida
# continua sendo o domínio (normalizar_nome e interpretar_dia), por isso entram como
# json_schema_extra, e não como restrições do Pydantic. Um max_length do Pydantic, por
# exemplo, contaria os espaços das pontas, que o domínio remove antes de medir.

# Os caracteres que str.isspace() considera espaço (os que str.strip() remove), um a um,
# porque o atalho de "espaço" das regex muda entre o Python e o JSON Schema (U+0085 etc.).
_ESPACOS = "".join(c for c in map(chr, range(sys.maxunicode + 1)) if c.isspace())
# Escapes de texto, que o Python e o JavaScript leem igual (sem invisíveis no contrato).
_CLASSE_DE_ESPACOS = _ESPACOS.encode("unicode_escape").decode()

ESQUEMA_NOME: dict[str, Any] = {
    "minLength": 1,
    "maxLength": LIMITE_NOME,
    # Ao menos um caractere que str.strip() não remove.
    "pattern": f"[^{_CLASSE_DE_ESPACOS}]",
    "description": (
        "Nome da tarefa. Obrigatório e não pode ficar em branco; os espaços das pontas "
        f"são removidos e o resultado pode ter no máximo {LIMITE_NOME} caracteres."
    ),
}
ESQUEMA_DIA: dict[str, Any] = {
    "format": "date",
    "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}$",
    "description": "Dia da agenda, uma data válida no formato AAAA-MM-DD (sem horário).",
}


class ModeloBase(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class TarefaCriar(ModeloBase):
    model_config = ConfigDict(extra="forbid")

    nome: Annotated[str, AfterValidator(normalizar_nome), Field(json_schema_extra=ESQUEMA_NOME)]
    # Entra como texto; o validador do domínio devolve `date`. O tipo `date` do Pydantic
    # não é usado porque aceita horário e timestamp (research R1).
    dia: Annotated[str, AfterValidator(interpretar_dia), Field(json_schema_extra=ESQUEMA_DIA)]


class SituacaoAtualizar(ModeloBase):
    model_config = ConfigDict(extra="forbid")

    # Estrito: só `true`/`false` do JSON; "true", "sim" ou 1 são recusados.
    feita: Annotated[bool, Field(strict=True)]


class TarefaResposta(ModeloBase):
    id: str
    nome: str
    dia: date
    feita: bool

    @classmethod
    def de_tarefa(cls, t: Tarefa) -> Self:
        return cls(id=t.id, nome=t.nome, dia=t.dia, feita=t.feita)


class DiaDaAgendaResposta(ModeloBase):
    dia: date
    tarefas: list[TarefaResposta]

    @classmethod
    def de_dia(cls, d: DiaDaAgenda) -> Self:
        return cls(dia=d.dia, tarefas=[TarefaResposta.de_tarefa(t) for t in d.tarefas])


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
