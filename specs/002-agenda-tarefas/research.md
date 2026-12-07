# Research: Agenda de Tarefas por Dia

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-07

Ambiente verificado: Python 3.14.4, FastAPI 0.165.2, Pydantic 2.14.4, httpx 0.29.0 (via
`fastapi[standard]`), pytest ≥ 9.2 (grupo `dev`).

## R1. Validação do campo `dia` (FR-005)

- **Decision**: receber `dia` como texto e convertê-lo com a função pura
  `interpretar_dia(texto) -> date`, que exige exatamente o formato `AAAA-MM-DD` e uma data de
  calendário existente. No modelo Pydantic e no parâmetro de consulta, o campo é
  `Annotated[str, AfterValidator(interpretar_dia)]`.
- **Rationale**: testado neste ambiente: o tipo `date` do Pydantic em modo padrão aceita
  `"2026-12-09T00:00:00Z"` e o número `1765238400` (timestamp), o que contraria "data sem
  horário". Com `strict=True`, ele recusa até `"2026-12-09"`, porque o FastAPI valida o corpo
  já convertido em objetos Python. A função pura resolve os dois casos, é testável sem HTTP
  (Princípio IV) e o erro dela vira um 422 comum.
- **Alternatives considered**: `date` padrão (aceita horário e timestamp); `date` estrito
  (recusa a forma válida); `constr(pattern=...)` + conversão na rota (espalha a regra pela
  camada HTTP).

## R2. Validação do nome (FR-003, FR-004)

- **Decision**: função pura `normalizar_nome(nome) -> str` remove espaços das pontas e
  levanta `NomeInvalido` se ficar vazio ou passar de 200 caracteres. É usada no modelo de
  entrada via `AfterValidator`. Nome ausente ou que não é texto é recusado pelo próprio
  Pydantic (`str` não converte números).
- **Rationale**: a regra fica num lugar só, testada como função; todos os erros de entrada
  chegam ao mesmo handler de validação.
- **Alternatives considered**: `Field(min_length=1, max_length=200)` + `str_strip_whitespace`
  (regra fica escondida na configuração do Pydantic e não tem teste unitário próprio).

## R3. Exceções de domínio e validadores

- **Decision**: `NomeInvalido` e `DiaInvalido` herdam de `ValueError`; `TarefaNaoEncontrada`
  herda de `LookupError`. O módulo de domínio não importa FastAPI nem Pydantic.
- **Rationale**: o Pydantic transforma um `ValueError` levantado num validador em erro de
  validação comum, com a mensagem original em `ctx["error"]`. Assim o handler mostra a
  mensagem em português escrita pelo domínio, sem o prefixo "Value error, ".

## R4. Formato de erro (Princípio II, FR-012, SC-007)

- **Decision**: módulo `problemas.py` com três handlers registrados na criação do app:
  1. `RequestValidationError` → 422, `type: "/problemas/dados-invalidos"`, `title: "Dados
     inválidos"`, extensão `invalidParams: [{name, reason}]`;
  2. `TarefaNaoEncontrada` → 404, `type: "/problemas/tarefa-nao-encontrada"`;
  3. `StarletteHTTPException` (rota inexistente, método não permitido) → `type:
     "about:blank"`, `title` = frase padrão do status.
  Erros não previstos → 500, `type: "about:blank"`, sem detalhes internos. Todas as
  respostas usam `JSONResponse(media_type="application/problem+json")`, com `instance` igual
  ao caminho da requisição.
- **Rationale**: RFC 9457 permite URIs relativas em `type`. `invalidParams` segue o exemplo
  da RFC (`invalid-params`) convertido para camelCase, como manda o Princípio I.
- **Mensagens**: `reason` em português. Tipos comuns do Pydantic (`missing`,
  `string_type`, `extra_forbidden`, `bool_type`, `json_invalid`, `model_attributes_type`)
  são traduzidos por uma tabela; erros de domínio usam a mensagem do domínio; outros caem
  na mensagem original do Pydantic. `name` usa o nome do campo em camelCase (o último item
  de `loc`; `body` quando o problema é o corpo inteiro).
- **Alternatives considered**: biblioteca externa de Problem Details (dependência extra para
  algo de ~60 linhas); manter o `{"detail": [...]}` padrão do FastAPI (viola o Princípio II).

## R5. Desenho dos endpoints

- **Decision**:
  - `POST /tarefas` → 201 + cabeçalho `Location: /tarefas/{id}`;
  - `GET /tarefas?dia=AAAA-MM-DD` → 200 com `{"dia", "tarefas"}` (parâmetro obrigatório);
    o dia vem sempre, mesmo sem tarefas (esclarecimento de 2026-12-07);
  - `PATCH /tarefas/{id}` com `{"feita": true|false}` → 200 com a tarefa.
- **Rationale**: recurso no plural (constituição). Um único PATCH cobre marcar e desmarcar,
  é idempotente por natureza (FR-010) e deixa espaço para futuras edições (mudar de dia)
  sem nova rota. O `id` no caminho é texto: formato inválido vira 404 (edge case da spec),
  não 422.
- **Alternatives considered**: `PUT`/`DELETE /tarefas/{id}/feita` (dois endpoints, DELETE com
  corpo de resposta soa estranho); `POST /tarefas/{id}/marcar` (não é REST).

## R6. Campos extras na entrada (FR-002)

- **Decision**: modelos de entrada com `extra="forbid"`. Enviar `feita` no registro, ou
  `nome`/`dia` no PATCH, gera 422 com `invalidParams` explicando que o campo não é aceito.
- **Rationale**: "o registro não permite informar a situação" fica verificável; ignorar em
  silêncio faria a pessoa achar que registrou como feita ou mudou o nome.

## R7. Identificador e ordem

- **Decision**: `id` = UUID4 em texto, gerado por `RepositorioEmMemoria.novo_id()` e passado
  a `nova_tarefa` (a função pura não gera aleatoriedade). A ordem "como foram
  registradas" é a ordem de inserção do `dict` do repositório (garantida pelo Python);
  `dia_da_agenda` filtra preservando a ordem recebida.
- **Rationale**: dispensa relógio (a "ordem em que foram registradas" da spec é representada pela
  ordem de inserção), o que mantém o domínio determinístico e testável.
- **Alternatives considered**: contador inteiro (expõe quantidade de tarefas e facilita
  adivinhar ids); timestamp (empates e dependência de relógio nos testes).

## R8. Armazenamento em memória e isolamento nos testes

- **Decision**: classe `RepositorioEmMemoria` (`novo_id`, `adicionar`, `obter`, `salvar`,
  `listar`).
  Uma fábrica `criar_app()` cria um repositório novo por app e o injeta via `Depends`;
  `app = criar_app()` no módulo serve para rodar o servidor. Rotas declaradas com
  `async def` (sem `await` de I/O), que rodam no laço de eventos sem threads: as operações
  no `dict` não concorrem entre si.
- **Rationale**: cada teste recebe um app limpo via fixture, sem estado vazando entre
  testes; não é preciso lock.
- **Alternatives considered**: variável global (testes interferem uns nos outros); rotas
  `def` + `threading.Lock` (mais código sem ganho).

## R9. Testes

- **Decision**: `tests/unit/` testa o domínio (funções puras) sem HTTP; `tests/api/` usa
  `TestClient(criar_app())` por fixture em `tests/conftest.py`. Cada cenário Given/When/Then
  da spec vira pelo menos um teste. SC-006 é verificado com 1.000 tarefas e
  `time.perf_counter()` < 1 s na consulta.
- **Rationale**: separa regras (rápidas, muitas) de contrato HTTP (status, cabeçalhos,
  formato JSON). Rodar com `uv run pytest`.

## R10. Execução local

- **Decision**: `uv run fastapi dev src/tarefas_sdd/app.py` para desenvolvimento. O script
  `tarefas-sdd` do `pyproject.toml` passa a subir o servidor com uvicorn.
- **Rationale**: tudo já vem em `fastapi[standard]`; nenhuma dependência nova.
