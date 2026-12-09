"""Modelos de entrada e saída da API (JSON em camelCase via alias)."""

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

# Os 29 caracteres que str.isspace() considera espaço (são os que str.strip() remove).
# Vão listados um a um porque o atalho de "espaço" das expressões regulares muda de
# sentido entre o Python e o JSON Schema (regex do JavaScript): U+001C a U+001F e
# U+0085 só são espaço no Python, e U+FEFF só no JavaScript.
_ESPACOS_DO_DOMINIO = (
    0x09, 0x0A, 0x0B, 0x0C, 0x0D,  # tab, quebra de linha, tab vertical, form feed, retorno
    0x1C, 0x1D, 0x1E, 0x1F,  # separadores de arquivo, grupo, registro e unidade
    0x20, 0x85, 0xA0, 0x1680,  # espaço, próxima linha, espaço sem quebra, espaço ogham
    *range(0x2000, 0x200B),  # espaços tipográficos (en, em, fino, etc.)
    0x2028, 0x2029, 0x202F, 0x205F, 0x3000,  # separadores de linha e parágrafo, e outros
)
# Escapes de texto, que o Python e o JavaScript leem igual (sem invisíveis no contrato).
_CLASSE_DE_ESPACOS = "".join(map(chr, _ESPACOS_DO_DOMINIO)).encode("unicode_escape").decode()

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
