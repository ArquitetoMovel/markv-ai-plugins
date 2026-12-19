# Agendador DAG Plano, Máquina de Estados e Retomada Contínua (Spec + Dev)

Referência canônica do `orchestrator-builder` para o agendamento contínuo `Spec + Dev`
em projeto único via DAG de dependências, máquina formal de 8 estados por feature,
barreiras de `Spec` e `Dev`, priorização WIP no pool único de slots, isolamento de falhas
por ramo (incluindo links externos sob `scope=local-only`), extensão aditiva da Camada 1
(`ledger.json` e `checkpoint.md`) e protocolos de checkpoint, rollover e retomada.

Estende de forma estritamente aditiva e retrocompatível as referências
[Execução por Ondas, Checkpoint de Contexto e Histórico em Duas Camadas](../../feature-builder/references/wave-execution.md)
e [Execução por Unidades Independentes](../../feature-builder/references/parallel-execution.md).
Todos os workers despachados obedecem ao contrato [work-unit](../../work-unit/SKILL.md),
às regras de validação do [spec-builder](../../spec-builder/SKILL.md) e ao protocolo
single-writer do [progress-tracker](../../progress-tracker/SKILL.md). Em `mode=solution`
completo, prevalece [solution-builder](../../solution-builder/SKILL.md).

---

## 1. Modelo Flat Scheduler e Pool Único de Slots

O `orchestrator-builder` opera como um **agendador DAG plano (flat scheduler)** na sessão
raiz do host: existe exatamente **um** orquestrador coordenando todas as etapas de `Spec`
e `Dev` do pipeline contínuo.

### 1.1 Proibição de Delegação Aninhada (Sem Sub-Orquestradores)

- O `orchestrator-builder` **nunca** despacha `sdd-spec-builder` nem `sdd-feature-builder`
  como sub-orquestradores que tentem abrir subagentes netos.
- Todo trabalho mutável ou de verificação é despachado diretamente pela sessão raiz a
  **workers folha** em um único nível de delegação:
  - `spec-worker` — gera e valida `spec.md`, `plan.md` e `tests.md` seguindo Steps 1–6 do
    `spec-builder` (com Auto-Accept Policy, sem editar `docs/prd_map_progress.json` nem
    executar `git stage`/`git commit`).
  - `implementation` — implementa unidades de código de produção conforme `work-unit`.
  - `integration` — aplica alterações em arquivos compartilhados (`.xcodeproj`, DI wiring,
    routers, manifestos, registries, cola entre features) exclusivamente via worker da
    stack, nunca inline no orquestrador.
  - `test-authoring` — escreve casos de teste em arquivos disjuntos conforme `tests.md`.
  - `test-execution` — executa builds e suítes de teste (`write_files: []`), grava logs e
    bundles estruturados em `<git-common-dir>/sdd-runs/<run-id>/artifacts/` e devolve
    resumo compacto com `tested_commit`.
  - `diagnostic` — executa sondagens e diagnósticos somente leitura (`write_files: []`).

### 1.2 Pool Único Global e Reciclagem de Slots

- **Teto efetivo compartilhado:** todas as unidades ativas — sejam `stage: "spec"` ou
  `stage: "dev"` — competem pelo mesmo pool global de concorrência:
  `slots_efetivos = min(max-workers, workerSlotCap)` (padrão `max-workers=3`; em
  `execution=sequential`, o teto efetivo é `1`).
- **Janela limpa obrigatória:** todo despacho usa o `cleanContextParam` detectado pelo
  host (contexto vazio/não bifurcado, sem herdar o histórico da sessão raiz).
- **Reciclagem estrita por unidade:** ao concluir uma unidade, o worker folha é encerrado
  e o slot retorna imediatamente ao pool para um **novo** worker limpo. É proibida a
  reutilização de worker entre features ou entre papéis (`spec-worker` → `implementation`,
  `implementation` → `test-execution`, etc.).
- **Contrato de Orquestrador Enxuto:** a sessão raiz apenas calcula elegibilidade no DAG,
  despacha pacotes autocontidos, inspeciona retornos compactos/diffs direcionados,
  serializa operações Git (`git worktree add/remove`, `git merge`, `git commit`,
  `git branch`), atualiza `docs/prd_map_progress.json` sob lock POSIX e mantém `ledger.json`
  e `checkpoint.md`. Nunca executa unidades inline para contornar slots ocupados.
- **Modelo e `reasoning` por papel:** use a política validada no pré-voo conforme a
  Seção 6 de [model-selection.md](../../feature-builder/references/model-selection.md).
  `spec-worker` usa o papel `spec`, cada `work-unit` usa seu próprio papel. Aplique o par
  nativamente e envie `model_origin`, `model_requested`, `model_resolved`,
  `reasoning_origin`, `reasoning_requested` e `reasoning_resolved`. O worker devolve
  também `model_effective` e `reasoning_effective`, sem trocar ou simular valores.
- **Fallback determinístico via `define_subagent` e adaptação por harness:** ao detectar
  **Modo A** (rejeição explícita no registro: `unknown component: tool "<Nome>" not found
  in registry`, `subagentToolRegistry = incompatível-claude-tools`) ou **Modo B** (ausência
  silenciosa de ferramentas requeridas pelo papel: `subagentToolRegistry =
  silent-tool-starvation`, ex.: agente pré-declarado sem `tools:` instanciado apenas com
  `read_file`), aplica-se integralmente o protocolo de
  [parallel-execution.md](../../feature-builder/references/parallel-execution.md) usando os
  workers dinâmicos sem colisão (`spec-builder-worker`, `<stack>-specialist-worker`,
  `test-author-worker`, `prd-reviewer-worker`, `diagnostic-readonly-worker`,
  `test-runner-worker`, `diagnostic-shell-worker`) conforme `harnessToolProfile` e
  `readOnlyShellCapability` (`desacoplado` | `acoplado-a-write-tools` | `indisponível`),
  registrando `tool-registry-fallback` e, quando `acoplado-a-write-tools` exigir
  `EnableWriteTools: true` em unidade shell `write_files: []` sob auditoria pré/pós-unidade
  do working tree, `readonly-shell-elevation` (`unit_id`, `actionability:
  "harness-limitation"`) em `ledger.json` — sem degradar para inline nem perder paralelismo
  quando `define_subagent` estiver disponível.

---

## 2. Máquina de Estados por Feature (8 Estados)

Cada feature incluída no escopo do pipeline contínuo possui exatamente um estado dentre os
**8 estados formais** abaixo, persistido em `ledger.json` (`feature_states.<Fxx>.state`) e
espelhado no `checkpoint.md`:

| Estado | Significado formal |
| --- | --- |
| `queued` | Feature elegível ao escopo, ainda sem spec válida no repositório; aguarda Barreira de Spec (`deps(Fx)` em `done` no `HEAD`) e slot livre. |
| `spec_running` | `spec-worker` folha ativo gerando `spec.md`, `plan.md` e `tests.md` para `Fx`. |
| `spec_ready` | Spec válida (`spec.md`, `plan.md`, `tests.md`) aprovada no Step 5 do `spec-builder`, `specPath` gravado em `docs/prd_map_progress.json` sob lock POSIX e commitada no `HEAD` (`spec_commit`); pronta para entrar em `dev_running` assim que houver slot e dependências integradas. |
| `dev_running` | Feature em implementação/testes no worktree isolado (`worktrees=auto\|on`) ou sequencialmente na branch atual (`worktrees=off`), executando unidades `implementation`, `integration`, `test-authoring`, `test-execution` e `diagnostic` por fase. |
| `integrating` | Todas as fases de `dev` concluídas; orquestrador serializa o merge/cherry-pick para a branch de integração e, se houver arquivos compartilhados, despacha unidade exclusiva de `integration` na branch de integração. |
| `verifying` | Código integrado na branch de integração; executando o Passo 8 (Verificação Final: `test-execution` com parse de bundles sobre `HEAD`, auditoria TC→AC e checagem de regressão / `missing-from-spec`). |
| `done` | Passo 8 aprovado (`tested_commit == HEAD`), `docs/prd_map_progress.json` atualizado para `status: "done"` sob lock POSIX e worktree/branch temporária limpos. Estado terminal de sucesso. |
| `blocked` | Feature impedida de avançar por falha de spec, hard-fail de dev/integração/verificação após limite de retries, propagação de dependência local bloqueada ou provider externo pendente (`projectId:Fxx`) em `scope=local-only`. |

### 2.1 Diagrama de Transições (`stateDiagram-v2`)

```mermaid
stateDiagram-v2
    [*] --> queued: sem spec valida
    [*] --> spec_ready: spec valida ja existe
    [*] --> blocked: provider externo pendente (local-only)

    queued --> spec_running: Barreira de Spec satisfeita + slot livre
    queued --> blocked: dependencia bloqueada ou provider externo pendente

    spec_running --> spec_ready: Step 5 OK + specPath gravado + commit no HEAD
    spec_running --> blocked: falha na geracao ou checklist Step 5

    spec_ready --> dev_running: Barreira de Dev satisfeita + worktree pronto + slot livre
    spec_ready --> blocked: dependencia bloqueada ou erro irrecuperavel de setup

    dev_running --> integrating: todas as fases concluidas e validadas
    dev_running --> blocked: hard-fail apos limite de retries (padrao 3)

    integrating --> verifying: merge concluido e unidade integration OK
    integrating --> blocked: conflito irreconciliavel ou falha alem dos retries

    verifying --> done: Passo 8 aprovado + roadmap done + limpeza worktree
    verifying --> dev_running: falha recuperavel dentro do limite de retries
    verifying --> blocked: regressao ou missing-from-spec apos limite de retries
```

### 2.2 Tabela Completa de Transições, Guardas e Ações do Orquestrador

| Origem | Destino | Guarda / Condição | Ação do Orquestrador |
| --- | --- | --- | --- |
| `(início)` | `queued` | Feature no escopo sem spec válida e sem provider externo pendente em `scope=local-only`. | Registra `state: "queued"`, `depends_on`, `spec_commit: null`, `worktree: null`, `blocked_reason: null` em `ledger.json`. |
| `(início)` | `spec_ready` | Feature já possui `spec.md`, `plan.md` e `tests.md` válidos (Step 5 OK), `specPath` no roadmap e arquivos commitados no `HEAD`. | Registra `state: "spec_ready"` com `spec_commit` do `HEAD`, pulando `spec_running`. |
| `(início)` | `blocked` | Em `scope=local-only`, feature consome provider externo pendente em `docs/solutions/<id>/solution.json`. | Registra `state: "blocked"` com `blocked_reason: "Provider externo pendente: <projectId>:<Fxx>"` e propaga aos dependentes locais. |
| `queued` | `spec_running` | Todas `u ∈ deps(Fx)` estão em `done` e integradas no `HEAD` (ou `deps(Fx) = ∅`), Foundation estabilizada e há slot livre após classes de prioridade 1–4. | Despacha `spec-worker` em janela limpa com `stage: "spec"`, atualiza `ledger.json`. |
| `queued` | `blocked` | Qualquer `u ∈ deps(Fx)` transitou para `blocked` (ou pendência externa descoberta). | Propaga `blocked` com causa raiz em `blocked_reason`, sem gravar `specPath` e mantendo `status: "todo"` no roadmap. |
| `spec_running` | `spec_ready` | `spec-worker` conclui com `spec.md`, `plan.md`, `tests.md` aprovados nos checklists do Step 5 (`spec-builder`). | Aposenta `spec-worker` (recicla slot), grava `specPath` em `docs/prd_map_progress.json` sob lock POSIX, commita os 3 arquivos na branch de integração (`spec_commit`), atualiza `feature_states.<Fx>`. |
| `spec_running` | `blocked` | `spec-worker` falha na geração ou não passa nos checklists do Step 5 após retentativa elegível. | Aposenta worker, mantém `status: "todo"` no roadmap sem gravar `specPath`, registra `blocked_reason` e propaga `blocked` apenas aos dependentes de `Fx`. |
| `spec_ready` | `dev_running` | `spec_commit` estabilizado no `HEAD`, `specPath` gravado, todas `u ∈ deps(Fx)` em `done` no `HEAD`, slot livre segundo prioridade WIP. | Marca `status: "in-progress"` no roadmap sob lock POSIX; cria worktree isolado a partir de `base_commit = HEAD` (quando `worktrees=auto\|on`) ou reserva execução sequencial (`worktrees=off`); despacha unidades da Fase 1 em workers limpos (`stage: "dev"`). |
| `spec_ready` | `blocked` | Dependência `u ∈ deps(Fx)` bloqueada antes do início de dev ou falha irrecuperável na preparação de workspace sem fallback. | Registra `blocked_reason`, propaga `blocked` apenas aos dependentes de `Fx`. |
| `dev_running` | `integrating` | Todas as fases de `plan.md` concluídas e validadas no worktree/branch com commits por fase. | Garante zero workers ativos no worktree de `Fx`, adquire fila serializada de integração na branch principal e inicia `git merge --no-ff` (ou `cherry-pick` limpo). |
| `dev_running` | `blocked` | Hard-fail de implementação/testes após atingir o limite de retries (padrão `3`) ou cancelamento/timeout irrecuperável. | Aguarda encerramento de workers ativos, mantém `status: "in-progress"` no roadmap com motivo em `note` (nunca `done`), preserva worktree, registra `blocked_reason` e propaga `blocked` apenas aos dependentes de `Fx`. |
| `integrating` | `verifying` | Merge concluído na branch de integração e, quando necessário, unidade exclusiva de `integration` concluída e commitada no `HEAD`. | Registra novo `HEAD`, dispara o Passo 8 (Verificação Final) com `test-execution` sobre o `HEAD` integrado. |
| `integrating` | `blocked` | Conflito de merge irreconciliável ou falha da unidade `integration` após o limite de retries. | Interrompe integração sem `git reset --hard` destrutivo sobre trabalho válido, mantém `status: "in-progress"` com motivo em `note`, preserva evidências/worktree e propaga `blocked` apenas aos dependentes de `Fx`. |
| `verifying` | `dev_running` | Passo 8 detecta falha recuperável (teste quebrado, cobertura ou lacuna de AC) e `retries < limite` (padrão `3`). | Incrementa contador de retries (trocar worker ou modelo nunca zera o limite), retorna `Fx` para `dev_running` com escopo mínimo de correção e reexecuta validação completa após o ajuste. |
| `verifying` | `done` | Passo 8 aprovado (`tested_commit == HEAD`, todos os ACs verificados, zero regressões e zero `missing-from-spec`). | Atualiza `docs/prd_map_progress.json` para `status: "done"` sob lock POSIX (fechamento incremental imediato), remove worktree e branch `sdd/<run-id>/<Fx>`, persiste `ledger.json`/`checkpoint.md` e reavalia barreiras dos dependentes de `Fx`. |
| `verifying` | `blocked` | Regressão ou `missing-from-spec` não resolvida após esgotar o limite de retries (padrão `3`). | Mantém `status: "in-progress"` no roadmap com motivo detalhado em `note` (nunca `done`), registra `blocked_reason`, preserva evidências/artefatos e propaga `blocked` apenas aos dependentes de `Fx`. |

---

## 3. Barreiras Formais do DAG

O pipeline contínuo combina **segurança de descoberta de padrões** (Barreira de Spec) com
**paralelismo máximo entre fases** (Barreira de Dev), eliminando o gargalo de esperar uma
onda inteira concluir `spec` antes de começar o `dev` da primeira feature pronta.

### 3.1 Barreira de Spec (Preservação do Pattern Discovery)

Uma feature `Fx` em `queued` só fica elegível para iniciar `spec(Fx)` (`queued → spec_running`)
quando **todas** as condições abaixo forem verdadeiras:

```text
elegivel_spec(Fx) ⟺
    state(Fx) == queued
    ∧ (deps(Fx) == ∅  ∨  ∀ u ∈ deps(Fx): state(u) == done ∧ integrado_em_HEAD(u))
    ∧ foundation_estabilizada_se_aplicavel(Fx)
    ∧ ¬bloqueada_por_provider_externo(Fx)
```

- **Preservação do Pattern Discovery:** exigir que todo `u ∈ deps(Fx)` esteja `done` e
  integrado no `HEAD` garante que o `spec-worker` de `Fx` inspecione a implementação real,
  os tipos públicos, convenções de pasta e contratos concretos deixados pelas dependências
  no repositório — nunca especificando contra interfaces hipotéticas.
- **Foundation Features (Greenfield e Partial Foundation):** em projeto greenfield ou com
  fundação parcial (`Partial Foundation`), features marcadas como Foundation executam em
  **sequência estrita** (`spec → spec_ready → dev_running → integrating → verifying → done`)
  até que a base compartilhada (estrutura de projeto, configuração de build/testes, núcleo
  de domínio/infra) esteja estabilizada no `HEAD`. Somente após o fechamento da Foundation
  é que os ramos paralelos subsequentes têm suas Barreiras de Spec liberadas.

### 3.2 Barreira de Dev (Paralelismo Contínuo Spec → Dev)

Uma feature `Fx` em `spec_ready` libera `dev(Fx)` (`spec_ready → dev_running`)
**imediatamente** assim que **todas** as condições abaixo forem satisfeitas:

```text
elegivel_dev(Fx) ⟺
    state(Fx) == spec_ready
    ∧ checklist_step5_aprovado(Fx)
    ∧ specPath_gravado_no_roadmap(Fx)
    ∧ arquivos_spec_commitados_em_HEAD(Fx, [spec.md, plan.md, tests.md])
    ∧ (deps(Fx) == ∅  ∨  ∀ u ∈ deps(Fx): state(u) == done ∧ integrado_em_HEAD(u))
```

1. **Checklist do Step 5 (`spec-builder`):** `spec.md`, `plan.md` e `tests.md` existem,
   são consistentes entre si e passaram em todos os critérios de validação do Step 5.
2. **`specPath` no roadmap sob lock POSIX:** o orquestrador raiz gravou `specPath` em
   `docs/prd_map_progress.json` seguindo o protocolo do `progress-tracker`.
3. **Estabilização em `base_commit`:** os 3 arquivos (`spec.md`, `plan.md`, `tests.md`)
   foram commitados na branch de integração (`spec_commit`), servindo de `base_commit`
   para o worktree isolado (`git worktree add -b sdd/<run-id>/<Fx> <worktree_path> <base_commit>`
   com `worktrees=auto|on`, ou execução sequencial na branch atual quando `worktrees=off`).
4. **Independência de outras specs da mesma onda:** `dev(Fx)` **não** aguarda a conclusão
   de `spec(Fy)` de outras features não relacionadas da mesma onda. Assim que `Fx` atinge
   `spec_ready`, `dev(Fx)` pode rodar em paralelo com `spec(Fy)` (e com `dev(Fz)` em
   worktrees distintos) compartilhando o mesmo pool global de slots.

---

## 4. Ordem Estrita de Priorização WIP no Pool Único

Para maximizar o fechamento incremental de features, reduzir conflitos de merge e evitar
acúmulo de trabalho em aberto (WIP), toda decisão de alocação de slot livre no pool único
`min(max-workers, workerSlotCap)` obedece rigorosamente à ordem abaixo:

| Prioridade | Classe de Estado | Trabalho Elegível para Slot | Racional Operacional |
| --- | --- | --- | --- |
| **1 (mais alta)** | `verifying` | Unidades `test-execution` / `diagnostic` do Passo 8 sobre `HEAD`. | Fecha features prontas, libera `status: "done"` no roadmap e destrava imediatamente dependentes no DAG. |
| **2** | `integrating` | Unidade exclusiva de `integration` após merge serializado na branch principal. | Drena worktrees concluídos antes que a branch de integração acumule divergência. |
| **3** | `dev_running` | Próximas unidades elegíveis (`implementation`, `integration`, `test-authoring`, `test-execution`, `diagnostic`) de features já em desenvolvimento ativo. | Conclui trabalho já iniciado antes de abrir novos worktrees. |
| **4** | `spec_ready` | Promoção de feature com spec pronta para `dev_running` (criação de worktree + despacho da Fase 1). | Converte specs recém-estabilizadas em entrega de código sem esperar outras specs. |
| **5 (mais baixa)** | `spec_running` | Despacho de `spec-worker` para features em `queued` com Barreira de Spec satisfeita. | Preenche capacidade ociosa do pool preparando próximas features elegíveis sem gerar excesso de WIP. |

### 4.1 Critério de Desempate Dentro da Mesma Classe

Quando duas ou mais features/unidades competem por slots dentro da **mesma classe** de
prioridade acima, aplica-se a chave de ordenação determinística (ordem lexicográfica das
três componentes):

1. **Menor onda (`wave`):** Onda 1 antes da Onda 2, Onda 2 antes da Onda 3.
2. **Maior prioridade PRD (`priority`):** prioridade `1` > `2` > `3` (menor valor numérico primeiro).
3. **Menor ID (`feature_id`):** `F01` < `F02` < `F03` < ... < `F10`.

### 4.2 Laço de Agendamento (Scheduling Loop)

A cada inicialização ou conclusão de worker:

1. Aposenta o worker concluído, recicla seu slot e persiste o resultado em `ledger.json`.
2. Executa transições de estado cabíveis (ex.: commit da spec `spec_running → spec_ready`;
   merge serializado `dev_running → integrating`; fechamento incremental `verifying → done`
   com limpeza de worktree e atualização de `docs/prd_map_progress.json`).
3. Verifica folga de contexto (Seção 6.3): se atingiu **≤ 20%** (rollover), interrompe
   novos despachos, aguarda unidades ativas e executa o protocolo de rollover.
4. Reavalia Barreiras de Spec e Dev no DAG e propaga eventuais bloqueios.
5. Enquanto `slots_ativos < min(max-workers, workerSlotCap)` e houver trabalho elegível,
   seleciona o próximo candidato pela tabela de prioridade WIP (1 → 5) + desempate
   (`wave`, `priority`, `feature_id`) e despacha em janela limpa (`cleanContextParam`).
6. Encerra o laço quando todas as features do escopo estiverem em `done` ou `blocked`.

---

## 5. Isolamento de Falhas por Ramo e Links Externos (`scope=local-only`)

Uma falha em uma feature nunca pode paralisar ramos independentes do DAG nem corromper o
estado do roadmap.

### 5.1 Falha na Geração ou Validação de `spec(Fx)`

- Ocorre quando `spec-worker` falha ou os artefatos gerados não atendem aos checklists do
  Step 5 do `spec-builder`.
- **Efeito no roadmap (`docs/prd_map_progress.json`):** mantém `status: "todo"` e **não**
  grava `specPath` (garantindo que nenhuma spec incompleta ou inválida seja publicada).
- **Efeito no DAG:** `Fx` transita para `blocked` com `blocked_reason` objetivo em
  `ledger.json` e `checkpoint.md`.

### 5.2 Hard-Fail em `dev(Fx)`, `integrating` ou `verifying`

- Ocorre quando `Fx` esgota o limite de retries (padrão `3`) em qualquer fase de `dev`,
  encontra conflito/falha irrecuperável em `integrating`, ou mantém regressão /
  `missing-from-spec` não resolvida no Passo 8 (`verifying`).
- **Violação detectada pela auditoria pré/pós-unidade do working tree (`readOnlyShellCapability = acoplado-a-write-tools`):**
  quando uma unidade `write_files: []` (`test-runner-worker` ou `diagnostic-shell-worker`)
  cria, modifica ou remove qualquer arquivo no working tree (comparação pré/pós de
  `git status --porcelain=v1` + checksum/stat, excluindo `<git-common-dir>/sdd-runs/<run-id>/artifacts/`),
  o orquestrador **invalida imediatamente a unidade como `failed`** (mesmo que o worker
  tenha reportado sucesso), registra os caminhos violadores e o desvio
  `readonly-shell-elevation` (`unit_id`, `actionability: "harness-limitation"`) no
  `ledger.json`, **bloqueia a aprovação da fase** (isolada ao ramo da feature `Fx` no DAG,
  sem impactar ramos independentes) e exige reconciliação segura preservando diffs
  preexistentes — **nunca** executando `git reset --hard` cego.
- **Efeito no roadmap (`docs/prd_map_progress.json`):** mantém `status: "in-progress"` com
  o motivo técnico objetivo gravado em `note`. **Nunca** promove a feature para `done`.
- **Efeito no workspace e DAG:** preserva o worktree com eventuais alterações não
  integradas (sem `git reset --hard`), registra caminho e `blocked_reason` em `ledger.json`
  e `checkpoint.md`, e transita `Fx` para `blocked`.

### 5.3 Propagação Controlada por Ramo

- Ao marcar `Fx` como `blocked`, o orquestrador calcula o conjunto de dependentes diretos
  e transitivos no DAG local: `D(Fx) = { Fy | Fx ∈ deps*(Fy) }`.
- Propaga `state: "blocked"` **exclusivamente** para cada `Fy ∈ D(Fx)`, com
  `blocked_reason` indicando a causa raiz (ex.: `Dependência bloqueada: F04`).
- Para toda feature independente `Fz ∉ ({Fx} ∪ D(Fx))`, nenhuma restrição é aplicada:
  seus ramos continuam normalmente o ciclo `queued → spec_running → spec_ready → dev_running → integrating → verifying → done`.

### 5.4 Links Externos em Projeto Participante de Solução (`scope=local-only`)

Quando o repositório único participa de uma solução multiprojeto identificada por
`docs/solutions/<id>/solution.json`, o `orchestrator-builder` opera estritamente sob
`scope=local-only`:

1. **Acesso estritamente somente leitura:** o orquestrador lê `docs/solutions/<id>/solution.json`
   apenas para inspecionar vínculos entre projetos. É **terminantemente proibido** criar,
   editar, sobrescrever ou commitar qualquer arquivo dentro de `docs/solutions/`.
2. **Detecção de providers externos pendentes:** para cada feature local `Fx` declarada
   como consumidora de um contrato/feature externo `projectId:Fxx`, verifica se o provider
   externo está concluído e disponível no snapshot de `solution.json`.
3. **Bloqueio seletivo com rastreabilidade:** se o provider externo estiver pendente,
   marca `Fx` como `blocked` com `blocked_reason` contendo o identificador canônico
   `projectId:Fxx` (ex.: `Provider externo pendente: billing-api:F03`), mantendo `Fx` sem
   despacho de spec/dev indevido e propagando `blocked` **apenas** aos dependentes locais
   diretos e transitivos de `Fx`.
4. **Liberação de ramos independentes:** todas as demais features locais sem dependência
   direta ou transitiva de providers externos pendentes seguem normalmente até `done`.

---

## 6. Extensão Aditiva da Camada 1 (`ledger.json` e `checkpoint.md`) e Retomada

Os artefatos locais da Camada 1 continuam no local canônico fora do Git definido em
[wave-execution.md](../../feature-builder/references/wave-execution.md):
`<git-common-dir>/sdd-runs/<run-id>/` (ou `<tmpdir>/sdd-runs/<project-hash>/<run-id>/`
quando não há `.git`). Nunca adicione nada desse diretório ao stage Git.

### 6.1 Campos Aditivos Retrocompatíveis de `ledger.json`

O pipeline contínuo estende o ledger de [wave-execution.md](../../feature-builder/references/wave-execution.md)
com campos aditivos. Registre a política dos seis papéis em `model_plan.roles` quando
houver planejamento ou overrides, inclusive sem a flag (`enabled: false`). Em cada
tentativa de `spec` ou `dev`, registre os seis campos do pacote e os dois efetivos
em `units[]`, mesmo com herança padrão.

| Local em `ledger.json` | Campo | Valores válidos | Semântica e Retrocompatibilidade |
| --- | --- | --- | --- |
| Raiz | `pipeline_mode` | `"continuous-spec-dev"` \| `"wave-dev-only"` | Identifica o modo do scheduler. Se ausente em ledger legado, assume-se `"wave-dev-only"`. |
| Raiz | `feature_states` | Objeto `{ "<Fxx>": { "state", "depends_on", "spec_commit", "worktree", "blocked_reason" } }` | Fotografia viva dos 8 estados do DAG por feature. Opcional em ledgers `"wave-dev-only"`; obrigatório em `"continuous-spec-dev"`. |
| Raiz (opcional) | `model_plan` | Objeto com `enabled` (booleano), `harness`, `discovery_source` (`session` \| `cli-local-config` \| `informative-reference` \| `null`) e `roles` | `enabled` indica uso de `--model-plan`. A ausência do bloco equivale a `{"enabled": false, "harness": null, "discovery_source": null, "roles": {}}`. |
| `units[]` | `stage` | `"spec"` \| `"dev"` | Distingue unidades da etapa de especificação (`spec-worker`) das unidades de implementação/testes/integração. Se ausente em ledger legado, assume-se `"dev"`. |
| `units[]` | `reasoning_origin` | `"explicit"` \| `"preference"` \| `"default"` | Origem da configuração de esforço de raciocínio (`reasoning`) da unidade. Se ausente em ledger legado, assume-se `"default"`. |
| `units[]` | `reasoning_requested` | String não vazia (ex.: `"inherit"`, `"High"`, `"XHigh"`) | Nível de `reasoning` solicitado para o papel. Se ausente em ledger legado, assume-se `"inherit"`. |
| `units[]` | `reasoning_resolved` | String não vazia (nível real do host, `"inherit"` ou `"não suportado pelo host"`) | Nível de `reasoning` resolvido contra o mecanismo real do harness. Se ausente em ledger legado, assume-se `"inherit"`. |
| `units[]` | `reasoning_effective` | String não vazia (nível informado pelo host, `"não suportado pelo host"` ou `"não informado pelo host"`) | Nível de `reasoning` efetivamente aplicado pelo host; nunca inferido de texto de prompt. Se ausente em ledger legado, assume-se `"não informado pelo host"`. |

Em `capabilities`, o `ledger.json` registra obrigatoriamente `harnessToolProfile`,
`readOnlyShellCapability` (`"desacoplado"` | `"acoplado-a-write-tools"` | `"indisponível"`)
e `subagentToolRegistry` (`"nativo-compatível"` | `"incompatível-claude-tools"` |
`"silent-tool-starvation"` | `"não-aplicável"`). Em `orchestration_deviations[]`, cada
registro inclui `unit_id` e `actionability` (`"user-action"` | `"harness-limitation"`),
separando formalmente `"readonly-shell-elevation"` de `"tool-registry-fallback"` e usando o
comando executável completo
`python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force`
em `requeue_opportunity` quando aplicável ao bundle Antigravity.

No exemplo de `ledger.json` em modo `"continuous-spec-dev"`, o perfil de `implementation`
não controla o esforço. O usuário confirmou prosseguir sem esse controle (`MP004`).
O pedido `Medium` permanece no histórico.

```json
{
  "run_id": "20261218T013000Z-pipeline",
  "pipeline_mode": "continuous-spec-dev",
  "project_root": "/abs/path/to/repo",
  "integration_branch": "main",
  "started_at": "2026-12-18T01:30:00Z",
  "updated_at": "2026-12-18T01:52:00Z",
  "capabilities": {
    "harness": "Antigravity Agy CLI",
    "harnessToolProfile": "antigravity-agy-cli",
    "readOnlyShellCapability": "acoplado-a-write-tools",
    "workerSlotCap": 3,
    "cleanContextParam": "fork_turns=none",
    "contextTelemetry": "exposto",
    "sessionRollover": "handoff manual",
    "subagentToolRegistry": "silent-tool-starvation",
    "dynamicSubagentFallback": "disponível (define_subagent)"
  },
  "model_plan": {
    "enabled": true,
    "harness": "Antigravity Agy CLI",
    "discovery_source": "session",
    "roles": {
      "spec": {
        "model_origin": "explicit",
        "model_requested": "Opus 5.5",
        "model_resolved": "Opus 5.5",
        "reasoning_origin": "explicit",
        "reasoning_requested": "High",
        "reasoning_resolved": "High"
      },
      "implementation": {
        "model_origin": "explicit",
        "model_requested": "Gemini 4 Neon",
        "model_resolved": "Gemini 4 Neon",
        "reasoning_origin": "explicit",
        "reasoning_requested": "Medium",
        "reasoning_resolved": "não suportado pelo host"
      },
      "integration": {
        "model_origin": "default",
        "model_requested": "inherit",
        "model_resolved": "inherit",
        "reasoning_origin": "default",
        "reasoning_requested": "inherit",
        "reasoning_resolved": "inherit"
      },
      "test-authoring": {
        "model_origin": "default",
        "model_requested": "inherit",
        "model_resolved": "inherit",
        "reasoning_origin": "default",
        "reasoning_requested": "inherit",
        "reasoning_resolved": "inherit"
      },
      "test-execution": {
        "model_origin": "default",
        "model_requested": "inherit",
        "model_resolved": "inherit",
        "reasoning_origin": "default",
        "reasoning_requested": "inherit",
        "reasoning_resolved": "inherit"
      },
      "diagnostic": {
        "model_origin": "default",
        "model_requested": "inherit",
        "model_resolved": "inherit",
        "reasoning_origin": "default",
        "reasoning_requested": "inherit",
        "reasoning_resolved": "inherit"
      }
    }
  },
  "feature_states": {
    "F01": {
      "state": "done",
      "depends_on": [],
      "spec_commit": "1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b",
      "worktree": null,
      "blocked_reason": null
    },
    "F02": {
      "state": "dev_running",
      "depends_on": ["F01"],
      "spec_commit": "2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c",
      "worktree": "/tmp/repo-sdd-20261218T013000Z-pipeline/F02",
      "blocked_reason": null
    },
    "F03": {
      "state": "spec_running",
      "depends_on": ["F01"],
      "spec_commit": null,
      "worktree": null,
      "blocked_reason": null
    },
    "F04": {
      "state": "blocked",
      "depends_on": [],
      "spec_commit": null,
      "worktree": null,
      "blocked_reason": "Provider externo pendente: billing-api:F03"
    }
  },
  "units": [
    {
      "unit_id": "F02-SPEC-U1",
      "feature": "F02",
      "stage": "spec",
      "phase": "spec",
      "role": "spec-worker",
      "worker_id": "w-spec-01",
      "worktree": "/abs/path/to/repo",
      "base_commit": "1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b",
      "tested_commit": null,
      "attempt": 1,
      "model_origin": "explicit",
      "model_requested": "Opus 5.5",
      "model_resolved": "Opus 5.5",
      "model_effective": "Opus 5.5",
      "reasoning_origin": "explicit",
      "reasoning_requested": "High",
      "reasoning_resolved": "High",
      "reasoning_effective": "High",
      "context_free_pct": 82,
      "artifact_path": null,
      "status": "completed",
      "started_at": "2026-12-18T01:35:00Z",
      "finished_at": "2026-12-18T01:41:00Z"
    },
    {
      "unit_id": "F02-P1-U1",
      "feature": "F02",
      "stage": "dev",
      "phase": "1",
      "role": "implementation",
      "worker_id": "w-dev-02",
      "worktree": "/tmp/repo-sdd-20261218T013000Z-pipeline/F02",
      "base_commit": "2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c",
      "tested_commit": null,
      "attempt": 1,
      "model_origin": "explicit",
      "model_requested": "Gemini 4 Neon",
      "model_resolved": "Gemini 4 Neon",
      "model_effective": "não informado pelo host",
      "reasoning_origin": "explicit",
      "reasoning_requested": "Medium",
      "reasoning_resolved": "não suportado pelo host",
      "reasoning_effective": "não suportado pelo host",
      "context_free_pct": 74,
      "artifact_path": null,
      "status": "running",
      "started_at": "2026-12-18T01:43:00Z",
      "finished_at": null
    },
    {
      "unit_id": "F03-SPEC-U1",
      "feature": "F03",
      "stage": "spec",
      "phase": "spec",
      "role": "spec-worker",
      "worker_id": "w-spec-03",
      "worktree": "/abs/path/to/repo",
      "base_commit": "2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c",
      "tested_commit": null,
      "attempt": 1,
      "model_origin": "explicit",
      "model_requested": "Opus 5.5",
      "model_resolved": "Opus 5.5",
      "model_effective": "não informado pelo host",
      "reasoning_origin": "explicit",
      "reasoning_requested": "High",
      "reasoning_resolved": "High",
      "reasoning_effective": "não informado pelo host",
      "context_free_pct": 74,
      "artifact_path": null,
      "status": "running",
      "started_at": "2026-12-18T01:44:00Z",
      "finished_at": null
    }
  ],
  "orchestration_deviations": [
    {
      "timestamp": "2026-12-18T01:35:05Z",
      "type": "tool-registry-fallback",
      "unit_id": "F02-SPEC-U1",
      "actionability": "user-action",
      "reason": "unknown component: tool \"Read\" not found in registry",
      "requeue_opportunity": "python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force"
    },
    {
      "timestamp": "2026-12-18T01:48:10Z",
      "type": "readonly-shell-elevation",
      "unit_id": "F02-P1-U3",
      "actionability": "harness-limitation",
      "reason": "readOnlyShellCapability=acoplado-a-write-tools exigiu EnableWriteTools=true em test-runner-worker (write_files=[]); auditoria pré/pós-unidade do working tree aprovada sem mutações",
      "requeue_opportunity": "migrar test-runner-worker para EnableWriteTools=false quando o harness expuser readOnlyShellCapability=desacoplado"
    }
  ]
}
```

### 6.2 Template Estendido de `checkpoint.md`

Preserve as seções de `wave-execution.md`. Registre uma linha de política por papel
(`spec`, `implementation`, `integration`, `test-authoring`, `test-execution`, `diagnostic`).
Indique o último efetivo de cada papel e mantenha o histórico por tentativa no ledger.

```markdown
# SDD Run Checkpoint — <run-id>

- **Timestamp (UTC):** <ISO-8601>
- **Modo do pipeline:** continuous-spec-dev
- **Branch de integração:** <branch> | **HEAD SHA:** <sha>
- **Folga de contexto:** <XX% livre ou heurística: N unidades>
- **Harness / Capacidades:** <harness, harnessToolProfile, readOnlyShellCapability, workerSlotCap, cleanContextParam, contextTelemetry, sessionRollover, subagentToolRegistry, dynamicSubagentFallback>
- **Política de modelos e reasoning (--model-plan: on|off)**, fonte `<session|cli-local-config|informative-reference|null>`
  - `<papel>` — `modelo=<model_origin/model_requested/model_resolved/model_effective>` | `reasoning=<reasoning_origin/reasoning_requested/reasoning_resolved/reasoning_effective>`
  - Se o host omitir um efetivo, use `não informado pelo host`. Sem controle nativo de esforço, use `não suportado pelo host` em `reasoning_effective`.

## Features e Worktrees
| Feature | Estado DAG | Status Roadmap | Spec Commit | Worktree / Branch | Base Commit | Último Commit | Próxima Ação |
| --- | --- | --- | --- | --- | --- | --- | --- |

## Quadro de Unidades (Resumo)
| Unit ID | Feature | Stage | Fase | Papel | Status | Commit Testado | Artefato Analisado |
| --- | --- | --- | --- | --- | --- | --- | --- |

## Evidências de Teste Verificadas
- `<caminho-do-artefato>` | SHA `<tested_commit>` | `<passed/failed/skipped>` | Parsed: sim

## Decisões Arquiteturais e Adaptações
- <decisão curta>

## Desvios de Orquestração Registrados
- <timestamp> | <unit_id> | <tipo: tool-registry-fallback|readonly-shell-elevation|...> | <actionability: user-action|harness-limitation> | <motivo> | <requeue_opportunity>

## Trabalho Pendente (Ordem Exata de Retomada)
1. <próximo passo concreto>
```

### 6.3 Guardrails de Folga de Contexto, Rollover e Fechamento Incremental

- **Gatilho de Checkpoint (≤ 30% de contexto livre):** ao atingir **≤ 30% de contexto
  livre** (ou heurística equivalente: a cada **6 unidades concluídas** ou ao fim de cada
  onda / 2 fases quando `contextTelemetry=heurística`), atualize imediatamente
  `<git-common-dir>/sdd-runs/<run-id>/checkpoint.md` e `ledger.json`.
- **Gatilho de Rollover (≤ 20% de contexto livre):** ao atingir **≤ 20% de contexto
  livre** (ou heurística equivalente: antes de ultrapassar **12–15 unidades orquestradas**
  na mesma sessão):
  1. **Pare imediatamente** de despachar novas specs, novas fases ou novas features.
  2. Aguarde a convergência de todas as unidades atualmente ativas (nunca abandone writers).
  3. Conclua o fechamento incremental de qualquer feature já verificada (`verifying → done`)
     em `docs/prd_map_progress.json`.
  4. Persista a versão final de `checkpoint.md` e `ledger.json` em
     `<git-common-dir>/sdd-runs/<run-id>/`.
  5. Acione ou instrua o usuário a abrir uma **nova sessão limpa** inicializada apenas com:
     - `<git-common-dir>/sdd-runs/<run-id>/checkpoint.md`
     - `<git-common-dir>/sdd-runs/<run-id>/ledger.json`
     - `docs/prd_map_progress.json`
     - As specs/planos estritamente necessários para a próxima unidade pendente.
- **Fechamento Incremental por Feature:** toda feature aprovada no Passo 8 (`verifying`)
  transita imediatamente para `done` em `docs/prd_map_progress.json` sob lock POSIX, tem
  seu worktree e branch temporária limpos e registra o checkpoint atualizado. Nunca acumule
  múltiplas features verificadas em `in-progress` para fechar o roadmap apenas ao final.

### 6.4 Protocolo e Cenários Concretos de Retomada

Ao retomar uma execução pós-rollover ou pós-interrupção abrupta, o orquestrador **não
confia cegamente** no último estado salvo; reconcilia deterministicamente cinco fontes de
verdade antes de despachar o primeiro worker:

1. `<git-common-dir>/sdd-runs/<run-id>/ledger.json` (estados do DAG, `spec_commit`, unidades e desvios).
2. `<git-common-dir>/sdd-runs/<run-id>/checkpoint.md` (ordem de retomada e worktrees preservados).
3. `git worktree list --porcelain` e `git status` em cada worktree ativo (estado real do disco).
4. Histórico da branch principal (`git rev-parse HEAD`, `git log`, branches `sdd/<run-id>/*`).
5. `docs/prd_map_progress.json` (estado canônico do roadmap e `specPath`).

Antes de qualquer escrita ou despacho, restaure a política de `model_plan.roles` e do
checkpoint, inclusive overrides sem a flag. Revalide os pares no harness atual sem
reabrir a coleta nem converter valores efetivos em preferências. Aplique os padrões
da Seção 6.1 aos campos ausentes em ledgers legados.

Regras determinísticas por cenário de retomada.

1. **Retomada após rollover limpo (≤ 20% de contexto livre):**
   - Features já em `done` no roadmap e presentes no `HEAD` da branch de integração são
     mantidas como `done` sem retrabalho.
   - Features em `spec_ready` cujo `spec_commit` está no `HEAD` e `specPath` consta no
     roadmap avançam diretamente para a Barreira de Dev (sem refazer `spec-worker`).
   - Features em `dev_running` retomam no worktree preservado a partir da próxima fase/unidade
     não commitada, respeitando a prioridade WIP (Seção 4).
2. **Retomada após interrupção durante `spec_running`:**
   - Verifica se os 3 arquivos (`spec.md`, `plan.md`, `tests.md`) já estão commitados no
     `HEAD` e com `specPath` no roadmap.
   - Se a spec estiver ausente, parcial ou sem validação do Step 5, registra o estado real,
     preserva eventuais arquivos não relacionados no workspace e reenfileira `Fx` em `queued`
     para novo `spec-worker` em janela limpa.
3. **Retomada após interrupção durante `dev_running` ou `integrating`:**
   - Localiza o worktree via `git worktree list --porcelain` e inspeciona commits já
     gravados e diffs pendentes.
   - Nunca executa `git reset --hard` nem descarta trabalho válido; reconcilia a fase em
     andamento com um novo worker limpo e exige nova validação (`test-execution`) sobre o
     commit atual — retorno antigo de worker nunca vale como aprovação do estado atual.
4. **Retomada após interrupção durante `verifying` (pós-merge antes do fechamento do roadmap):**
   - Detecta que o merge da feature já consta no `HEAD` da branch de integração, mas
     `docs/prd_map_progress.json` ainda registra `in-progress`.
   - Mantém `Fx` em `verifying` (Prioridade 1), despacha `test-execution` sobre o `HEAD`
     atual para obter evidência válida com `tested_commit == HEAD`, atualiza o roadmap para
     `done` sob lock POSIX e só então remove o worktree e a branch temporária.
5. **Retomada com ramos `blocked` (falha local ou `scope=local-only`):**
   - Mantém `state: "blocked"` e `blocked_reason` preservados por padrão.
   - Se a causa raiz tiver sido resolvida desde a execução anterior (ex.: dependência local
     corrigida e marcada `done`, ou provider externo `projectId:Fxx` concluído no
     `docs/solutions/<id>/solution.json` relido em modo somente leitura), reavalia o DAG e
     promove o ramo desbloqueado de volta para `queued` (ou `spec_ready` se a spec válida
     já estiver commitada no `HEAD`).
