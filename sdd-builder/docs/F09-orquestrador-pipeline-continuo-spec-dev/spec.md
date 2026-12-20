# Especificação Técnica: Orquestrador de Pipeline Contínuo Spec + Dev em Projeto Único

## 1. Visão Técnica Geral

### O quê

Esta especificação define a criação da 7ª skill compartilhada do `sdd-builder-plugin` — **`skills/orchestrator-builder/SKILL.md`** acompanhada da referência **`skills/orchestrator-builder/references/dag-scheduler.md`** — para orquestrar um pipeline contínuo e paralelo de **Especificação (`Spec`) + Desenvolvimento (`Dev`)** em um único repositório Git, integrado sob demanda ao roteamento de `sdd-builder` e ao protocolo single-writer de `progress-tracker`, **sem adicionar um 14º agente** e **sem conflitar com `solution-builder`**, `spec-builder`, `feature-builder` ou com os cinco hosts suportados (**Claude Code**, **Cursor**, **GitHub Copilot CLI**, **OpenCode 2.2.6** e **Antigravity CLI**).

### Por quê

Atualmente, em execuções single-project com múltiplas features pendentes, o usuário precisa aguardar o término integral do Batch Mode de `spec-builder` para uma onda inteira antes de acionar o Wave Mode de `feature-builder`. Executar ambos simultaneamente sem coordenação única provoca estouro do orçamento de slots (`workerSlotCap`), corrida de escrita em `docs/prd_map_progress.json` e no índice Git, falhas em hosts sem delegação aninhada e risco de violar os portões de contrato do `solution-builder` em repositórios participantes de uma solução. A entrega de um agendador DAG plano (flat scheduler) como skill compartilhada resolve a vazão `Spec → Dev` preservando o Pattern Discovery entre dependências, mantendo a separação estrita entre orquestrador multiprojeto (`solution-builder`) e orquestrador de projeto único (`orchestrator-builder`), e evitando proliferação de agentes nos cinco hosts.

### Escopo

**Incluído (escopo integral de F09 — sem divisão Core/Full no PRD):**

- Contratos consumidos de **F01**: schema `1.0` e protocolo single-writer com lock POSIX de `docs/prd_map_progress.json`, além do diretório compartilhado `skills/` nos cinco hosts.
- Contratos consumidos de **F03**: Steps 1–6, checklists de validação e Auto-Accept Policy de `skills/spec-builder/SKILL.md` (referenciados por composição, sem duplicação).
- Contratos consumidos de **F04**: contrato `skills/work-unit/SKILL.md`, matriz de capacidades/modelos em `skills/feature-builder/references/model-selection.md`, paralelismo em `parallel-execution.md`, worktrees/checkpoints/Camada 1 em `wave-execution.md` e verificação final (Passo 8) em `skills/feature-builder/SKILL.md`.
- Contratos consumidos de **F05**: ponto de entrada único e ordem de roteamento em `agents/sdd-builder.md` (descoberta de solução sempre antes do fluxo local).
- Contratos consumidos de **F06**: descoberta de `docs/solutions/*/solution.json`, leitura somente leitura de `links` externos e regra de coordenador global único em `skills/solution-builder/SKILL.md`.
- Contratos consumidos de **F08**: empacotamento determinístico dos 13 agentes (`scripts/antigravity_packaging.py`), capacidades `subagentToolRegistry`/`dynamicSubagentFallback` e protocolo oficial de fallback `define_subagent` (`tool-registry-fallback`).
- Nova skill compartilhada `skills/orchestrator-builder/SKILL.md` e referência `skills/orchestrator-builder/references/dag-scheduler.md`.
- Atualização de `skills/progress-tracker/SKILL.md` (inclusão de `orchestrator-builder` na tabela de escritores autorizados exclusivamente em single-project) e `skills/feature-builder/references/wave-execution.md` (extensão aditiva retrocompatível de `ledger.json` e `checkpoint.md`).
- Atualização em lockstep de `sdd-builder` nas 3 árvores (`agents/sdd-builder.md`, `copilot-agents/sdd-builder.agent.md`, `antigravity-agents/sdd-builder.md`) com referência à skill `sdd-builder-plugin:orchestrator-builder` e roteamento sob demanda pós-checagem de solução.
- Atualização de `sdd-builder/README.md`, `sdd-builder/tests/test_packaging.py`, `sdd-builder/opencode/tests/install.test.mjs` (reconhecimento da 7ª skill / 8 recursos no OpenCode mantendo 13 agentes) e nova suíte contratual `sdd-builder/tests/test_orchestrator_contracts.py`.

**Excluído (Fora do escopo):**

- Criação de um 14º agente dedicado (`sdd-orchestrator-builder`) ou de um novo comando `/sdd-orchestrate` no OpenCode na v1.
- Execução do `orchestrator-builder` em `mode=solution` ou como sub-orquestrador dentro de `sdd-solution-builder` (orquestração multiprojeto permanece exclusiva de `solution-builder`).
- Alteração incompatível do schema `1.0` de `docs/prd_map_progress.json`, da contagem de 13 agentes ou do comportamento dos fluxos independentes `prd-builder`, `spec-builder` (single/batch) e `feature-builder` (single/Wave Mode).
- Criação de runtime/daemon externo em Python/Node para substituir o despacho nativo dos hosts.

---

## 2. Impacto Arquitetural

A arquitetura preserva `sdd-builder` como porta de entrada única e mantém **dois orquestradores mutuamente exclusivos por escopo**: `solution-builder` para soluções multiprojeto e `orchestrator-builder` para pipeline contínuo `Spec + Dev` em projeto único. O `orchestrator-builder` opera como um **agendador DAG plano (flat scheduler)** na sessão raiz — nunca abrindo sub-orquestradores aninhados — e compõe por referência os contratos já validados de `spec-builder`, `feature-builder`, `work-unit`, `wave-execution` e `progress-tracker`.

### Componentes afetados

- **Nova skill e referência de agendamento:** `sdd-builder/skills/orchestrator-builder/SKILL.md` (novo) e `sdd-builder/skills/orchestrator-builder/references/dag-scheduler.md` (novo).
- **Contratos compartilhados atualizados:** `sdd-builder/skills/progress-tracker/SKILL.md` (modificado) e `sdd-builder/skills/feature-builder/references/wave-execution.md` (modificado).
- **Agente roteador sincronizado nas 3 árvores:** `sdd-builder/agents/sdd-builder.md` (modificado), `sdd-builder/copilot-agents/sdd-builder.agent.md` (modificado) e `sdd-builder/antigravity-agents/sdd-builder.md` (modificado via `scripts/antigravity_packaging.py --sync-agents`).
- **Documentação:** `sdd-builder/README.md` (modificado).
- **Suítes de validação multi-host:** `sdd-builder/tests/test_orchestrator_contracts.py` (novo), `sdd-builder/tests/test_packaging.py` (modificado) e `sdd-builder/opencode/tests/install.test.mjs` (modificado).

### Fluxo de precedência e pipeline contínuo `Spec → Dev`

```mermaid
graph TD
    User["Entrada do Usuário (sdd-builder ou /orchestrator-builder)"] --> Step0["Passo 0: Sonda de Solução (docs/solutions/*/solution.json)"]
    Step0 -->|"Diretório neutro, multiprojeto ou mode=solution"| SolBuilder["sdd-solution-builder (Coordenador Multiprojeto Único)"]
    Step0 -->|"Projeto participante sem escopo local explícito"| SolBuilder
    Step0 -->|"Projeto participante + escopo local explícito"| LinkGate["Leitura read-only de links externos"]
    LinkGate -->|"Provider externo pendente"| BlockCons["Marcar consumidora como blocked (projectId:Fxx)"]
    LinkGate -->|"Features independentes elegíveis"| DAG["Agendador DAG Plano (orchestrator-builder)"]
    Step0 -->|"Projeto único standalone"| DAG
    DAG --> Pool["Pool Único de Workers: min(max-workers, workerSlotCap)"]
    Pool --> SpecW["spec-worker (Steps 1-6 + Auto-Accept -> docs/Fxx/)"]
    SpecW --> SpecGate["Validação Step 5 + Commit Spec + specPath no Roadmap"]
    SpecGate --> DevWT["Worktree Isolado a partir de base_commit atualizado"]
    Pool --> DevW["work-unit Workers (implementation / integration / test-*)"]
    DevWT --> DevW
    DevW --> Close["Merge Serializado + Step 8 + Roadmap done (Incremental)"]
    Close -->|"Libera dependências no DAG"| DAG
```

### Máquina de estados por feature no DAG

```mermaid
stateDiagram-v2
    [*] --> queued
    queued --> blocked : "Dependência falhou ou link externo pendente"
    queued --> spec_running : "Todas deps em done e integradas (sem specPath)"
    queued --> spec_ready : "Todas deps em done e spec válida já existente"
    spec_running --> spec_ready : "Checklists Step 5 OK + commit spec + specPath gravado"
    spec_running --> blocked : "Falha na geração/validação da spec"
    spec_ready --> dev_running : "Slot livre + worktree criado + roadmap in-progress"
    dev_running --> integrating : "Fases concluídas no worktree"
    dev_running --> blocked : "Hard-fail após limite de retries"
    integrating --> verifying : "Merge na branch principal + integração exclusiva OK"
    verifying --> done : "Step 8 verde no HEAD final + roadmap done"
    verifying --> dev_running : "Regressão detectada dentro do limite de retries"
    verifying --> blocked : "Regressão ou missing-from-spec não resolvida"
```

---

## 3. Decisões Técnicas e Premissas

### Tecnologia primária detectada

Pelo Pattern Discovery em duas camadas sobre o repositório atual (`v1.6.0`, pós-F08), a base do `sdd-builder-plugin` combina:
1. **Artefatos declarativos Markdown/YAML + JSON multi-host** (`skills/*/SKILL.md`, `agents/sdd-*.md`, `copilot-agents/sdd-*.agent.md`, `antigravity-agents/sdd-*.md`, 4 manifests de plugin e 4 manifests de marketplace).
2. **Python 3.9+ (`stdlib` pura + `unittest`, zero dependências externas)** em `sdd-builder/scripts/antigravity_packaging.py` e `sdd-builder/tests/` (decisão `D02` do roadmap).
3. **Node.js 22+ / TypeScript ESM (`node:test`)** em `sdd-builder/opencode/`, onde `opencode/src/resources.ts` descobre dinamicamente todas as pastas de `skills/` (`sdd-<dir>`) e `opencode/tests/install.test.mjs` verifica a contagem exata de recursos empacotados (`skills + sdd-opencode`) e os 13 agentes.

### Decisões técnicas

| Decisão | Abordagem Escolhida | Alternativa Considerada | Trade-off |
| --- | --- | --- | --- |
| Forma de distribuição na v1 | Entregar como 7ª skill compartilhada (`skills/orchestrator-builder/SKILL.md` + `references/dag-scheduler.md`) acoplada sob demanda ao `sdd-builder`, mantendo exatamente 13 agentes sincronizados. | Criar um 14º agente dedicado (`sdd-orchestrator-builder`) + comando `/sdd-orchestrate` no OpenCode. | Elimina risco de colisão de gatilhos entre coordenadores, evita manutenção extra em 3 árvores de agentes + `antigravity_packaging.py` + CLI OpenCode e funciona imediatamente nos 5 hosts via `skills/`; pode ser promovido a agente dedicado em versão futura sem quebra de contrato. |
| Fronteira com `solution-builder` | Impor precedência absoluta de `solution-builder` no Passo 0 (`docs/solutions/*/solution.json`): redirecionar diretório neutro, multiprojeto e `mode=solution`, e bloquear consumidoras com link externo pendente sob escopo local explícito. | Permitir que `orchestrator-builder` rode dentro de `mode=solution` ou ignore `docs/solutions/`. | Garante zero conflito com os 3 portões de contrato, locks de `gitRoot` e coordenador global único do `solution-builder`, ao custo de manter orquestração multiprojeto fora do escopo da F09. |
| Modelo de agendamento (flat vs. aninhado) | Agendador DAG plano (flat scheduler) na sessão raiz despachando diretamente `spec-worker` e `work-unit` workers no mesmo pool `min(max-workers, workerSlotCap)`. | `orchestrator-builder` invocando `sdd-spec-builder` e `sdd-feature-builder` como subagentes concorrentes. | Funciona em hosts sem delegação aninhada (Claude Code, OpenCode), evita estouro de slots e centraliza locks Git/roadmap em um único escritor; exige que o orquestrador mantenha contexto enxuto e respeite checkpoint 30%/rollover 20%. |
| Regra de elegibilidade de `spec(Fx)` | Exigir que todas as dependências `u ∈ deps(Fx)` estejam `done` e integradas na branch principal (e Foundations sequenciais em greenfield/Partial Foundation) antes de disparar `spec(Fx)`. | Disparar `spec` de múltiplas ondas em paralelo antecipadamente. | Preserva 100% do valor do Pattern Discovery em 2 camadas (specs observam o código real das dependências), sacrificando apenas paralelismo especulativo inter-onda que causaria retrabalho. |
| Priorização do pool único de slots | Priorizar fechamento de trabalho em andamento (`verifying` > `integrating` > `dev_running` > `spec_ready` > `spec_running`), com desempate por onda, prioridade PRD e ID. | Fila FIFO pura ou priorização de specs antes de devs. | Minimiza trabalho semiacabado (WIP), fecha features incrementalmente no roadmap e reduz risco de conflitos de merge em worktrees abertos por muito tempo. |
| Evolução do `ledger.json` (Camada 1) | Extensão estritamente aditiva e retrocompatível (`pipeline_mode`, `feature_states`, `units[].stage`) sobre o schema existente de `wave-execution.md`. | Criar um diretório ou formato paralelo separado fora de `<git-common-dir>/sdd-runs/`. | Mantém ferramenta única de retenção local (Camada 1) e exportação sanitizada opt-in (`save-run-report`, Camada 2), sem quebrar checkpoints existentes do `feature-builder`. |
| Escrita da spec antes do worktree de dev | Cada `spec-worker` escreve apenas sua pasta disjunta `docs/<ID>-<kebab>/`; o orquestrador valida os 3 arquivos, atualiza `specPath` sob lock POSIX e commita a spec na branch de integração antes de abrir o worktree `dev(Fx)`. | Gerar a spec diretamente dentro de um worktree de dev sem commit prévio. | Garante que o `base_commit` do worktree de dev contenha `spec.md`/`plan.md`/`tests.md` imutáveis e que `docs/<ID>-<kebab>/` permaneça íntegro mesmo se `dev(Fx)` falhar ou for abortado. |

### Premissas e rastreabilidade

As decisões estruturais abaixo foram alinhadas explicitamente com o usuário nesta sessão e rastreadas ao PRD (`docs/PRD.md`, F09) e ao código real do repositório:

1. **Separação de dois orquestradores por escopo** *(Alinhamento direto com o usuário + PRD F09 / Decisão D03)* — `solution-builder` permanece como orquestrador exclusivo de soluções multiprojeto; `orchestrator-builder` atua exclusivamente como orquestrador de pipeline contínuo `Spec + Dev` em projeto único.
2. **Entrega como 7ª skill compartilhada sem 14º agente** *(Alinhamento direto com o usuário + Pattern Discovery em `AGENTS.md`, `scripts/antigravity_packaging.py` e `opencode/src/resources.ts`)* — preserva `EXPECTED_AGENT_COUNT = 13` e exige atualização pontual da lista/contagem de skills em `tests/test_packaging.py` (`6 → 7`) e `opencode/tests/install.test.mjs` (`7 → 8` recursos com `sdd-opencode`).
3. **Compatibilidade Python 3.9+ na nova suíte de testes** *(Decisão D02 do roadmap + Pattern Discovery em `tests/test_contracts.py`)* — `tests/test_orchestrator_contracts.py` utiliza exclusivamente Python 3.9+ stdlib (`from __future__ import annotations` + `unittest`), sem dependências externas.
4. **Política de Auto-Accept obrigatória para specs no pipeline** *(PRD F09 + `spec-builder/SKILL.md`)* — assim como no Batch Mode, `spec-worker` no pipeline contínuo aplica a Auto-Accept Policy (registrando premissas na spec) para não travar slots esperando entrevista interativa; features que demandam entrevista continuam usando `sdd-spec-builder` em modo single antes de acionar o pipeline.
5. **Idioma de saída `pt-BR`** *(Regra de idioma via `docs/prd_map_progress.json` `lang: "pt-BR"`)* — toda prosa da skill, referências, documentação e testes segue `pt-BR`, mantendo identificadores técnicos, flags e literais de erro na forma original.

---

## 4. Visão Geral de Componentes

### Nova Skill Compartilhada e Referência de Agendamento

| Caminho do Arquivo | Novo/Modificado | Propósito | Responsabilidades Principais |
| --- | --- | --- | --- |
| `sdd-builder/skills/orchestrator-builder/SKILL.md` | Novo | Contrato canônico do orquestrador de pipeline contínuo `Spec + Dev` em projeto único | Definir Passo 0 (precedência absoluta de `solution-builder`), resolução de entrada/overrides, pré-checagem de ambiente (Passo 4.2), detecção de capacidades + política `inherit` + fallback `define_subagent`, loop do agendador DAG plano com pool único `min(max-workers, workerSlotCap)`, serialização Git/worktrees, escritor único do roadmap, checkpoints 30%/20%, fechamento incremental e relatório consolidado. |
| `sdd-builder/skills/orchestrator-builder/references/dag-scheduler.md` | Novo | Especificação formal do grafo DAG, estados, priorização e recuperação | Detalhar a máquina de estados por feature (`queued` → `spec_running` → `spec_ready` → `dev_running` → `integrating` → `verifying` → `done` \| `blocked`), regras formais das barreiras de Spec (Pattern Discovery + Foundations) e Dev (worktree após commit da spec), tabela de prioridade WIP, propagação isolada de falhas por ramo, formato de `ledger.json`/`checkpoint.md` estendido e cenários de retomada. |

### Contratos Compartilhados e Agente Roteador (Lockstep nas 3 Árvores)

| Caminho do Arquivo | Novo/Modificado | Propósito | Responsabilidades Principais |
| --- | --- | --- | --- |
| `sdd-builder/skills/progress-tracker/SKILL.md` | Modificado | Tabela de escritores autorizados do roadmap | Adicionar `orchestrator-builder` em **Allowed writers** exclusivamente no modo single-project (`specPath`, `status`, `note`, `updatedAt`, `decisions`), explicitando proibição de uso em `mode=solution` e proibição de concorrência com `spec-builder`/`feature-builder`, mantendo schema `1.0` e lock POSIX intactos. |
| `sdd-builder/skills/feature-builder/references/wave-execution.md` | Modificado | Esquema compartilhado de Camada 1 (`ledger.json` e `checkpoint.md`) | Documentar os campos aditivos opcionais retrocompatíveis (`pipeline_mode`, `feature_states`, `units[].stage`) utilizados quando o `orchestrator-builder` persiste o estado unificado `Spec + Dev` em `<git-common-dir>/sdd-runs/<run-id>/`. |
| `sdd-builder/agents/sdd-builder.md` | Modificado | Entry-point canônico Claude Code/Cursor | Adicionar `sdd-builder-plugin:orchestrator-builder` em `skills:` no frontmatter, incluir entrada sob demanda na tabela de roteamento single-project para pipeline contínuo `Spec + Dev` (estritamente após o Roteamento de solução) e reforçar a separação de escopo entre `solution-builder` (multiprojeto) e `orchestrator-builder` (projeto único). |
| `sdd-builder/copilot-agents/sdd-builder.agent.md` | Modificado | Espelho Copilot CLI de `sdd-builder` | Replicar byte-a-byte o corpo atualizado de `agents/sdd-builder.md` mantendo o frontmatter Copilot CLI (`tools` JSON minúsculas, sem `model`/`skills`). |
| `sdd-builder/antigravity-agents/sdd-builder.md` | Modificado | Espelho Antigravity CLI de `sdd-builder` | Regenerar via `scripts/antigravity_packaging.py --sync-agents` refletindo `sdd-builder-plugin:orchestrator-builder` em `skills:`, corpo idêntico byte-a-byte e ausência total de ferramentas Claude Code. |

### Documentação e Suítes de Validação Multi-Host

| Caminho do Arquivo | Novo/Modificado | Propósito | Responsabilidades Principais |
| --- | --- | --- | --- |
| `sdd-builder/README.md` | Modificado | Documentação do plugin | Documentar a 7ª skill `orchestrator-builder`, a tabela comparativa de quando usar `solution-builder` (multiprojeto) vs. `orchestrator-builder` (pipeline contínuo single-project) vs. `spec-builder`/`feature-builder` (etapas isoladas), o diretório atualizado em `skills/` e o comando de invocação. |
| `sdd-builder/tests/test_packaging.py` | Modificado | Testes determinísticos de empacotamento multi-host | Atualizar `SHARED_SKILLS` incluindo `"orchestrator-builder"` (7 skills compartilhadas) mantendo `EXPECTED_AGENT_COUNT = 13` e validando a presença da 7ª skill no bundle exportado pelo CLI Antigravity. |
| `sdd-builder/tests/test_orchestrator_contracts.py` | Novo | Testes determinísticos dos contratos da F09 | Validar todos os requisitos contratuais da F09 em `skills/orchestrator-builder/`, `progress-tracker/SKILL.md`, `wave-execution.md`, `sdd-builder` (nas 3 árvores) e `README.md`, incluindo precedência `solution-builder`, barreiras DAG, pool único, prioridade WIP, fallback `define_subagent`, máquina de estados e integração ponta a ponta. |
| `sdd-builder/opencode/tests/install.test.mjs` | Modificado | Regressão do adaptador OpenCode 2.2.6 | Atualizar a asserção de recursos empacotados de `7` para `8` (7 skills compartilhadas + `sdd-opencode`), confirmando a descoberta automática de `sdd-orchestrator-builder` e preservando exatamente `13` agentes instalados. |

---

## 5. Contratos de Interface e Protocolos

Como o plugin é composto por skills/agentes declarativos sem servidor HTTP, os contratos de interface definem a invocação da skill, a matriz de precedência do Passo 0, as regras formais do agendador DAG plano e o protocolo de serialização Git/roadmap.

### 5.1 Interface de Invocação e Opções (`orchestrator-builder`)

**Formas de ativação suportadas:**
- Invocação direta da skill: `/sdd-builder-plugin:orchestrator-builder <alvo> [opções]` (ou `sdd-orchestrator-builder` no OpenCode).
- Roteamento sob demanda via `sdd-builder` quando o usuário solicita explicitamente execução contínua `Spec + Dev` em projeto único (ex.: `"especificar e implementar em paralelo as ondas 2 e 3"`, `"executar pipeline contínuo do roadmap pendente"`).

| Parâmetro / Opção | Padrão | Validação | Semântica |
| --- | --- | --- | --- |
| `<alvo>` (IDs, ondas ou `all` / roadmap pendente) | Features `todo`/`in-progress` do roadmap | Todos os IDs devem existir na Seção 8 do PRD; sem ciclos no grafo | Conjunto de features elegíveis para o pipeline contínuo `Spec → Dev`. |
| `execution=parallel\|sequential` | `parallel` | Enum válida | `parallel` compartilha pool único entre `spec` e `dev`; `sequential` mantém 1 worker ativo por vez preservando isolamento de contexto. |
| `max-workers=N` | `3` | Inteiro positivo | Teto efetivo global de workers simultâneos: `min(N, workerSlotCap)`, compartilhado entre `spec-worker` e `work-unit`. |
| `worktrees=auto\|on\|off` | `auto` | Enum válida | `auto`/`on` isola cada `dev(Fx)` em worktree próprio a partir do `base_commit` já contendo a spec; `off` serializa fases de `dev` na branch atual. |
| `implementation-model=inherit\|<ID>` | `inherit` | Validado conforme `model-selection.md` | Modelo aplicado a `spec-worker` (escrita de contratos/specs) e a `implementation`/`integration`, mantendo herança por padrão. |
| `test-model=inherit\|<ID>` | `inherit` | Validado conforme `model-selection.md` | Modelo aplicado a `test-authoring`, `test-execution` e `diagnostic`, mantendo herança por padrão. |
| `scope=local-only` (ou instrução equivalente explícita) | ausente | Só aplicável quando projeto participa de solução | Autoriza operar somente sobre o projeto local em repositório participante de solução, mantendo bloqueio obrigatório para features com providers externos pendentes. |
| `save-run-report[=<caminho>]` | desativado | Caminho gravável opcional | Exportação opt-in sanitizada da Camada 2 (`run-summary.md` e `metrics.json`) conforme `wave-execution.md`. |

### 5.2 Matriz de Decisão do Passo 0 (Precedência Absoluta de `solution-builder`)

Antes de ler `docs/PRD.md`, abrir workers ou tocar no roadmap, o `orchestrator-builder` executa a sonda de solução (`docs/solutions/*/solution.json` no projeto atual e `./*/docs/solutions/*/solution.json` em diretório neutro):

| Condição Detectada no Passo 0 | Escopo Local Explícito? | Ação Obrigatória | Escrita Permitida? |
| --- | --- | --- | --- |
| Diretório neutro (sem `.git` na raiz ou com projetos filhos imediatos) | Qualquer | Recusar execução single-project e redirecionar imediatamente para `sdd-solution-builder`. | Nenhuma. |
| Invocação com `mode=solution` ou pedido multiprojeto | Qualquer | Recusar execução (`orchestrator-builder` nunca atua como sub-orquestrador em `mode=solution`) e delegar integralmente ao `sdd-solution-builder`. | Nenhuma. |
| Projeto atual contém `docs/solutions/<id>/solution.json` | Não | Redirecionar por padrão para `sdd-solution-builder`, informando o `solutionId` detectado para preservar a coordenação global única. | Nenhuma. |
| Projeto atual contém `docs/solutions/<id>/solution.json` | Sim (`scope=local-only`) | Ler `solution.json` em modo somente leitura, listar `links` potencialmente afetados, marcar como `blocked` toda feature consumidora com provider externo não satisfeito (`projectId:Fxx`) e prosseguir apenas com features independentes. | Somente no `docs/` local (nunca em `docs/solutions/`). |
| Projeto único standalone (sem `docs/solutions/*/solution.json` e com `.git` válido) | N/A | Prosseguir com carregamento do PRD/roadmap, Passo 4.2 e Plano Inicial consolidado do pipeline DAG. | Conforme protocolo single-writer. |

### 5.3 Protocolo do Agendador DAG Plano (`Spec → Dev`)

1. **Invariante de Orquestrador Único (Flat Scheduling):** o `orchestrator-builder` é o único agendador da sessão raiz. Ele **nunca** despacha `sdd-spec-builder` ou `sdd-feature-builder` como sub-orquestradores que tentem abrir netos; despacha diretamente workers folha em contexto limpo (`cleanContextParam`), reciclando slots ao concluir cada unidade:
   - `spec-worker` (`EnableWriteTools: true` no fallback `define_subagent`): executa Steps 1–6 + Auto-Accept Policy de `spec-builder` para **uma única feature**, escrevendo exclusivamente `docs/<ID>-<kebab>/{spec,plan,tests}.md`, proibido de editar `docs/prd_map_progress.json` e retornando resumo compacto.
   - `implementation` / `integration` (`<stack>-specialist`, `EnableWriteTools: true`): executa unidade `work-unit` no worktree da feature (ou branch de integração na barreira exclusiva de `integration`).
   - `test-authoring` (`sdd-test-specialist`, `EnableWriteTools: true`): escreve testes no escopo autorizado.
   - `test-execution` / `diagnostic` (`sdd-test-specialist`, `EnableWriteTools: false` no fallback `define_subagent`, `write_files: []`): valida testes/ambiente com timeout explícito, grava logs/bundles em `<git-common-dir>/sdd-runs/<run-id>/artifacts/`, faz parse obrigatório e retorna resumo limitado vinculado a `tested_commit`.
2. **Barreiras formais por aresta do DAG (Seção 8 do PRD):**
   - **Elegibilidade de `spec(Fx)`:** `Fx` está em `queued` sem spec válida, **todas** as dependências `u ∈ deps(Fx)` estão em `done` e integradas na branch principal (`HEAD`), e — caso o projeto esteja em estado greenfield ou Partial Foundation — nenhuma Foundation pendente anterior a `Fx` está aberta (Foundations executam em sequência estrita `spec → dev → done` até a base estabilizar).
   - **Elegibilidade de `dev(Fx)`:** `Fx` está em `spec_ready` (seus 3 arquivos `spec.md`, `plan.md`, `tests.md` passaram nos checklists de Step 5, `specPath` foi gravado no roadmap e a spec está commitada/presente no `base_commit` da branch de integração) e todas as dependências `u ∈ deps(Fx)` estão em `done` e integradas.
3. **Ordem de prioridade no pool único `min(max-workers, workerSlotCap)`:**
   1. `verifying` (Passo 8 / verificação final para fechar feature imediatamente)
   2. `integrating` (unidade exclusiva `integration` / merge na branch principal)
   3. `dev_running` (unidades pendentes de features já em desenvolvimento ativo)
   4. `spec_ready` (abrir worktree e iniciar `dev` de feature cuja spec já está pronta)
   5. `spec_running` (iniciar `spec-worker` para próxima feature `queued` elegível)
   - Critério de desempate dentro da mesma classe: menor onda → maior prioridade PRD (`1` > `2` > `3`) → menor ID (`F01` < `F02`).
4. **Fallback determinístico `define_subagent`:** aplica integralmente a matriz de `model-selection.md` e `parallel-execution.md` — diante de `unknown component: tool "<Nome>" not found in registry`, aciona imediatamente `define_subagent` (`spec-builder-worker`, `<stack>-specialist-worker`, `test-specialist-worker`, `diagnostic-worker`), registra `tool-registry-fallback` em `ledger.json`/Desvios de Orquestração e **nunca** degrada para execução inline quando `define_subagent` existir. Na ausência de `define_subagent`, aplica degradação sequencial controlada exclusivamente em single-project com registro em Desvios.
5. **Isolamento de falhas por ramo do DAG:** falha na validação de `spec(Fx)` ou hard-fail em `dev(Fx)` após o limite de retries (padrão `3`) marca `Fx` como `blocked`, registra o motivo no `ledger.json` e no roadmap (mantendo `todo` se falhou na spec ou `in-progress` + `note` se falhou no dev), propaga `blocked` apenas aos dependentes diretos e transitivos de `Fx`, e permite que todos os ramos independentes do DAG continuem até o fechamento.

### 5.4 Protocolo de Serialização Git, Worktrees e Roadmap Single-Writer

Todas as mutações na branch de integração e no roadmap ocorrem exclusivamente no orquestrador, em ordem determinística:
1. `spec-worker` conclui `docs/<ID>-<kebab>/{spec,plan,tests}.md` → orquestrador confere os 3 arquivos e checklists → aplica `specPath` em `docs/prd_map_progress.json` sob lock POSIX (`status` permanece `todo`) → faz stage explícito dos 3 arquivos da spec e commita na branch de integração (`docs(F<ID>): adiciona spec, plano e casos de teste` ou padrão do repo).
2. Ao promover `Fx` para `dev_running` → orquestrador captura `base_commit=$(git rev-parse HEAD)` já contendo a spec → cria worktree isolado `git worktree add -b sdd/<run-id>/<feature-id> <worktree_path> <base_commit>` (com `worktrees=auto|on`) → marca `Fx` como `in-progress` sob lock POSIX → despacha unidades de fase no worktree.
3. Ao convergir as fases de `Fx` → orquestrador executa `git merge --no-ff` serializado na branch de integração (despachando unidade exclusiva `integration` se houver arquivos compartilhados), executa Passo 8 (`F<ID>-FINAL-VAL` em `HEAD` final), remove worktree/branch temporária e marca `Fx` como `done` incrementalmente sob lock POSIX — liberando imediatamente dependentes de `Fx` no DAG.

---

## 6. Modelo de Dados e Schemas

Não há banco de dados relacional nem migrações SQL. Os schemas afetados são o frontmatter YAML da nova skill e a extensão aditiva retrocompatível de `ledger.json` e `checkpoint.md` na Camada 1 (`<git-common-dir>/sdd-runs/<run-id>/`).

### 6.1 Frontmatter YAML: `sdd-builder/skills/orchestrator-builder/SKILL.md`

| Campo | Tipo | Obrigatório | Restrições | Descrição |
| --- | --- | --- | --- | --- |
| `name` | `string` | Sim | Valor fixo `orchestrator-builder` | Identificador da skill compatível com Claude Code, Cursor, Copilot CLI, Antigravity e `opencode/src/resources.ts` (`sdd-orchestrator-builder`). |
| `description` | `string` | Sim | Texto em `pt-BR` indicando claramente escopo single-project, pipeline contínuo `Spec + Dev` e não-uso em `mode=solution` | Descrição de descoberta sem colidir com os gatilhos exclusivos de `solution-builder` ou `prd-builder`. |

### 6.2 Extensão Aditiva Retrocompatível do `ledger.json` (Camada 1)

| Campo Aditivo | Tipo | Obrigatório (Pipeline) | Valores Permitidos / Restrições | Descrição |
| --- | --- | --- | --- | --- |
| `pipeline_mode` | `string` | Sim (em `orchestrator-builder`) | `"continuous-spec-dev"` \| `"wave-dev-only"` | Identifica se a execução usa o agendador DAG unificado `Spec + Dev` ou apenas o Wave Mode clássico de `feature-builder`. |
| `feature_states` | `object` | Sim (em `orchestrator-builder`) | Mapa `feature_id -> estado` | Estado vivo por feature no DAG para priorização, desbloqueio e retomada exata pós-rollover. |
| `feature_states.<ID>.state` | `string` | Sim | `"queued"` \| `"spec_running"` \| `"spec_ready"` \| `"dev_running"` \| `"integrating"` \| `"verifying"` \| `"done"` \| `"blocked"` | Estado atual da máquina de estados da feature. |
| `feature_states.<ID>.depends_on` | `string[]` | Sim | Lista de IDs locais (`F01`..) | Dependências da Seção 8 usadas nas barreiras de liberação. |
| `feature_states.<ID>.spec_commit` | `string \| null` | Sim | SHA curto/completo ou `null` | Commit na branch de integração que estabilizou `docs/<ID>-<kebab>/` antes da criação do worktree. |
| `feature_states.<ID>.worktree` | `string \| null` | Sim | Caminho absoluto ou `null` | Worktree ativo de `dev(Fx)` (retorna a `null` após limpeza pós-merge). |
| `feature_states.<ID>.blocked_reason` | `string \| null` | Sim | Texto curto ou `null` | Motivo objetivo quando `state == "blocked"` (ex.: dependência falhou ou link externo `projectId:Fxx` pendente). |
| `units[].stage` | `string` | Sim (em `orchestrator-builder`) | `"spec"` \| `"dev"` | Distingue unidades de geração/validação de spec de unidades de implementação/integração/testes no mesmo pool de slots. |

**Exemplo JSON do `ledger.json` estendido (100% retrocompatível com `wave-execution.md`):**

```json
{
  "run_id": "20261217T221000Z-pipeline",
  "pipeline_mode": "continuous-spec-dev",
  "project_root": "/abs/path/to/repo",
  "integration_branch": "main",
  "started_at": "2026-12-17T22:10:00Z",
  "updated_at": "2026-12-17T22:24:00Z",
  "capabilities": {
    "harness": "Antigravity CLI",
    "workerSlotCap": 3,
    "cleanContextParam": "invoke_subagent (nova conversa isolada sem fork)",
    "contextTelemetry": "heurística",
    "sessionRollover": "handoff manual",
    "subagentToolRegistry": "nativo-compatível",
    "dynamicSubagentFallback": "disponível (define_subagent)"
  },
  "feature_states": {
    "F04": {
      "state": "dev_running",
      "depends_on": ["F01"],
      "spec_commit": "a1b2c3d",
      "worktree": "/tmp/repo-sdd-run/F04",
      "blocked_reason": null
    },
    "F05": {
      "state": "spec_running",
      "depends_on": ["F01"],
      "spec_commit": null,
      "worktree": null,
      "blocked_reason": null
    },
    "F07": {
      "state": "queued",
      "depends_on": ["F04", "F05"],
      "spec_commit": null,
      "worktree": null,
      "blocked_reason": null
    }
  },
  "units": [
    {
      "unit_id": "F05-SPEC-U1",
      "stage": "spec",
      "feature": "F05",
      "phase": "spec",
      "role": "spec-authoring",
      "worker_id": "w-02",
      "worktree": "/abs/path/to/repo",
      "base_commit": "a1b2c3d",
      "tested_commit": null,
      "attempt": 1,
      "model_origin": "default",
      "model_requested": "inherit",
      "model_resolved": "inherit",
      "model_effective": "não informado pelo host",
      "context_free_pct": null,
      "artifact_path": null,
      "status": "running",
      "started_at": "2026-12-17T22:18:00Z",
      "finished_at": null
    }
  ],
  "orchestration_deviations": []
}
```

### 6.3 Extensão do `checkpoint.md` e Preservação do Roadmap (`schema 1.0`)

- `checkpoint.md` acrescenta a coluna `Estado DAG` e `Spec Commit` na tabela `## Features e Worktrees` para retomada exata em nova sessão limpa após rollover (≤ 20% livre), preservando todas as seções já definidas em `wave-execution.md`.
- `docs/prd_map_progress.json` mantém o **schema `1.0` 100% inalterado** (`todo`, `in-progress`, `done`). Apenas a tabela **Allowed writers** em `skills/progress-tracker/SKILL.md` passa a listar `orchestrator-builder` com a restrição explícita de modo single-project exclusivo.

---

## 7. Estratégia de Testes

### Estrutura de arquivos de teste

| Arquivo de Teste | Tipo | Alvo | Meta de Cobertura |
| --- | --- | --- | --- |
| `sdd-builder/tests/test_orchestrator_contracts.py` | Unit + Integration | `skills/orchestrator-builder/{SKILL.md,references/dag-scheduler.md}`, `skills/progress-tracker/SKILL.md`, `skills/feature-builder/references/wave-execution.md`, `sdd-builder` (3 árvores) e `README.md` | 100% das cláusulas contratuais da F09 (precedência `solution-builder`, DAG plano, barreiras Pattern Discovery/Dev, prioridade WIP, fallback `define_subagent`, máquina de estados, single-writer, isolamento de falhas e coerência ponta a ponta). |
| `sdd-builder/tests/test_packaging.py` | Unit + Integration + E2E CLI | 13 agentes sincronizados, 7 skills compartilhadas (`SHARED_SKILLS`), manifests e bundle Antigravity (`--export-bundle` / `--check --json`) | 100% de paridade nos 13 agentes, presença das 7 skills no bundle exportado e zero regressão nos validadores de Claude Code, Cursor, Copilot CLI e Antigravity. |
| `sdd-builder/opencode/tests/install.test.mjs` e `runtime.test.mjs` | Integration (regressão existente atualizada) | Pacote `opencode-sdd-builder` (`npm run check && npm test`) | 100% verde com `8` recursos (`7` skills + `sdd-opencode`), `13` agentes e `sdd-orchestrator-builder` descoberto automaticamente. |

### Funções de teste especificadas

**`sdd-builder/tests/test_orchestrator_contracts.py`:**

| Função de Teste | Descrição | Asserções Principais |
| --- | --- | --- |
| `test_orchestrator_skill_frontmatter_and_structure` (`TC01`) | Valida presença e frontmatter YAML de `skills/orchestrator-builder/SKILL.md` e existência de `references/dag-scheduler.md` | Frontmatter válido com `name: orchestrator-builder` e `description` em `pt-BR` declarando escopo single-project; referência `dag-scheduler.md` existente e linkada. |
| `test_solution_builder_precedence_step_zero` (`TC02`) | Valida precedência absoluta de `solution-builder` no Passo 0 | Sonda `docs/solutions/*/solution.json` no projeto atual e filhos imediatos; recusa diretório neutro, pedido multiprojeto e `mode=solution` redirecionando para `sdd-solution-builder`; proíbe atuação como sub-orquestrador em `mode=solution`. |
| `test_participant_project_local_scope_blocks_pending_external_links` (`TC03`) | Valida cenário negativo de projeto participante de solução sob escopo local explícito | Sem escopo local explícito redireciona para `sdd-solution-builder`; com `scope=local-only` lê `solution.json` em modo somente leitura, alerta sobre `links` e marca como `blocked` consumidoras com provider externo pendente (`projectId:Fxx`), sem editar `docs/solutions/`. |
| `test_flat_dag_scheduler_single_slot_pool_and_priority` (`TC04`) | Valida agendador plano, pool único e priorização WIP | Proíbe delegação aninhada (`sdd-spec-builder`/`sdd-feature-builder` como sub-orquestradores), impõe pool único `min(max-workers, workerSlotCap)` com `cleanContextParam` e reciclagem de slot, e declara ordem de prioridade `verifying` > `integrating` > `dev_running` > `spec_ready` > `spec_running`. |
| `test_dag_barriers_preserve_pattern_discovery_and_unlock_dev` (`TC05`) | Valida barreiras formais de Spec e Dev no DAG | `spec(Fx)` exige todas `u ∈ deps(Fx)` em `done` e integradas na branch principal (e Foundations sequenciais em greenfield/Partial Foundation); `dev(Fx)` libera imediatamente após `spec(Fx)` validar checklists Step 5, gravar `specPath` e commitar/estabilizar `base_commit` para o worktree. |
| `test_define_subagent_fallback_and_no_inline_degradation` (`TC06`) | Valida fallback oficial `define_subagent` no pipeline contínuo | Gatilho `unknown component: tool ... not found in registry`, `define_subagent` com `EnableWriteTools` por papel (`true` para `spec-builder-worker`/`implementation`/`integration`/`test-authoring`; `false` para `diagnostic`/`test-execution`), `model: inherit`, `tool-registry-fallback`, proibição de degradação inline quando disponível e degradação controlada apenas em single-project quando indisponível. |
| `test_unified_state_machine_layer1_ledger_and_rollover` (`TC07`) | Valida máquina de estados, JSON retrocompatível da Camada 1 e checkpoints | Presença dos 8 estados (`queued`, `spec_running`, `spec_ready`, `dev_running`, `integrating`, `verifying`, `done`, `blocked`), campos aditivos (`pipeline_mode`, `feature_states`, `stage`) com bloco JSON válido em `dag-scheduler.md`/`wave-execution.md`, checkpoint ≤ 30%, rollover ≤ 20% e fechamento incremental. |
| `test_failure_isolation_and_branch_blocking_in_dag` (`TC08`) | Valida cenário negativo de falha em spec ou dev de um ramo | Falha em `spec(Fx)` ou hard-fail após retries em `dev(Fx)` isola a falha, propaga `blocked` apenas aos dependentes diretos/transitivos de `Fx` e mantém ramos independentes em execução; trabalho em `docs/prd_map_progress.json` não marca `Fx` como `done`. |
| `test_progress_tracker_single_writer_and_no_worker_writes` (`TC09`) | Valida atualização de `skills/progress-tracker/SKILL.md` | `orchestrator-builder` listado em **Allowed writers** exclusivamente no modo single-project, mantendo schema `1.0`, lock POSIX `mkdir`, proibição de escrita por workers e proibição em `mode=solution` ou concorrência com `spec-builder`/`feature-builder`. |
| `test_sdd_builder_on_demand_routing_parity_three_trees` (`TC10`) | Valida atualização de `sdd-builder` nas 3 árvores (`agents/`, `copilot-agents/`, `antigravity-agents/`) | `sdd-builder-plugin:orchestrator-builder` presente em `skills:` de `agents/sdd-builder.md` e `antigravity-agents/sdd-builder.md`; tabela de roteamento single-project (após roteamento de solução) referencia `orchestrator-builder` sem alterar o fluxo multiprojeto; corpos idênticos byte-a-byte nas 3 árvores. |
| `test_cross_feature_integration_f01_f03_f04_f05_f06_f08_f09` (`TC11`, `TC12`) | Valida integração ponta a ponta e documentação em `README.md` | Coerência terminológica entre `orchestrator-builder`, `dag-scheduler.md`, `progress-tracker`, `wave-execution.md`, `sdd-builder` (3 árvores) e `README.md` (tabela comparativa `solution-builder` vs. `orchestrator-builder` vs. etapas isoladas, 7 skills e 13 agentes preservados). |

**`sdd-builder/tests/test_packaging.py` e `sdd-builder/opencode/tests/install.test.mjs` (regressão + empacotamento multi-host `TC13`–`TC16`):**

- `tests/test_packaging.py::test_sync_agents_and_export_bundle_integration` (`TC13`) e `test_cli_packaging_end_to_end_and_idempotency` (`TC16`): validam que `SHARED_SKILLS` inclui todas as 7 skills (incluindo `orchestrator-builder`), `EXPECTED_AGENT_COUNT` permanece `13`, `--check --json` retorna `"status": "ok"` (`TC14`) e o bundle exportado inclui `skills/orchestrator-builder/SKILL.md` + `references/dag-scheduler.md`.
- `opencode/tests/install.test.mjs` (`TC15`): `cd sdd-builder/opencode && npm run check && npm test` confirma `8` recursos (`7` skills + `sdd-opencode`, incluindo `sdd-orchestrator-builder`) e `13` agentes instalados sem regressão.
