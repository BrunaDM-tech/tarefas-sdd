# Contrato HTTP: Agenda de Tarefas

**Feature**: [../spec.md](../spec.md) | **Modelo**: [../data-model.md](../data-model.md)

Todas as respostas de sucesso usam `Content-Type: application/json`; todas as de erro,
`application/problem+json` (RFC 9457). Campos JSON em camelCase. O OpenAPI gerado pelo
FastAPI em `/docs` deve refletir este contrato.

## Recurso `Tarefa`

```json
{ "id": "3f2b8c1e-6a4d-4f0e-9a7b-2c1d5e8f9a01", "nome": "Ir ao dentista", "dia": "2026-12-09", "feita": false }
```

---

## `POST /tarefas` — registrar (US1; FR-001 a FR-006, FR-013)

**Corpo** (só estes campos; qualquer outro → 422):

```json
{ "nome": "Ir ao dentista", "dia": "2026-12-09" }
```

| Situação | Status | Corpo |
|---|---|---|
| Sucesso | **201**, cabeçalho `Location: /tarefas/{id}` | `Tarefa` com `feita: false` e `nome` sem espaços nas pontas |
| `nome` ausente, não-texto, vazio, só espaços ou > 200 | **422** | Problem `dados-invalidos`, `invalidParams[].name = "nome"` |
| `dia` ausente, não-texto, fora de `AAAA-MM-DD` ou inexistente | **422** | Problem `dados-invalidos`, `invalidParams[].name = "dia"` |
| Campo extra (ex.: `feita`) | **422** | Problem `dados-invalidos`, `invalidParams[].name = "feita"` |
| Corpo que não é um objeto JSON | **422** | Problem `dados-invalidos`, `invalidParams[].name = "body"` |

Recusas não guardam nada (SC-003).

## `GET /tarefas?dia=AAAA-MM-DD` — um dia da agenda (US2; FR-007, FR-008)

Todo dia válido existe na agenda: a resposta sempre traz o dia, com ou sem tarefas.

```json
{
  "dia": "2026-12-09",
  "tarefas": [
    { "id": "3f2b8c1e-6a4d-4f0e-9a7b-2c1d5e8f9a01", "nome": "Ir ao dentista", "dia": "2026-12-09", "feita": false }
  ]
}
```

Dia sem tarefas:

```json
{ "dia": "2026-12-11", "tarefas": [] }
```

| Situação | Status | Corpo |
|---|---|---|
| Dia válido | **200** | `DiaDaAgenda`: o dia pedido + `tarefas` só daquele dia, na ordem de registro (`[]` se não houver) |
| `dia` ausente ou inválido | **422** | Problem `dados-invalidos`, `invalidParams[].name = "dia"` |

## `PATCH /tarefas/{id}` — marcar/desmarcar (US3; FR-009 a FR-011, FR-013)

**Corpo** (só este campo; obrigatório; booleano):

```json
{ "feita": true }
```

| Situação | Status | Corpo |
|---|---|---|
| Tarefa existe | **200** | `Tarefa` atualizada (também quando já estava nessa situação) |
| `id` inexistente ou malformado | **404** | Problem `tarefa-nao-encontrada` |
| `feita` ausente ou não booleano | **422** | Problem `dados-invalidos`, `invalidParams[].name = "feita"` |
| Campo extra (ex.: `nome`, `dia`) | **422** | Problem `dados-invalidos` |

Se o `id` não existe **e** o corpo é inválido, o 422 vem primeiro (a validação do corpo
acontece antes de buscar a tarefa).

---

## Problem Details

Campos sempre presentes: `type`, `title`, `status`, `detail`, `instance` (= caminho da
requisição).

### `/problemas/dados-invalidos` (422)

```json
{
  "type": "/problemas/dados-invalidos",
  "title": "Dados inválidos",
  "status": 422,
  "detail": "Um ou mais campos da requisição são inválidos.",
  "instance": "/tarefas",
  "invalidParams": [
    { "name": "nome", "reason": "O nome é obrigatório e não pode ficar em branco." }
  ]
}
```

### `/problemas/tarefa-nao-encontrada` (404)

```json
{
  "type": "/problemas/tarefa-nao-encontrada",
  "title": "Tarefa não encontrada",
  "status": 404,
  "detail": "Não existe tarefa com o identificador 'abc'.",
  "instance": "/tarefas/abc"
}
```

### Erros genéricos de HTTP (404 de rota, 405) e 500

`type: "about:blank"`, `title` = frase padrão do status (ex.: `"Method Not Allowed"`),
`detail` em português. O 500 nunca expõe detalhes internos (stack trace, mensagem da
exceção).

## Mensagens (`invalidParams[].reason`)

| Origem | Mensagem |
|---|---|
| Campo ausente | "Campo obrigatório." |
| Texto esperado | "Deve ser um texto." |
| Booleano esperado | "Deve ser verdadeiro (true) ou falso (false)." |
| Campo extra | "Campo não aceito nesta operação." |
| Corpo inválido | "O corpo deve ser um objeto JSON." |
| `NomeInvalido` (vazio) | "O nome é obrigatório e não pode ficar em branco." |
| `NomeInvalido` (longo) | "O nome pode ter no máximo 200 caracteres." |
| `DiaInvalido` | "O dia deve ser uma data válida no formato AAAA-MM-DD." |
