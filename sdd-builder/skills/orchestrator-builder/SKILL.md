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

Conduz um **pipeline contínuo de `Spec` + `Dev` em projeto único Git**, com **agendador DAG plano** e **pool único de workers** sob um único orquestrador raiz.

## Banner canônico na primeira resposta

Na primeira resposta do chat de cada invocação, emita o banner canônico **antes** do Passo 0, do Plano Inicial ou de qualquer bloqueio. Fonte canônica: [banner.md](../solution-builder/references/banner.md). Escolha **exatamente um** perfil conforme a superfície do host (nunca emita os dois juntos):

- **Terminal / CLI / TUI** (Claude Code CLI, GitHub Copilot CLI, OpenCode TUI, Antigravity CLI, Codex CLI e terminais monoespaçados): incorpore o bloco Unicode idêntico abaixo (espaços à esquerda fazem parte da silhueta):

```text
          ▄▄
         ████
          ▀▀
          ██
    ▄▄▄▄▄▄██▄▄▄▄▄▄
  ▄████████████████▄
  ██              ██      ▄█████▄  ██████▄  ██████▄
████  ████  ████  ████    ██   ▀▀  ██   ██  ██   ██
████  ████  ████  ████    ▀█████▄  ██   ██  ██   ██
████              ████    ▄▄   ██  ██   ██  ██   ██
  ██   ▀▄▄▄▄▄▄▀   ██      ▀█████▀  ██████▀  ██████▀
  ▀████████████████▀
    ▀▀▀▀▀▀▀▀▀▀▀▀▀▀
```

- **Interface rica baseada na Web / GUI sem suporte ao alinhamento TUI** (ChatGPT, Claude Desktop, Grok Build, Antigravity 2 e chats ricos equivalentes): emita o banner rico em **Markdown puro** (sem HTML `<img>`, sem ANSI e sem blocos `█ ▀ ▄`) usando `assets/banner.svg` — caminho local resolvido do plugin quando suportado pelo host, URL pública do GitHub em ambientes Web/Cloud, ou apenas a linha blockquote como fallback limpo se imagens estiverem bloqueadas/offline:

```markdown
![SDD Retro Arcade — Orchestrator Builder](https://raw.githubusercontent.com/ArquitetoMovel/markv-ai-plugins/main/sdd-builder/assets/banner.svg)

> **SDD · Orchestrator Builder** — Pipeline Contínuo `Spec + Dev` (Projeto Único)
```

- A primeira resposta inclui o banner mesmo quando redireciona para `solution-builder`, quando `--model-plan` retorna `MP001` ou quando o desfecho imediato é `blocked`.
- Respostas subsequentes da mesma invocação não repetem o banner. Nova invocação ou nova sessão após rollover emite o banner uma vez.
- Formato principal em terminal: blocos Unicode em cerca `text` (ANSI só colore no TUI; proibido raster, emoji ou ASCII como formato principal). Em interfaces ricas, use exclusivamente o banner rico acima.
- Workers (`spec-worker`, `work-unit`, `define_subagent`) e especialistas nunca emitem o banner. Não altera Passo 0, DAG, single-writer ou isolamento.

## Escopo, Composição e Distribuição

- **7ª skill compartilhada:** opera sobre os **13 agentes sincronizados** (sem 14º agente) nos 5 hosts (Claude Code, Cursor, GitHub Copilot CLI, OpenCode 2.2.6 e Antigravity CLI).
- **Composição por referência:** [spec-builder](../spec-builder/SKILL.md), [feature-builder](../feature-builder/SKILL.md), [work-unit](../work-unit/SKILL.md), [progress-tracker](../progress-tracker/SKILL.md), [model-selection.md](../feature-builder/references/model-selection.md), [parallel-execution.md](../feature-builder/references/parallel-execution.md), [wave-execution.md](../feature-builder/references/wave-execution.md), [fallback-protocol.md](../feature-builder/references/fallback-protocol.md), [xcode-validation.md](../feature-builder/references/xcode-validation.md), [dag-scheduler.md](references/dag-scheduler.md) e [final-report-template.md](templates/final-report-template.md).
- **Exclusivamente projeto único:** em cenário multiprojeto/solução prevalece [solution-builder](../solution-builder/SKILL.md).

## Passo 0: Sonda de Solução e Precedência Absoluta de `solution-builder`

Execute **antes** de ler `docs/PRD.md`, inspecionar o roadmap, abrir workers ou realizar qualquer mutação em disco: sonde `docs/solutions/*/solution.json` (`git rev-parse --show-toplevel`) e `./*/docs/solutions/*/solution.json` + filhos imediatos (`./*/.git`).

| Cenário | Decisão | Escritas |
| --- | --- | --- |
| **1. Diretório neutro** (sem `.git` na raiz / múltiplos projetos filhos) | Recusar e redirecionar para `sdd-solution-builder` ([solution-builder](../solution-builder/SKILL.md)). | Nenhuma escrita |
| **2. `mode=solution` ou pedido multiprojeto** | Recusar execução (`orchestrator-builder` nunca atua como sub-orquestrador dentro de `mode=solution` nem mantém dois coordenadores globais concorrentes); delegar a `sdd-solution-builder`. | Nenhuma escrita |
| **3. Participante com `solution.json` SEM escopo local explícito** | Redirecionar por padrão para `sdd-solution-builder` informando `solutionId` e `scope=local-only`. | Nenhuma escrita |
| **4. Participante com `solution.json` e `scope=local-only`** | Ler `solution.json` em modo **somente leitura**, listar `links` afetados, marcar como `blocked` consumidoras com provider externo pendente (`projectId:Fxx`), proibir edição em `docs/solutions/` e rodar só features independentes. | Só features elegíveis |
| **5. Projeto único standalone** | Seguir para pré-voo e DAG. | Fluxo normal |

## Interface de Invocação e Opções

Invocação: `/sdd-builder-plugin:orchestrator-builder <alvo> [opções]` (ou `sdd-orchestrator-builder` no OpenCode), ou roteada pelo `sdd-builder`.

### Opções Suportadas

| Opção | Padrão | Semântica |
| --- | --- | --- |
| `<alvo>` | obrigatório | IDs (`F01 F02`), ondas (`wave 1`, `wave 1-3`), `all`/`todo` (múltiplas ondas permitidas pelo DAG). |
| `execution=parallel\|sequential` | `parallel` | `parallel` até o teto do pool; `sequential` mantém 1 worker ativo por vez. |
| `max-workers=N` | `3` | Limita workers simultâneos no pool (`min(N, workerSlotCap)`). |
| `worktrees=auto\|on\|off` | `auto` | `auto`/`on`: worktrees por feature a partir de `base_commit`; `off`: serializa na branch de integração. |
| `--model-plan` | desativado | Planejamento interativo opt-in de modelo e `reasoning`. |
| `implementation-model=<ID>`, `implementation-reasoning=<nível>` | `inherit` | Grupo programação (`implementation`, `integration` e `spec` neste pipeline). |
| `test-model=<ID>`, `test-reasoning=<nível>` | `inherit` | Grupo testes (`test-authoring`, `test-execution`, `diagnostic`). |
| `all-models=<ID>`, `reasoning=<nível>` | `inherit` | Grupo todos (seis papéis). |
| `spec-model=<ID>`, `spec-reasoning=<nível>` | `inherit` | Só `spec` (`spec-worker`). |
| `integration-model=<ID>`, `integration-reasoning=<nível>` | `inherit` | Só `integration`. |
| `test-authoring-model=<ID>`, `test-authoring-reasoning=<nível>` | `inherit` | Só `test-authoring`. |
| `test-execution-model=<ID>`, `test-execution-reasoning=<nível>` | `inherit` | Só `test-execution` (inclusive Passo 8). |
| `diagnostic-model=<ID>`, `diagnostic-reasoning=<nível>` | `inherit` | Só `diagnostic` (inclusive Passo 4.2). |
| `scope=local-only` | desativado | Autoriza execução local restrita (Cenário 4 do Passo 0). |
| `save-run-report[=<caminho>]` | desativado | Exportação sanitizada opt-in da Camada 2 (`docs/sdd-runs/<run-id>/` ou `<caminho>`). |

Sem `--model-plan`, preserve `implementation-model=inherit`, `test-model=inherit` e `reasoning=inherit` sem perguntas obrigatórias nem bloqueio. Papéis não alterados mantêm `inherit`. Nenhuma opção altera o modelo ou o esforço do orquestrador principal. Equivalentes em linguagem natural seguem [parallel-execution.md](../feature-builder/references/parallel-execution.md) e [model-selection.md](../feature-builder/references/model-selection.md). **Núcleo imutável:** Passo 8, rastreabilidade de ACs e atualização do roadmap.

## Passo 1: Pré-voo, Capacidades, Plano Inicial e Fallback `define_subagent`

Com `--model-plan` sem interação, vá direto ao bloqueio `MP001` (Seção 1.3). Até validar, trabalhe só em memória, sem workers nem Camada 1.

### 1.1 Leitura do PRD, Grafo e Roadmap

1. Localize o PRD (`docs/PRD.md`, `PRD.md` ou informado); se ausente, oriente a usar `prd-builder`.
2. Extraia semanticamente grafo, *Execution Waves*, *Foundation Features* e ACs + *Cross-Feature Integration*.
3. Valide referências inexistentes e ciclos no DAG; problemas marcam features afetadas como `blocked` (nunca relaxe dependências).
4. Leia `docs/prd_map_progress.json` (schema `1.0`, [progress-tracker](../progress-tracker/SKILL.md)): `done` satisfaz deps (confirmado no código); `spec.md`/`plan.md`/`tests.md` válidos + `specPath` entram em `spec_ready`; Foundations pendentes em `greenfield`/`Partial Foundation` rodam sequenciais (`spec → dev → done`).

### 1.2 Pré-checagem de Ambiente (Passo 4.2)

Execute o Passo 4.2 de [feature-builder](../feature-builder/SKILL.md) ao fim da Seção 1.4 em unidade `diagnostic` somente leitura (`write_files: []`, janela limpa). Registre indisponibilidades como `Soft-fail` no Plano Inicial e no `ledger.json`. Em projetos Apple/Xcode, siga [xcode-validation.md](../feature-builder/references/xcode-validation.md): pré-checagem não destrutiva de sessão gráfica macOS (`CGSSessionScreenIsLocked` / `SecurityAgent`), `-derivedDataPath` compartilhado por feature (`<git-common-dir>/sdd-runs/<run-id>/artifacts/DerivedData-<feature-id>`), `XCUITest` como `Soft-fail` ambiental (`soft-fail:local-auth-shield`) em `Code=-4` / `elementWindow < shield` com comando `xcodebuild` reproduzível, preservando `Swift Testing`/`XCTest` não-UI e nunca marcando E2E não executado como `passed`.

### 1.3 Capacidades do Harness e Política de Modelos

Detecte as **8 capacidades operacionais** ([model-selection.md](../feature-builder/references/model-selection.md)):
1. `harnessToolProfile` (6 executores: **Antigravity Agy CLI** → `antigravity-agy-cli`, **Codex** → `codex-native`, **Claude Code** → `claude-code-native`, **OpenCode** → `opencode-adapter`, **Pi** → `pi-native`, **Agent do Grok Build / antigo Cursor** → `grok-build-cursor-native`)
2. `readOnlyShellCapability` (`desacoplado` | `acoplado-a-write-tools` | `indisponível`)
3. `workerSlotCap` (teto efetivo `min(max-workers, workerSlotCap)`)
4. `cleanContextParam` (janela limpa não bifurcada)
5. `contextTelemetry` (`exposto` vs. `heurística`)
6. `sessionRollover` (`nativo` vs. `handoff manual`)
7. `subagentToolRegistry` (`nativo-compatível`, `incompatível-claude-tools`, `silent-tool-starvation`, `não-aplicável`)
8. `dynamicSubagentFallback` (`disponível (define_subagent)`, `disponível (<primitiva>)`, `indisponível`)

Aplique a Seção 6 de [model-selection.md](../feature-builder/references/model-selection.md) antes do diagnóstico, de iniciar `spec`, criar/editar arquivos ou marcar `in-progress`:
- `--model-plan` sem interação (CI/batch), mesmo com overrides: bloqueio imediato `MP001` sem aguardar, sem criar/editar arquivos nem alterar o roadmap; payload da Seção 6.5 com harness, fonte, opções e exemplos (`spec-model=<ID> spec-reasoning=<nível>`, `implementation-model=<ID> test-model=<ID> reasoning=<nível>`).
- `--model-plan` interativo: descubra catálogo na ordem `session` → `cli-local-config` (sem credenciais) → `informative-reference` (“referência informativa (acesso da conta não verificado)”). Exiba harness, fonte, modelos e níveis de `reasoning` e faça **uma única coleta** por papel, por grupo (programação, testes, todos) ou `inherit`, mantendo `inherit` nos não alterados.
- Precedência (com ou sem a flag): papel individual > grupo específico > todos > escolha interativa confirmada (`explicit`) > preferência aceita (`preference`) > `inherit` (`default`).
- Valide pelo mecanismo real/nativo do harness; é proibido simular modelo ou `reasoning` via texto no prompt. `MP002`/`MP003` bloqueiam o despacho afetado informando papel, valor solicitado, motivo e alternativas reais, sem substituir silenciosamente por `inherit`. Sem controle nativo de esforço, registre `não suportado pelo host` em `reasoning_effective`; `MP004`/`MP005` exigem confirmação explícita ou ajuste.

### 1.4 Plano Inicial Consolidado

Apresente antes do primeiro despacho/escrita: escopo, elegibilidade inicial (`spec` vs. `dev`, Foundations sequenciais, `blocked`), concorrência (`execution`, `max-workers`, `workerSlotCap`), worktrees, prioridade WIP, as **8 capacidades** (`harnessToolProfile`, `readOnlyShellCapability`, `workerSlotCap`, `cleanContextParam`, `contextTelemetry`, `sessionRollover`, `subagentToolRegistry`, `dynamicSubagentFallback`), `--model-plan` e fonte, e para os seis papéis: `model_origin`/`model_requested`/`model_resolved`/`model_effective` e `reasoning_origin`/`reasoning_requested`/`reasoning_resolved`/`reasoning_effective` (ou `não informado pelo host`). Inicialize a Camada 1 (`<git-common-dir>/sdd-runs/<run-id>/`) e execute a Seção 1.2 antes da primeira escrita mutável.

### 1.5 Protocolo Oficial de Fallback via `define_subagent`

Revalide o par do papel antes de qualquer fallback. Procedimento completo em [fallback-protocol.md](../feature-builder/references/fallback-protocol.md):

- **Gatilhos:** Modo A (`subagentToolRegistry = incompatível-claude-tools`, erro `unknown component: tool "<Nome>" not found in registry`), Modo B (`subagentToolRegistry = silent-tool-starvation`: agente sem `tools:` instanciado só com `read_file` — aborte imediatamente a tentativa incompleta) e Grok Build (`Agent refused to start` / `would start with zero tools` — `requeue_opportunity: grok plugin update sdd-builder-plugin`).
- **Com `dynamicSubagentFallback = disponível (define_subagent)`:** acione `define_subagent` sem colisão: `spec-builder-worker` → `EnableWriteTools: true` (`spec-worker`); `<stack>-specialist-worker` → `EnableWriteTools: true` (`implementation`/`integration`); `test-author-worker` → `EnableWriteTools: true` (`test-authoring`); `prd-reviewer-worker` → `EnableWriteTools: false` e `write_files: []`; `diagnostic-readonly-worker` → `EnableWriteTools: false` e `write_files: []` (`diagnostic`); `test-runner-worker` → `test-execution` com `write_files: []`; `diagnostic-shell-worker` → `diagnostic` CLI com `write_files: []`. **Regra de `EnableWriteTools` para `test-runner-worker` e `diagnostic-shell-worker`:** `readOnlyShellCapability = desacoplado`: `EnableWriteTools: false`; `readOnlyShellCapability = acoplado-a-write-tools`: `EnableWriteTools: true` sob `write_files: []` + auditoria pré/pós-unidade (`git status --porcelain=v1` + checksum/stat); arquivo criado, modificado ou removido no working tree invalida imediatamente a unidade como `failed`, registra os caminhos violadores e bloqueia a aprovação da fase sem `git reset --hard` cego. Preserve `model: inherit` (ou override válido) e `cleanContextParam`. Quando `define_subagent` estiver disponível, é proibido degradar para execução inline ou perder paralelismo. Registre `tool-registry-fallback` separado de `readonly-shell-elevation` em **Desvios de Orquestração** (`actionability`: `user-action` | `harness-limitation`, `unit_id`, `reason`, `requeue_opportunity`: `python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force`).
- **Com `dynamicSubagentFallback = indisponível` ou `readOnlyShellCapability = indisponível`:** esta skill executa exclusivamente em projeto único (nunca em `mode=solution`) — degradação sequencial/inline controlada com registro (`tool-registry-fallback` + `inline-unit` ou `readonly-shell-elevation` + `inline-unit`, `unit_id`, `actionability`), preservando Passo 8, ACs e Passo 9.

## Passo 2: Loop do Agendador DAG Plano

Especificação formal e schema do `ledger.json`: [dag-scheduler.md](references/dag-scheduler.md).

### 2.1 Orquestrador Único e Pool Compartilhado

- **Arquitetura plana:** só o orquestrador raiz conduz o DAG; nunca despache `sdd-spec-builder` ou `sdd-feature-builder` como sub-orquestradores.
- **Pool único** `min(max-workers, workerSlotCap)` (ou `1` em `sequential`) compartilhado entre `spec-worker` (Steps 1–6 + *Auto-Accept Policy* de [spec-builder](../spec-builder/SKILL.md), Pattern Discovery próprio, sem tocar no roadmap nem commitar) e workers `work-unit` ([work-unit](../work-unit/SKILL.md)).
- **Pacote Autocontido de `spec-worker` e `work-unit`:** aplique nativamente o par validado a cada despacho/retry e envie `model_origin`, `model_requested`, `model_resolved`, `reasoning_origin`, `reasoning_requested`, `reasoning_resolved`. É proibido trocar ou simular modelo ou `reasoning`. No retorno, registre `model_effective` e `reasoning_effective` (ou `não informado pelo host` / `não suportado pelo host`).
- **Janela limpa e reciclagem:** todo worker nasce em `cleanContextParam` não bifurcado e é aposentado ao concluir; é proibido reutilizar um worker entre features ou entre papéis.

### 2.2 Máquina de Estados e Prioridade WIP

8 estados: `queued` → `spec_running` → `spec_ready` → `dev_running` → `integrating` → `verifying` → `done` (ou `blocked`).

Ordem estrita de prioridade WIP:
```text
verifying  >  integrating  >  dev_running  >  spec_ready  >  spec_running
```
Desempate: (1) menor onda no PRD, (2) maior prioridade no PRD, (3) menor ID (`F01 < F02`).

### 2.3 Barreiras Formais

1. **Barreira de `spec(Fx)`:** elegível só quando todas `deps(Fx)` estiverem `done` e integradas no `HEAD`. Em projetos `greenfield` ou `Partial Foundation`, toda *Foundation feature* pendente executa de forma estritamente sequencial (`spec → dev → done`).
2. **Barreira de `dev(Fx)`:** liberado imediatamente após Step 5 válido, `specPath` gravado e `base_commit` estabilizado. Não aguarde outras specs da mesma onda para liberar `dev(Fx)`. Com `worktrees=off`, serialize `dev_running` na branch de integração.

### 2.4 Camada 1, Checkpoint e Rollover

Estado operacional em `<git-common-dir>/sdd-runs/<run-id>/` (`ledger.json` retrocompatível com `pipeline_mode`, `feature_states`, `units[].stage`, `model_plan` opcional e auditoria `model_*`/`reasoning_*`), invisível ao `git status`. Governança de contexto ([wave-execution.md](../feature-builder/references/wave-execution.md)): **≤ 30% de contexto livre** → atualizar `checkpoint.md`/`ledger.json`; **≤ 20% de contexto livre** → parar novos despachos, convergir ativas, atualizar checkpoint e acionar `sessionRollover`.

## Passo 3: Serialização Git, Worktrees, Escritor Único e Isolamento

O orquestrador raiz é único escritor de Git e de `docs/prd_map_progress.json` (lock POSIX `mkdir docs/prd_map_progress.lock` de [progress-tracker](../progress-tracker/SKILL.md)).

### 3.1 Sequência Serializada

1. **`spec_running` → `spec_ready`:** validar 3 arquivos contra Step 5 de [spec-builder](../spec-builder/SKILL.md), gravar `specPath` sob lock (mantendo `status: todo`), stage explícito (nunca `git add -A`/`.`) e commit na branch de integração.
2. **`spec_ready` → `dev_running`:** capturar `base_commit=$(git rev-parse HEAD)`; com `worktrees=auto|on`, `git worktree add -b sdd/<run-id>/<feature-id> <worktree_path> <base_commit>` (com `off`, serializar na branch de integração); marcar `status: in-progress` sob lock; conduzir fases (Steps 5 e 7 de [feature-builder](../feature-builder/SKILL.md)).
3. **`integrating` → `verifying` → `done` (fechamento incremental):** `git merge --no-ff` um por vez (conflitos/arquivos compartilhados via unidade `integration`); Passo 8 completo sobre `HEAD` integrado (`test-execution` com `write_files: []`, 8.2, 8.3 com parse de bundles e mesmo `tested_commit`, 8.4); só em `success`, remover worktree/branch, marcar `done` + `decisions` sob lock e reavaliar o DAG.

### 3.2 Isolamento de Falhas e Propagação Seletiva de `blocked`

- **Falha em `spec(Fx)`:** mantenha `status: todo` no roadmap, não grave `specPath`, não commite incompleto e marque `Fx` como `blocked` no `ledger.json`.
- **Hard-fail em `dev(Fx)`** (excedeu limite de retries — padrão `3`): mantenha `status: in-progress` no roadmap com motivo em `note` (nunca marque `done`), pare despachos da feature, preserve diffs/worktree (sem `git reset --hard` cego) e marque `blocked`.
- **Propagação restrita:** propague `blocked` **apenas** aos dependentes diretos e transitivos de `Fx`; ramos independentes continuam normalmente.

## Passo 4: Relatório Final Consolidado

Persista `run-summary.md` e `metrics.json` na Camada 1 (e exporte Camada 2 só com `save-run-report[=<caminho>]`). Siga [final-report-template.md](templates/final-report-template.md), incluindo:
1. Resumo do pipeline, `run-id`, branch/`HEAD`, concorrência, worktrees, Camada 1/2 e métricas de contexto.
2. As **8 capacidades** (`harnessToolProfile`, `readOnlyShellCapability`, `workerSlotCap`, `cleanContextParam`, `contextTelemetry`, `sessionRollover`, `subagentToolRegistry`, `dynamicSubagentFallback`), `--model-plan`/fonte e, por papel, `model_origin`, `model_requested`, `model_resolved`, `model_effective`, `reasoning_origin`, `reasoning_requested`, `reasoning_resolved`, `reasoning_effective` (`não informado pelo host` / `não suportado pelo host` quando aplicáveis).
3. Status por feature (DAG, roadmap, `specPath`, commits, ACs e `tested_commit`).
4. **Adaptações de Spec/Código** separadas de **Desvios de Orquestração** (`tool-registry-fallback`, `readonly-shell-elevation`, `inline-unit`, `worker-reuse`, `missing-clean-fork`, `fragmented-validation`, com `timestamp`, `unit_id`, `actionability: user-action | harness-limitation`, `reason`, `requeue_opportunity`).
5. Soft-fails, falhas pré-existentes e comando `xcodebuild` reproduzível quando aplicável.
6. Ramos bloqueados, causa-raiz e próximo passo.

## Regras (Sempre / Nunca)

### Sempre
- Executar o **Passo 0** antes de ler PRD, abrir workers ou tocar no roadmap (precedência absoluta de `solution-builder`).
- Manter orquestrador único na sessão raiz, pool único `min(max-workers, workerSlotCap)`, janela limpa, reciclagem de slot, prioridade WIP (`verifying > integrating > dev_running > spec_ready > spec_running`) e barreiras de `spec`/`dev`.
- Detectar as 8 capacidades, validar modelo/`reasoning`, apresentar Plano Inicial antes do Passo 4.2 e auditar `model_*`/`reasoning_*` no plano, Camada 1 e Relatório Final.
- Aplicar [fallback-protocol.md](../feature-builder/references/fallback-protocol.md) nos Modos A/B com `define_subagent` (sem degradar para inline), separando `readonly-shell-elevation` (`harness-limitation`) de `tool-registry-fallback` com `requeue_opportunity` completo.
- Serializar escritas do roadmap (lock POSIX), stage explícito, commits, worktrees e `git merge --no-ff`; isolar falhas por ramo e persistir Camada 1 com checkpoint ≤ 30% e rollover ≤ 20%.

### Nunca
- Executar em `mode=solution`, atuar como sub-orquestrador de `solution-builder`, operar em diretório neutro ou editar `docs/solutions/`.
- Despachar `sdd-spec-builder`/`sdd-feature-builder` como sub-orquestradores ou adicionar um 14º agente.
- Iniciar `spec(Fx)` com dependência local fora de `done`/`HEAD` ou esperar outras specs da onda para liberar `dev(Fx)`.
- Degradar para inline ou silenciar Modo A/B quando `define_subagent` estiver disponível; reutilizar worker entre features/papéis; permitir que workers escrevam roadmap, commitem ou deleguem.
- Usar `git add -A`/`.`, commitar `<git-common-dir>/sdd-runs/`, marcar `done` sem Passo 8 `success` ou abortar ramos independentes por falha isolada.
