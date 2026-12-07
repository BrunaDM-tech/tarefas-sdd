# Data Model: Agenda de Tarefas por Dia

**Feature**: [spec.md](spec.md) | **Research**: [research.md](research.md)

## Entidade: Tarefa

Representação no domínio (`dominio.py`): dataclass imutável (`frozen=True`). Mudar a
situação gera uma nova instância.

| Campo (Python) | Campo (JSON) | Tipo | Regras | Origem |
|---|---|---|---|---|
| `id` | `id` | texto (UUID4) | Gerado pelo sistema; único; nunca muda | FR-006 |
| `nome` | `nome` | texto | Obrigatório; espaços das pontas removidos; 1 a 200 caracteres após remover | FR-001, FR-003, FR-004 |
| `dia` | `dia` | data (`AAAA-MM-DD`) | Obrigatório; data de calendário existente; sem horário; passado, hoje ou futuro | FR-001, FR-005 |
| `feita` | `feita` | booleano | Sempre `false` ao registrar; não pode ser informado no registro | FR-002, FR-009 |

Todos os nomes de campo são uma palavra só, então snake_case e camelCase coincidem. Os
modelos Pydantic usam `alias_generator=to_camel` mesmo assim (Princípio I), para que
campos futuros sigam a regra automaticamente.

A ordem de registro (usada na consulta por dia, FR-007) não é um campo: é a ordem de
inserção no repositório (research R7).

## Visão: Dia da agenda

Não é guardado: é montado a cada consulta (FR-007, FR-008), por isso todo dia válido
"existe" mesmo sem tarefas.

| Campo (Python) | Campo (JSON) | Tipo | Regras |
|---|---|---|---|
| `dia` | `dia` | data (`AAAA-MM-DD`) | O dia consultado, sempre presente |
| `tarefas` | `tarefas` | lista de Tarefa | Só as tarefas desse dia, na ordem de registro; `[]` se não houver |

No domínio: dataclass imutável `DiaDaAgenda(dia, tarefas: tuple[Tarefa, ...])`.

## Validação

| Regra | Onde | Erro |
|---|---|---|
| Nome ausente ou não-texto | Pydantic (`str` obrigatório) | 422, `invalidParams[].name = "nome"` |
| Nome vazio / só espaços / > 200 | `normalizar_nome` → `NomeInvalido` | 422, mensagem do domínio |
| Dia ausente ou não-texto | Pydantic (`str` obrigatório) | 422, `name = "dia"` |
| Dia fora de `AAAA-MM-DD` ou inexistente | `interpretar_dia` → `DiaInvalido` | 422, mensagem do domínio |
| Campo extra (`feita` no registro, `nome` no PATCH…) | Pydantic `extra="forbid"` | 422, campo não aceito |
| `feita` não booleano no PATCH | Pydantic (`bool` estrito) | 422 |
| `id` inexistente ou malformado | `RepositorioEmMemoria.obter` → `TarefaNaoEncontrada` | 404 |

## Transições de estado

```text
              registrar
                  │
                  ▼
        ┌──── não feita ◄───┐
 marcar │        ▲ │        │ desmarcar
        ▼        │ │        │
      feita ─────┘ └────────┘
  (marcar em "feita" e desmarcar em "não feita" não mudam nada)
```

- `marcar_feita(t)` → tarefa com `feita=True` (idempotente, FR-010).
- `desmarcar(t)` → tarefa com `feita=False` (idempotente, FR-010).
- Nenhuma transição altera `id`, `nome` ou `dia` (edge case da spec).
- O dia da tarefa não restringe as transições (FR-009).

## Funções puras do domínio

| Função | Entrada → Saída | Requisitos |
|---|---|---|
| `normalizar_nome(nome: str) -> str` | nome bruto → nome limpo, ou `NomeInvalido` | FR-003, FR-004 |
| `interpretar_dia(texto: str) -> date` | texto → data, ou `DiaInvalido` | FR-005, FR-008 |
| `nova_tarefa(id, nome, dia) -> Tarefa` | dados → tarefa "não feita" (valida nome) | FR-001, FR-002 |
| `marcar_feita(t) -> Tarefa` / `desmarcar(t) -> Tarefa` | tarefa → tarefa atualizada | FR-009, FR-010 |
| `dia_da_agenda(tarefas, dia) -> DiaDaAgenda` | sequência + dia → o dia com só as tarefas dele, mesma ordem (vazio se não houver) | FR-007, FR-008 |

## Armazenamento

`RepositorioEmMemoria` guarda `dict[str, Tarefa]` (chave = `id`). Não contém regras de
negócio: `novo_id` gera um UUID4, `adicionar` insere a tarefa já criada por `nova_tarefa`,
`obter` devolve ou levanta `TarefaNaoEncontrada`,
`salvar` substitui, `listar` devolve na ordem de inserção. Os dados se perdem ao reiniciar
(constituição).
