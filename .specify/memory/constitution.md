<!--
Sync Impact Report
- Version change: (template não preenchido) → 1.0.0
- Princípios definidos (primeira ratificação):
  - [PRINCIPLE_1_NAME] → I. Contrato JSON em camelCase
  - [PRINCIPLE_2_NAME] → II. Erros como Problem Details (RFC 9457)
  - [PRINCIPLE_3_NAME] → III. Teste Primeiro (INEGOCIÁVEL)
  - [PRINCIPLE_4_NAME] → IV. Regras de Negócio em Funções Puras
  - [PRINCIPLE_5_NAME] → V. Mudanças Pequenas
- Added sections: Restrições Técnicas; Fluxo de Desenvolvimento; Governance
- Removed sections: nenhuma
- Templates: nenhum template modificado (lidos em tempo de execução pelos comandos Spec Kit)
- Follow-up TODOs: nenhum
-->

# API de Tarefas Constitution

## Core Principles

### I. Contrato JSON em camelCase

- Todo campo JSON exposto pela API (requisições e respostas) MUST usar camelCase.
- Todo identificador no código Python MUST usar snake_case.
- A conversão entre os dois MUST ser feita por alias do Pydantic (por exemplo,
  `alias_generator=to_camel` com `populate_by_name=True`), nunca renomeando campos à mão
  nas rotas.
- Respostas MUST ser serializadas por alias (`by_alias=True` / `response_model`).

**Justificativa**: camelCase é a convenção dominante para clientes JSON; snake_case é a
convenção do Python. O alias mantém os dois mundos idiomáticos com uma única fonte de verdade.

### II. Erros como Problem Details (RFC 9457)

- Toda resposta de erro (4xx e 5xx), incluindo erros de validação do Pydantic/FastAPI e
  `HTTPException`, MUST seguir o formato Problem Details da RFC 9457.
- O corpo MUST conter ao menos `type`, `title` e `status`; SHOULD conter `detail` e
  `instance` quando houver informação útil. Membros de extensão também seguem camelCase.
- O cabeçalho `Content-Type` dessas respostas MUST ser `application/problem+json`.
- Os handlers de exceção que produzem esse formato MUST ser centralizados, não repetidos
  em cada rota.

**Justificativa**: um formato de erro padronizado e documentado permite que clientes tratem
falhas de forma uniforme e previsível.

### III. Teste Primeiro (INEGOCIÁVEL)

- Toda regra de negócio MUST ter teste automatizado com pytest.
- O teste MUST ser escrito antes do código de produção e MUST falhar antes da
  implementação (ciclo Red → Green → Refactor).
- Correções de bug MUST começar por um teste que reproduz o bug.
- Nenhuma mudança é considerada pronta com testes falhando.

**Justificativa**: o projeto existe para estudar Spec-Driven Development; testes escritos
primeiro transformam a especificação em critérios verificáveis.

### IV. Regras de Negócio em Funções Puras

- Regras de negócio (validações de domínio, transições de estado, cálculos) MUST viver em
  funções puras, em módulo separado das rotas HTTP.
- Essas funções MUST NOT importar FastAPI, acessar `Request`/`Response`, nem ler ou alterar
  o armazenamento em memória diretamente; recebem dados e devolvem resultados (ou levantam
  exceções de domínio).
- As rotas MUST se limitar a: receber e validar a entrada, chamar as regras e o
  armazenamento, e traduzir o resultado (ou exceção de domínio) para HTTP.

**Justificativa**: funções puras são testáveis sem servidor HTTP, determinísticas e
reutilizáveis; isso torna o Princípio III barato de cumprir.

### V. Mudanças Pequenas

- Cada mudança MUST caber em um único pull request, com um objetivo claro.
- Uma funcionalidade grande MUST ser dividida em incrementos independentes, cada um
  entregável e testado por si só.
- Um PR MUST NOT misturar refatoração ampla com nova funcionalidade.

**Justificativa**: PRs pequenos são mais fáceis de revisar, testar e reverter, e mantêm o
ciclo especificar → planejar → implementar curto.

## Restrições Técnicas

- Linguagem: Python (versão definida em `.python-version` / `pyproject.toml`).
- Framework HTTP: FastAPI; modelos e validação: Pydantic.
- Persistência: dados exclusivamente em memória. Não há banco de dados; os dados se perdem
  ao reiniciar o processo. Introduzir persistência exige emenda a esta constituição.
- Testes: pytest. Gerenciamento de dependências e execução: uv.
- Estilo: API REST, com recursos nomeados no plural e métodos/códigos de status HTTP usados
  conforme a semântica padrão.

## Fluxo de Desenvolvimento

- Toda funcionalidade segue o fluxo Spec Kit: especificação (`/speckit-specify`) →
  esclarecimento (`/speckit-clarify`) → plano (`/speckit-plan`) → tarefas (`/speckit-tasks`) →
  implementação (`/speckit-implement`) → convergência (`/speckit-converge`), repetindo
  implementação e convergência até "Converged".
- O plano de cada funcionalidade MUST incluir um "Constitution Check" verificando os
  Princípios I–V.
- Nas tarefas, os testes de cada regra MUST aparecer antes das tarefas de implementação
  correspondentes.
- Quality gate antes do merge: `uv run pytest` passando sem falhas.

## Governance

- Esta constituição prevalece sobre outras práticas do projeto. Em caso de conflito, ela vence.
- Emendas MUST ser feitas via `/speckit-constitution`, em um PR próprio, com justificativa e
  atualização do Sync Impact Report.
- Versionamento semântico:
  - MAJOR: remoção ou redefinição incompatível de um princípio ou regra de governança.
  - MINOR: novo princípio/seção ou expansão material de orientação existente.
  - PATCH: esclarecimentos, redação e correções sem mudança de significado.
- Revisão de conformidade: todo PR MUST ser verificado contra os Princípios I–V; qualquer
  desvio MUST ser justificado explicitamente no plano (seção de complexidade) ou no PR.

**Version**: 1.0.0 | **Ratified**: 2026-12-06 | **Last Amended**: 2026-12-06
