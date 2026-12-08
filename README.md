# API de Tarefas

API REST para organizar as tarefas do dia a dia como uma agenda: cada tarefa tem um nome e
um dia, e pode ser marcada ou desmarcada como feita. Feita em Python com FastAPI e Pydantic,
com dados em memória, para estudar **Spec-Driven Development** com o
[Spec Kit](https://github.com/github/spec-kit).

As regras do projeto estão na [constituição](.specify/memory/constitution.md), e a
funcionalidade atual está especificada em [specs/002-agenda-tarefas](specs/002-agenda-tarefas/spec.md).

## Requisitos

- [uv](https://docs.astral.sh/uv/) (ele instala o Python 3.14 se precisar)

## Instalar

```bash
uv sync
```

## Rodar os testes

```bash
uv run pytest
```

## Contrato OpenAPI (Spectral)

O contrato fica versionado em `openapi.json`. Depois de mudar rotas ou modelos,
regenere o arquivo (um teste falha se ele ficar desatualizado):

```bash
uv run python -m tarefas_sdd.exportar_openapi
```

Para validar o contrato com as regras de `.spectral.yaml` (precisa de Node.js;
o CI roda o mesmo comando):

```bash
npx @stoplight/spectral-cli@6 lint openapi.json --fail-severity warn
```

## Subir a API

```bash
uv run fastapi dev src/tarefas_sdd/app.py
```

A documentação interativa fica em <http://127.0.0.1:8000/docs>. Os dados ficam só em
memória: reiniciar o servidor apaga as tarefas.

## Endpoints

| Método e caminho | O que faz |
|---|---|
| `POST /tarefas` | Registra uma tarefa: `{"nome": "Ir ao dentista", "dia": "2026-12-09"}` |
| `GET /tarefas?dia=AAAA-MM-DD` | Mostra o dia com as tarefas dele: `{"dia": "...", "tarefas": [...]}` |
| `PATCH /tarefas/{id}` | Marca ou desmarca como feita: `{"feita": true}` |

Erros seguem o formato Problem Details (RFC 9457), com `Content-Type:
application/problem+json`. Detalhes em [contracts/api.md](specs/002-agenda-tarefas/contracts/api.md).

Um roteiro para testar à mão está em
[quickstart.md](specs/002-agenda-tarefas/quickstart.md).
