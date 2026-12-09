# Feature Specification: Agenda de Tarefas por Dia

**Feature Branch**: `002-agenda-tarefas`

**Created**: 2026-12-06

**Status**: Implemented

**Input**: User description: "A pessoa quer organizar as tarefas do dia a dia como uma agenda.
Cada tarefa tem um nome e um dia. Ela quer registrar o que precisa fazer nos próximos dias e
também o que fez hoje. Quer ver as tarefas de um dia específico e marcar cada uma como feita.
Se marcou errado, quer poder desmarcar. Uma tarefa sem nome não faz sentido."

## Clarifications

### Session 2026-12-06

- Q: Uma tarefa pode ser registrada num dia que já passou? → A: Sim, qualquer dia (passado,
  hoje ou futuro) é aceito.
- Q: Ao registrar uma tarefa, a pessoa pode já informar que ela foi feita? → A: Não; toda
  tarefa nasce "não feita". Para registrar o que já fez, a pessoa registra e depois marca.
- Q: A pessoa precisa excluir tarefas ou mudá-las de dia nesta versão? → A: Não; excluir e
  mudar de dia ficam para uma funcionalidade futura.

### Session 2026-12-07

- Q: O que acontece com um dia sem nenhuma tarefa na agenda? → A: O dia continua existindo:
  a consulta devolve o próprio dia junto com a lista das tarefas dele, vazia quando não há
  nenhuma.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Registrar uma tarefa num dia (Priority: P1)

A pessoa anota uma tarefa informando o nome e o dia em que ela acontece; o dia pode ser
passado, hoje ou futuro. Toda tarefa nasce "não feita"; para registrar algo que
já fez, a pessoa registra a tarefa e depois a marca como feita (User Story 3).

**Why this priority**: sem registrar tarefas não existe agenda; sozinha, esta história já
permite guardar o planejamento dos próximos dias.

**Independent Test**: registrar tarefas com nome e dia e verificar que cada uma é
devolvida com identificador, nome, dia e situação "não feita"; tentar
registrar sem nome ou sem dia e verificar a recusa.

**Acceptance Scenarios**:

1. **Given** uma agenda vazia, **When** a pessoa registra a tarefa "Ir ao dentista" no dia
   2026-12-09, **Then** a tarefa é guardada com um identificador único, esse nome, esse dia
   e situação "não feita".
2. **Given** uma agenda vazia, **When** a pessoa registra a tarefa "Caminhar 30 minutos" no
   dia de hoje, **Then** a tarefa é guardada com situação "não feita", mesmo que a pessoa já
   a tenha cumprido; marcar como feita é uma ação separada.
3. **Given** qualquer estado, **When** a pessoa tenta registrar uma tarefa sem nome, com nome
   vazio ou formado só por espaços, **Then** o registro é recusado, nada é guardado e a
   pessoa recebe uma mensagem explicando que o nome é obrigatório.
4. **Given** qualquer estado, **When** a pessoa tenta registrar uma tarefa sem dia ou com um
   dia que não é uma data válida (por exemplo, "2026-02-30" ou "amanhã"), **Then** o
   registro é recusado com uma mensagem explicando o problema no dia.

---

### User Story 2 - Ver as tarefas de um dia (Priority: P2)

A pessoa escolhe um dia e vê todas as tarefas daquele dia, com a situação de cada uma, para
saber o que tem a fazer ou o que já fez.

**Why this priority**: é a forma de consultar a agenda; sem ela, o que foi registrado não
serve para organizar o dia.

**Independent Test**: registrar tarefas em dias diferentes, pedir as tarefas de um dia e
verificar que vêm exatamente as daquele dia, na ordem em que foram registradas.

**Acceptance Scenarios**:

1. **Given** as tarefas A (dia 2026-12-09), B (dia 2026-12-10) e C (dia 2026-12-09),
   registradas nessa ordem, **When** a pessoa pede as tarefas do dia 2026-12-09, **Then**
   recebe o dia 2026-12-09 com as tarefas A e C, nessa ordem, cada uma com sua situação.
2. **Given** nenhuma tarefa no dia 2026-12-11, **When** a pessoa pede as tarefas desse dia,
   **Then** recebe o dia 2026-12-11 com uma lista de tarefas vazia (não um erro).
3. **Given** qualquer estado, **When** a pessoa pede as tarefas sem informar o dia ou com um
   dia inválido, **Then** o pedido é recusado com uma mensagem explicando o problema.

---

### User Story 3 - Marcar e desmarcar uma tarefa como feita (Priority: P3)

A pessoa marca uma tarefa como feita quando a cumpre; se marcou por engano, desmarca e a
tarefa volta a "não feita".

**Why this priority**: completa o uso da agenda no dia a dia; depende de haver tarefas
registradas (P1), mas pode ser testada de forma independente.

**Independent Test**: registrar uma tarefa, marcá-la como feita e verificar a situação;
desmarcá-la e verificar que voltou a "não feita"; tentar marcar uma tarefa inexistente e
verificar a recusa.

**Acceptance Scenarios**:

1. **Given** uma tarefa não feita, **When** a pessoa a marca como feita, **Then** a tarefa
   passa a "feita" e o resultado devolve a tarefa atualizada.
2. **Given** uma tarefa feita, **When** a pessoa a desmarca, **Then** a tarefa volta a
   "não feita".
3. **Given** uma tarefa já feita, **When** a pessoa a marca como feita de novo, **Then** a
   operação é aceita e nada muda (sem erro); o mesmo vale para desmarcar uma tarefa já
   não feita.
4. **Given** nenhuma tarefa com o identificador informado, **When** a pessoa tenta marcar ou
   desmarcar, **Then** o pedido é recusado com uma mensagem informando que a tarefa não foi
   encontrada.
5. **Given** uma tarefa num dia futuro, **When** a pessoa a marca como feita, **Then** a
   operação é aceita (a agenda não impede adiantar tarefas).

---

### Edge Cases

- Nome com espaços no início ou no fim: os espaços são removidos antes de guardar; se não
  sobrar nenhum caractere, o nome é considerado ausente.
- Nome muito longo: nomes com mais de 200 caracteres (após remover espaços das pontas) são
  recusados com mensagem explicativa.
- Dia no passado: é aceito (a pessoa pode registrar algo que esqueceu de anotar).
- Várias tarefas com o mesmo nome no mesmo dia: são permitidas e tratadas como tarefas
  distintas.
- Marcar ou desmarcar não altera o nome nem o dia da tarefa.
- Identificador em formato inválido ao marcar/desmarcar: tratado como tarefa não encontrada.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: O sistema MUST permitir registrar uma tarefa informando um nome e um dia, ambos
  obrigatórios.
- **FR-002**: Toda tarefa registrada MUST começar com situação "não feita"; o registro não
  permite informar a situação.
- **FR-003**: O sistema MUST recusar o registro sem nome, com nome vazio ou composto apenas
  por espaços, sem guardar nada.
- **FR-004**: O sistema MUST remover espaços do início e do fim do nome antes de validá-lo e
  guardá-lo, e MUST recusar nomes com mais de 200 caracteres.
- **FR-005**: O sistema MUST aceitar como dia apenas uma data de calendário válida (dia, mês
  e ano, sem horário) e MUST recusar registros sem dia ou com dia inválido. Qualquer data
  válida é aceita, seja no passado, hoje ou no futuro.
- **FR-006**: Toda tarefa registrada MUST receber um identificador único.
- **FR-007**: O sistema MUST permitir consultar um dia específico, devolvendo o próprio dia
  e apenas as tarefas daquele dia, na ordem em que foram registradas.
- **FR-008**: Todo dia válido MUST poder ser consultado, tenha tarefas ou não: um dia sem
  tarefas é devolvido com a lista de tarefas vazia. A consulta sem dia ou com dia inválido
  MUST ser recusada.
- **FR-009**: O sistema MUST permitir marcar uma tarefa existente como feita e desmarcá-la,
  voltando a "não feita", independentemente de o dia ser passado, hoje ou futuro.
- **FR-010**: Marcar uma tarefa já feita e desmarcar uma tarefa já não feita MUST ser aceitos
  sem erro e sem alteração (operações idempotentes).
- **FR-011**: Marcar ou desmarcar uma tarefa inexistente MUST ser recusado com indicação de
  que a tarefa não foi encontrada.
- **FR-012**: Toda recusa MUST vir acompanhada de uma mensagem que explique o motivo de forma
  compreensível, no formato padronizado de erros do projeto.
- **FR-013**: Toda operação bem-sucedida de registrar, marcar ou desmarcar MUST devolver a
  tarefa resultante (identificador, nome, dia e situação).

### Key Entities *(include if feature involves data)*

- **Tarefa**: algo que a pessoa vai fazer ou fez num dia. Atributos: identificador único
  (gerado pelo sistema), nome (texto obrigatório, 1 a 200 caracteres), dia (data
  obrigatória, sem horário) e situação (feita ou não feita). As tarefas de um mesmo dia
  aparecem na ordem em que foram registradas; essa ordem não é um dado informado pela pessoa.
- **Dia da agenda**: uma data do calendário e as tarefas registradas nela. Todo dia existe na
  agenda, mesmo sem tarefas; não é criado nem guardado separadamente, é montado na consulta.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A pessoa consegue registrar uma tarefa num dia em uma única ação, informando só
  o nome e o dia.
- **SC-002**: A pessoa consegue registrar algo que já fez hoje em duas ações: registrar e
  marcar como feita.
- **SC-003**: 100% das tentativas de registrar tarefa sem nome válido ou sem dia válido são
  recusadas e não deixam nada guardado.
- **SC-004**: Em 100% dos casos, a consulta de um dia devolve exatamente as tarefas daquele
  dia — nenhuma a mais, nenhuma a menos.
- **SC-005**: Marcar ou desmarcar aparece imediatamente na próxima consulta do dia.
- **SC-006**: A consulta de um dia responde em menos de 1 segundo com até 1.000 tarefas
  guardadas.
- **SC-007**: Toda recusa traz uma mensagem que permite à pessoa entender o que corrigir sem
  consultar documentação adicional.

## Assumptions

- Há uma única pessoa usando o sistema; não há contas, login nem separação por usuário nesta
  versão.
- O aplicativo de celular e qualquer interface visual estão fora do escopo; esta
  funcionalidade cobre apenas guardar e organizar as tarefas.
- As operações ficarão disponíveis de forma que um aplicativo de celular futuro possa usá-las
  sem mudanças nas regras definidas aqui.
- As tarefas existem apenas enquanto o sistema está em execução (dados em memória, conforme a
  constituição); perdê-las ao reiniciar é aceitável.
- O dia é sempre informado pela pessoa; o sistema não precisa saber qual é "hoje" nem lidar
  com fuso horário.
- Editar nome ou dia, mover tarefa de dia, excluir tarefas, ver vários dias de uma vez (semana
  ou mês), horários e lembretes estão fora do escopo. Excluir e mudar de dia são candidatos a
  uma funcionalidade futura, que não deve exigir mudança nas regras desta.
- O limite de 200 caracteres para o nome é um padrão razoável para tarefas do dia a dia.
