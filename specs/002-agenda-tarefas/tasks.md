---

description: "Task list for Agenda de Tarefas por Dia"
---

# Tasks: Agenda de Tarefas por Dia

**Input**: Design documents from `/specs/002-agenda-tarefas/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/api.md](contracts/api.md), [quickstart.md](quickstart.md)

**Tests**: OBRIGATÓRIOS. A constituição (Princípio III, inegociável) exige teste com pytest
escrito **antes** do código e visto **falhando** (Red → Green → Refactor). Em cada fase, as
tarefas de teste vêm primeiro; só comece a implementação depois de rodar `uv run pytest` e
ver os testes novos falharem.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Projeto único com layout `src/` do uv: código em `src/tarefas_sdd/`, testes em `tests/`
(`tests/unit/` para funções puras, `tests/api/` para HTTP). Rodar tudo com `uv run pytest`.

## Regras que valem para todas as tarefas

- `src/tarefas_sdd/dominio.py` MUST NOT importar `fastapi` nem `pydantic` (Princípio IV).
- Rotas só traduzem HTTP ↔ domínio; nenhuma regra de negócio em `app.py` (Princípio IV).
- Modelos Pydantic usam `ConfigDict(alias_generator=to_camel, populate_by_name=True)`;
  rotas declaram `response_model` (Princípio I).
- Toda resposta de erro usa `media_type="application/problem+json"` com `type`, `title`,
  `status`, `detail`, `instance` (Princípio II; formato em [contracts/api.md](contracts/api.md)).
- Mensagens para a pessoa usuária em português, exatamente como na tabela "Mensagens" de
  [contracts/api.md](contracts/api.md).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Estrutura de pastas e configuração do pytest

- [X] T001 Criar as pastas `tests/unit/` e `tests/api/` (sem `__init__.py`; os nomes de arquivo de teste são únicos) e o arquivo vazio `tests/conftest.py`
- [X] T002 Adicionar em `pyproject.toml` a seção `[tool.pytest.ini_options]` com `testpaths = ["tests"]` e `addopts = "-ra"`; confirmar com `uv run pytest` que o pytest roda (sem testes coletados) sem erro de importação
- [X] T003 [P] Trocar o corpo de `main()` em `src/tarefas_sdd/__init__.py` para subir o servidor: `uvicorn.run("tarefas_sdd.app:app", host="127.0.0.1", port=8000)` (import de `uvicorn` dentro da função) (research R10)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Fábrica do app, repositório vazio e handlers genéricos de Problem Details, usados por todas as histórias

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational (escrever primeiro, ver falhar) ⚠️

- [X] T004 Criar em `tests/conftest.py` a fixture `cliente` que devolve `TestClient(criar_app())` (importando `criar_app` de `tarefas_sdd.app`), um app novo por teste (research R8)
- [X] T005 [P] Escrever `tests/api/test_problemas.py` com: (a) `GET /rota-inexistente` → 404, `Content-Type` começando com `application/problem+json`, corpo com `type == "about:blank"`, `title == "Not Found"`, `status == 404`, `detail` não vazio e `instance == "/rota-inexistente"`; (b) uma rota de teste que levanta `RuntimeError("segredo")`, adicionada ao app da fixture com `app.add_api_route`, usando `TestClient(app, raise_server_exceptions=False)` → 500 `problem+json`, `type == "about:blank"` e o texto `"segredo"` ausente do corpo inteiro; (c) uma rota de teste só com `GET`, adicionada do mesmo jeito, chamada com `POST` → 405 `problem+json`, `type == "about:blank"`, `title == "Method Not Allowed"` e `detail == "Método não permitido para este recurso."`
- [X] T006 [P] Escrever `tests/unit/test_repositorio.py`: `novo_id()` devolve textos UUID4 distintos a cada chamada; `listar()` de repositório novo é vazio; `adicionar(t)` seguido de `listar()` devolve as tarefas na ordem de inserção; `obter(id)` devolve a tarefa salva; `salvar(t)` substitui a tarefa de mesmo `id` mantendo a posição na ordem. Use instâncias de `Tarefa` criadas diretamente (`Tarefa(id=..., nome=..., dia=date(...), feita=False)`)

### Implementation for Foundational

- [X] T007 Criar `src/tarefas_sdd/dominio.py` com a dataclass `Tarefa` (`frozen=True`) com os campos `id: str`, `nome: str`, `dia: date`, `feita: bool` — e nada além disso por enquanto (data-model "Entidade: Tarefa")
- [X] T008 Criar `src/tarefas_sdd/repositorio.py` com `RepositorioEmMemoria`: atributo `dict[str, Tarefa]`; `novo_id() -> str` (`str(uuid4())`); `adicionar(tarefa)`; `obter(id) -> Tarefa` (por ora, `KeyError` se não existir; vira `TarefaNaoEncontrada` em T035); `salvar(tarefa)`; `listar() -> list[Tarefa]` na ordem de inserção. Sem regra de negócio (data-model "Armazenamento")
- [X] T009 Criar `src/tarefas_sdd/problemas.py` com: função auxiliar `problema(request, status, title, detail, type="about:blank", **extensoes) -> JSONResponse` que monta o corpo com `instance = request.url.path` e `media_type="application/problem+json"`; handler de `starlette.exceptions.HTTPException` (`title` = `http.HTTPStatus(status).phrase`, `detail` em português, ex.: "O recurso pedido não existe." para 404 e "Método não permitido para este recurso." para 405); handler de `Exception` → 500, `detail` "Erro interno inesperado.", sem dados da exceção; e `registrar_handlers(app)` que registra todos (research R4)
- [X] T010 Criar `src/tarefas_sdd/app.py` com `criar_app() -> FastAPI` (título "API de Tarefas"), que cria um `RepositorioEmMemoria` novo, guarda em `app.state.repositorio`, expõe a dependência `obter_repositorio(request) -> RepositorioEmMemoria` e chama `registrar_handlers(app)`; e `app = criar_app()` no fim do módulo (research R8)
- [X] T011 Rodar `uv run pytest` e confirmar que T005 e T006 passam

**Checkpoint**: app sobe com `uv run fastapi dev src/tarefas_sdd/app.py`, sem rotas de negócio; erros genéricos já saem em Problem Details

---

## Phase 3: User Story 1 - Registrar uma tarefa num dia (Priority: P1) 🎯 MVP

**Goal**: `POST /tarefas` registra uma tarefa com nome e dia, sempre "não feita"; entradas inválidas são recusadas com 422 Problem Details

**Independent Test**: registrar com nome e dia válidos → 201 com `id`, `nome`, `dia`, `feita: false` e `Location`; registrar sem nome, com nome em branco, com dia inválido ou com `feita` no corpo → 422 `dados-invalidos` apontando o campo

### Tests for User Story 1 (escrever primeiro, ver falhar) ⚠️

- [X] T012 [P] [US1] Escrever `tests/unit/test_nome.py` para `normalizar_nome` (de `tarefas_sdd.dominio`): `"Ir ao dentista"` → igual; `"  Ir ao dentista  "` → `"Ir ao dentista"`; `""`, `"   "` e `"\t\n"` levantam `NomeInvalido` com a mensagem "O nome é obrigatório e não pode ficar em branco."; nome com exatamente 200 caracteres é aceito; com 201 caracteres levanta `NomeInvalido` com "O nome pode ter no máximo 200 caracteres."; `"  " + "a"*200 + "  "` é aceito (limite conta após remover espaços); `NomeInvalido` é subclasse de `ValueError` (FR-003, FR-004)
- [X] T013 [P] [US1] Escrever `tests/unit/test_dia.py` para `interpretar_dia`: `"2026-12-09"` → `date(2026, 12, 9)`; `"2024-02-29"` aceito; datas passadas (`"2020-01-01"`) e futuras (`"2099-12-31"`) aceitas; levantam `DiaInvalido` com "O dia deve ser uma data válida no formato AAAA-MM-DD.": `"2026-02-30"`, `"2025-02-29"`, `"amanhã"`, `""`, `"20261209"`, `"2026-12-9"`, `"09/12/2026"`, `"2026-12-09T00:00:00"`, `"2026-12-09T00:00:00Z"`, `" 2026-12-09"`, `"2026-W50-3"`; `DiaInvalido` é subclasse de `ValueError` (FR-005, research R1)
- [X] T014 [P] [US1] Escrever `tests/unit/test_transicoes.py` com os testes de `nova_tarefa(id, nome, dia)`: devolve `Tarefa` com o `id` e o `dia` recebidos, `feita is False` e nome normalizado (`"  Pão "` → `"Pão"`); nome inválido levanta `NomeInvalido` (FR-001, FR-002)
- [X] T015 [P] [US1] Escrever `tests/api/test_registrar.py` cobrindo os cenários 1–4 da US1 e o contrato de `POST /tarefas`: sucesso com `{"nome": "Ir ao dentista", "dia": "2026-12-09"}` → 201, corpo exatamente com as chaves `id`, `nome`, `dia`, `feita`, `feita is False`, `Location == f"/tarefas/{id}"`; nome com espaços nas pontas volta limpo; dia passado aceito; dois registros iguais geram `id`s diferentes; e, para cada caso de 422, verificar `Content-Type` `application/problem+json`, `type == "/problemas/dados-invalidos"`, `title == "Dados inválidos"`, `status == 422`, `instance == "/tarefas"` e o `name`/`reason` esperado em `invalidParams`: sem `nome` ("Campo obrigatório."), `"nome": "   "` (mensagem de `NomeInvalido`), `"nome": 123` ("Deve ser um texto."), nome com 201 caracteres, sem `dia`, `"dia": "2026-02-30"`, `"dia": "amanhã"` e `"dia": "2026-12-09T00:00:00Z"` (todos com a mensagem de `DiaInvalido`), `"dia": 1765238400` ("Deve ser um texto.", porque o Pydantic recusa o número antes de `interpretar_dia`), `"feita": true` no corpo (`name == "feita"`, "Campo não aceito nesta operação."), corpo `[]` (`name == "body"`, "O corpo deve ser um objeto JSON."), JSON com sintaxe inválida enviado com `content="{bad"` e `headers={"Content-Type": "application/json"}` (`name == "body"`, "O corpo deve ser um objeto JSON."). Ao final de cada recusa, o repositório do app (`cliente.app.state.repositorio.listar()`) continua vazio (SC-003)

### Implementation for User Story 1

- [X] T016 [US1] Em `src/tarefas_sdd/dominio.py`, adicionar `NomeInvalido(ValueError)`, `DiaInvalido(ValueError)`, `LIMITE_NOME = 200` e as funções puras `normalizar_nome(nome: str) -> str` ("Obrigatório; espaços das pontas removidos; 1 a 200 caracteres após remover") e `interpretar_dia(texto: str) -> date` (aceita só `^\d{4}-\d{2}-\d{2}$` via `re.fullmatch` e depois `date.fromisoformat`; qualquer falha → `DiaInvalido`), com as mensagens exatas de T012/T013 (research R1, R2, R3)
- [X] T017 [US1] Em `src/tarefas_sdd/dominio.py`, adicionar `nova_tarefa(id: str, nome: str, dia: date) -> Tarefa`, que chama `normalizar_nome` e devolve `Tarefa(..., feita=False)` ("Sempre `false` ao registrar")
- [X] T018 [US1] Criar `src/tarefas_sdd/esquemas.py` com a base `ModeloBase(BaseModel)` (`alias_generator=to_camel`, `populate_by_name=True`); `TarefaCriar(ModeloBase)` com `extra="forbid"`, `nome: Annotated[str, AfterValidator(normalizar_nome)]` e `dia: Annotated[str, AfterValidator(interpretar_dia)]` (entra texto, o validador devolve `date`; não usar o tipo `date` do Pydantic, que aceita horário e timestamp); e `TarefaResposta(ModeloBase)` com `id: str`, `nome: str`, `dia: date`, `feita: bool` e o método de classe `de_tarefa(t: Tarefa)` (research R1, R6)
- [X] T019 [US1] Em `src/tarefas_sdd/problemas.py`, adicionar o handler de `RequestValidationError` → 422 com `type="/problemas/dados-invalidos"`, `title="Dados inválidos"`, `detail="Um ou mais campos da requisição são inválidos."` e extensão `invalidParams`: uma entrada `{name, reason}` por erro, com `name` = último item de `loc` que for texto (ou `"body"` se `loc` só tiver `"body"`) e `reason` = mensagem de `ctx["error"]` quando o erro vier de `ValueError` do domínio, senão tradução por `type` (`missing`, `string_type`, `bool_type`, `extra_forbidden`, `json_invalid`, `model_attributes_type`, `list_type` → textos da tabela "Mensagens" de contracts/api.md), senão a `msg` original; registrar em `registrar_handlers` (research R4)
- [X] T020 [US1] Em `src/tarefas_sdd/app.py`, adicionar `POST /tarefas` (`async def`, `status_code=201`, `response_model=TarefaResposta`): recebe `TarefaCriar`, chama `nova_tarefa(repo.novo_id(), dados.nome, dados.dia)`, `repo.adicionar(...)`, define `response.headers["Location"] = f"/tarefas/{id}"` e devolve `TarefaResposta.de_tarefa(...)` (contracts/api.md)
- [X] T021 [US1] Rodar `uv run pytest` e confirmar que todos os testes de T012–T015 passam, sem quebrar os da Fase 2

**Checkpoint**: MVP — tarefas podem ser registradas e todo erro de entrada sai em Problem Details. Abrir o PR 1 (plan.md "Entrega incremental").

---

## Phase 4: User Story 2 - Ver as tarefas de um dia (Priority: P2)

**Goal**: `GET /tarefas?dia=AAAA-MM-DD` devolve `{"dia", "tarefas"}` com só as tarefas daquele dia, na ordem de registro; dia sem tarefas vem com `tarefas: []`

**Independent Test**: registrar A (2026-12-09), B (2026-12-10), C (2026-12-09); consultar 2026-12-09 → `{"dia": "2026-12-09", "tarefas": [A, C]}`; consultar 2026-12-11 → `{"dia": "2026-12-11", "tarefas": []}`; sem `dia` ou com dia inválido → 422

### Tests for User Story 2 (escrever primeiro, ver falhar) ⚠️

- [X] T022 [P] [US2] Escrever `tests/unit/test_dia_da_agenda.py` para `dia_da_agenda(tarefas, dia)`: com A(09), B(10), C(09) devolve `DiaDaAgenda(dia=date(2026,12,9), tarefas=(A, C))` na mesma ordem; para um dia sem tarefas devolve `DiaDaAgenda` com o dia pedido e `tarefas == ()`; lista de entrada vazia → `tarefas == ()`; tarefas feitas e não feitas do dia aparecem todas; a função não altera a sequência recebida (FR-007, FR-008)
- [X] T023 [P] [US2] Escrever `tests/api/test_consultar_dia.py` com os cenários 1–3 da US2: registrar A, B, C via `POST /tarefas` e `GET /tarefas?dia=2026-12-09` → 200, corpo exatamente `{"dia": "2026-12-09", "tarefas": [A, C]}` (com os objetos completos devolvidos no registro); `?dia=2026-12-11` → 200 `{"dia": "2026-12-11", "tarefas": []}`; app sem nenhuma tarefa também devolve o dia com `[]`; sem `dia`, `?dia=amanhã`, `?dia=2026-02-30` e `?dia=2026-12-09T00:00:00` → 422 `problem+json`, `type == "/problemas/dados-invalidos"`, `invalidParams[0].name == "dia"` (FR-007, FR-008, SC-004)
- [X] T024 [P] [US2] Em `tests/api/test_consultar_dia.py`, adicionar o teste de desempenho SC-006: preencher o repositório do app com 1.000 tarefas espalhadas por 10 dias (via `cliente.app.state.repositorio` com `nova_tarefa`, para o teste ser rápido), medir `GET /tarefas?dia=...` com `time.perf_counter()` e exigir 200 e duração `< 1.0` s

### Implementation for User Story 2

- [X] T025 [US2] Em `src/tarefas_sdd/dominio.py`, adicionar a dataclass `DiaDaAgenda` (`frozen=True`; `dia: date`, `tarefas: tuple[Tarefa, ...]`) e a função pura `dia_da_agenda(tarefas: Iterable[Tarefa], dia: date) -> DiaDaAgenda`, que filtra por `t.dia == dia` preservando a ordem (data-model "Visão: Dia da agenda")
- [X] T026 [US2] Em `src/tarefas_sdd/esquemas.py`, adicionar `DiaDaAgendaResposta(ModeloBase)` com `dia: date` e `tarefas: list[TarefaResposta]` e o método de classe `de_dia(d: DiaDaAgenda)`
- [X] T027 [US2] Em `src/tarefas_sdd/app.py`, adicionar `GET /tarefas` (`async def`, `response_model=DiaDaAgendaResposta`) com o parâmetro de consulta obrigatório `dia: Annotated[str, Query(), AfterValidator(interpretar_dia)]`; chamar `dia_da_agenda(repo.listar(), dia)` e devolver `DiaDaAgendaResposta.de_dia(...)`. Conferir que o erro de `dia` ausente gera `invalidParams[0].name == "dia"` (último item de `loc` = `("query", "dia")`)
- [X] T028 [US2] Rodar `uv run pytest` e confirmar que T022–T024 passam, sem quebrar as fases anteriores

**Checkpoint**: US1 e US2 funcionam juntas e de forma independente. Abrir o PR 2.

---

## Phase 5: User Story 3 - Marcar e desmarcar uma tarefa como feita (Priority: P3)

**Goal**: `PATCH /tarefas/{id}` com `{"feita": true|false}` muda a situação de forma idempotente; tarefa inexistente → 404 Problem Details

**Independent Test**: registrar uma tarefa; `PATCH {"feita": true}` → 200 `feita: true`; repetir → 200 sem mudança; `PATCH {"feita": false}` → 200 `feita: false`; `id` inventado → 404 `tarefa-nao-encontrada`

### Tests for User Story 3 (escrever primeiro, ver falhar) ⚠️

- [X] T029 [P] [US3] Em `tests/unit/test_transicoes.py`, adicionar testes de `marcar_feita(t)` e `desmarcar(t)`: não feita → feita; feita → não feita; marcar uma já feita e desmarcar uma já não feita devolvem tarefa igual à original (idempotentes, FR-010); `id`, `nome` e `dia` nunca mudam; a tarefa original não é alterada (dataclass imutável); uma tarefa com dia futuro pode ser marcada (FR-009)
- [X] T030 [P] [US3] Em `tests/unit/test_repositorio.py`, adicionar: `obter("nao-existe")` e `obter("abc")` (formato inválido) levantam `TarefaNaoEncontrada` (subclasse de `LookupError`) com a mensagem "Não existe tarefa com o identificador 'abc'." (research R3)
- [X] T031 [P] [US3] Escrever `tests/api/test_marcar.py` com os cenários 1–5 da US3: `PATCH /tarefas/{id}` `{"feita": true}` → 200 com a tarefa completa e `feita: true`; repetir → 200 igual; `{"feita": false}` → 200 `feita: false`; repetir → 200 igual; tarefa com dia futuro pode ser marcada; após marcar, `GET /tarefas?dia=...` já mostra `feita: true` (SC-005); `nome` e `dia` inalterados; `id` inexistente e `id` malformado (`"abc"`) → 404 `problem+json`, `type == "/problemas/tarefa-nao-encontrada"`, `title == "Tarefa não encontrada"`, `instance == "/tarefas/abc"`; corpo sem `feita`, `{"feita": "sim"}`, `{"feita": 1}` → 422 com `invalidParams[0].name == "feita"`; `{"feita": true, "nome": "x"}` → 422 com `name == "nome"`; `id` inexistente com corpo inválido → 422 (validação antes da busca, contracts/api.md)

### Implementation for User Story 3

- [X] T032 [US3] Em `src/tarefas_sdd/dominio.py`, adicionar `marcar_feita(t: Tarefa) -> Tarefa` e `desmarcar(t: Tarefa) -> Tarefa` usando `dataclasses.replace` (data-model "Transições de estado")
- [X] T033 [US3] Em `src/tarefas_sdd/dominio.py`, adicionar `TarefaNaoEncontrada(LookupError)` com o atributo `id` e a mensagem "Não existe tarefa com o identificador '{id}'."
- [X] T034 [US3] Em `src/tarefas_sdd/esquemas.py`, adicionar `SituacaoAtualizar(ModeloBase)` com `extra="forbid"` e `feita: Annotated[bool, Field(strict=True)]` (só `true`/`false` JSON)
- [X] T035 [US3] Em `src/tarefas_sdd/repositorio.py`, fazer `obter(id)` levantar `TarefaNaoEncontrada(id)` em vez de `KeyError`
- [X] T036 [US3] Em `src/tarefas_sdd/problemas.py`, adicionar o handler de `TarefaNaoEncontrada` → 404 com `type="/problemas/tarefa-nao-encontrada"`, `title="Tarefa não encontrada"`, `detail=str(exc)`; registrar em `registrar_handlers`
- [X] T037 [US3] Em `src/tarefas_sdd/app.py`, adicionar `PATCH /tarefas/{id}` (`async def`, `response_model=TarefaResposta`, `id: str` no caminho, corpo `SituacaoAtualizar`): `t = repo.obter(id)`, aplicar `marcar_feita` ou `desmarcar` conforme `dados.feita`, `repo.salvar(...)` e devolver `TarefaResposta.de_tarefa(...)`
- [X] T038 [US3] Rodar `uv run pytest` e confirmar que T029–T031 passam, sem quebrar as fases anteriores

**Checkpoint**: as três histórias funcionam de forma independente. Abrir o PR 3.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Verificações finais que valem para todas as histórias

- [X] T039 [P] Adicionar em `tests/api/test_problemas.py` um teste de arquitetura: o código-fonte de `src/tarefas_sdd/dominio.py` não contém `import fastapi`, `from fastapi`, `import pydantic` nem `from pydantic` (Princípio IV)
- [X] T040 [P] Adicionar em `tests/api/test_problemas.py` um teste de regressão nas rotas reais: `DELETE /tarefas` → 405 `problem+json` com `type == "about:blank"` e `title == "Method Not Allowed"` (o comportamento já é coberto antes da implementação por T005 (c); este teste só garante que continua valendo com as rotas de negócio)
- [X] T041 [P] Preencher `README.md` com: objetivo do projeto, como instalar (`uv sync`), rodar testes (`uv run pytest`), subir a API (`uv run fastapi dev src/tarefas_sdd/app.py`) e link para [quickstart.md](quickstart.md)
- [X] T044 [P] Documentar no OpenAPI as respostas de erro reais, no lugar do `HTTPValidationError` padrão do FastAPI (Princípio II; formato em [contracts/api.md](contracts/api.md) "Problem Details"). **Executar antes de T042 e T043** (o ID é maior só porque a tarefa foi acrescentada depois). (a) **Teste primeiro, ver falhar**: criar `tests/api/test_openapi.py`, que faz `GET /openapi.json` e confere: `POST /tarefas` e `GET /tarefas` documentam `422`; `PATCH /tarefas/{id}` documenta `404` e `422`; em todas essas respostas o único media type em `content` é `application/problem+json`, com `schema` = `{"$ref": "#/components/schemas/Problema"}`; `components.schemas` contém `Problema` com as propriedades `type`, `title`, `status`, `detail`, `instance` (todas obrigatórias) e `invalidParams` (opcional; lista de `ParametroInvalido` com `name` e `reason`, ambos obrigatórios); e `components.schemas` **não** contém `HTTPValidationError` nem `ValidationError`. (b) **Implementar**: em `src/tarefas_sdd/esquemas.py`, criar `ParametroInvalido(ModeloBase)` (`name: str`, `reason: str`) e `Problema(ModeloBase)` (`type: str`, `title: str`, `status: int`, `detail: str`, `instance: str`, `invalid_params: list[ParametroInvalido] | None = None`, que vira `invalidParams` pelo alias camelCase); em `src/tarefas_sdd/app.py`, declarar em cada rota `responses={...}` com os status acima, cada um com `"description"` em português e `"content": {"application/problem+json": {"schema": {"$ref": "#/components/schemas/Problema"}}}`; registrar `Problema` (e `ParametroInvalido`) em `components.schemas`, por exemplo sobrescrevendo `app.openapi` com uma função que chama `fastapi.openapi.utils.get_openapi`, adiciona os schemas de `Problema.model_json_schema(by_alias=True, ref_template="#/components/schemas/{model}")` e guarda o resultado em `app.openapi_schema`. Declarar `422` em `responses` já impede o FastAPI de gerar o `HTTPValidationError`. Os handlers de `problemas.py` não mudam: esta tarefa só documenta o que a API já faz. Rodar `uv run pytest` e conferir em `/docs` que os erros aparecem como `application/problem+json`
- [X] T042 Executar o roteiro manual de [quickstart.md](quickstart.md) com o servidor rodando e conferir cada resposta contra [contracts/api.md](contracts/api.md); abrir `/docs` e conferir que os campos aparecem como no contrato
- [X] T043 Rodar `uv run pytest` completo (quality gate da constituição) e confirmar zero falhas

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: sem dependências
- **Foundational (Phase 2)**: depende do Setup; BLOQUEIA todas as histórias
- **US1 (Phase 3)**: depende da Fase 2
- **US2 (Phase 4)**: depende da Fase 2; os testes de API usam `POST /tarefas` (US1) para preparar dados, então na prática vem depois da US1
- **US3 (Phase 5)**: depende da Fase 2; os testes de API usam `POST /tarefas` (US1) e T031 usa `GET` (US2) para SC-005
- **Polish (Phase 6)**: depende das histórias desejadas

### Within Each User Story

- Testes escritos e vistos **falhando** antes da implementação (Princípio III)
- Domínio (`dominio.py`) → esquemas (`esquemas.py`) → handlers (`problemas.py`) → rota (`app.py`)
- Tarefa "rodar `uv run pytest`" fecha cada fase

### Parallel Opportunities

- T003 em paralelo com T001–T002
- T005 e T006 em paralelo (arquivos diferentes)
- US1: T012, T013, T014, T015 em paralelo (quatro arquivos de teste)
- US2: T022 e T023/T024 em paralelo (T023 e T024 no mesmo arquivo: escreva em sequência)
- US3: T029, T030, T031 em paralelo
- Polish: T039, T040, T041 e T044 em paralelo (T039 e T040 no mesmo arquivo: em sequência); T044 antes de T042 e T043
- Implementações dentro de uma história mexem quase sempre em `dominio.py`/`app.py`: execute-as em sequência

---

## Parallel Example: User Story 1

```bash
# Escrever juntos os testes da US1 (arquivos diferentes):
Task: "T012 tests/unit/test_nome.py"
Task: "T013 tests/unit/test_dia.py"
Task: "T014 tests/unit/test_transicoes.py"
Task: "T015 tests/api/test_registrar.py"
# Rodar `uv run pytest` → todos falham (Red). Depois T016 → T020 em sequência (Green).
```

## Parallel Example: User Story 3

```bash
Task: "T029 tests/unit/test_transicoes.py (marcar/desmarcar)"
Task: "T030 tests/unit/test_repositorio.py (TarefaNaoEncontrada)"
Task: "T031 tests/api/test_marcar.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Fase 1 (Setup) → Fase 2 (Foundational)
2. Fase 3 (US1): testes falhando → implementação → `uv run pytest` verde
3. **PARAR E VALIDAR**: registrar tarefas pelo `/docs` ou `curl` (quickstart US1)
4. Abrir o PR 1

### Incremental Delivery (um PR por história, Princípio V)

1. PR 1 = Fases 1 + 2 + 3 (base + registrar)
2. PR 2 = Fase 4 (ver um dia)
3. PR 3 = Fase 5 (marcar/desmarcar)
4. PR 4 (opcional, pequeno) = Fase 6 (polimento); pode ser absorvido pelo PR 3

---

## Notes

- [P] = arquivos diferentes, sem dependência de tarefa incompleta
- [Story] liga a tarefa à história para rastreabilidade
- Faça commit ao fim de cada tarefa ou grupo lógico; nunca com testes falhando na branch do PR
- Cada fase termina num checkpoint em que a história pode ser validada sozinha

---

## Phase 7: Convergence

- [X] T045 Fazer o 405 de `/tarefas` anunciar todos os métodos aceitos (`Allow: GET, POST`), não só o da primeira rota que o Starlette encontra; primeiro acrescentar em `tests/api/test_problemas.py` a verificação do cabeçalho `Allow` em `DELETE /tarefas` (ver falhar), depois ajustar `src/tarefas_sdd/problemas.py` (ex.: no handler de 405, montar `Allow` com os métodos de todas as rotas de `request.app.routes` cujo caminho casa com a requisição) per Constitution: Restrições Técnicas — semântica HTTP padrão (partial)
- [X] T046 Remover de `_MENSAGENS_VALIDACAO` em `src/tarefas_sdd/problemas.py` a entrada `list_type` ("Deve ser uma lista."), que nenhum campo da API usa e não está na tabela "Mensagens" de contracts/api.md — ou, se for mantida, acrescentá-la ao contrato com justificativa per contracts/api.md "Mensagens" (unrequested)
