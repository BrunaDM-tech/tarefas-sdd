# Quickstart: validar a Agenda de Tarefas

**Feature**: [spec.md](spec.md) | **Contrato**: [contracts/api.md](contracts/api.md)

## Pré-requisitos

- [uv](https://docs.astral.sh/uv/) instalado; Python 3.14 é obtido pelo próprio uv.
- Na raiz do repositório: `uv sync` (instala FastAPI, Pydantic e pytest).

## 1. Testes automatizados (quality gate da constituição)

```bash
uv run pytest
```

Esperado: todos passam. `tests/unit/` cobre as regras puras; `tests/api/` cobre cada
cenário de aceitação da spec, os Problem Details e o tempo da consulta com 1.000 tarefas
(SC-006).

## 2. Rodar a API

```bash
uv run fastapi dev src/tarefas_sdd/app.py
```

Documentação interativa: <http://127.0.0.1:8000/docs>.

## 3. Roteiro manual (um cenário por história)

Exemplos com `curl` (no PowerShell, use `curl.exe`).

**US1 – registrar** → 201, `feita: false`, cabeçalho `Location`:

```bash
curl -i -X POST http://127.0.0.1:8000/tarefas -H "Content-Type: application/json" \
  -d '{"nome": "  Ir ao dentista  ", "dia": "2026-12-09"}'
```

Repita com `"nome": "   "`, com `"dia": "2026-02-30"` e com `"feita": true` no corpo →
422 com `Content-Type: application/problem+json` e `invalidParams` apontando o campo.

**US2 – ver um dia** → 200, o dia pedido com só as tarefas dele, na ordem de registro:

```bash
curl -i "http://127.0.0.1:8000/tarefas?dia=2026-12-09"
```

`?dia=2026-12-11` (sem tarefas) → `{"dia": "2026-12-11", "tarefas": []}`; sem `?dia` → 422.

**US3 – marcar/desmarcar** (use o `id` devolvido no registro) → 200:

```bash
curl -i -X PATCH http://127.0.0.1:8000/tarefas/<id> -H "Content-Type: application/json" \
  -d '{"feita": true}'
```

Repita a mesma chamada (continua 200, sem mudança); depois `{"feita": false}`. Com um `id`
inventado → 404 `tarefa-nao-encontrada`.

## Resultado esperado

Todas as respostas batem com [contracts/api.md](contracts/api.md); reiniciar o servidor
apaga as tarefas (armazenamento em memória).
