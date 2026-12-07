# Implementation Plan: Agenda de Tarefas por Dia

**Branch**: `002-agenda-tarefas` | **Date**: 2026-12-07 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/002-agenda-tarefas/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

API REST para registrar tarefas com nome e dia, consultar as tarefas de um dia e marcar ou
desmarcar cada uma como feita. Três endpoints (`POST /tarefas`, `GET /tarefas?dia=`,
`PATCH /tarefas/{id}`) em FastAPI. As regras (nome, dia, transições, filtro por dia) ficam
em funções puras; um repositório em memória guarda as tarefas; todo erro sai como Problem
Details. Validar `dia` com uma função própria, e não com o tipo `date` do Pydantic, é a
decisão técnica central (ver [research.md](research.md) R1).

## Technical Context

**Language/Version**: Python 3.14 (3.14.4 instalado via uv)

**Primary Dependencies**: FastAPI 0.165 (`fastapi[standard]`, inclui uvicorn e httpx), Pydantic 2.14

**Storage**: Em memória (`dict` dentro de `RepositorioEmMemoria`); sem banco

**Testing**: pytest ≥ 9.2 + `fastapi.testclient.TestClient`, pasta `tests/`

**Target Platform**: Servidor local (Windows/Linux/macOS) via uvicorn; cliente futuro: app de celular

**Project Type**: web-service (API REST, sem interface visual)

**Performance Goals**: Consulta de um dia < 1 s com 1.000 tarefas guardadas (SC-006)

**Constraints**: Dados se perdem ao reiniciar; uma única pessoa usuária; sem autenticação; sem novas dependências

**Scale/Scope**: Até ~1.000 tarefas; 3 endpoints; 1 entidade

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Como o plano cumpre | Pré | Pós-design |
|---|---|---|---|
| I. JSON em camelCase | Modelos Pydantic com `alias_generator=to_camel`, `populate_by_name=True`; rotas com `response_model` (serializa por alias); extensão de erro `invalidParams` em camelCase | ✅ | ✅ |
| II. Problem Details | `problemas.py` centraliza handlers de `RequestValidationError`, `TarefaNaoEncontrada`, `HTTPException` e `Exception`, todos com `application/problem+json` ([contracts/api.md](contracts/api.md)) | ✅ | ✅ |
| III. Teste primeiro | Cada função pura e cada cenário Given/When/Then tem teste em `tests/`, escrito e visto falhando antes do código (ordem imposta em `tasks.md`) | ✅ | ✅ |
| IV. Funções puras | `dominio.py` não importa FastAPI nem Pydantic, não acessa o repositório; rotas só traduzem HTTP ↔ domínio | ✅ | ✅ |
| V. Mudanças pequenas | Entrega em 3 PRs, um por história (ver "Entrega incremental") | ✅ | ✅ |
| Restrições técnicas | FastAPI, Pydantic, pytest, uv, memória; recurso no plural (`/tarefas`); status HTTP semânticos (201, 200, 404, 422) | ✅ | ✅ |

Nenhuma violação: "Complexity Tracking" não se aplica.

## Project Structure

### Documentation (this feature)

```text
specs/002-agenda-tarefas/
├── plan.md              # Este arquivo
├── research.md          # Fase 0: decisões técnicas (R1–R10)
├── data-model.md        # Fase 1: entidade Tarefa, validações, estados
├── quickstart.md        # Fase 1: como validar
├── contracts/
│   └── api.md           # Fase 1: contrato HTTP e Problem Details
├── checklists/
│   └── requirements.md
└── tasks.md             # Fase 2 (/speckit-tasks; não criado aqui)
```

### Source Code (repository root)

```text
src/tarefas_sdd/
├── __init__.py          # main(): sobe o servidor com uvicorn
├── dominio.py           # Tarefa, exceções de domínio e funções puras (sem FastAPI/Pydantic)
├── repositorio.py       # RepositorioEmMemoria
├── esquemas.py          # Modelos Pydantic de entrada/saída (camelCase por alias)
├── problemas.py         # Handlers centralizados de Problem Details
└── app.py               # criar_app(), rotas /tarefas, app = criar_app()

tests/
├── conftest.py          # fixture `cliente` = TestClient(criar_app())
├── unit/
│   ├── test_nome.py         # normalizar_nome
│   ├── test_dia.py          # interpretar_dia
│   ├── test_transicoes.py   # nova_tarefa, marcar_feita, desmarcar
│   └── test_dia_da_agenda.py
└── api/
    ├── test_registrar.py      # US1
    ├── test_consultar_dia.py  # US2 (+ SC-006)
    ├── test_marcar.py         # US3
    └── test_problemas.py      # formato de erro, 404 de rota, 405, 500
```

**Structure Decision**: projeto único no layout `src/` criado pelo uv, um módulo por
responsabilidade, sem subpacotes (o tamanho não justifica). Testes separados em `unit/`
(domínio puro) e `api/` (contrato HTTP).

## Fluxo de uma requisição

```text
HTTP ─► app.py (rota) ─► esquemas.py (Pydantic + validadores do domínio)
                           │ erro ─► problemas.py ─► 422 problem+json
                           ▼
                        dominio.py (funções puras) ◄──► repositorio.py (dict)
                           │ TarefaNaoEncontrada ─► problemas.py ─► 404 problem+json
                           ▼
                        esquemas.py (TarefaResposta, por alias) ─► HTTP 200/201
```

## Entrega incremental

| PR | Conteúdo | Requisitos |
|---|---|---|
| 1 | Base: `dominio.py` (nome, dia, `nova_tarefa`), repositório, esquemas, `problemas.py`, `criar_app()`, `POST /tarefas` | US1; FR-001–006, 012, 013; Princípios I e II |
| 2 | `DiaDaAgenda` + `dia_da_agenda` + `GET /tarefas?dia=` + teste de desempenho | US2; FR-007, 008; SC-004, 006 |
| 3 | `marcar_feita`/`desmarcar` + `PATCH /tarefas/{id}` | US3; FR-009–011; SC-005 |

Cada PR começa pelos testes da sua história e termina com `uv run pytest` verde.

## Complexity Tracking

Não se aplica: nenhuma violação da constituição.
