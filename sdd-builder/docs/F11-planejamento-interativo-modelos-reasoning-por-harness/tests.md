# Casos de Teste: F11 Planejamento Interativo de Modelos e Esforço de Raciocínio por Harness (`--model-plan`)

## Resumo de cobertura

| Tipo | Casos | Meta |
| --- | --- | --- |
| Unitário | 9 | 100% das regras de `--model-plan` opt-in, ordem de descoberta em 3 níveis nos 6 harnesses, seleção pelos 6 papéis/grupos, validação real sem simulação, cenários de borda/negativos (`MP001`–`MP005`), propagação em `work-unit`/`spec-worker` e parse JSON estrito da Camada 1 |
| Integração | 4 | 100% dos contratos consumidos (`F01/F03/F04/F05/F08/F09/F10 → F11`), paridade byte-a-byte dos 13 agentes nas 3 árvores e regressão limpa dos 39 testes Python, `--check --json` e 20 testes OpenCode |
| E2E | 1 | Cadeia contratual completa de `--model-plan` (`sdd-builder` → `model-selection.md` → `spec-builder`/`work-unit`/`parallel-execution.md` → Camada 1 → Relatório Final → `README.md`) somada à auditoria multi-host real via CLI |

## Rastreabilidade

| Critério de aceitação (PRD Seção 9) | Casos de teste |
| --- | --- |
| Sem a flag `--model-plan`, `orchestrator-builder`, `feature-builder`, `spec-builder` e `sdd-builder` preservam 100% do comportamento padrão atual (`implementation-model=inherit`, `test-model=inherit`, sem perguntas obrigatórias nem bloqueio) | TC01, TC09, TC10, TC11, TC14 |
| Com `--model-plan` em sessão interativa, o orquestrador detecta o harness ativo entre os 6 harnesses (`Antigravity Agy CLI`, `Codex`, `Claude Code`, `OpenCode`, `Pi`, `Agent do Grok Build / antigo Cursor`), consulta o catálogo de modelos e níveis de `reasoning` estritamente na ordem (1) schema/enum das ferramentas da sessão → (2) CLI/config local documentada → (3) matriz de referência por família de modelos marcada como informativa (sem presumir acesso da conta sem verificação) | TC02, TC05, TC10, TC13, TC14 |
| O fluxo interativo lista modelos e níveis de `reasoning` disponíveis no harness e permite configurar modelo + `reasoning` por papel/fase (`spec`, `implementation`, `integration`, `test-authoring`, `test-execution`, `diagnostic`), em grupo ou mantendo `inherit` nos papéis não alterados, antes de iniciar `spec`, alterar arquivos ou marcar `in-progress` | TC03, TC09, TC10, TC14 |
| Toda escolha é validada contra o mecanismo real do harness: quando um modelo ou nível de `reasoning` é incompatível, o fluxo bloqueia o despacho afetado informando motivo e alternativas reais, nunca simulando seleção nem esforço de raciocínio apenas no texto do prompt | TC04, TC05, TC10, TC13, TC14 |
| Com `--model-plan` em execução não interativa / CI / batch, o fluxo retorna bloqueio explícito e imediato listando como passar overrides explícitos por papel, sem espera indefinida e sem mutar arquivos nem roadmap | TC06, TC09, TC10, TC14 |
| O Pacote Autocontido (`work-unit` e `spec-worker`) propaga modelo + `reasoning` resolvidos por papel, e o Plano Inicial, `ledger.json`, `checkpoint.md` e Relatório Final registram os campos `reasoning_origin`, `reasoning_requested`, `reasoning_resolved` e `reasoning_effective` (incluindo `não suportado pelo host` ou `não informado pelo host` quando aplicável) ao lado dos campos de modelo | TC05, TC07, TC08, TC10, TC11, TC14 |
| **Integração `F01/F03/F04/F05/F08/F09/F10 → F11`:** a flag `--model-plan` consome a detecção dos 6 harnesses e o perfil de override de F10, integra-se ao roteamento `sdd-builder` (F05), a `spec-builder`/`spec-worker` (F03), a `feature-builder`/`model-selection.md`/`work-unit` (F04), ao empacotamento validado de F01/F08 e ao pipeline contínuo `orchestrator-builder` (F09), propagando modelo + `reasoning` por papel e persistindo `reasoning_origin`/`reasoning_requested`/`reasoning_resolved`/`reasoning_effective` no Plano Inicial, `ledger.json`, `checkpoint.md` e Relatório Final sem afetar execuções sem a flag | TC10, TC11, TC12, TC13, TC14 |

---

## Casos de teste unitários

### TC01 — Preservação de 100% do comportamento padrão quando `--model-plan` não é informada
- **Alvo:** `sdd-builder/tests/test_model_plan.py::TestModelPlanContracts::test_default_behavior_preserved_without_model_plan`
- **Tipo:** unit
- **Pré-condições:** `model-selection.md`, `parallel-execution.md`, `feature-builder/SKILL.md`, `spec-builder/SKILL.md`, `orchestrator-builder/SKILL.md` e agentes `sdd-builder`, `sdd-spec-builder` e `sdd-feature-builder` (nas 3 árvores) atualizados.
- **Passos:** Inspecionar os contratos de invocação e opções padrão em cada skill/referência e coordenador, verificando o caráter estritamente opt-in de `--model-plan` e o comportamento padrão quando a flag é omitida.
- **Resultado esperado:** Todos os documentos declaram `--model-plan` como opt-in (desativado por padrão) e garantem que, sem a flag, `implementation-model=inherit` e `test-model=inherit` permanecem ativos sem abrir seletores interativos, sem perguntas obrigatórias e sem bloqueio.
- **Cobre:** Critério de aceitação 1 (F11).

### TC02 — Ordem estrita de descoberta em 3 níveis e matriz informativa dos 6 harnesses executores
- **Alvo:** `sdd-builder/tests/test_model_plan.py::TestModelPlanContracts::test_dynamic_catalog_discovery_order_and_six_harnesses_reference`
- **Tipo:** unit
- **Pré-condições:** `skills/feature-builder/references/model-selection.md` atualizado com a Seção 6 de `--model-plan` mantendo intacta a tabela de 6 harnesses da Seção 2.
- **Passos:** Extrair a Seção 6 de `model-selection.md`, verificar a ordem sequencial estrita dos 3 níveis de descoberta e validar a tabela de referência informativa para todos os 6 harnesses executores e seus níveis de `reasoning`.
- **Resultado esperado:** A ordem (1) schema/enum das ferramentas da sessão → (2) CLI/config local documentada (citando `sdd_models` no OpenCode e proibição de expor credenciais) → (3) matriz de referência marcada como informativa (sem presumir acesso da conta) aparece na sequência exata; os 6 harnesses estão cobertos com suas famílias e níveis esperados (`Antigravity Agy CLI`: `Gemini 4 Neon`, `Hydrogen`, `Helium`, `Opus 5.5` + `Low`, `Medium`, `High`, `XHigh`; `Codex`: `GPT Astra 6.3`, `GPT Sol 6.2` + `reasoning` effort; `Claude Code`: `Opus 5.5`, `Sonnet 5.5` + effort; `OpenCode`: `providerID/modelID` via `sdd_models`; `Pi`; `Agent do Grok Build` / `Cursor`).
- **Cobre:** Critério de aceitação 2 (F11).

### TC03 — Fluxo interativo por 6 papéis canônicos, atalhos de grupo e `inherit` antes de mutações
- **Alvo:** `sdd-builder/tests/test_model_plan.py::TestModelPlanContracts::test_interactive_role_group_selection_and_inherit_preservation`
- **Tipo:** unit
- **Pré-condições:** `model-selection.md`, `feature-builder/SKILL.md`, `spec-builder/SKILL.md` e `orchestrator-builder/SKILL.md` atualizados.
- **Passos:** Inspecionar o protocolo do fluxo interativo de `--model-plan` nos documentos de contrato verificando exibição de opções + fonte de descoberta, lista de papéis configuráveis, atalhos por grupo, preservação de `inherit` e barreira pré-mutação.
- **Resultado esperado:** O fluxo exibe modelos e níveis de `reasoning` junto da fonte de descoberta, cobre explicitamente todos os 6 papéis canônicos (`spec`, `implementation`, `integration`, `test-authoring`, `test-execution`, `diagnostic`), permite seleção por grupo (programação, testes, todos) e mantém `inherit` em qualquer papel não alterado, executando obrigatoriamente antes de iniciar `spec`, editar arquivos ou marcar `in-progress`.
- **Cobre:** Critério de aceitação 3 (F11).

### TC04 — Validação estrita contra o mecanismo real do harness e proibição absoluta de simulação textual
- **Alvo:** `sdd-builder/tests/test_model_plan.py::TestModelPlanContracts::test_strict_harness_validation_and_zero_prompt_simulation`
- **Tipo:** unit
- **Pré-condições:** `model-selection.md`, `parallel-execution.md`, `feature-builder/SKILL.md`, `spec-builder/SKILL.md`, `orchestrator-builder/SKILL.md` e `work-unit/SKILL.md` atualizados.
- **Passos:** Inspecionar as regras de validação pré-despacho e tratamento de incompatibilidade de modelo ou `reasoning` em todos os documentos alvo.
- **Resultado esperado:** Todos os documentos exigem validação contra o mecanismo real do harness, proíbem expressamente simular modelo ou esforço de raciocínio via texto no prompt, determinam bloqueio do despacho afetado diante de incompatibilidade (`MP002`/`MP003`) informando papel, valor solicitado, motivo e alternativas reais, e proíbem substituição silenciosa por `inherit`.
- **Cobre:** Critério de aceitação 4 (F11) e cenário negativo de Tratamento de Erros 2.

### TC05 — Fronteira/negativo: host sem suporte nativo de `reasoning` e catálogo exclusivamente informativo
- **Alvo:** `sdd-builder/tests/test_model_plan.py::TestModelPlanContracts::test_unsupported_reasoning_host_and_informative_only_fallback`
- **Tipo:** unit
- **Pré-condições:** `model-selection.md` e `work-unit/SKILL.md` atualizados.
- **Passos:** Inspecionar o tratamento de dois casos de borda em `model-selection.md` e `work-unit/SKILL.md`: (a) harness que suporta modelo mas não expõe parâmetro nativo de `reasoning` (`MP004`); (b) ausência de catálogo consultável na sessão e na CLI/config local recaindo no Nível 3 informativo (`MP005`).
- **Resultado esperado:** No cenário (a), o contrato exige informar a limitação no planejamento interativo, registrar o literal exato `não suportado pelo host` em `reasoning_effective` e exigir confirmação explícita caso um nível de `reasoning` diferente de `inherit` tenha sido solicitado; no cenário (b), exige marcar a matriz como informativa sem presumir acesso da conta e bloquear override não verificável até confirmação ou ajuste do usuário.
- **Cobre:** Critérios de aceitação 2, 4 e 6 (F11) e cenários negativos de Tratamento de Erros 3 e 4.

### TC06 — Cenário negativo: `--model-plan` em execução não interativa / CI / batch bloqueia imediatamente sem mutações
- **Alvo:** `sdd-builder/tests/test_model_plan.py::TestModelPlanContracts::test_noninteractive_ci_batch_blocks_immediately_with_explicit_overrides`
- **Tipo:** unit
- **Pré-condições:** `model-selection.md`, `parallel-execution.md`, `feature-builder/SKILL.md`, `spec-builder/SKILL.md`, `orchestrator-builder/SKILL.md` e `sdd-builder` (nas 3 árvores) atualizados.
- **Passos:** Inspecionar o tratamento de `--model-plan` quando não há canal interativo (CI / batch / headless), verificando o código de bloqueio (`MP001`), o exemplo JSON de bloqueio em `model-selection.md` (parse `json.loads`), a ausência de espera indefinida/mutação e a listagem de overrides explícitos.
- **Resultado esperado:** Todos os documentos exigem bloqueio explícito e imediato sem espera indefinida, sem editar arquivos e sem marcar `in-progress` no roadmap, listando opções descobertas (quando disponíveis) e a sintaxe de overrides explícitos (`implementation-model`, `test-model`, `spec-model`, `reasoning`, `*-reasoning`); o exemplo de payload `MP001` faz parse estrito em `json.loads` com `status == "blocked"`.
- **Cobre:** Critério de aceitação 5 (F11) e cenário negativo de Tratamento de Erros 1.

### TC07 — Propagação de modelo e `reasoning` no Pacote Autocontido (`work-unit` e `spec-worker`) e retorno do worker
- **Alvo:** `sdd-builder/tests/test_model_plan.py::TestModelPlanContracts::test_self_contained_packet_propagates_model_and_reasoning`
- **Tipo:** unit
- **Pré-condições:** `work-unit/SKILL.md`, `parallel-execution.md`, `spec-builder/SKILL.md`, `orchestrator-builder/SKILL.md` e `sdd-test-specialist` (nas 3 árvores) atualizados.
- **Passos:** Extrair as seções de Pacote Autocontido e Retorno obrigatório em `work-unit/SKILL.md`, bem como as instruções de despacho de `spec-worker` em `spec-builder/SKILL.md` e `orchestrator-builder/SKILL.md` e as regras de `sdd-test-specialist`.
- **Resultado esperado:** Tanto o Pacote Autocontido de `work-unit` quanto o pacote de `spec-worker` propagam `reasoning_origin`, `reasoning_requested` e `reasoning_resolved` ao lado dos campos de modelo; o bloco **Retorno obrigatório** inclui `reasoning_effective` (aceitando `não suportado pelo host` e `não informado pelo host`); e o worker é expressamente proibido de trocar ou simular seu próprio modelo ou nível de `reasoning`.
- **Cobre:** Critério de aceitação 6 (F11).

### TC08 — Auditoria `reasoning_*` no Plano Inicial, `ledger.json` (parse `json.loads`), `checkpoint.md` e Relatório Final
- **Alvo:** `sdd-builder/tests/test_model_plan.py::TestModelPlanContracts::test_layer1_ledger_checkpoint_plan_and_report_reasoning_audit_fields`
- **Tipo:** unit
- **Pré-condições:** `model-selection.md`, `wave-execution.md`, `dag-scheduler.md`, `feature-builder/SKILL.md` e `orchestrator-builder/SKILL.md` atualizados.
- **Passos:** Extrair e fazer parse estrito com `json.loads` de TODOS os blocos ` ```json ` de `ledger.json` em `wave-execution.md` e `dag-scheduler.md`, e inspecionar os templates de Plano Inicial (`model-selection.md` Seção 3, `orchestrator-builder/SKILL.md` Seção 1.4), `checkpoint.md` (`wave-execution.md` Seção 2.2, `dag-scheduler.md` Seção 6.2) e Relatório Final (`feature-builder/SKILL.md` Passo 10, `orchestrator-builder/SKILL.md` Passo 4).
- **Resultado esperado:** Todos os blocos ` ```json ` fazem parse sem erro, preservam integralmente `capabilities` e `orchestration_deviations` exigidos por F08/F09/F10 e declaram em cada unidade de `units[]` os 4 campos `reasoning_origin` (`explicit` | `preference` | `default`), `reasoning_requested`, `reasoning_resolved` e `reasoning_effective` (demonstrando inclusive `não suportado pelo host` ou `não informado pelo host`) ao lado de `model_*`; Plano Inicial, `checkpoint.md` e Relatório Final registram todos os 4 campos `reasoning_*`.
- **Cobre:** Critério de aceitação 6 (F11).

### TC09 — Precedência de overrides individuais vs. grupos e isolamento do orquestrador
- **Alvo:** `sdd-builder/tests/test_model_plan.py::TestModelPlanContracts::test_override_syntax_precedence_and_group_granularity_rules`
- **Tipo:** unit
- **Pré-condições:** `model-selection.md`, `parallel-execution.md`, `feature-builder/SKILL.md` e `orchestrator-builder/SKILL.md` atualizados.
- **Passos:** Inspecionar a tabela de overrides explícitos e a regra de precedência entre papel individual (`spec-model`/`spec-reasoning`, `integration-model`/`integration-reasoning`, `test-authoring-*`, `test-execution-*`, `diagnostic-*`), grupo (`implementation-model`, `test-model`, `implementation-reasoning`, `test-reasoning`, `reasoning`) e `inherit`.
- **Resultado esperado:** Papel individual tem precedência sobre grupo, que tem precedência sobre preferência aceita e `inherit`; um override em um papel nunca sobrescreve nem exige override nos demais papéis (que permanecem `inherit`); nenhum override nem `--model-plan` altera o modelo ou o esforço de raciocínio do orquestrador principal.
- **Cobre:** Critérios de aceitação 1, 3 e 5 (F11).

---

## Casos de teste de integração

### TC10 — Coerência ponta a ponta entre skills, 4 agentes sincronizados nas 3 árvores e `README.md` (`F01/F03/F04/F05/F08/F09/F10 → F11`)
- **Alvo:** `sdd-builder/tests/test_model_plan.py::TestModelPlanContracts::test_cross_feature_coherence_agents_skills_and_readme`
- **Tipo:** integration
- **Pré-condições:** Todas as skills, referências, os 4 agentes atualizados (`sdd-builder`, `sdd-spec-builder`, `sdd-feature-builder`, `sdd-test-specialist`) nas 3 árvores e `README.md` sincronizados.
- **Passos:** Comparar byte-a-byte os corpos Markdown dos 4 agentes entre `agents/`, `copilot-agents/` e `antigravity-agents/`, validar ausência de `tools:` em `antigravity-agents/`, confirmar preservação exata de 13 agentes, 7 skills compartilhadas e 5 empacotamentos físicos (0 diretórios Codex/Pi e 0 nomes legados colididos), e verificar documentação de `--model-plan`, 6 harnesses, 6 papéis, bloqueio CI/batch e `reasoning_*` em `README.md`.
- **Resultado esperado:** Zero divergência byte-a-byte nas 3 árvores, 13 agentes + 7 skills + 5 empacotamentos físicos preservados, coerência terminológica total entre F01/F03/F04/F05/F08/F09/F10 e F11, e documentação completa em `README.md` referenciando `test_model_plan.py`.
- **Cobre:** Critérios de aceitação 1–6 (F11) e integração cross-feature `F01/F03/F04/F05/F08/F09/F10 → F11`.

### TC11 — Regressão limpa das 4 suítes Python pré-existentes (39 testes de F01/F08/F09/F10)
- **Alvo:** `sdd-builder/tests/{test_packaging,test_contracts,test_orchestrator_contracts,test_harness_adaptation}.py`
- **Tipo:** integration
- **Pré-condições:** Todas as alterações da F11 aplicadas e espelhos Antigravity sincronizados.
- **Passos:** Executar `python3 -m unittest sdd-builder/tests/test_packaging.py sdd-builder/tests/test_contracts.py sdd-builder/tests/test_orchestrator_contracts.py sdd-builder/tests/test_harness_adaptation.py -v`.
- **Resultado esperado:** 100% dos 39 testes pré-existentes aprovados sem skip nem alteração nas asserções originais, confirmando integridade da tabela de 6 linhas da Seção 2 de `model-selection.md`, parse JSON de `wave-execution.md`/`dag-scheduler.md`, zero workers colididos e comando `requeue_opportunity` completo.
- **Cobre:** Critérios de aceitação 1 e 6 (F11) e integração `F01/F08/F09/F10 → F11`.

### TC12 — Auditoria determinística multi-host via `antigravity_packaging.py --check --json`
- **Alvo:** `sdd-builder/scripts/antigravity_packaging.py --check --json`
- **Tipo:** integration
- **Pré-condições:** Alterações da F11 aplicadas e sincronização executada em `antigravity-agents/`.
- **Passos:** Executar `python3 sdd-builder/scripts/antigravity_packaging.py --check --json` na raiz do repositório.
- **Resultado esperado:** Exit code `0`, JSON válido com `status: "ok"`, 13 agentes sincronizados nas 3 árvores, 7 skills compartilhadas, 0 ferramentas Claude Code proibidas em `antigravity-agents/` e sincronização íntegra dos 4 manifests de plugin, 4 manifests de marketplace e `opencode/package.json`.
- **Cobre:** Integração `F01/F08/F10 → F11`.

### TC13 — Regressão integral do adaptador OpenCode 2.2.6 (`opencode-sdd-builder`)
- **Alvo:** `sdd-builder/opencode/tests/install.test.mjs` e `sdd-builder/opencode/tests/runtime.test.mjs`
- **Tipo:** integration
- **Pré-condições:** Dependências npm instaladas em `sdd-builder/opencode/` e alterações da F11 aplicadas em `agents/` e `skills/`.
- **Passos:** Executar `cd sdd-builder/opencode && npm run check && npm test`.
- **Resultado esperado:** Typecheck (`tsc --noEmit`), build (`scripts/build.mjs`) e 100% dos 20 testes aprovados sem regressão, confirmando 13 agentes, 8 recursos (7 skills compartilhadas + `sdd-opencode`) e funcionamento íntegro de `sdd_models` e `sdd_dispatch`.
- **Cobre:** Critérios de aceitação 2 e 4 (F11) e integração `F01/F07/F10 → F11`.

---

## Casos de teste E2E

### TC14 — Jornada contratual completa de `--model-plan` e auditoria multi-host ponta a ponta
- **Alvo:** `sdd-builder/tests/test_model_plan.py::TestModelPlanContracts::test_full_multihost_validation_and_model_plan_contract_e2e`
- **Tipo:** e2e
- **Pré-condições:** Repositório `sdd-builder/` com todas as fases da F11 concluídas e agentes sincronizados.
- **Passos:** (1) Executar `python3 sdd-builder/scripts/antigravity_packaging.py --check --json` via subprocesso contra o repositório real; (2) percorrer de ponta a ponta a cadeia contratual `--model-plan` em `sdd-builder` → `model-selection.md` → `spec-builder`/`work-unit`/`parallel-execution.md` → `wave-execution.md`/`dag-scheduler.md` → `feature-builder`/`orchestrator-builder` → `README.md`; (3) confirmar execução conjunta via `python3 -m unittest discover -s sdd-builder/tests -v`.
- **Resultado esperado:** Subprocesso `--check --json` retorna exit code `0` com `status: "ok"`, 13 agentes, 7 skills e 0 ferramentas proibidas; toda a cadeia de roteamento, descoberta em 3 níveis, validação sem simulação, bloqueio não interativo `MP001`, propagação `work-unit`/`spec-worker` e auditoria `reasoning_*` está consistente ponta a ponta; suíte descoberta completa (39 testes existentes + 11 novos testes de `test_model_plan.py`) passa 100% verde.
- **Cobre:** Critérios de aceitação 1–6 (F11) e integração cross-feature `F01/F03/F04/F05/F08/F09/F10 → F11`.
