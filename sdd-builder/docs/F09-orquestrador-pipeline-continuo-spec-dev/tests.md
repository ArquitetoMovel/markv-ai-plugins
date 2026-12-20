# Casos de Teste: F09 Orquestrador de Pipeline Contínuo Spec + Dev em Projeto Único

## Resumo de cobertura

| Tipo | Casos | Meta |
| --- | --- | --- |
| Unitário | 10 | 100% das regras do Passo 0, agendador DAG, barreiras, fallback `define_subagent`, estados e single-writer |
| Integração | 5 | 100% dos contratos consumidos (`F01/F03/F04/F05/F06/F08 → F09`) e zero regressão nos 5 hosts (13 agentes + 7 skills) |
| E2E (CLI) | 1 | Exportação idempotente de bundle Antigravity contendo a 7ª skill `orchestrator-builder` e 13 agentes limpos |

## Rastreabilidade

| Critério de aceitação (PRD Seção 9) | Casos de teste |
| --- | --- |
| Existe a skill compartilhada `skills/orchestrator-builder/SKILL.md` (com frontmatter YAML válido e documentação de apoio) que mantém os 13 agentes sincronizados sem adicionar 14º agente e funciona nos 5 hosts (Claude Code, Cursor, Copilot CLI, OpenCode 2.2.6 e Antigravity CLI) | TC01, TC13, TC15, TC16 |
| O Passo 0 de `skills/orchestrator-builder/SKILL.md` impõe precedência absoluta de `solution-builder`: sonda `docs/solutions/*/solution.json`, recusa diretório neutro/`mode=solution` redirecionando para `sdd-solution-builder`, e em projeto participante com escopo local explícito alerta sobre `links` e bloqueia features consumidoras com provider externo pendente | TC02, TC03, TC11 |
| O agendador DAG plano (flat scheduler) de `skills/orchestrator-builder/SKILL.md` compartilha um único pool `min(max-workers, workerSlotCap)` entre `spec-worker` e `work-unit` (com janela limpa `cleanContextParam`, reciclagem de slot e fallback `define_subagent` / `tool-registry-fallback`), priorizando fechamento de features em andamento (`verifying` > `integrating` > `dev_running` > `spec_ready` > `spec_running`) | TC04, TC06, TC11 |
| As barreiras do DAG preservam integralmente o Pattern Discovery: `spec(Fx)` só inicia quando todas as dependências `u ∈ deps(Fx)` estão em `done` e integradas na branch principal (com Foundation features sequenciais em greenfield/Partial Foundation), enquanto `dev(Fx)` inicia em worktree isolado imediatamente após `spec(Fx)` validar os checklists, gravar `specPath` e estabilizar o `base_commit` na branch de integração | TC05, TC11 |
| A máquina de estados por feature (`queued → spec_running → spec_ready → dev_running → integrating → verifying → done \| blocked`) persiste de forma retrocompatível na Camada 1 (`<git-common-dir>/sdd-runs/<run-id>/ledger.json` e `checkpoint.md`), com checkpoint em ≤ 30%, rollover em ≤ 20%, fechamento incremental e isolamento de falhas por ramo do DAG | TC07, TC08, TC12 |
| `skills/progress-tracker/SKILL.md` registra `orchestrator-builder` como escritor autorizado exclusivamente no modo single-project (mantendo schema `1.0`, lock POSIX, proibição de escrita por workers e proibição de escrita em `mode=solution`), e `agents/sdd-builder.md` (+ espelhos Copilot/Antigravity) inclui roteamento sob demanda para `orchestrator-builder` somente após a checagem prioritária de solução | TC09, TC10, TC12 |
| Todos os validadores multi-host (`python3 -m unittest discover -s sdd-builder/tests -v`, `python3 sdd-builder/scripts/antigravity_packaging.py --check --json` e `cd sdd-builder/opencode && npm run check && npm test`) permanecem 100% verdes reconhecendo a 7ª skill compartilhada (`orchestrator-builder` / 8 recursos no OpenCode) e preservando os 13 agentes sem regressão | TC13, TC14, TC15, TC16 |
| **Integração `F01/F03/F04/F05/F06/F08 → F09`:** a skill `orchestrator-builder` integra-se ao roteamento de `sdd-builder` (F05), respeita precedência absoluta de `solution-builder` (F06), compõe sem duplicação os contratos de `spec-builder` (F03), `feature-builder`/`work-unit`/`wave-execution` (F04) e fallback `define_subagent` (F08), usa o protocolo single-writer de `progress-tracker` (F01) e mantém os 13 agentes e as 7 skills 100% verdes nos 5 hosts (incluindo OpenCode e Antigravity) | TC11, TC12, TC13, TC14, TC15, TC16 |

---

## Casos de teste unitários

### TC01 — Estrutura e frontmatter YAML da 7ª skill compartilhada `orchestrator-builder`
- **Alvo:** `sdd-builder/tests/test_orchestrator_contracts.py::TestOrchestratorContracts::test_orchestrator_skill_frontmatter_and_structure`
- **Tipo:** unit
- **Pré-condições:** Arquivos `skills/orchestrator-builder/SKILL.md` e `skills/orchestrator-builder/references/dag-scheduler.md` criados.
- **Passos:** Fazer parse do frontmatter YAML de `skills/orchestrator-builder/SKILL.md`, verificar campos obrigatórios, confirmar existência de `references/dag-scheduler.md` e confirmar que a contagem de agentes em `agents/` continua exatamente `13`.
- **Resultado esperado:** Frontmatter válido com `name: orchestrator-builder` e `description` não vazia em `pt-BR` delimitando escopo single-project; `SKILL.md` referencia `references/dag-scheduler.md`; nenhum 14º agente adicionado em `agents/`, `copilot-agents/` ou `antigravity-agents/`.
- **Cobre:** Critério de aceitação 1 (F09).

### TC02 — Precedência absoluta de `solution-builder` no Passo 0 (cenários de recusa)
- **Alvo:** `sdd-builder/tests/test_orchestrator_contracts.py::TestOrchestratorContracts::test_solution_builder_precedence_step_zero`
- **Tipo:** unit
- **Pré-condições:** `skills/orchestrator-builder/SKILL.md` criado com Passo 0 explícito.
- **Passos:** Inspecionar a seção do Passo 0 e regras negativas da skill verificando a sonda de `docs/solutions/*/solution.json` e o tratamento de diretório neutro, pedido multiprojeto e `mode=solution`.
- **Resultado esperado:** O contrato exige sondar `docs/solutions/*/solution.json` no projeto atual e filhos imediatos antes de qualquer escrita local, recusa diretório neutro, pedido multiprojeto e `mode=solution` redirecionando imediatamente para `sdd-solution-builder`, e proíbe atuar como sub-orquestrador dentro de `mode=solution` ou manter dois coordenadores globais concorrentes.
- **Cobre:** Critério de aceitação 2 (F09) e cenário negativo de conflito com `solution-builder`.

### TC03 — Projeto participante de solução sob escopo local explícito e bloqueio de links externos pendentes
- **Alvo:** `sdd-builder/tests/test_orchestrator_contracts.py::TestOrchestratorContracts::test_participant_project_local_scope_blocks_pending_external_links`
- **Tipo:** unit
- **Pré-condições:** `skills/orchestrator-builder/SKILL.md` e `references/dag-scheduler.md` presentes.
- **Passos:** Verificar as cláusulas aplicáveis quando `docs/solutions/<id>/solution.json` existe no projeto atual com e sem escopo local explícito (`scope=local-only`).
- **Resultado esperado:** Sem escopo local explícito redireciona por padrão para `sdd-solution-builder`; com `scope=local-only` lê `solution.json` em modo somente leitura, lista os `links` potencialmente afetados, marca como `blocked` qualquer feature consumidora com provider externo pendente (`projectId:Fxx`) e proíbe qualquer edição em `docs/solutions/`.
- **Cobre:** Critério de aceitação 2 (F09) e cenário negativo de provider externo pendente.

### TC04 — Agendador DAG plano, pool único de slots e ordem de priorização WIP
- **Alvo:** `sdd-builder/tests/test_orchestrator_contracts.py::TestOrchestratorContracts::test_flat_dag_scheduler_single_slot_pool_and_priority`
- **Tipo:** unit
- **Pré-condições:** `skills/orchestrator-builder/SKILL.md` e `references/dag-scheduler.md` presentes.
- **Passos:** Inspecionar as regras de despacho, limite de concorrência, isolamento de contexto e priorização da fila de unidades.
- **Resultado esperado:** Declara expressamente o modelo flat scheduler (proibindo despachar `sdd-spec-builder` ou `sdd-feature-builder` como sub-orquestradores com netos), compartilha um único pool `min(max-workers, workerSlotCap)` (padrão `3`) entre `spec-worker` e `work-unit`, impõe janela limpa (`cleanContextParam`) e reciclagem de slot, e define prioridade estrita `verifying` > `integrating` > `dev_running` > `spec_ready` > `spec_running`.
- **Cobre:** Critério de aceitação 3 (F09).

### TC05 — Barreiras do DAG preservando Pattern Discovery e desbloqueio imediato de `dev(Fx)`
- **Alvo:** `sdd-builder/tests/test_orchestrator_contracts.py::TestOrchestratorContracts::test_dag_barriers_preserve_pattern_discovery_and_unlock_dev`
- **Tipo:** unit
- **Pré-condições:** `skills/orchestrator-builder/SKILL.md` e `references/dag-scheduler.md` presentes.
- **Passos:** Verificar as condições formais de liberação das barreiras de `Spec` e `Dev`, tratamento de Foundation features e protocolo de serialização Git/worktrees.
- **Resultado esperado:** `spec(Fx)` só inicia quando todas as dependências `u ∈ deps(Fx)` estiverem em `done` e integradas na branch principal (com Foundation features sequenciais em greenfield/Partial Foundation); `dev(Fx)` libera imediatamente após `spec(Fx)` passar nos checklists Step 5, gravar `specPath` no roadmap e commitar/estabilizar o `base_commit` na branch de integração para criação do worktree (`worktrees=auto|off`), sem aguardar outras specs da mesma onda.
- **Cobre:** Critério de aceitação 4 (F09) e cenário de borda de Foundation greenfield.

### TC06 — Protocolo determinístico de fallback `define_subagent` no pipeline contínuo
- **Alvo:** `sdd-builder/tests/test_orchestrator_contracts.py::TestOrchestratorContracts::test_define_subagent_fallback_and_no_inline_degradation`
- **Tipo:** unit
- **Pré-condições:** `skills/orchestrator-builder/SKILL.md` atualizado com capacidades e protocolo de fallback.
- **Passos:** Inspecionar a detecção de capacidades e o tratamento do erro `unknown component: tool ... not found in registry`.
- **Resultado esperado:** Declara `subagentToolRegistry` e `dynamicSubagentFallback`, aciona `define_subagent` com `EnableWriteTools` por papel (`true` para `spec-builder-worker`, `<stack>-specialist-worker` e `test-authoring`; `false` para `diagnostic-worker` e `test-execution` com `write_files: []`), preserva `model: inherit`, janela limpa e `min(max-workers, workerSlotCap)`, exige registro `tool-registry-fallback` em **Desvios de Orquestração**, proíbe degradação inline quando `define_subagent` existir e restringe degradação sequencial controlada ao modo single-project quando indisponível.
- **Cobre:** Critério de aceitação 3 (F09) e cenário negativo de registro de ferramentas incompatível.

### TC07 — Máquina de estados unificada, schema retrocompatível da Camada 1 e checkpoints 30%/20%
- **Alvo:** `sdd-builder/tests/test_orchestrator_contracts.py::TestOrchestratorContracts::test_unified_state_machine_layer1_ledger_and_rollover`
- **Tipo:** unit
- **Pré-condições:** `skills/orchestrator-builder/SKILL.md`, `references/dag-scheduler.md` e `skills/feature-builder/references/wave-execution.md` atualizados.
- **Passos:** Verificar os 8 estados da máquina, fazer parse JSON (`json.loads`) dos exemplos de `ledger.json` em `dag-scheduler.md` e `wave-execution.md`, e verificar os gatilhos de checkpoint/rollover e fechamento incremental.
- **Resultado esperado:** Todos os 8 estados (`queued`, `spec_running`, `spec_ready`, `dev_running`, `integrating`, `verifying`, `done`, `blocked`) estão definidos; os blocos JSON de exemplo fazem parse sem erro e preservam retrocompatibilidade com `wave-execution.md` (campos aditivos `pipeline_mode`, `feature_states`, `stage`); gatilhos ≤ 30% (checkpoint em `<git-common-dir>/sdd-runs/<run-id>/checkpoint.md`) e ≤ 20% (rollover) e fechamento incremental por feature estão documentados.
- **Cobre:** Critério de aceitação 5 (F09).

### TC08 — Isolamento de falhas por ramo do DAG e propagação controlada de `blocked`
- **Alvo:** `sdd-builder/tests/test_orchestrator_contracts.py::TestOrchestratorContracts::test_failure_isolation_and_branch_blocking_in_dag`
- **Tipo:** unit
- **Pré-condições:** `skills/orchestrator-builder/SKILL.md` e `references/dag-scheduler.md` presentes.
- **Passos:** Inspecionar a seção de tratamento de falhas em `spec(Fx)` e hard-fail após limite de retries em `dev(Fx)`.
- **Resultado esperado:** Falha em `spec(Fx)` mantém `status: todo` sem gravar `specPath`; hard-fail em `dev(Fx)` mantém `status: in-progress` com motivo em `note` (nunca `done`); o agendador marca `Fx` como `blocked`, propaga `blocked` somente aos dependentes diretos/transitivos de `Fx` no DAG e permite que ramos independentes continuem até o encerramento.
- **Cobre:** Critério de aceitação 5 (F09) e cenário negativo de falha parcial no DAG.

### TC09 — Registro de `orchestrator-builder` em `progress-tracker` como escritor único single-project
- **Alvo:** `sdd-builder/tests/test_orchestrator_contracts.py::TestOrchestratorContracts::test_progress_tracker_single_writer_and_no_worker_writes`
- **Tipo:** unit
- **Pré-condições:** `skills/progress-tracker/SKILL.md` atualizado.
- **Passos:** Inspecionar a tabela **Allowed writers**, a seção **Forbidden writers**, o modo solução e o protocolo de lock POSIX.
- **Resultado esperado:** `orchestrator-builder` aparece em **Allowed writers** com escopo estritamente restrito ao modo single-project (`specPath`, `status`, `note`, `updatedAt`, `decisions`), sem alterar o schema `1.0` nem o lock POSIX (`mkdir docs/prd_map_progress.lock`), mantendo proibição explícita de escrita por workers e proibição em `mode=solution` ou concorrência com `spec-builder`/`feature-builder`.
- **Cobre:** Critério de aceitação 6 (F09) e invariante F01.

### TC10 — Roteamento sob demanda em `sdd-builder` com paridade nas três árvores de agentes
- **Alvo:** `sdd-builder/tests/test_orchestrator_contracts.py::TestOrchestratorContracts::test_sdd_builder_on_demand_routing_parity_three_trees`
- **Tipo:** unit
- **Pré-condições:** `agents/sdd-builder.md`, `copilot-agents/sdd-builder.agent.md` e `antigravity-agents/sdd-builder.md` atualizados e sincronizados.
- **Passos:** Verificar frontmatters, posição do roteamento de `orchestrator-builder` (estritamente após o bloco de Roteamento de solução) e paridade byte-a-byte dos corpos nas 3 árvores.
- **Resultado esperado:** `agents/sdd-builder.md` e `antigravity-agents/sdd-builder.md` incluem `sdd-builder-plugin:orchestrator-builder` em `skills:`; `copilot-agents/sdd-builder.agent.md` mantém schema Copilot sem `model:`/`skills:`; os corpos nas 3 árvores são 100% idênticos byte-a-byte; o roteamento para `orchestrator-builder` aparece somente no bloco single-project após a checagem prioritária de solução.
- **Cobre:** Critério de aceitação 6 (F09) e contrato F05/F01.

---

## Casos de teste de integração

### TC11 — Coerência ponta a ponta de precedência, DAG e fallback (`F03/F04/F06/F08 → F09`)
- **Alvo:** `sdd-builder/tests/test_orchestrator_contracts.py::TestOrchestratorContracts::test_cross_feature_integration_f01_f03_f04_f05_f06_f08_f09` (bloco de orquestração)
- **Tipo:** integration
- **Pré-condições:** `skills/orchestrator-builder/`, `skills/spec-builder/SKILL.md`, `skills/feature-builder/{SKILL.md,references/{model-selection,parallel-execution,wave-execution}.md}`, `skills/work-unit/SKILL.md` e `skills/solution-builder/SKILL.md` presentes e atualizados.
- **Passos:** Validar consistência terminológica cruzada de `subagentToolRegistry`, `dynamicSubagentFallback`, `tool-registry-fallback`, `define_subagent`, `Auto-Accept Policy`, `work-unit`, `docs/solutions/*/solution.json`, `min(max-workers, workerSlotCap)` e composição sem reescrita de regras.
- **Resultado esperado:** Zero divergência terminológica entre F03, F04, F06, F08 e F09; todas as referências relativas em `skills/orchestrator-builder/SKILL.md` apontam para arquivos reais existentes em `skills/`.
- **Cobre:** Critérios de aceitação 2, 3, 4 e integração `F01/F03/F04/F05/F06/F08 → F09`.

### TC12 — Coerência ponta a ponta de roadmap, roteamento e documentação (`F01/F05 → F09`)
- **Alvo:** `sdd-builder/tests/test_orchestrator_contracts.py::TestOrchestratorContracts::test_cross_feature_integration_f01_f03_f04_f05_f06_f08_f09` (bloco de governança e documentação)
- **Tipo:** integration
- **Pré-condições:** `skills/progress-tracker/SKILL.md`, `skills/feature-builder/references/wave-execution.md`, `sdd-builder` (3 árvores) e `sdd-builder/README.md` atualizados.
- **Passos:** Verificar consistência entre escritores do roadmap, extensão de `ledger.json`, tabela de roteamento de `sdd-builder` e documentação comparativa em `README.md`.
- **Resultado esperado:** `README.md` documenta a 7ª skill `orchestrator-builder`, a diferença entre `solution-builder` (multiprojeto), `orchestrator-builder` (pipeline contínuo single-project) e etapas isoladas (`spec-builder`/`feature-builder`), preservando a menção aos 13 agentes sincronizados.
- **Cobre:** Critérios de aceitação 5, 6 e integração `F01/F03/F04/F05/F06/F08 → F09`.

### TC13 — Empacotamento da 7ª skill compartilhada preservando os 13 agentes (`F01/F08 → F09`)
- **Alvo:** `sdd-builder/tests/test_packaging.py::TestAntigravityPackaging::test_sync_agents_and_export_bundle_integration`
- **Tipo:** integration
- **Pré-condições:** `skills/orchestrator-builder/` criada e `tests/test_packaging.py` atualizado com as 7 skills em `SHARED_SKILLS`.
- **Passos:** Executar `--export-bundle <tmp_dir>` sobre o plugin real e inspecionar manifest, agentes e skills no diretório exportado.
- **Resultado esperado:** O bundle exportado contém `plugin.json` limpo, exatamente `13` agentes sem ferramentas Claude Code com corpos idênticos aos canônicos, e todas as `7` skills compartilhadas (incluindo `skills/orchestrator-builder/SKILL.md` e `references/dag-scheduler.md`).
- **Cobre:** Critérios de aceitação 1, 7 e integração `F01/F03/F04/F05/F06/F08 → F09`.

### TC14 — Zero regressão nos validadores de Claude Code, Cursor, Copilot CLI e Antigravity
- **Alvo:** `sdd-builder/tests/test_packaging.py` + `sdd-builder/scripts/antigravity_packaging.py --check --json`
- **Tipo:** integration
- **Pré-condições:** Todas as alterações da F09 aplicadas e `antigravity-agents/` sincronizado via `--sync-agents`.
- **Passos:** Executar `python3 -m unittest discover -s sdd-builder/tests -v` e `python3 sdd-builder/scripts/antigravity_packaging.py --check --json`.
- **Resultado esperado:** Exit code `0` em ambos os comandos; 100% dos testes de `test_packaging.py`, `test_contracts.py` e `test_orchestrator_contracts.py` aprovados; JSON confirma 4 manifests do plugin, 4 manifests do marketplace, `opencode_package: true`, `agent_count: 13`, `forbidden_antigravity_tools_found: 0` e `errors: []`.
- **Cobre:** Critério de aceitação 7 e integração `F01/F03/F04/F05/F06/F08 → F09`.

### TC15 — Zero regressão e descoberta automática da 7ª skill no adaptador OpenCode 2.2.6 (`F07 → F09`)
- **Alvo:** `sdd-builder/opencode/` (`scripts/build.mjs`, `src/resources.ts`, `tests/install.test.mjs`, `tests/runtime.test.mjs`)
- **Tipo:** integration
- **Pré-condições:** `skills/orchestrator-builder/SKILL.md` presente e `opencode/tests/install.test.mjs` atualizado para `8` recursos (`7` skills + `sdd-opencode`).
- **Passos:** Executar `cd sdd-builder/opencode && npm run check && npm test`.
- **Resultado esperado:** `tsc --noEmit`, `build.mjs` e 100% dos testes (`install.test.mjs` e `runtime.test.mjs`) passam com exit code `0`, confirmando `resources().length == 8` (incluindo `sdd-orchestrator-builder`) e `13` agentes instalados sem regressão.
- **Cobre:** Critérios de aceitação 1, 7 e integração `F01/F03/F04/F05/F06/F08 → F09`.

---

## Casos de teste E2E (CLI)

### TC16 — Fluxo CLI completo de empacotamento, idempotência e proteção de destino com 7 skills e 13 agentes
- **Alvo:** `sdd-builder/tests/test_packaging.py::TestAntigravityPackaging::test_cli_packaging_end_to_end_and_idempotency`
- **Tipo:** e2e
- **Pré-condições:** Cópia temporária isolada do plugin e manifests do marketplace após conclusão da F09.
- **Passos:** Executar sequência completa `--sync-agents` (2x verificando idempotência por SHA-256) → `--check --json` → `--export-bundle <dest>` → `--export-bundle <dest>` sem `--force` → `--export-bundle <dest> --force`.
- **Resultado esperado:** Idempotência 100% preservada nos 13 agentes; `--check --json` retorna `"status": "ok"`; `--export-bundle` inclui todas as 7 skills (incluindo `orchestrator-builder`) e protege destino existente com exit `2` (`AGY002`) sem `--force`, sobrescrevendo de forma limpa com `--force` (exit `0`).
- **Cobre:** Critérios de aceitação 1, 7 e integração `F01/F03/F04/F05/F06/F08 → F09`.

---

## Fora do escopo automatizado

- **Execução real de pipeline contínuo `Spec + Dev` com chamadas a LLM sobre um projeto alvo multi-onda:** exige consumo real de modelos/tokens e repositório alvo com múltiplas features `todo`; deve ser validada manualmente em um projeto piloto após a implementação e exportação do bundle atualizado.
