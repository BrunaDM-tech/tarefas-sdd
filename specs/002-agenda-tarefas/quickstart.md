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

Exemplos com `curl` para Bash (Linux, macOS ou Git Bash no Windows). No PowerShell, use os
exemplos da [seção 4](#4-roteiro-manual-no-powershell-windows): o JSON entre aspas simples
dos comandos abaixo não chega inteiro ao `curl.exe` no PowerShell 5.1.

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

## 4. Roteiro manual no PowerShell (Windows)

Mesmos cenários da seção 3, com `Invoke-RestMethod`. Testado no Windows PowerShell 5.1.

**US1 – registrar** (guarda a tarefa em `$tarefa` para usar o `id` depois):

```powershell
$api = "http://127.0.0.1:8000"
$json = "application/json; charset=utf-8"

$tarefa = Invoke-RestMethod -Method Post -Uri "$api/tarefas" -ContentType $json `
  -Body '{"nome": "  Ir ao dentista  ", "dia": "2026-12-09"}'
$tarefa
```

**US2 – ver um dia** (`ConvertTo-Json` mostra a lista de tarefas inteira):

```powershell
Invoke-RestMethod "$api/tarefas?dia=2026-12-09" | ConvertTo-Json -Depth 5
Invoke-RestMethod "$api/tarefas?dia=2026-12-11" | ConvertTo-Json -Depth 5   # tarefas: []
```

**US3 – marcar/desmarcar**:

```powershell
Invoke-RestMethod -Method Patch -Uri "$api/tarefas/$($tarefa.id)" -ContentType $json -Body '{"feita": true}'
Invoke-RestMethod -Method Patch -Uri "$api/tarefas/$($tarefa.id)" -ContentType $json -Body '{"feita": false}'
```

**Ver um erro (Problem Details)**: o `Invoke-RestMethod` trata 4xx como exceção; o corpo do
erro fica em `$_.ErrorDetails.Message`:

```powershell
try {
  Invoke-RestMethod -Method Post -Uri "$api/tarefas" -ContentType $json -Body '{"nome": "   ", "dia": "2026-12-09"}'
} catch {
  $_.Exception.Response.StatusCode.value__   # 422
  $_.ErrorDetails.Message                    # problem+json com invalidParams
}
```

Troque o corpo ou o caminho para ver os outros erros (ex.: `PATCH "$api/tarefas/inventado"` → 404).

**Acentos no PowerShell 5.1**:

- Mantenha `charset=utf-8` no `-ContentType`. Sem ele, nomes com acento ("Comprar pão")
  são enviados em outra codificação e a API recusa a requisição.
- O PowerShell 5.1 pode **exibir** a resposta como "Comprar pÃ£o". É só a exibição: a API
  guarda e devolve "Comprar pão" corretamente. No PowerShell 7 (`pwsh`) isso não acontece.

## Resultado esperado

Todas as respostas batem com [contracts/api.md](contracts/api.md); reiniciar o servidor
apaga as tarefas (armazenamento em memória).
