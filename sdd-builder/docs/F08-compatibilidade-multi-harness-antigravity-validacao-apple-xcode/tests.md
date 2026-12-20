# Casos de Teste: F08 Compatibilidade Multi-Harness Antigravity e Endurecimento de Validação Apple/Xcode

## Resumo de cobertura

| Tipo | Casos | Meta |
| --- | --- | --- |
| Unitário | 12 | 100% das regras de empacotamento, contratos de fallback e salvaguardas Apple/Xcode |
| Integração | 5 | 100% dos contratos consumidos (`F01/F03/F04 → F08`) e zero regressão nos 5 hosts |
| E2E (CLI) | 1 | Fluxo completo de sincronização, validação JSON e exportação idempotente de bundle Antigravity |

## Rastreabilidade

| Critério de aceitação (PRD Seção 9) | Casos de teste |
| --- | --- |
| Existe empacotamento/perfis compatíveis com Antigravity para os 13 agentes do plugin sem nenhuma declaração de ferramenta Claude Code inválida no registro Antigravity (`Read`, `Glob`, `Grep`, `Write`, `Edit`, `Bash`, `Task`), verificados por teste/script determinístico | TC01, TC02, TC03, TC13, TC18 |
| Os validadores existentes de Claude Code (`.claude-plugin/plugin.json` e `agents/sdd-*.md`), Cursor (`.cursor-plugin/plugin.json`), Copilot CLI (`plugin.json` e `copilot-agents/sdd-*.agent.md`) e OpenCode (`cd sdd-builder/opencode && npm run check && npm test`) continuam 100% aprovados sem regressão | TC04, TC05, TC14, TC15 |
| `skills/feature-builder/references/model-selection.md` documenta a capacidade `subagentToolRegistry` / `dynamicSubagentFallback` na detecção do harness e no formato do Plano Inicial e do Relatório Final | TC06, TC16 |
| `skills/spec-builder/SKILL.md`, `skills/feature-builder/SKILL.md`, `skills/feature-builder/references/parallel-execution.md` e `agents/sdd-builder.md` (+ espelhos) especificam o protocolo determinístico de fallback via `define_subagent` diante de `unknown component: tool ... not found in registry`, preservando `model: inherit`, janela limpa, limite `min(max-workers, workerSlotCap)` e registro obrigatório em **Desvios de Orquestração** — sem degradar para inline quando `define_subagent` estiver disponível | TC07, TC08, TC16 |
| Quando o host não suporta `define_subagent` nem resolve os agentes pré-declarados, o contrato distingue corretamente single-project (degradação controlada com registro em Desvios) de modo solução (`blocked` com handoff, preservando isolamento obrigatório) | TC09, TC16 |
| `agents/sdd-swift-specialist.md`, `agents/sdd-test-specialist.md` (+ espelhos) e `skills/work-unit/SKILL.md` exigem `-derivedDataPath` idêntico e explícito entre `build`/`build-for-testing` e `test-without-building`, proibindo reaproveitamento silencioso de DerivedData distinto | TC10, TC17 |
| O Passo 4.2 em `skills/feature-builder/SKILL.md` e os agentes Swift/Test incluem pré-checagem e tratamento explícito de bloqueios `LocalAuthentication Code=-4` e janelas sob shield em macOS, classificando `XCUITest` como `Soft-fail` ambiental sem mascarar casos não executados como `passed` | TC11, TC12, TC17 |
| **Integração `F01/F03/F04 → F08`:** a camada Antigravity, o fallback `define_subagent` e as regras Apple/Xcode integram-se aos 13 agentes/espelhos (F01), ao Batch Mode do `spec-builder` (F03) e à matriz de capacidades, `work-unit`, Passo 4.2 e especialistas Swift/Test do `feature-builder` (F04) sem quebrar Claude Code, Cursor, Copilot CLI ou OpenCode | TC13, TC14, TC15, TC16, TC17, TC18 |

---

## Casos de teste unitários

### TC01 — Perfis Antigravity dos 13 agentes sem ferramentas Claude Code
- **Alvo:** `sdd-builder/tests/test_packaging.py::test_antigravity_agents_have_no_claude_tools`
- **Tipo:** unit
- **Pré-condições:** Diretório `sdd-builder/antigravity-agents/` gerado com os 13 arquivos `sdd-*.md`.
- **Passos:** Listar os arquivos em `antigravity-agents/`, fazer parse do frontmatter YAML de cada arquivo e inspecionar chaves e valores declarados.
- **Resultado esperado:** Exatamente 13 arquivos presentes correspondendo aos 13 agentes canônicos; todos possuem `name`, `description`, `model: inherit`, `subagent: true` e `skills` válidos; nenhum arquivo declara a chave `tools:` nem contém os identificadores `Read`, `Glob`, `Grep`, `Write`, `Edit`, `Bash` ou `Task` no frontmatter; coordenadores declaram `mainAgent: true`.
- **Cobre:** Critério de aceitação 1 (F08).

### TC02 — Rejeição determinística de ferramenta Claude Code proibida em perfil Antigravity
- **Alvo:** `sdd-builder/tests/test_packaging.py::test_validator_rejects_forbidden_claude_tool_in_antigravity`
- **Tipo:** unit
- **Pré-condições:** Cópia temporária de fixture válida de `sdd-builder/` onde um arquivo em `antigravity-agents/` recebe artificialmente `tools: [Read, Bash]`.
- **Passos:** Executar `scripts/antigravity_packaging.py --check --json` apontando para a fixture temporária.
- **Resultado esperado:** Processo encerra com exit code `1`; saída JSON retorna `"status": "error"`, `forbidden_antigravity_tools_found >= 1` e erro estruturado com código `AGY001` identificando o arquivo infrator e o identificador proibido.
- **Cobre:** Critério de aceitação 1 (F08) e cenário negativo de registro incompatível.

### TC03 — Paridade byte-a-byte de corpos entre os 3 diretórios de agentes e detecção de drift
- **Alvo:** `sdd-builder/tests/test_packaging.py::test_agent_body_parity_and_drift_detection`
- **Tipo:** unit
- **Pré-condições:** Árvores `agents/`, `copilot-agents/` e `antigravity-agents/` presentes no repositório real, mais fixture temporária com alteração de 1 linha no corpo de um espelho e outra fixture com apenas 12 agentes.
- **Passos:** Comparar os corpos Markdown (após o segundo delimitador `---`) de todos os 13 agentes entre as três árvores no repositório real; depois executar o validador sobre as duas fixtures adulteradas.
- **Resultado esperado:** No repositório real, os 13 agentes possuem corpos idênticos byte-a-byte nas três árvores; na fixture com corpo alterado o validador falha com código `PKG005`; na fixture com agente ausente falha com código `PKG004`.
- **Cobre:** Critério de aceitação 1 (F08) e contrato F01 de paridade multi-host.

### TC04 — Sincronização de metadados entre manifests do plugin, marketplaces e OpenCode
- **Alvo:** `sdd-builder/tests/test_packaging.py::test_manifests_metadata_sync_and_drift_detection`
- **Tipo:** unit
- **Pré-condições:** Os 4 manifests do plugin (`.claude-plugin/plugin.json`, `.cursor-plugin/plugin.json`, `plugin.json`, `.antigravity-plugin/plugin.json`), os 4 manifests do marketplace e `opencode/package.json` presentes; fixture temporária com versão divergente em um manifest e outra com JSON malformado.
- **Passos:** Validar o repositório real e, em seguida, invocar o validador sobre as duas fixtures corrompidas.
- **Resultado esperado:** No repositório real, todos os arquivos fazem parse como JSON válido e possuem `name`, `version`, `description`, `keywords`, `author` e `license` sincronizados (e `.github/plugin/marketplace.json` preserva `"name": "arquiteto-movel-plugins"` enquanto os demais preservam `"markv-ai-plugins"`); fixture com drift falha com `PKG002`; fixture com JSON inválido falha com `PKG001`.
- **Cobre:** Critério de aceitação 2 (F08) e invariante F01.

### TC05 — Preservação estrita de schemas específicos de Claude Code, Cursor, Copilot CLI e Antigravity
- **Alvo:** `sdd-builder/tests/test_packaging.py::test_host_specific_manifest_and_frontmatter_rules`
- **Tipo:** unit
- **Pré-condições:** Repositório real e fixtures temporárias violando regras específicas de host (ex.: adição de `"agents"` em `.claude-plugin/plugin.json` ou `.antigravity-plugin/plugin.json`, ou `model:` em `copilot-agents/`).
- **Passos:** Inspecionar os manifests e frontmatters reais por host e rodar o validador contra as fixtures com violações.
- **Resultado esperado:** `.claude-plugin/plugin.json`, `.cursor-plugin/plugin.json` e `.antigravity-plugin/plugin.json` não declaram `agents` nem `skills`; `plugin.json` raiz declara `"agents": "copilot-agents/"` e `"skills": ["skills/"]`; `agents/*.md` mantém `model: inherit`, `tools:` e `skills:`; `copilot-agents/*.agent.md` mantém `tools` JSON minúsculas sem `model:` nem `skills:`; cada fixture violada falha com `PKG003` ou `PKG006`.
- **Cobre:** Critério de aceitação 2 (F08).

### TC06 — Capacidades `subagentToolRegistry` e `dynamicSubagentFallback` na matriz e schemas de execução
- **Alvo:** `sdd-builder/tests/test_contracts.py::test_model_selection_documents_tool_registry_capabilities`
- **Tipo:** unit
- **Pré-condições:** Arquivos `skills/feature-builder/references/model-selection.md`, `skills/feature-builder/references/wave-execution.md` e `skills/feature-builder/SKILL.md` atualizados.
- **Passos:** Verificar a Seção 2 (tabela de capacidades) e Seção 3 (Plano Inicial) de `model-selection.md`, o template de Relatório Final (Passo 10) de `feature-builder/SKILL.md` e os templates de `ledger.json` e `checkpoint.md` em `wave-execution.md`.
- **Resultado esperado:** Todos os artefatos documentam `subagentToolRegistry` e `dynamicSubagentFallback` com seus estados permitidos; `wave-execution.md` e o Passo 10 incluem o tipo de desvio `tool-registry-fallback` na enumeração oficial de `orchestration_deviations`.
- **Cobre:** Critério de aceitação 3 (F08).

### TC07 — Protocolo determinístico de fallback via `define_subagent` nos coordenadores e skills
- **Alvo:** `sdd-builder/tests/test_contracts.py::test_define_subagent_fallback_contract_in_skills_and_agents`
- **Tipo:** unit
- **Pré-condições:** Arquivos `skills/spec-builder/SKILL.md`, `skills/feature-builder/SKILL.md`, `skills/feature-builder/references/parallel-execution.md`, `agents/sdd-builder.md`, `agents/sdd-spec-builder.md`, `agents/sdd-feature-builder.md` e respectivos espelhos atualizados.
- **Passos:** Inspecionar cada arquivo quanto às cláusulas obrigatórias do gatilho e da execução do fallback dinâmico.
- **Resultado esperado:** Todos especificam o gatilho `unknown component: tool ... not found in registry`, o acionamento imediato via `define_subagent` com `EnableWriteTools` configurado por papel, preservação de `model: inherit` (ou override válido), janela limpa não bifurcada, limite `min(max-workers, workerSlotCap)` (ou `available_host_slots` no `spec-builder`), contrato completo `work-unit`/`spec-builder` e registro obrigatório em **Desvios de Orquestração**.
- **Cobre:** Critério de aceitação 4 (F08).

### TC08 — Proibição explícita de degradação inline quando `define_subagent` estiver disponível
- **Alvo:** `sdd-builder/tests/test_contracts.py::test_define_subagent_forbids_inline_when_available`
- **Tipo:** unit
- **Pré-condições:** Documentos contratuais de `spec-builder`, `feature-builder`, `parallel-execution.md` e `sdd-builder` atualizados.
- **Passos:** Verificar a presença da regra negativa que bloqueia a degradação para execução inline e a perda de paralelismo quando `define_subagent` estiver disponível no harness.
- **Resultado esperado:** Cada documento declara explicitamente que o orquestrador não deve cair para execução inline diante de erro de registro de ferramentas quando `define_subagent` existir, exigindo o registro `tool-registry-fallback` em vez de silenciar o erro.
- **Cobre:** Critério de aceitação 4 (F08) e cenário de tratamento de erro 1.

### TC09 — Distinção entre single-project e modo solução na ausência de `define_subagent`
- **Alvo:** `sdd-builder/tests/test_contracts.py::test_fallback_distinguishes_single_project_and_solution_mode`
- **Tipo:** unit
- **Pré-condições:** Documentos `skills/spec-builder/SKILL.md`, `skills/feature-builder/SKILL.md`, `skills/feature-builder/references/parallel-execution.md`, `agents/sdd-builder.md`, `agents/sdd-solution-builder.md` e espelhos atualizados.
- **Passos:** Verificar as cláusulas aplicáveis quando o host falha na resolução de ferramentas dos agentes pré-declarados e não possui `define_subagent`.
- **Resultado esperado:** O contrato estabelece degradação sequencial/inline controlada com registro em **Desvios de Orquestração** apenas para single-project, e exige obrigatoriamente retorno `blocked` com handoff estruturado em `mode=solution` (proibindo execução inline no chat da solução).
- **Cobre:** Critério de aceitação 5 (F08) e cenário de tratamento de erro 2.

### TC10 — Exigência de `-derivedDataPath` idêntico e aborto em divergência no Xcode
- **Alvo:** `sdd-builder/tests/test_contracts.py::test_xcode_derived_data_path_contract`
- **Tipo:** unit
- **Pré-condições:** `agents/sdd-swift-specialist.md`, `agents/sdd-test-specialist.md` (e espelhos nas 3 árvores) e `skills/work-unit/SKILL.md` atualizados.
- **Passos:** Inspecionar as regras de build/teste Xcode em cada documento.
- **Resultado esperado:** Todos exigem `-derivedDataPath` explícito e idêntico compartilhado entre `build`/`build-for-testing` e `test-without-building`, proíbem `test-without-building` sem confirmação de que o build mais recente escreveu naquele mesmo caminho, e determinam abortar `test-without-building` para rodar `build-for-testing` ou `test` completo no `-derivedDataPath` canônico em caso de divergência.
- **Cobre:** Critério de aceitação 6 (F08) e cenário de tratamento de erro 3.

### TC11 — Pré-checagem macOS no Passo 4.2 para `LocalAuthentication Code=-4` e `elementWindow < shield`
- **Alvo:** `sdd-builder/tests/test_contracts.py::test_macos_local_authentication_preflight_in_step_4_2`
- **Tipo:** unit
- **Pré-condições:** `skills/feature-builder/SKILL.md` (Passo 4.2), `agents/sdd-swift-specialist.md` e `agents/sdd-test-specialist.md` (+ espelhos) atualizados.
- **Passos:** Inspecionar a seção do Passo 4.2 e as seções de validação/diagnóstico macOS nos agentes Swift e Test.
- **Resultado esperado:** O Passo 4.2 e os agentes incluem pré-checagem de sessão gráfica macOS desbloqueada, reconhecem explicitamente `com.apple.LocalAuthentication Code=-4` (`"System authentication is running."`) e `elementWindow < shield`, classificam `XCUITest` como `Soft-fail` ambiental conhecido no Plano Inicial e `ledger.json`, e garantem continuidade integral das suítes unitárias e de integração (`Swift Testing` / `XCTest`).
- **Cobre:** Critério de aceitação 7 (F08).

### TC12 — Proibição de mascarar casos `XCUITest` bloqueados como `passed` e exigência de comando reproduzível
- **Alvo:** `sdd-builder/tests/test_contracts.py::test_macos_soft_fail_forbids_masking_e2e_as_passed`
- **Tipo:** unit
- **Pré-condições:** `skills/feature-builder/SKILL.md`, `skills/work-unit/SKILL.md`, `agents/sdd-swift-specialist.md` e `agents/sdd-test-specialist.md` (+ espelhos) atualizados.
- **Passos:** Verificar as cláusulas negativas de reporte para `XCUITest` afetado por bloqueio `LocalAuthentication Code=-4` ou shield.
- **Resultado esperado:** Os contratos proíbem explicitamente marcar casos E2E não executados como `passed` ou critérios de aceite dependentes como `✓`, e exigem a inclusão de um comando reproduzível (`xcodebuild` com `-derivedDataPath` e `-resultBundlePath`) para execução posterior em sessão gráfica desbloqueada.
- **Cobre:** Critério de aceitação 7 (F08) e cenário de tratamento de erro 4.

---

## Casos de teste de integração

### TC13 — Sincronização e exportação do bundle Antigravity a partir das fontes canônicas (F01 → F08)
- **Alvo:** `scripts/antigravity_packaging.py` → `agents/` + `.antigravity-plugin/plugin.json` + `skills/` → diretório de bundle exportado (`test_packaging.py::test_sync_agents_and_export_bundle_integration`)
- **Tipo:** integration
- **Pré-condições:** Fontes canônicas `agents/sdd-*.md`, `.antigravity-plugin/plugin.json` e `skills/` válidas no repositório.
- **Passos:** Executar `--export-bundle <tmp_dir>` para gerar o bundle Antigravity completo e validar a estrutura resultante em disco.
- **Resultado esperado:** O diretório exportado contém `plugin.json` idêntico a `.antigravity-plugin/plugin.json` (sem `agents`/`skills` Copilot), `agents/` com exatamente 13 arquivos `sdd-*.md` livres de ferramentas Claude Code e com corpos idênticos aos canônicos, `skills/` com todas as 6 skills compartilhadas (`solution-builder`, `prd-builder`, `spec-builder`, `feature-builder`, `work-unit`, `progress-tracker`) e `README.md`.
- **Cobre:** Critério de aceitação 1 e integração `F01/F03/F04 → F08`.

### TC14 — Zero regressão nos validadores de Claude Code, Cursor e Copilot CLI (F01 → F08)
- **Alvo:** `sdd-builder/tests/test_packaging.py` + `scripts/antigravity_packaging.py --check` sobre o repositório real `markv-ai-plugins`
- **Tipo:** integration
- **Pré-condições:** Todas as alterações da F08 aplicadas em `sdd-builder/` e manifests sincronizados.
- **Passos:** Executar `python3 -m unittest discover -s sdd-builder/tests -v` e `python3 sdd-builder/scripts/antigravity_packaging.py --check --json`.
- **Resultado esperado:** Exit code `0` em ambos os comandos; 100% dos testes aprovados; saída JSON confirma 4 manifests do plugin, 4 manifests do marketplace, `opencode_package: true`, 13 agentes sincronizados e `forbidden_antigravity_tools_found: 0`.
- **Cobre:** Critério de aceitação 2 e integração `F01/F03/F04 → F08`.

### TC15 — Zero regressão no build e suíte de testes do adaptador OpenCode 2.2.6 (F01/F04 → F07/F08)
- **Alvo:** `sdd-builder/opencode/` (`scripts/build.mjs`, `tests/install.test.mjs`, `tests/runtime.test.mjs`)
- **Tipo:** integration
- **Pré-condições:** Node.js 22+ e dependências instaladas em `sdd-builder/opencode/node_modules`; agentes e skills atualizados pela F08.
- **Passos:** Executar `cd sdd-builder/opencode && npm run check && npm test`.
- **Resultado esperado:** Verificação TypeScript (`tsc --noEmit`), build dos 13 agentes/7 recursos de skill em `dist/assets/` e 100% dos testes em `install.test.mjs` e `runtime.test.mjs` encerram com exit code `0`, confirmando que os corpos atualizados em `agents/sdd-*.md` foram incorporados sem quebrar o adaptador OpenCode.
- **Cobre:** Critério de aceitação 2 e integração `F01/F03/F04 → F08`.

### TC16 — Coerência ponta a ponta do protocolo `define_subagent` entre F01, F03 e F04
- **Alvo:** `sdd-builder/tests/test_contracts.py::test_cross_feature_integration_f01_f03_f04_f08` (bloco de orquestração)
- **Tipo:** integration
- **Pré-condições:** Skills `spec-builder`, `feature-builder` (incluindo `model-selection.md`, `parallel-execution.md`, `wave-execution.md`), `sdd-builder`, `sdd-solution-builder`, `sdd-spec-builder`, `sdd-feature-builder` (nas 3 árvores) e `README.md` atualizados.
- **Passos:** Validar referências cruzadas de nomes de capacidades (`subagentToolRegistry`, `dynamicSubagentFallback`), tipo de desvio (`tool-registry-fallback`), mapeamento de `EnableWriteTools` e paridade entre as três árvores de agentes.
- **Resultado esperado:** Nenhuma divergência terminológica entre `spec-builder` (F03), `feature-builder` (F04), `README.md` e os espelhos dos agentes coordenadores nas três árvores (F01); documentação explica a instalação Antigravity e o fallback oficial.
- **Cobre:** Critérios de aceitação 3, 4, 5 e integração `F01/F03/F04 → F08`.

### TC17 — Coerência ponta a ponta das salvaguardas Apple/Xcode entre `feature-builder`, `work-unit` e especialistas Swift/Test
- **Alvo:** `sdd-builder/tests/test_contracts.py::test_cross_feature_integration_f01_f03_f04_f08` (bloco Apple/Xcode)
- **Tipo:** integration
- **Pré-condições:** `skills/feature-builder/SKILL.md`, `skills/work-unit/SKILL.md`, `sdd-swift-specialist` e `sdd-test-specialist` (nas 3 árvores) atualizados.
- **Passos:** Verificar consistência mútua entre a pré-checagem do Passo 4.2, os campos do Pacote Autocontido (`derived_data_path`), as instruções de `xcodebuild` dos dois especialistas e a paridade byte-a-byte entre `agents/`, `copilot-agents/` e `antigravity-agents/`.
- **Resultado esperado:** Todos os documentos referenciam de forma consistente `-derivedDataPath`, `LocalAuthentication Code=-4`, `elementWindow < shield` e classificação `Soft-fail` ambiental sem mascarar E2E como `passed`, com paridade integral nas três árvores de agentes.
- **Cobre:** Critérios de aceitação 6, 7 e integração `F01/F03/F04 → F08`.

---

## Casos de teste E2E (CLI)

### TC18 — Jornada completa de empacotamento, idempotência e proteção contra sobrescrita no Antigravity CLI
- **Alvo:** Fluxo completo do mantenedor/usuário com `scripts/antigravity_packaging.py` (`test_packaging.py::test_cli_packaging_end_to_end_and_idempotency`)
- **Tipo:** e2e
- **Pré-condições:** Cópia temporária isolada de `sdd-builder/` + manifests do marketplace simulando o fluxo real de manutenção e exportação para `~/.gemini/config/plugins/sdd-builder-plugin/`.
- **Passos:** (1) Executar `--sync-agents` duas vezes consecutivas e comparar hashes dos 13 arquivos gerados; (2) executar `--check --json`; (3) executar `--export-bundle <dest>`; (4) reexecutar `--export-bundle <dest>` sem `--force`; (5) reexecutar `--export-bundle <dest> --force`.
- **Resultado esperado:** Passo 1 produz hashes 100% idênticos nas duas execuções (idempotência); Passo 2 retorna exit code `0` com `"status": "ok"`; Passo 3 cria bundle completo e válido; Passo 4 aborta com exit code `2` e código `AGY002` protegendo o destino existente; Passo 5 atualiza o bundle com sucesso (exit code `0`) preservando a integridade dos 13 agentes sem ferramentas Claude Code.
- **Cobre:** Critério de aceitação 1 e integração `F01/F03/F04 → F08`.

---

## Fora do escopo automatizado

- **Invocação real de subagentes com LLM no runtime do Antigravity CLI:** requer sessão ativa conectada ao Language Server do Antigravity e consumo de cota/LLM; é verificada manualmente ao instalar o bundle exportado em `~/.gemini/config/plugins/sdd-builder-plugin/` e executar um fluxo real de `spec-builder` / `feature-builder`.
- **Disparo real de `XCUITest` sob sessão gráfica macOS bloqueada (`LocalAuthentication Code=-4` / `elementWindow < shield`):** depende de estado físico de tela bloqueada e do WindowServer do macOS, não reprodutível em CI headless; a cobertura automatizada valida o contrato e os padrões de detecção nos agentes e skills, enquanto a execução de `xcodebuild` real fica restrita a projetos macOS alvo com Xcode instalado.
