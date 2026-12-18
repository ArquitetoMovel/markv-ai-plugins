---
name: orchestrator-builder
description: >
  Orquestra o pipeline contínuo Spec + Dev em projeto único por meio de um agendador DAG
  plano e um pool único de workers em janela limpa, eliminando barreiras rígidas entre
  especificação e implementação sem perder o Pattern Discovery nem o isolamento de
  worktrees. Respeita precedência absoluta do solution-builder e nunca é usada em
  mode=solution nem em soluções multiprojeto. Use para executar spec e implementação
  contínuas de múltiplas features, ondas ou backlog de um único repositório.
---

# Orchestrator Builder (Pipeline Contínuo Spec + Dev — Projeto Único)

Esta skill compõe os contratos existentes do `sdd-builder-plugin` para conduzir um **pipeline contínuo de especificação (`Spec`) e implementação (`Dev`) em um único projeto Git**, usando um **agendador DAG plano (Flat Scheduler)** e um **pool único de workers** sob um único orquestrador na sessão raiz.

## Escopo, Composição e Distribuição

- **7ª skill compartilhada do `sdd-builder-plugin`:** opera sobre os **13 agentes sincronizados** do plugin, **sem adicionar um 14º agente**, mantendo compatibilidade integral com os 5 hosts: **Claude Code**, **Cursor**, **GitHub Copilot CLI**, **OpenCode 2.2.6** (via `sdd-orchestrator-builder`) e **Antigravity CLI**.
- **Composição pura por referência:** reaproveita sem duplicação os contratos de [spec-builder](../spec-builder/SKILL.md), [feature-builder](../feature-builder/SKILL.md), [work-unit](../work-unit/SKILL.md), [progress-tracker](../progress-tracker/SKILL.md), [model-selection.md](../feature-builder/references/model-selection.md), [parallel-execution.md](../feature-builder/references/parallel-execution.md), [wave-execution.md](../feature-builder/references/wave-execution.md) e [dag-scheduler.md](references/dag-scheduler.md). Os fluxos independentes de `prd-builder`, `spec-builder`, `feature-builder` e `solution-builder` permanecem intactos.
- **Restrição rígida de escopo:** esta skill destina-se **exclusivamente a projeto único**. Em qualquer cenário multiprojeto ou solução, prevalece [solution-builder](../solution-builder/SKILL.md).

---

## Passo 0: Sonda de Solução e Precedência Absoluta de `solution-builder`

**OBRIGATÓRIO:** execute esta sonda **antes** de ler `docs/PRD.md`, inspecionar o roadmap, abrir qualquer worker ou realizar qualquer mutação em disco.

Sonde no ambiente atual:
1. `docs/solutions/*/solution.json` no diretório do projeto atual (e valide `git rev-parse --show-toplevel`).
2. `./*/docs/solutions/*/solution.json` e filhos imediatos (`./*/.git`) caso o diretório atual seja um workspace neutro (sem `.git` na raiz).

Aplique estritamente a matriz de decisão abaixo:

| Cenário detectado | Decisão obrigatória | Efeitos colaterais permitidos |
| --- | --- | --- |
| **1. Diretório neutro** (sem `.git` na raiz ou contendo múltiplos projetos filhos imediatos) | **Recusar** execução single-project e redirecionar imediatamente para `sdd-solution-builder` ([solution-builder](../solution-builder/SKILL.md)). | **Nenhuma escrita.** |
| **2. Invocação com `mode=solution` ou pedido multiprojeto** | **Recusar** execução. `orchestrator-builder` **nunca** atua como sub-orquestrador dentro de `mode=solution` nem mantém dois coordenadores globais concorrentes; delegar integralmente ao `sdd-solution-builder`. | **Nenhuma escrita.** |
| **3. Projeto atual contém `docs/solutions/<id>/solution.json` SEM escopo local explícito** | **Redirecionar por padrão** para `sdd-solution-builder`, informando o `solutionId` detectado e instruindo o uso explícito de `scope=local-only` somente se o usuário desejar atuar apenas em features locais independentes. | **Nenhuma escrita.** |
| **4. Projeto atual contém `docs/solutions/<id>/solution.json` COM escopo local explícito** (`scope=local-only` ou instrução equivalente) | Ler `solution.json` em modo **somente leitura**, listar os `links` potencialmente afetados, marcar como `blocked` toda feature consumidora com provider externo pendente (`projectId:Fxx`), proibir qualquer edição em `docs/solutions/` e prosseguir **apenas** com features independentes (ou encerrar sem mutações se nenhuma feature estiver elegível). | Leituras + pipeline local apenas nas features elegíveis; **proibido tocar em `docs/solutions/`**. |
| **5. Projeto único standalone** (sem `docs/solutions/*/solution.json` e com `.git` válido) | Prosseguir para a resolução de entrada, pré-voo e execução contínua do DAG. | Fluxo normal single-project. |

---

## Interface de Invocação e Opções

A skill pode ser invocada diretamente (`/sdd-builder-plugin:orchestrator-builder <alvo> [opções]` ou `sdd-orchestrator-builder` no OpenCode) ou roteada sob demanda pelo entry-point `sdd-builder` quando o usuário solicitar pipeline contínuo `Spec + Dev` em projeto único.

### Opções Suportadas

São instruções interpretadas pela skill (não flags globais de CLI nem alterações permanentes de configuração):

| Opção | Padrão | Semântica |
| --- | --- | --- |
| `<alvo>` | obrigatório (ou backlog pendente quando explícito) | Lista de IDs (`F01 F02 F03`), ondas (`wave 1`, `wave 1-3`), `all` / `todo` (todas as features pendentes no PRD/roadmap) ou combinação de IDs/nomes no mesmo projeto único. Diferentemente do batch de `spec-builder`, o agendador DAG plano aceita múltiplas ondas, pois impõe as barreiras de dependência do grafo. |
| `execution=parallel\|sequential` | `parallel` | Em `parallel`, agenda workers concorrentes até o teto do pool; em `sequential`, mantém no máximo 1 worker ativo por vez preservando janelas limpas e barreiras do DAG. |
| `max-workers=N` | `3` | Inteiro positivo que limita apenas **workers simultaneamente ativos** no pool único (`spec-worker` + `work-unit`). Teto efetivo: `min(N, workerSlotCap)`. |
| `worktrees=auto\|on\|off` | `auto` | Controla o isolamento por Git worktree na fase `dev_running`: `auto` e `on` criam worktrees por feature a partir do `base_commit` estável; `off` serializa a implementação na branch de integração sem criar worktrees. |
| `implementation-model=inherit\|<ID>` | `inherit` | Modelo aplicado aos papéis `spec-worker`, `implementation` e `integration` (inclusive retries e correções). Não altera o modelo do orquestrador. |
| `test-model=inherit\|<ID>` | `inherit` | Modelo aplicado aos papéis `test-authoring`, `test-execution` e `diagnostic` (inclusive Passo 4.2 e verificação final Passo 8). Não altera o modelo do orquestrador. |
| `scope=local-only` | desativado | Autoriza execução local restrita a features independentes quando o repositório contém `docs/solutions/<id>/solution.json` (Cenário 4 do Passo 0). |
| `save-run-report[=<caminho>]` | desativado | Ativa a exportação sanitizada opt-in da Camada 2 (`docs/sdd-runs/<run-id>/` ou `<caminho>` informado), sem expor artefatos brutos da Camada 1. |

Equivalentes em linguagem natural (ex.: `modo sequencial`, `no máximo 2 agentes`, `sem worktrees`, `apenas local`) são aceitos seguindo a precedência de [parallel-execution.md](../feature-builder/references/parallel-execution.md) e [model-selection.md](../feature-builder/references/model-selection.md). **Núcleo imutável:** a validação final (Passo 8), a rastreabilidade de critérios de aceite e a atualização canônica do roadmap não podem ser desativados por overrides.

---

## Passo 1: Pré-voo, Capacidades do Harness, Plano Inicial e Fallback `define_subagent`

### 1.1 Leitura do PRD, Validação do Grafo e Roadmap

1. **PRD obrigatório:** localize o PRD (`docs/PRD.md`, `PRD.md` ou caminho informado). Se ausente, interrompa e oriente o usuário a criá-lo com `prd-builder`.
2. **Localização semântica no PRD:** extraia o grafo de dependências, *Execution Waves* e *Foundation Features* (tipicamente Seção 8) e os critérios de aceite por feature + *Cross-Feature Integration* (tipicamente Seção 9) **por conteúdo semântico**, nunca assumindo apenas números fixos de seção.
3. **Validação de integridade do DAG:** verifique referências inexistentes e ciclos no grafo de dependências antes de qualquer despacho. Qualquer ciclo ou dependência inexistente marca imediatamente as features afetadas como `blocked`; nunca relaxe uma dependência para forjar um DAG artificial.
4. **Leitura do roadmap (`docs/prd_map_progress.json`, schema `1.0`):** carregue `lang`, `status` e `specPath` conforme [progress-tracker](../progress-tracker/SKILL.md):
   - Features já `done` são preservadas e usadas para satisfazer dependências (confirmadas também no código-fonte, conforme Step 1.2 de [spec-builder](../spec-builder/SKILL.md)).
   - Features com `spec.md`, `plan.md` e `tests.md` válidos e `specPath` já presentes entram diretamente em `spec_ready` (sem regenerar spec, salvo solicitação explícita).
   - Detecte o estado de *Foundation Features* (`greenfield`, `Partial Foundation`, `Foundation complete`) para impor execução sequencial (`spec → dev → done`) das Foundations ainda não implementadas.

### 1.2 Pré-checagem de Ambiente (Passo 4.2)

Execute a pré-checagem de toolchains, runtimes, simuladores, serviços e assinatura exigidos pelo projeto delegando uma unidade rápida somente leitura (`role=diagnostic`, `write_files: []`, janela limpa) conforme o Passo 4.2 de [feature-builder](../feature-builder/SKILL.md).

- Registre imediatamente toolchains ou serviços indisponíveis como `Soft-fail` conhecido no Plano Inicial e no `ledger.json`.
- **Projetos Apple/Xcode (`*.xcodeproj` / `*.xcworkspace`):** aplique integralmente as regras do Passo 4.2 de [feature-builder](../feature-builder/SKILL.md):
  - Pré-checagem não destrutiva de sessão gráfica macOS desbloqueada (`CGSSessionScreenIsLocked` / `SecurityAgent`), além de `xcodebuild -list`, `xcrun simctl list devices available` e `security find-identity -v -p codesigning`.
  - Defina `-derivedDataPath` explícito e compartilhado por feature (`<git-common-dir>/sdd-runs/<run-id>/artifacts/DerivedData-<feature-id>`) em todas as execuções de `xcodebuild build`, `build-for-testing` e `test-without-building` (proibido reaproveitar silenciosamente `DerivedData` distinto).
  - Diante de `CGSSessionScreenIsLocked`, `com.apple.LocalAuthentication Code=-4` (`"System authentication is running."`) ou `elementWindow < shield`, classifique **apenas `XCUITest`** como `Soft-fail` ambiental (`ui_test_env_status: soft-fail:local-auth-shield`), mantendo integrais as suítes `Swift Testing` / `XCTest` não-UI, registrando o comando `xcodebuild` reproduzível (`-derivedDataPath` e `-resultBundlePath`) e nunca marcando E2E não executado como `passed` nem AC dependente como `✓`.

### 1.3 Capacidades do Harness e Política de Modelos

Detecte e registre obrigatoriamente as **6 capacidades operacionais** de [model-selection.md](../feature-builder/references/model-selection.md):
1. `workerSlotCap` (slots totais vs. slots disponíveis para workers; teto efetivo `min(max-workers, workerSlotCap)`)
2. `cleanContextParam` (parâmetro/primitiva de janela limpa não bifurcada)
3. `contextTelemetry` (`exposto` vs. `heurística`)
4. `sessionRollover` (`nativo` vs. `handoff manual`)
5. `subagentToolRegistry` (`nativo-compatível`, `incompatível-claude-tools`, `não-aplicável`)
6. `dynamicSubagentFallback` (`disponível (define_subagent)`, `disponível (<primitiva>)`, `indisponível`)

Aplique a política de modelos:
- `implementation-model=inherit` (cobrindo `spec-worker`, `implementation` e `integration`) e `test-model=inherit` (cobrindo `test-authoring`, `test-execution` e `diagnostic`) são os padrões documentados (`origem: default`).
- A ausência de preferência de modelo **nunca bloqueia** o início; apresente o Plano Inicial e prossiga com `inherit`.
- Somente overrides/preferências incompatíveis ou contradições sem fallback autorizado bloqueiam o início (antes de qualquer escrita ou marcação `in-progress`).

### 1.4 Plano Inicial Consolidado

Antes do primeiro despacho mutável, apresente um plano conciso contendo:
- Escopo resolvido, grafo de elegibilidade inicial (`spec` vs. `dev`, Foundations sequenciais e eventuais features `blocked` por ciclo, dependência faltante ou `scope=local-only`).
- Política de concorrência (`execution`, `max-workers`, `workerSlotCap`), estratégia de worktrees (`auto|on|off`) e ordem de prioridade WIP (`verifying` > `integrating` > `dev_running` > `spec_ready` > `spec_running`).
- As 6 capacidades detectadas do harness e os modelos por papel com origem (`default`, `preference` ou `explicit`), solicitado e resolvido.
- `Soft-fails` ambientais detectados no Passo 4.2 e caminho da Camada 1 (`<git-common-dir>/sdd-runs/<run-id>/`).

### 1.5 Protocolo Oficial de Fallback via `define_subagent`

Se a invocação de um agente pré-declarado do plugin falhar com erro de registro de ferramentas — gatilho literal `unknown component: tool "<Nome>" not found in registry` — ou se `subagentToolRegistry = incompatível-claude-tools` for detectado previamente, aplique deterministicamente o protocolo de [parallel-execution.md](../feature-builder/references/parallel-execution.md):

1. **Com `dynamicSubagentFallback = disponível (define_subagent)`:**
   - Acione **imediatamente** `define_subagent` criando workers equivalentes com `EnableWriteTools` estritamente aderente ao papel:
     - `spec-builder-worker` → `EnableWriteTools: true` (papel `spec-worker`, Steps 1–6 + Auto-Accept Policy de `spec-builder`, proibido de tocar em `docs/prd_map_progress.json`).
     - `<stack>-specialist-worker` → `EnableWriteTools: true` (papéis `implementation` e `integration`, contrato `work-unit`).
     - `test-specialist-worker` → `EnableWriteTools: true` (papel `test-authoring`, contrato `work-unit`).
     - `test-specialist-worker` → `EnableWriteTools: false` e `write_files: []` (papel `test-execution`, gravando logs/bundles via redirecionamento/flags em `<git-common-dir>/sdd-runs/<run-id>/artifacts/`).
     - `diagnostic-worker` → `EnableWriteTools: false` e `write_files: []` (papel `diagnostic`, incluindo Passo 4.2).
   - Preserve obrigatoriamente `model: inherit` (ou override válido), janela limpa não bifurcada (`cleanContextParam`), reciclagem de slot por unidade, teto `min(max-workers, workerSlotCap)` e o contrato integral de `spec-builder`/`work-unit`.
   - Registre imediatamente o desvio `tool-registry-fallback` no `ledger.json` e na seção **Desvios de Orquestração** do relatório final, com `reason` (o erro literal recebido) e `requeue_opportunity` (ex.: atualizar o bundle Antigravity via `scripts/antigravity_packaging.py --export-bundle`).
   - **Proibição explícita:** quando `define_subagent` estiver disponível, é **proibido** degradar para execução inline no orquestrador, silenciar o erro ou abrir mão do paralelismo.
2. **Com `dynamicSubagentFallback = indisponível`:**
   - Como esta skill executa **exclusivamente em projeto único** (nunca em `mode=solution`), aplique degradação sequencial/inline controlada com ciência das restrições, registrando imediatamente **`tool-registry-fallback` + `inline-unit`** no `ledger.json` e em **Desvios de Orquestração**, e preservando integralmente os checklists Step 5 da spec, a validação final (Passo 8), os critérios de aceite e a atualização do roadmap (Passo 9).

---

## Passo 2: Loop do Agendador DAG Plano (Flat Scheduler)

Consulte [dag-scheduler.md](references/dag-scheduler.md) para a especificação formal do loop, invariantes de desempate, transições de estado e esquema completo do `ledger.json`.

### 2.1 Orquestrador Único e Pool Compartilhado

- **Arquitetura plana (zero aninhamento):** o orquestrador na sessão raiz conduz todo o loop do DAG. **Nunca** despache `sdd-spec-builder` ou `sdd-feature-builder` como sub-orquestradores que tentem abrir netos.
- **Pool único de workers:** um único orçamento `min(max-workers, workerSlotCap)` (ou `1` em `execution=sequential`) é compartilhado entre:
  - **`spec-worker`:** executa Steps 1–6 + *Auto-Accept Policy* de [spec-builder](../spec-builder/SKILL.md) para uma única feature, realizando seu próprio **Pattern Discovery em duas camadas** sobre o `HEAD` atual, escrevendo exclusivamente `docs/<ID>-<kebab>/{spec.md,plan.md,tests.md}` e retornando resumo compacto. Usa `implementation-model` e é **proibido** de tocar em `docs/prd_map_progress.json` ou commitar.
  - **Workers `work-unit`:** executam unidades `implementation`, `integration`, `test-authoring`, `test-execution` e `diagnostic` sob o contrato [work-unit](../work-unit/SKILL.md) e as regras de [parallel-execution.md](../feature-builder/references/parallel-execution.md).
- **Janela limpa e reciclagem de slot:** todo worker nasce em contexto vazio não bifurcado (`cleanContextParam`), recebe um pacote autocontido sem histórico do chat pai e é **aposentado** ao concluir sua unidade para reciclar o slot. É proibido reutilizar um worker entre features ou entre papéis (`spec-worker` → `implementation` → `test-authoring` → `test-execution` → `diagnostic`).

### 2.2 Máquina de Estados e Prioridade WIP

Cada feature no escopo transita estritamente entre os 8 estados:
`queued` → `spec_running` → `spec_ready` → `dev_running` → `integrating` → `verifying` → `done` (ou `blocked` em falha/dependência bloqueada).

A cada slot livre no pool, o agendador seleciona a próxima unidade elegível segundo a **ordem estrita de prioridade WIP** (drenando trabalho mais próximo do fechamento antes de abrir novas specs):

```text
verifying  >  integrating  >  dev_running  >  spec_ready  >  spec_running
```

**Desempate determinístico** dentro do mesmo nível de prioridade:
1. Menor onda no PRD (Seção 8);
2. Maior prioridade declarada no PRD;
3. Menor ID de feature em ordem lexicográfica/numérica (`F01 < F02 < ...`).

### 2.3 Barreiras Formais do Pipeline Contínuo

1. **Barreira de `spec(Fx)` (preservação do Pattern Discovery):**
   - `spec(Fx)` só se torna elegível quando **todas** as dependências `u ∈ deps(Fx)` estiverem em `done` **e** integradas na branch principal (`HEAD`).
   - Em projetos `greenfield` ou `Partial Foundation`, toda *Foundation feature* ainda pendente executa de forma estritamente sequencial (`spec → dev → done`) antes de liberar outras Foundations ou features não-Foundation dependentes da base compartilhada.
   - Assim, cada `spec-worker` sempre observa o código real das dependências já implementadas e integradas.
2. **Barreira de `dev(Fx)` (liberação imediata pós-spec):**
   - `dev(Fx)` é liberado **imediatamente** assim que `spec(Fx)` passar em todos os checklists do Step 5 de [spec-builder](../spec-builder/SKILL.md), o orquestrador gravar `specPath` no roadmap e commitar/estabilizar o `base_commit` na branch de integração.
   - **Não aguarde** outras specs da mesma onda concluírem para promover `Fx` de `spec_ready` para `dev_running`.

### 2.4 Persistência na Camada 1, Checkpoint e Rollover

Seguindo [wave-execution.md](../feature-builder/references/wave-execution.md) e [dag-scheduler.md](references/dag-scheduler.md):
- Todo estado operacional vive na **Camada 1** em `<git-common-dir>/sdd-runs/<run-id>/` (`ledger.json`, `checkpoint.md`, `run-summary.md`, `metrics.json`, `artifacts/`), invisível ao `git status` e **nunca** adicionado ao stage Git.
- O `ledger.json` é estritamente retrocompatível com `feature-builder`, adicionando os campos aditivos `pipeline_mode`, `feature_states` e `units[].stage`.
- **Governança de contexto:** monitore a folga de contexto a cada ciclo do loop:
  - **≤ 30% de contexto livre** (ou limiar heurístico equivalente) → grave/atualize `checkpoint.md` e `ledger.json`.
  - **≤ 20% de contexto livre** → pare novos despachos, aguarde convergência segura das unidades ativas, atualize `checkpoint.md` e acione rollover limpo (`sessionRollover`) para nova sessão de orquestrador retomar exatamente do estado persistido.

---

## Passo 3: Serialização Git, Worktrees, Escritor Único do Roadmap e Isolamento de Falhas

O orquestrador raiz é o **único escritor** de operações Git (`add`, `commit`, `merge`, `worktree`) e do roadmap `docs/prd_map_progress.json` (sempre sob o protocolo de lock POSIX `mkdir docs/prd_map_progress.lock` de [progress-tracker](../progress-tracker/SKILL.md)).

### 3.1 Sequência Determinística Serializada pelo Orquestrador

1. **Fechamento pós-`spec-worker` (`spec_running` → `spec_ready`):**
   - Valide a existência e o conteúdo dos 3 documentos em `docs/<ID>-<kebab>/{spec.md,plan.md,tests.md}` contra todos os checklists do Step 5 de [spec-builder](../spec-builder/SKILL.md) (inclusive idioma, rastreabilidade de critérios de aceite e tecnologia primária detectada).
   - Adquira o lock POSIX (`mkdir docs/prd_map_progress.lock`), grave apenas `specPath` no roadmap (**mantendo `status: todo`**) e libere o lock.
   - Faça stage explícito apenas dos 3 arquivos da spec (e do roadmap se versionado pelo fluxo do repositório — nunca `git add -A` ou `git add .`) e commite na branch de integração (ex.: `docs(F<ID>): add technical spec, plan and test cases`).
2. **Promoção para implementação (`spec_ready` → `dev_running`):**
   - Capture o SHA verificado contendo a spec na branch de integração: `base_commit=$(git rev-parse HEAD)`.
   - Com `worktrees=auto` ou `worktrees=on`: crie o worktree isolado da feature sem trocar a branch do checkout principal:
     ```bash
     git worktree add -b sdd/<run-id>/<feature-id> <worktree_path> <base_commit>
     ```
     (Com `worktrees=off`, serialize `dev_running` na branch de integração sem paralelismo inter-feature.)
   - Sob lock POSIX, marque `status: in-progress` no roadmap (uma única vez por feature).
   - Conduza as fases de `plan.md` conforme Steps 5 e 7 de [feature-builder](../feature-builder/SKILL.md): detecte a stack por unidade, despache unidades `work-unit` (`implementation`, `integration`, `test-authoring`, `test-execution`) no pool compartilhado, valide cada fase (hard-fail com até 3 retries, soft-fail e falhas pré-existentes) e commite fase a fase no worktree/branch da feature.
3. **Convergência, Verificação Final e Fechamento Incremental (`integrating` → `verifying` → `done`):**
   - **Integração serializada (`integrating`):** execute `git merge --no-ff` da branch da feature na branch de integração, um merge por vez. Conflitos ou arquivos compartilhados (`.xcodeproj`, wiring DI, rotas, manifestos, schemas globais) **nunca** são editados inline pelo orquestrador — despache uma unidade exclusiva `integration` ao especialista da stack.
   - **Verificação final independente (`verifying`):** execute o Passo 8 de [feature-builder](../feature-builder/SKILL.md) integralmente sobre o `HEAD` final integrado: suíte completa via nova unidade `test-execution` (`write_files: []`, `test-model`), Component Overview walk-through (8.2), re-check de TCs e ACs com parse obrigatório de bundles estruturados e reconciliação pelo mesmo `tested_commit` SHA (8.3), e smoke check de ambiente quando aplicável (8.4).
   - **Limpeza e fechamento incremental (`done`):** somente após o Passo 8.5 resultar em `success`, remova o worktree e a branch temporária (`git worktree remove <worktree_path>` e `git branch -d sdd/<run-id>/<feature-id>`), marque `status: done` (e registre `decisions` transversais) sob lock POSIX no roadmap, e reavalie imediatamente o DAG para liberar dependentes (`deps(Fy) ⊆ done`) no próximo tick do agendador.

### 3.2 Isolamento de Falhas e Propagação Seletiva de `blocked`

- **Falha em `spec(Fx)`** (erro de worker ou não conformidade nos checklists do Step 5):
  - Mantenha `status: todo` no roadmap, **não** grave `specPath` e **não** commite arquivos incompletos na branch de integração.
  - Marque `Fx` como `blocked` no `ledger.json` com a causa exata.
- **Hard-fail em `dev(Fx)`** (excedeu o limite de retries — padrão `3` — ou Passo 8.5 resultou em `completed with regressions`, `incomplete` ou `aborted`):
  - Mantenha `status: in-progress` no roadmap com o motivo objetivo em `note` (**nunca** marque `done`).
  - Pare novos despachos da feature, aguarde/encerre workers ativos daquela feature, preserve diffs/worktree para diagnóstico e marque `Fx` como `blocked` no agendador.
- **Propagação restrita ao subgrafo dependente:**
  - Propague `blocked` **apenas** aos dependentes diretos e transitivos de `Fx` no DAG.
  - Todos os ramos independentes de `Fx` **continuam executando normalmente** até sua conclusão. Nunca aborte a sessão inteira por falha em um ramo isolado.

---

## Passo 4: Relatório Final Consolidado

Ao drenar o DAG (todas as features em `done` ou `blocked`), persista obrigatoriamente na **Camada 1**:
- `<git-common-dir>/sdd-runs/<run-id>/run-summary.md`
- `<git-common-dir>/sdd-runs/<run-id>/metrics.json`

Somente quando `save-run-report[=<caminho>]` tiver sido informado, exporte a cópia sanitizada para a **Camada 2** (`docs/sdd-runs/<run-id>/` ou `<caminho>` informado).

Apresente no chat o relatório consolidado contendo:
1. **Resumo do Pipeline:** alvo, `run-id`, branch de integração, `HEAD` final, modo efetivo (`parallel|sequential`), `max-workers` / `workerSlotCap`, worktrees (`auto|on|off`), caminhos Camada 1 / Camada 2 e métricas de contexto/checkpoints/rollovers.
2. **Capacidades do Harness e Modelos:** as 6 capacidades (`workerSlotCap`, `cleanContextParam`, `contextTelemetry`, `sessionRollover`, `subagentToolRegistry`, `dynamicSubagentFallback`), mais origem (`default`, `preference`, `explicit`) e modelos **solicitado → resolvido → efetivo** (ou `não informado pelo host`) para programação (`spec-worker`/`implementation`/`integration`) e testes (`test-authoring`/`test-execution`/`diagnostic`).
3. **Status por Feature:** tabela com `ID`, estado final no DAG (`done` / `blocked`), `status` no roadmap (`done` / `in-progress` / `todo`), `specPath`, commits de spec e implementação na branch de integração e resumo dos critérios de aceite (✓ / ✗ / —) com rastreabilidade TC→AC vinculada ao `tested_commit` SHA.
4. **Desvios (obrigatoriamente separados):**
   - **Adaptações de Spec/Código:** divergências estruturais legítimas absorvidas durante a implementação.
   - **Desvios de Orquestração:** lista cronológica de ocorrências (`tool-registry-fallback`, `inline-unit`, `worker-reuse`, `missing-clean-fork`, `fragmented-validation`) com `timestamp`, `reason` literal e `requeue_opportunity`.
5. **Soft-fails e Falhas Pré-existentes:** achados do Passo 4.2, checks pulados por ambiente (incluindo comando `xcodebuild` reproduzível em bloqueio macOS de `XCUITest`) e falhas pré-existentes da branch.
6. **Ramos Bloqueados e Causa-Raiz:** features que falharam em `spec` ou `dev`, seus dependentes transitivos bloqueados (e eventuais consumers bloqueados por `scope=local-only`) e o próximo passo recomendado para retomada.

---

## Regras (Sempre / Nunca)

### Sempre
- Executar o **Passo 0** (sonda de `docs/solutions/*/solution.json` e diretório neutro) **antes** de ler `docs/PRD.md`, abrir workers ou tocar no roadmap, respeitando precedência absoluta de `solution-builder`.
- Manter um **único orquestrador na sessão raiz** conduzindo o agendador DAG plano e um **pool único** `min(max-workers, workerSlotCap)` compartilhado entre `spec-worker` e `work-unit`, com janela limpa (`cleanContextParam`) e reciclagem de slot ao concluir cada unidade.
- Impor a ordem estrita de prioridade WIP (`verifying` > `integrating` > `dev_running` > `spec_ready` > `spec_running`) e as duas barreiras formais: `spec(Fx)` só após todas as `deps(Fx)` em `done` na branch principal (e Foundations sequenciais em greenfield/Partial Foundation); `dev(Fx)` liberado imediatamente após `spec(Fx)` validada, registrada em `specPath` e commitada.
- Executar o Passo 4.2 em unidade `diagnostic` somente leitura, detectar as 6 capacidades do harness e apresentar o Plano Inicial com `inherit` padrão sem perguntar por modelos ausentes.
- Diante de `unknown component: tool "<Nome>" not found in registry` (ou `subagentToolRegistry = incompatível-claude-tools`) com `dynamicSubagentFallback = disponível (define_subagent)`, acionar imediatamente `define_subagent` com o mapeamento exato de `EnableWriteTools` por papel, preservando paralelismo, `model: inherit` (ou override válido) e janela limpa, e registrando `tool-registry-fallback` em `ledger.json` e em **Desvios de Orquestração** (`reason` + `requeue_opportunity`).
- Serializar no orquestrador todas as escritas do roadmap (lock POSIX `mkdir docs/prd_map_progress.lock`), commits (stage explícito), criação/remoção de worktrees e `git merge --no-ff`, fechando cada feature incrementalmente após o Passo 8 (`test-execution` no `HEAD` final com parse de bundles e mesmo `tested_commit` SHA).
- Isolar falhas por ramo do DAG: manter `status: todo` sem `specPath` em falha de `spec(Fx)`, manter `status: in-progress` com `note` em hard-fail de `dev(Fx)` e propagar `blocked` apenas aos dependentes diretos/transitivos, mantendo ramos independentes em execução.
- Persistir estado operacional apenas na Camada 1 (`<git-common-dir>/sdd-runs/<run-id>/`) com campos aditivos retrocompatíveis (`pipeline_mode`, `feature_states`, `units[].stage`), aplicando checkpoint em ≤ 30% e rollover em ≤ 20% de contexto livre.

### Nunca
- Executar em `mode=solution`, atuar como sub-orquestrador de `solution-builder`, operar em diretório neutro ou editar qualquer arquivo em `docs/solutions/`.
- Despachar `sdd-spec-builder` ou `sdd-feature-builder` como sub-orquestradores que tentem abrir netos, ou adicionar um 14º agente ao plugin.
- Iniciar `spec(Fx)` com dependência local ainda não integrada (`done` no `HEAD`), ou aguardar outras specs da mesma onda concluírem para liberar `dev(Fx)`.
- Degradar para execução inline, silenciar erro de registro de ferramentas ou abrir mão do paralelismo quando `define_subagent` estiver disponível (`dynamicSubagentFallback = disponível (define_subagent)`).
- Reutilizar um worker entre features ou entre papéis, editar arquivos compartilhados de integração inline no orquestrador quando houver workers disponíveis, ou permitir que workers escrevam em `docs/prd_map_progress.json`, façam stage/commit ou deleguem subagentes.
- Usar `git add -A` / `git add .`, commitar `<git-common-dir>/sdd-runs/` ou marcar `status: done` para feature cujo Passo 8 não resultou em `success` (ou cujo E2E foi bloqueado em macOS e marcado falsamente como `passed`).
- Abandonar ramos independentes do DAG por causa de falha isolada em outra feature, ou acumular múltiplas features abertas em `in-progress` até o fim da sessão.
