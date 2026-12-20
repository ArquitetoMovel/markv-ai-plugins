# Casos de Teste: F10 Adaptação e Override de Subagentes e Ferramentas por Harness Executor

## Resumo de cobertura

| Tipo | Casos | Meta |
| --- | --- | --- |
| Unitário | 10 | 100% das regras de 6 harnesses, Modo A/Modo B, workers sem colisão, taxonomia de desvios, auditoria pré/pós-unidade e atomicidade/`--check-installed` CLI |
| Integração | 5 | 100% dos contratos consumidos (`F01/F03/F04/F05/F06/F08/F09 → F10`), `--install` composto e regressão limpa nos 5 empacotamentos físicos |
| E2E (CLI) | 1 | Fluxo CLI completo `--install` → `--check-installed` → `--check --json` confirmando 13 agentes, 7 skills e 0 ferramentas proibidas |

## Rastreabilidade

| Critério de aceitação (PRD Seção 9) | Casos de teste |
| --- | --- |
| A matriz de capacidades e detecção (`skills/feature-builder/references/model-selection.md` e referências correlatas) cobre explicitamente os **6 harnesses executores** (`Antigravity Agy CLI`, `Codex`, `Claude Code`, `OpenCode`, `Pi`, `Agent do Grok Build / antigo Cursor`), definindo `harnessToolProfile` e `readOnlyShellCapability` (`desacoplado` \| `acoplado-a-write-tools` \| `indisponível`), sem criar 14º agente nem diretórios físicos novos para Codex ou Pi | TC01, TC02, TC12 |
| O protocolo de resolução/override de subagentes trata determinísticamente **ambos** os cenários de incompatibilidade em runtime — (a) rejeição explícita (`unknown component: tool "<Nome>" not found in registry`) e (b) ausência silenciosa de ferramentas requeridas pelo papel (ex.: worker sem `tools:` instanciado apenas com `read_file`) — acionando `define_subagent` ou override por harness sem degradar para execução inline quando o host suportar primitiva dinâmica | TC03, TC04, TC12 |
| O protocolo de fallback `define_subagent` separa formalmente workers de leitura pura (`EnableWriteTools: false`: `prd-reviewer-worker`, `diagnostic-readonly-worker`) de workers de execução shell sob contrato `write_files: []` (`test-runner-worker`, `diagnostic-shell-worker`), reservando `test-author-worker` (ou `test-specialist-worker`) exclusivamente para `test-authoring` e `test-runner-worker` exclusivamente para `test-execution` (0 colisões de nomes) | TC05, TC12, TC13, TC14 |
| A taxonomia de **Desvios de Orquestração** (`ledger.json`, `checkpoint.md` e Relatório Final) separa formalmente `readonly-shell-elevation` de `tool-registry-fallback`, exigindo `unit_id` e `actionability` (`user-action` vs. `harness-limitation`) em todo registro | TC06, TC12, TC14 |
| Quando `readOnlyShellCapability=acoplado-a-write-tools` em uma unidade com `write_files: []`, o protocolo exige auditoria pré/pós-unidade do working tree (`git status --porcelain=v1` + checksum/stat); qualquer arquivo criado, modificado ou removido durante a unidade invalida imediatamente a unidade como `failed` e bloqueia a aprovação da fase | TC07, TC12 |
| `sdd-builder/scripts/antigravity_packaging.py` implementa `--check-installed [dest_dir]`, `--install [dest_dir]` (`sync` + `check` + `export` atômico) e `--export-bundle --force` atômico via staging temporário + pós-validação antes da troca (preservando o destino anterior em caso de falha), com testes automatizados cobrindo sucesso e falha | TC09, TC10, TC11, TC16 |
| Todos os exemplos de `requeue_opportunity` usam o comando executável completo (`python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force`), e todos os 5 empacotamentos físicos existentes (Claude Code, Cursor/Grok Build, Copilot CLI, OpenCode 2.2.6, Antigravity CLI) permanecem 100% verdes nos validadores automatizados (`unittest`, `--check --json` e `opencode` `npm run check && npm test`) com exatamente 13 agentes sincronizados | TC02, TC08, TC12, TC13, TC14, TC15, TC16 |
| **Integração `F01/F03/F04/F05/F06/F08/F09 → F10`:** a adaptação/override de subagentes e ferramentas para os 6 harnesses integra-se aos 13 agentes e skills compartilhadas (F01), ao `spec-worker` do `spec-builder` (F03), à matriz de capacidades, `work-unit` e Camada 1 do `feature-builder` (F04), ao roteamento `sdd-builder` (F05), à regra de isolamento de `solution-builder` (F06), ao empacotamento atômico e fallback `define_subagent` de `antigravity_packaging.py` (F08) e ao pool unificado de `orchestrator-builder` (F09), mantendo 100% dos validadores dos 5 empacotamentos físicos verdes | TC12, TC13, TC14, TC15, TC16 |

---

## Casos de teste unitários

### TC01 — Cobertura dos 6 harnesses executores e novas capacidades operacionais
- **Alvo:** `sdd-builder/tests/test_harness_adaptation.py::TestHarnessAdaptationContracts::test_six_harnesses_and_new_capabilities_in_model_selection`
- **Tipo:** unit
- **Pré-condições:** `skills/feature-builder/references/model-selection.md`, `skills/feature-builder/SKILL.md` e `skills/orchestrator-builder/SKILL.md` atualizados.
- **Passos:** Extrair as Seções 2 e 3 de `model-selection.md`, os Passos 5.1/10 de `feature-builder/SKILL.md` e as Seções 1.3/1.4/Passo 4 de `orchestrator-builder/SKILL.md`, verificando os identificadores dos 6 harnesses e os valores permitidos das novas capacidades.
- **Resultado esperado:** Os 6 harnesses (`Antigravity Agy CLI`, `Codex`, `Claude Code`, `OpenCode`, `Pi`, `Agent do Grok Build` / `Cursor`) estão explicitamente mapeados com `harnessToolProfile`; `readOnlyShellCapability` declara exatamente os 3 valores (`desacoplado`, `acoplado-a-write-tools`, `indisponível`); `subagentToolRegistry` inclui `silent-tool-starvation` sem remover os valores existentes; tanto o Plano Inicial quanto o Relatório Final exibem `harnessToolProfile` e `readOnlyShellCapability`.
- **Cobre:** Critério de aceitação 1 (F10).

### TC02 — Preservação de exatamente 13 agentes e ausência de diretórios físicos extras para Codex/Pi
- **Alvo:** `sdd-builder/tests/test_harness_adaptation.py::TestHarnessAdaptationContracts::test_no_extra_agent_or_codex_pi_physical_dirs`
- **Tipo:** unit
- **Pré-condições:** Árvore do repositório `sdd-builder/` após as atualizações da F10.
- **Passos:** Contar agentes em `agents/sdd-*.md`, `copilot-agents/sdd-*.agent.md` e `antigravity-agents/sdd-*.md`, e verificar a inexistência de diretórios físicos de empacotamento novos para Codex ou Pi no diretório do plugin.
- **Resultado esperado:** Exatamente 13 agentes sincronizados em cada uma das 3 árvores (0 agentes extras / nenhum 14º agente); inexistência de pastas físicas dedicadas a Codex ou Pi (ex.: `codex-agents/`, `.codex-plugin/`, `pi-agents/`, `.pi-plugin/`); mantidos exclusivamente os 5 empacotamentos físicos existentes.
- **Cobre:** Critérios de aceitação 1 e 7 (F10) e restrição da Seção 7 do PRD.

### TC03 — Resolução determinística de Modo A (rejeição explícita) e Modo B (`silent-tool-starvation`) sem degradação inline
- **Alvo:** `sdd-builder/tests/test_harness_adaptation.py::TestHarnessAdaptationContracts::test_runtime_incompatibility_modes_a_and_b_resolution`
- **Tipo:** unit
- **Pré-condições:** `parallel-execution.md`, `feature-builder/SKILL.md`, `spec-builder/SKILL.md`, `orchestrator-builder/SKILL.md`, `work-unit/SKILL.md` e os agentes coordenadores nas 3 árvores atualizados.
- **Passos:** Inspecionar cada documento quanto à detecção do Modo A (`unknown component: tool "<Nome>" not found in registry`) e do Modo B (`silent-tool-starvation` — agente pré-declarado sem `tools:` instanciado apenas com `read_file`, sem escrita/shell), verificando a ação de recuperação e a cláusula proibitiva de fallback inline.
- **Resultado esperado:** Todos os documentos tratam ambos os modos de forma determinística, exigindo abortar a tentativa incompleta, acionar `define_subagent` ou override por harness com perfil completo do papel e proibindo degradar para execução inline quando a primitiva dinâmica estiver disponível.
- **Cobre:** Critério de aceitação 2 (F10) e cenários de Tratamento de Erros 1 e 2.

### TC04 — Cenário negativo: indisponibilidade de primitiva dinâmica ou shell distingue single-project de `mode=solution`
- **Alvo:** `sdd-builder/tests/test_harness_adaptation.py::TestHarnessAdaptationContracts::test_unavailable_dynamic_fallback_single_vs_solution_mode`
- **Tipo:** unit
- **Pré-condições:** `parallel-execution.md`, `feature-builder/SKILL.md`, `spec-builder/SKILL.md` e os agentes `sdd-builder`, `sdd-solution-builder`, `sdd-spec-builder`, `sdd-feature-builder` nas 3 árvores atualizados.
- **Passos:** Inspecionar as cláusulas aplicáveis quando `dynamicSubagentFallback = indisponível` ou `readOnlyShellCapability = indisponível` nos contextos single-project e `mode=solution`.
- **Resultado esperado:** Em single-project, admite degradação sequencial/inline controlada com registro obrigatório em Desvios de Orquestração; em `mode=solution`, exige interrupção imediata com retorno `blocked` e handoff estruturado para nova sessão isolada, proibindo explicitamente execução inline no chat da solução.
- **Cobre:** Critério de aceitação 2 (F10), cenário negativo de Tratamento de Erros 5 e invariante F06.

### TC05 — Separação formal de workers dinâmicos no fallback `define_subagent` com zero colisão de nomes
- **Alvo:** `sdd-builder/tests/test_harness_adaptation.py::TestHarnessAdaptationContracts::test_dynamic_worker_separation_zero_name_collision`
- **Tipo:** unit
- **Pré-condições:** `parallel-execution.md`, `feature-builder/SKILL.md`, `spec-builder/SKILL.md`, `orchestrator-builder/SKILL.md` e coordenadores atualizados.
- **Passos:** Extrair a tabela de workers dinâmicos e as referências de mapeamento de papéis verificando nomes únicos, `write_files` e regras de `EnableWriteTools`.
- **Resultado esperado:** Leitura pura mapeia `prd-reviewer-worker` e `diagnostic-readonly-worker` com `EnableWriteTools: false`; escrita mapeia `spec-builder-worker`, `<stack>-specialist-worker` e `test-author-worker` (exclusivo para `test-authoring`) com `EnableWriteTools: true`; execução shell imutável (`write_files: []`) mapeia `test-runner-worker` (exclusivo para `test-execution`) e `diagnostic-shell-worker` (exclusivo para `diagnostic` com comandos CLI) com `EnableWriteTools: false` quando `desacoplado` e `EnableWriteTools: true` + auditoria pré/pós-unidade quando `acoplado-a-write-tools`; 0 colisões de nome (nenhum papel compartilha `test-specialist-worker` ou `diagnostic-worker` ambíguo).
- **Cobre:** Critério de aceitação 3 (F10).

### TC06 — Taxonomia refinada de Desvios de Orquestração (`readonly-shell-elevation`, `unit_id`, `actionability`) e parse JSON da Camada 1
- **Alvo:** `sdd-builder/tests/test_harness_adaptation.py::TestHarnessAdaptationContracts::test_deviation_taxonomy_separates_readonly_shell_elevation`
- **Tipo:** unit
- **Pré-condições:** `wave-execution.md`, `parallel-execution.md`, `feature-builder/SKILL.md`, `orchestrator-builder/SKILL.md`, `dag-scheduler.md` e `spec-builder/SKILL.md` atualizados.
- **Passos:** Extrair seções de Desvios de Orquestração, templates de `checkpoint.md`, templates de Relatório Final e todos os blocos ```json de `ledger.json` em `wave-execution.md` e `dag-scheduler.md`, executando `json.loads` estrito.
- **Resultado esperado:** `readonly-shell-elevation` está formalmente separado de `tool-registry-fallback`; todos os registros de desvio nos exemplos JSON e templates incluem `unit_id` e `actionability` com valores válidos (`user-action` para `tool-registry-fallback` de bundle; `harness-limitation` para `readonly-shell-elevation`); todos os blocos JSON fazem parse sem erro e declaram `harnessToolProfile` e `readOnlyShellCapability` em `capabilities`.
- **Cobre:** Critério de aceitação 4 (F10).

### TC07 — Protocolo de auditoria pré/pós-unidade do working tree e invalidação em mutação indevida
- **Alvo:** `sdd-builder/tests/test_harness_adaptation.py::TestHarnessAdaptationContracts::test_pre_post_working_tree_audit_protocol_for_coupled_shell`
- **Tipo:** unit
- **Pré-condições:** `parallel-execution.md`, `work-unit/SKILL.md`, `feature-builder/SKILL.md`, `wave-execution.md` e `orchestrator-builder/SKILL.md` atualizados.
- **Passos:** Inspecionar as regras de execução de unidades `write_files: []` sob `readOnlyShellCapability = acoplado-a-write-tools` quanto à captura pré/pós e ao tratamento de mutações detectadas.
- **Resultado esperado:** O protocolo exige captura pré-unidade e pós-unidade de `git status --porcelain=v1` + checksum/stat do working tree (excluindo artefatos fora do working tree na Camada 1); diante de qualquer arquivo criado, modificado ou removido no working tree, exige invalidar imediatamente a unidade como `failed`, registrar os arquivos violadores e `readonly-shell-elevation` (`actionability: harness-limitation`) no `ledger.json`, e bloquear a aprovação da fase (sem `git reset --hard` cego).
- **Cobre:** Critério de aceitação 5 (F10) e cenário negativo de Tratamento de Erros 3.

### TC08 — Comando executável completo obrigatório em todos os exemplos de `requeue_opportunity`
- **Alvo:** `sdd-builder/tests/test_harness_adaptation.py::TestHarnessAdaptationContracts::test_executable_requeue_opportunity_command_everywhere`
- **Tipo:** unit
- **Pré-condições:** Todas as skills, referências, agentes e `README.md` atualizados.
- **Passos:** Varrer todos os arquivos Markdown em `skills/`, `agents/`, `copilot-agents/`, `antigravity-agents/` e `README.md` buscando ocorrências de `antigravity_packaging.py --export-bundle` em contextos de `requeue_opportunity`.
- **Resultado esperado:** 100% das referências de `requeue_opportunity` para atualização do bundle Antigravity contêm o comando executável completo `python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force`; zero ocorrências da forma truncada antiga (`scripts/antigravity_packaging.py --export-bundle` sem `python3`, caminho de destino e `--force`).
- **Cobre:** Critério de aceitação 7 (F10).

### TC09 — Auditoria `--check-installed [dest_dir]` (sucesso, drift de hash/versão, ferramenta proibida e destino ausente)
- **Alvo:** `sdd-builder/tests/test_packaging.py::TestAntigravityPackaging::test_check_installed_validates_integrity_and_detects_drift`
- **Tipo:** unit
- **Pré-condições:** `scripts/antigravity_packaging.py` com `--check-installed` implementado e fixture isolada temporária criada.
- **Passos:** (1) Exportar bundle para `dest_dir` temporário e executar `--check-installed <dest_dir> --json`; (2) alterar versão/conteúdo de `plugin.json` e de uma skill instalada e reexecutar; (3) injetar `tools: [Read]` em um agente instalado e reexecutar; (4) executar `--check-installed` apontando para diretório inexistente.
- **Resultado esperado:** Cenário (1) retorna exit code `0`, `status: "ok"`, `agent_count: 13`, `skill_count: 7`, `mismatched_files: 0`, `forbidden_antigravity_tools_found: 0`; cenário (2) retorna exit code `1` com código `AGY003` apontando o arquivo divergente; cenário (3) retorna exit code `1` com código `AGY001`; cenário (4) retorna exit code `2` com código `AGY002`.
- **Cobre:** Critério de aceitação 6 (F10) e cenários negativos/fronteira de `--check-installed`.

### TC10 — Atomicidade de `--export-bundle --force` via staging irmão e preservação do destino anterior em falha
- **Alvo:** `sdd-builder/tests/test_packaging.py::TestAntigravityPackaging::test_export_bundle_force_is_atomic_and_preserves_existing_on_failure`
- **Tipo:** unit
- **Pré-condições:** `scripts/antigravity_packaging.py` com staging irmão + `_validate_staged_bundle` + swap atômico; fixture isolada temporária com bundle pré-existente em `dest_dir` contendo marcador verificável (`marker.txt` e hash conhecido de `plugin.json`).
- **Passos:** (1) Executar `export_bundle(..., force=True)` forçando falha na pós-validação do staging (via monkeypatch em `_validate_staged_bundle` levantando `PackagingError("AGY003", ...)` e via fonte com ferramenta proibida detectada antes da troca); (2) inspecionar `dest_dir` e `dest_dir.parent`; (3) repetir com sucesso e verificar substituição limpa sem resíduos temporários.
- **Resultado esperado:** Em ambos os cenários de falha, a operação retorna erro/exit code não zero, remove completamente o diretório temporário de staging (zero diretórios `.staging-*` órfãos em `dest_dir.parent`) e preserva byte-a-byte o `dest_dir` anterior (`marker.txt` e `plugin.json` originais intactos); no cenário de sucesso, `dest_dir` é atualizado atomicamente sem resíduos temporários.
- **Cobre:** Critério de aceitação 6 (F10) e cenário negativo de Tratamento de Erros 4.

---

## Casos de teste de integração

### TC11 — Atalho `--install [dest_dir]` (`sync` + `check` + `export` atômico) em sucesso e aborto seguro
- **Alvo:** `sdd-builder/tests/test_packaging.py::TestAntigravityPackaging::test_install_command_runs_sync_check_and_atomic_export`
- **Tipo:** integration
- **Pré-condições:** Fixture isolada temporária do plugin + marketplace e diretório de destino temporário `dest_dir`.
- **Passos:** (1) Executar `--install <dest_dir> --json --plugin-root ... --marketplace-root ...` em fixture íntegra (após remover propositalmente um perfil em `antigravity-agents/` para comprovar que `sync` executa antes de `check`); (2) validar com `--check-installed <dest_dir> --json`; (3) introduzir drift intencional em `copilot-agents/sdd-builder.agent.md` e executar `--install <dest_dir> --json` novamente.
- **Resultado esperado:** No passo (1), `sync` restaura os 13 perfis, `check` passa e `export` atômico instala o bundle retornando exit code `0` (`action: "install"`, `steps` todos `"ok"`); passo (2) retorna exit code `0`; no passo (3), `--install` falha no `check` (exit code `1`, `PKG005`) e **não altera** o bundle válido já instalado em `dest_dir`.
- **Cobre:** Critério de aceitação 6 (F10) e integração entre os subcomandos do empacotador.

### TC12 — Coerência ponta a ponta entre skills, referências, coordenadores nas 3 árvores e `README.md` (`F01/F03/F04/F05/F06/F08/F09 → F10`)
- **Alvo:** `sdd-builder/tests/test_harness_adaptation.py::TestHarnessAdaptationContracts::test_cross_feature_coherence_skills_and_coordinators`
- **Tipo:** integration
- **Pré-condições:** Todos os documentos de skills, referências, os 4 agentes coordenadores nas 3 árvores e `README.md` atualizados e sincronizados.
- **Passos:** Verificar paridade byte-a-byte dos corpos Markdown dos 4 coordenadores entre `agents/`, `copilot-agents/` e `antigravity-agents/`, coerência terminológica cruzada de `harnessToolProfile`, `readOnlyShellCapability`, `silent-tool-starvation`, `readonly-shell-elevation`, `actionability`, novos nomes de workers e comando `requeue_opportunity` em todos os contratos, e presença da documentação atualizada em `README.md` (6 harnesses, 5 empacotamentos físicos, `--check-installed`, `--install`, atomicidade).
- **Resultado esperado:** Zero divergência byte-a-byte entre as 3 árvores, 100% de consistência terminológica entre F01/F03/F04/F05/F06/F08/F09 e F10, e documentação completa em `README.md`.
- **Cobre:** Critérios de aceitação 1–5, 7 e integração cross-feature `F01/F03/F04/F05/F06/F08/F09 → F10`.

### TC13 — Regressão limpa da suíte contratual F08 (`tests/test_contracts.py`)
- **Alvo:** `sdd-builder/tests/test_contracts.py::TestSDDContracts`
- **Tipo:** integration
- **Pré-condições:** `tests/test_contracts.py` evoluído apenas nos nomes de workers dinâmicos de `parallel-execution.md`, mantendo todas as verificações de F08 (capacidades, fallback, single-project vs. `mode=solution`, Apple/Xcode `-derivedDataPath` e `LocalAuthentication Code=-4`).
- **Passos:** Executar `python3 -m unittest sdd-builder/tests/test_contracts.py -v`.
- **Resultado esperado:** 100% dos testes de `TestSDDContracts` aprovados sem skip nem regressão de nenhum requisito da F08.
- **Cobre:** Critérios de aceitação 3 e 7 (F10) e integração `F08 → F10`.

### TC14 — Regressão limpa da suíte contratual F09 (`tests/test_orchestrator_contracts.py`)
- **Alvo:** `sdd-builder/tests/test_orchestrator_contracts.py::TestOrchestratorContracts`
- **Tipo:** integration
- **Pré-condições:** `tests/test_orchestrator_contracts.py` evoluído na seção de nomes de workers dinâmicos e regras de `readOnlyShellCapability`, preservando todas as asserções da F09 (Passo 0, DAG plano, barreiras Pattern Discovery/Dev, Camada 1, single-writer).
- **Passos:** Executar `python3 -m unittest sdd-builder/tests/test_orchestrator_contracts.py -v`.
- **Resultado esperado:** 100% dos testes de `TestOrchestratorContracts` aprovados sem skip nem regressão de nenhum requisito da F09.
- **Cobre:** Critérios de aceitação 3, 4 e 7 (F10) e integração `F09 → F10`.

### TC15 — Regressão integral do adaptador OpenCode 2.2.6 (`opencode-sdd-builder`)
- **Alvo:** `sdd-builder/opencode/tests/install.test.mjs` e `sdd-builder/opencode/tests/runtime.test.mjs`
- **Tipo:** integration
- **Pré-condições:** Dependências npm instaladas em `sdd-builder/opencode/` e alterações da F10 aplicadas em `agents/` e `skills/`.
- **Passos:** Executar `cd sdd-builder/opencode && npm run check && npm test`.
- **Resultado esperado:** Typecheck (`tsc --noEmit`), build (`scripts/build.mjs`) e 100% dos testes de instalação e runtime aprovados, confirmando exatamente 13 agentes e 8 recursos (7 skills compartilhadas + `sdd-opencode`) sem regressão.
- **Cobre:** Critério de aceitação 7 (F10) e integração `F01/F07 → F10`.

---

## Casos de teste E2E

### TC16 — Fluxo CLI ponta a ponta: instalação atômica, auditoria de destino e checagem multi-host real
- **Alvo:** `sdd-builder/tests/test_packaging.py::TestAntigravityPackaging::test_cli_install_check_installed_and_full_multihost_audit_e2e`
- **Tipo:** e2e
- **Pré-condições:** Repositório real `sdd-builder/` atualizado com todas as fases da F10 e diretório temporário de instalação simulando `~/.gemini/config/plugins/sdd-builder-plugin`.
- **Passos:** Executar via subprocesso real contra o repositório `sdd-builder/`: (1) `python3 sdd-builder/scripts/antigravity_packaging.py --check --json`, (2) `python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle <tmp_dest> --force --json` (e em fixture isolada `--install <tmp_dest> --json`), (3) `python3 sdd-builder/scripts/antigravity_packaging.py --check-installed <tmp_dest> --json`.
- **Resultado esperado:** Todas as invocações retornam exit code `0` e JSON válido com `status: "ok"`, `agent_count: 13`, `skill_count: 7`, `forbidden_antigravity_tools_found: 0`, `mismatched_files: 0` e zero diretórios de staging temporários residuais; os 5 empacotamentos físicos existentes permanecem 100% íntegros.
- **Cobre:** Critérios de aceitação 6 e 7 (F10) e integração multi-host ponta a ponta.
