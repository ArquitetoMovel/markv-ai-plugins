# Execução por unidades independentes

Referência canônica de agendamento do `feature-builder`. Leia ao preparar cada fase.
O contrato enviado aos workers está na skill [work-unit](../../work-unit/SKILL.md).

## Precedência no modo solução

Com `mode=solution`, leia [solution-builder](../../solution-builder/SKILL.md). O teto é
global: janelas de PRD/SPEC/feature/integração e workers internos compartilham os slots,
sem multiplicar `max-workers` por feature. Reserve espaço para filhos antes de abrir
coordenadores. `workerSlotsGranted` limita o lote interno. Sem delegação aninhada, a
janela `feature-plan` retorna unidades e termina; o root despacha workers diretamente,
converge e usa outra janela `feature-review`. Sem contexto isolado — ou diante de incompatibilidade de registro/ferramentas (Modo A `incompatível-claude-tools` ou Modo B `silent-tool-starvation`) com `dynamicSubagentFallback = indisponível`, ou quando `readOnlyShellCapability = indisponível` impedir a execução shell isolada — interrompa imediatamente e persista handoff `blocked` para nova sessão isolada; não aplique o fallback inline descrito abaixo para single-project.

Etapas mutáveis no mesmo `gitRoot` usam uma concessão exclusiva; workers da mesma fase
compartilham seu token. Publicação das réplicas também reserva o Git e aguarda writers
terminarem. Roadmap e `docs/solutions/` só são escritos pelo root. O quadro persistível
de unidades/propostas fica no estado global, não em documentos de planejamento locais.

## Opções da invocação

São instruções interpretadas pela skill, não flags de um executável nem configurações
globais do host. Valem só para a execução atual, inclusive retries e verificação final.

| Opção | Padrão | Semântica |
| --- | --- | --- |
| `execution=parallel` ou `execution=sequential` | `parallel` | Paralelo somente entre unidades elegíveis da mesma fase; sequencial mantém um worker ativo por vez. |
| `max-workers=N` | `3` | Inteiro positivo. Limita apenas **workers simultaneamente ativos** (slots de concorrência), não o total de workers criados na execução. Teto efetivo: `min(N, workerSlotCap)`. |
| `--model-plan` | desativado | Flag **opt-in** que ativa o planejamento interativo de modelo e esforço de raciocínio (`reasoning`) por harness antes de iniciar `spec`, editar arquivos ou marcar `in-progress` (conforme [Seleção de modelos](model-selection.md)). Sem a flag, valide overrides e preferências sem abrir o seletor. Sem escolhas, prossiga com `implementation-model=inherit`, `test-model=inherit` e `reasoning=inherit`, sem perguntas ou bloqueio. |
| `implementation-model=inherit\|<ID>` | `inherit` | Modelo do grupo de programação (`implementation`, `integration`, e `spec` no `orchestrator-builder` quando `spec-model` não for informado), inclusive correções. |
| `test-model=inherit\|<ID>` | `inherit` | Modelo do grupo de testes (`test-authoring`, `test-execution` e `diagnostic`), inclusive validações finais. |
| `all-models=inherit\|<ID>` | `inherit` | Atalho de grupo para aplicar o mesmo modelo a todos os 6 papéis canônicos sem override mais específico. |
| `implementation-reasoning=inherit\|<nível>` | `inherit` | Esforço de raciocínio (`reasoning`) do grupo de programação (`implementation`, `integration`, e `spec` no `orchestrator-builder` quando `spec-reasoning` não for informado). |
| `test-reasoning=inherit\|<nível>` | `inherit` | Esforço de raciocínio (`reasoning`) do grupo de testes (`test-authoring`, `test-execution` e `diagnostic`). |
| `reasoning=inherit\|<nível>` | `inherit` | Esforço de raciocínio (`reasoning`) de grupo para todos os 6 papéis canônicos sem override mais específico. |
| `spec-model=inherit\|<ID>` / `spec-reasoning=inherit\|<nível>` | `inherit` | Overrides individuais de modelo e `reasoning` exclusivos do papel `spec` (`spec-worker`). |
| `integration-model=inherit\|<ID>` / `integration-reasoning=inherit\|<nível>` | `inherit` | Overrides individuais de modelo e `reasoning` exclusivos do papel `integration`. |
| `test-authoring-model=inherit\|<ID>` / `test-authoring-reasoning=inherit\|<nível>` | `inherit` | Overrides individuais de modelo e `reasoning` exclusivos do papel `test-authoring`. |
| `test-execution-model=inherit\|<ID>` / `test-execution-reasoning=inherit\|<nível>` | `inherit` | Overrides individuais de modelo e `reasoning` exclusivos do papel `test-execution`. |
| `diagnostic-model=inherit\|<ID>` / `diagnostic-reasoning=inherit\|<nível>` | `inherit` | Overrides individuais de modelo e `reasoning` exclusivos do papel `diagnostic`. |
| `worktrees=auto\|on\|off` | `auto` | Em modo onda/multi-feature (projeto único), usa worktrees por feature automaticamente quando disponíveis (`off` desativa e serializa features). |
| `save-run-report` ou `save-run-report=<caminho>` | desativado | Exportação opt-in (Camada 2) do resumo sanitizado da execução para `docs/sdd-runs/` ou caminho informado. |

**Precedência determinística por papel** — resolva modelo e `reasoning` independentemente.
Para cada campo, use o primeiro valor aplicável, inclusive `inherit` explícito.
`spec` integra o grupo de programação somente no pipeline contínuo.

1. **Papel individual** explícito na invocação atual (`spec-model`/`spec-reasoning`, `integration-model`/`integration-reasoning`, `test-authoring-model`/`test-authoring-reasoning`, `test-execution-model`/`test-execution-reasoning`, `diagnostic-model`/`diagnostic-reasoning`) → `origin: "explicit"`.
2. **Grupo específico** explícito na invocação atual (`implementation-model`, `test-model`, `implementation-reasoning`, `test-reasoning`) → `origin: "explicit"`.
3. Override **global** (`all-models`, `reasoning`) → `origin: "explicit"`.
4. Escolha confirmada no fluxo interativo `--model-plan` da execução atual → `origin: "explicit"`.
5. **Preferência já aceita** no escopo da execução/projeto/solução → `origin: "preference"`.
6. Padrão **`inherit`** para cada campo sem escolha aplicável → `origin: "default"`.

Um override explícito altera **exclusivamente** o campo e os papéis do seu escopo. Papéis sem escolha aplicável permanecem em `inherit` (`origin: "default"`), sem exigir override nos demais papéis. **Nenhum override de papel/grupo nem `--model-plan` altera o modelo ou o esforço de raciocínio do orquestrador principal.**

Aceite equivalentes como `modo paralelo`, `sem paralelismo`, `no máximo 2 agentes`
e preferências por nome de modelo ou nível de `reasoning` para qualquer papel ou grupo. Resolva nomes/IDs no harness atual conforme [Seleção de modelos](model-selection.md).
`max-workers=1` serializa sem eliminar os contextos separados. Restrições explícitas
de não delegar/paralelizar prevalecem; em sequencial, o teto efetivo de workers é 1.

Opções inválidas/contraditórias de execução mantêm o padrão da opção afetada e são
registradas em Overrides ignored. Escolhas de **modelo** ou **`reasoning`** inválidas, incompatíveis ou ambíguas voltam
à resolução com o usuário, salvo fallback autorizado; **nunca substitua overrides incompatíveis
por `inherit` em silêncio**.

## Capacidade do host e seleção efetiva do modelo

Antes de iniciar a implementação, siga [Plano de execução e escolha de modelos por
harness](model-selection.md): identifique o harness ativo (entre os 6 harnesses executores
suportados) e suas capacidades reais (`harnessToolProfile`, `readOnlyShellCapability`,
`subagentToolRegistry`, `dynamicSubagentFallback`, `workerSlotCap`, `cleanContextParam`,
`contextTelemetry` e `sessionRollover`), apresente o plano e aplique
`inherit` aos campos sem escolha aplicável. Sem `--model-plan`, consulte o catálogo apenas
quando necessário e prossiga sem confirmação se as escolhas forem válidas. Incompatibilidades
sem fallback autorizado bloqueiam implementação e `in-progress` mesmo sem a flag.

Aplique o par `(modelo, reasoning)` resolvido para cada um dos 6 papéis canônicos (`spec`,
`implementation`, `integration`, `test-authoring`, `test-execution` e `diagnostic`) usando a
ferramenta nativa de delegação e seu **mecanismo real** de seleção (parâmetro por chamada ou
perfil real validado). Perfis herdam o modelo; não há modelo de provedor fixo em agente algum.
Origem (`default`, `preference` ou `explicit`), solicitado, resolvido e efetivo são
registrados separadamente tanto para modelo (`model_origin`, `model_requested`, `model_resolved`,
`model_effective`) quanto para esforço de raciocínio (`reasoning_origin`, `reasoning_requested`,
`reasoning_resolved`, `reasoning_effective`).

**Validação estrita contra o mecanismo real do harness e códigos de bloqueio (`MP001`–`MP005`):**

- **Zero simulação textual:** é **terminantemente proibido** simular troca de modelo ou controle de esforço de raciocínio (`reasoning`) escrevendo instruções no texto do prompt do worker. Somente o mecanismo nativo real do harness comprova aplicação.
- **Proibição de substituição silenciosa:** diante de qualquer modelo ou `reasoning` incompatível com o mecanismo real do host, **nunca** substitua silenciosamente por `inherit`, por timeout nem por opção preselecionada; um valor indisponível exige alternativa aceita, salvo fallback já autorizado pelo usuário.
- **`MP001` — `--model-plan` em execução não interativa / CI / batch / headless:** retorne **bloqueio imediato e claro**, sem entrar em espera indefinida, sem criar/editar arquivos e sem mutar `docs/prd_map_progress.json` (`status` ou `specPath`). Liste o harness detectado, as opções descobertas (com a fonte de descoberta, quando disponíveis) e exemplos prontos de overrides explícitos por papel/grupo (`implementation-model`, `test-model`, `spec-model`, `integration-model`, `test-authoring-model`, `test-execution-model`, `diagnostic-model`, `reasoning`, `implementation-reasoning`, `test-reasoning`, `*-reasoning`) para reexecução não interativa.
- **`MP002` — Modelo incompatível com o mecanismo real do harness:** bloqueie imediatamente o despacho afetado (sem editar arquivos nem marcar `in-progress`), informando o papel afetado, o valor solicitado (`model_requested`), o motivo objetivo da incompatibilidade e as alternativas reais suportadas pelo harness.
- **`MP003` — Nível de `reasoning` incompatível com o catálogo/mecanismo real do harness:** bloqueie imediatamente o despacho afetado (sem editar arquivos nem marcar `in-progress`), informando o papel afetado, o nível solicitado (`reasoning_requested`), o motivo objetivo da incompatibilidade e os níveis reais suportados pelo harness (zero simulação textual).
- **`MP004` — Harness sem controle nativo de `reasoning` por chamada/perfil:** informe explicitamente a limitação no planejamento, registre `reasoning_effective: "não suportado pelo host"` e, quando o usuário tiver solicitado um nível explícito de `reasoning` diferente de `inherit`, bloqueie o despacho afetado até confirmação explícita de prosseguir sem controle nativo de `reasoning` ou ajuste para `inherit`.
- **`MP005` — Catálogo exclusivamente informativo (Níveis 1 e 2 indisponíveis):** exiba a matriz de referência marcada explicitamente como informativa (sem presumir acesso da conta) e bloqueie qualquer override explícito não verificável contra o mecanismo real do harness até confirmação ou ajuste pelo usuário.
  A confirmação não comprova acesso da conta nem dispensa a validação real. Se a escolha continuar não verificável, mantenha o despacho bloqueado.

Se `sdd-builder` já estiver coordenando a sessão e o host impedir delegação aninhada,
ele aplica `feature-builder` na sessão atual e despacha os workers diretamente. Há um
único orquestrador da etapa 3. Se a restrição só for descoberta dentro de um subagente,
reavalie com o usuário a execução inline e a herança de modelo quando diferirem do plano
aceito; não abra outra árvore de agentes nem dispense testes.

## Protocolo Oficial de Fallback via `define_subagent`

Quando um host rejeita explicitamente ferramentas declaradas em um agente pré-declarado do plugin ou instancia o agente sem as ferramentas mínimas exigidas pelo papel, aplique o protocolo determinístico de resolução e override por harness abaixo em vez de degradar silenciosamente para execução inline.

### Detecção de Incompatibilidades em Runtime (Modo A e Modo B)

- **Modo A — Rejeição explícita no registro (`subagentToolRegistry = incompatível-claude-tools`):** erro retornado pelo host ao instanciar um agente pré-declarado do plugin, contendo o padrão literal `unknown component: tool "<Nome>" not found in registry` (por exemplo, ferramentas Claude Code `Read`, `Glob`, `Grep`, `Write`, `Edit`, `Bash`, `Task` em harnesses como Antigravity CLI, ou variante equivalente de ferramenta desconhecida). Classificado como desvio `tool-registry-fallback` com `actionability: "user-action"` e `requeue_opportunity` contendo o comando executável completo de atualização do bundle.
- **Modo B — Ausência silenciosa de ferramentas requeridas pelo papel (`subagentToolRegistry = silent-tool-starvation`):** o agente pré-declarado é instanciado sem erro explícito de registro, porém **sem as ferramentas mínimas exigidas pelo papel** (por exemplo, agente em `antigravity-agents/sdd-*.md` sem campo `tools:` carregado no Antigravity CLI apenas com `read_file`, sem `write_file`, `edit_file` ou `run_command`).
  - **Sinais de detecção:** (1) pré-voo de capacidades/introspecção do harness identificando que agentes pré-declarados não recebem ferramentas de escrita ou shell, ou (2) primeiro retorno do worker reportando `blocked` por ausência de ferramenta necessária ao papel (ex.: impossibilidade de escrever arquivo em `spec-worker`, `implementation`, `integration` ou `test-authoring`, ou de executar comandos CLI em `test-execution` ou `diagnostic` com shell).
  - **Ação determinística:** abortar a tentativa incompleta e recriar imediatamente o worker via `define_subagent` (ou mecanismo equivalente de override por harness) usando o perfil exato da tabela canônica abaixo, **sem degradar para execução inline** quando `dynamicSubagentFallback` estiver disponível, registrando `tool-registry-fallback` com `unit_id`, `actionability` (`"harness-limitation"` quando estrutural do carregamento de agentes pré-declarados do host, ou `"user-action"` quando resolúvel por atualização do bundle), `reason` descrevendo a ausência silenciosa detectada e `requeue_opportunity`.

### Matriz de Decisão (`subagentToolRegistry` × `dynamicSubagentFallback` × `readOnlyShellCapability`)

| `subagentToolRegistry` | `dynamicSubagentFallback` | `readOnlyShellCapability` | Contexto | Ação obrigatória |
| --- | --- | --- | --- | --- |
| `nativo-compatível` | qualquer | `desacoplado` (ou unidade sem shell) | single-project ou `mode=solution` | Invocar normalmente o agente pré-declarado do plugin. |
| `incompatível-claude-tools` (Modo A: erro `unknown component: tool "<Nome>" not found in registry`) ou `silent-tool-starvation` (Modo B: ausência silenciosa de ferramentas do papel) | `disponível (define_subagent)` ou override nativo do harness | `desacoplado` (ou unidade sem shell) | single-project ou `mode=solution` | Abortar a tentativa incompleta e acionar imediatamente `define_subagent` (ou override por harness) com o worker sem colisão da tabela canônica abaixo, preservando paralelismo, `model: inherit` (ou override válido), janela limpa e reciclagem de slots. Registrar `tool-registry-fallback` (`unit_id`, `actionability`, `reason`, `requeue_opportunity`) em **Desvios de Orquestração** (`ledger.json`, `checkpoint.md` e Relatório Final). **NÃO** degradar para inline. |
| qualquer (`nativo-compatível`, Modo A ou Modo B) em unidade shell imutável (`write_files: []`: `test-runner-worker` ou `diagnostic-shell-worker`) | `disponível (define_subagent)` ou override nativo do harness | `acoplado-a-write-tools` | single-project ou `mode=solution` | Instanciar `test-runner-worker` ou `diagnostic-shell-worker` com `EnableWriteTools: true` sob contrato explícito `write_files: []`, executar obrigatoriamente o **Protocolo de Auditoria Pré/Pós-Unidade do Working Tree** abaixo e registrar `readonly-shell-elevation` (`unit_id`, `actionability: "harness-limitation"`). Se também houve fallback de Modo A/Modo B, registrar separadamente `tool-registry-fallback`. **NÃO** degradar para inline. |
| `incompatível-claude-tools` (Modo A) ou `silent-tool-starvation` (Modo B) com `dynamicSubagentFallback = indisponível`; **OU** unidade shell com `readOnlyShellCapability = indisponível` | `indisponível` (ou shell indisponível) | qualquer / `indisponível` | **single-project** | Aplicar degradação sequencial/inline controlada com ciência das restrições, registrando em **Desvios de Orquestração** os desvios correspondentes com `unit_id` e `actionability` (`tool-registry-fallback` + `inline-unit`, ou `readonly-shell-elevation` + `inline-unit` quando `readOnlyShellCapability = indisponível`), preservando validação final (Passo 8), critérios de aceite e protocolo do roadmap (Passo 9). |
| `incompatível-claude-tools` (Modo A) ou `silent-tool-starvation` (Modo B) com `dynamicSubagentFallback = indisponível`; **OU** unidade shell com `readOnlyShellCapability = indisponível` | `indisponível` (ou shell indisponível) | qualquer / `indisponível` | **`mode=solution`** | Interromper imediatamente **sem executar inline** no chat da solução e retornar `blocked` com handoff estruturado para nova sessão isolada externa (preservando o isolamento obrigatório). |

### Mapeamento Padronizado de Workers Dinâmicos (`define_subagent`) — Tabela Canônica Sem Colisão

Cada categoria de papel possui um identificador único e imutável no registro dinâmico do host (zero colisões de nome entre escrita, leitura pura e execução shell):

| Categoria | Papel / Etapa | Nome do Worker Dinâmico | `write_files` | `EnableWriteTools` | Contrato, Guarda e Desvio Obrigatório |
| --- | --- | --- | --- | --- | --- |
| **Escritor** | Etapa 2 Batch / Pipeline (`spec-worker`) | `spec-builder-worker` | `docs/<ID>-<kebab>/{spec,plan,tests}.md` | `true` | Steps 1–6 de `spec-builder`, Auto-Accept Policy, proibido editar `docs/prd_map_progress.json` ou commitar, retorno compacto e teto `min(max-workers, available_host_slots)`. |
| **Escritor** | Implementação / Integração por Stack (`implementation` / `integration`) | `<stack>-specialist-worker` | Lista concreta de arquivos da unidade | `true` | Contrato completo `work-unit`, convenções da stack detectada e escrita estritamente limitada a `write_files`; `integration` em janela exclusiva. |
| **Escritor** | Autoria de Testes (`test-authoring`) | `test-author-worker` | Lista concreta de arquivos de teste | `true` | Exclusivo para autoria (`status: pending`), contrato completo `work-unit`, convenções de teste da stack e escrita estritamente limitada a `write_files`; nunca colide com `test-runner-worker`. |
| **Leitura Pura** | Revisão Pré-Voo (PRD / Spec Gap Analysis) | `prd-reviewer-worker` | `[]` | `false` | Auditoria somente leitura de PRD/specs contra o código, sem shell necessário, retorno estruturado compacto com evidências `arquivo:linha`. |
| **Leitura Pura** | Diagnóstico somente leitura (`diagnostic` sem comandos shell) | `diagnostic-readonly-worker` | `[]` | `false` | Contrato completo `work-unit`, inspeção pura de arquivos, bundles e logs em disco sem escrita nem shell e retorno compacto. |
| **Execução Shell Imutável** | Execução de Testes (`test-execution`) | `test-runner-worker` | `[]` | `false` se `readOnlyShellCapability = desacoplado`; `true` se `acoplado-a-write-tools` | Exclusivo para execução; contrato completo `work-unit`, gravação de logs/bundles apenas no diretório de artefatos da Camada 1 (`<git-common-dir>/sdd-runs/<run-id>/artifacts/`), parse obrigatório de bundles estruturados e retorno compacto com `tested_commit` SHA. Sob `acoplado-a-write-tools`, **exige** auditoria pré/pós-unidade do working tree + desvio `readonly-shell-elevation` (`actionability: "harness-limitation"`). |
| **Execução Shell Imutável** | Diagnóstico com comandos shell (`diagnostic` CLI / Passo 4.2) | `diagnostic-shell-worker` | `[]` | `false` se `readOnlyShellCapability = desacoplado`; `true` se `acoplado-a-write-tools` | Exclusivo para sondagens e comandos CLI (ex.: pré-checagem Passo 4.2); contrato completo `work-unit`, gravação de logs/artefatos apenas na Camada 1. Sob `acoplado-a-write-tools`, **exige** auditoria pré/pós-unidade do working tree + desvio `readonly-shell-elevation` (`actionability: "harness-limitation"`). |

### Protocolo de Auditoria Pré/Pós-Unidade do Working Tree (`readOnlyShellCapability = acoplado-a-write-tools`)

Obrigatório em **100% das unidades** com `write_files: []` despachadas com `EnableWriteTools: true` (`test-runner-worker` e `diagnostic-shell-worker`):

1. **Snapshot Pré-Unidade (imediatamente antes do despacho):** o orquestrador executa no `worktree_path`/`project_root`:
   - Captura a saída bruta de `git status --porcelain=v1` (incluindo arquivos untracked).
   - Captura checksum SHA-256 (ou par `mtime` + `size` + SHA-256 / checksum/stat) para todos os arquivos modificados/untracked preexistentes no working tree (e, quando necessário, para arquivos críticos do escopo), armazenando o snapshot em memória ou em `<git-common-dir>/sdd-runs/<run-id>/artifacts/<unit_id>-audit.json`.
   - **Exclusão da Camada 1:** o diretório externo de artefatos (`<git-common-dir>/sdd-runs/<run-id>/artifacts/`) reside fora do working tree rastreado pelo Git e é o único destino autorizado para gravação de logs/bundles pelo worker — logo não entra na comparação do working tree e não produz falsos positivos.
2. **Execução da Unidade:** o worker executa estritamente sob o contrato `write_files: []`, gravando logs/bundles exclusivamente em `<git-common-dir>/sdd-runs/<run-id>/artifacts/`.
3. **Snapshot Pós-Unidade e Verificação (imediatamente após o retorno):** o orquestrador recaptura `git status --porcelain=v1` e os mesmos checksums/stats no working tree e calcula a diferença contra o snapshot pré-unidade.
4. **Decisão Determinística:**
   - **Zero divergências:** registra `readonly-shell-elevation` (`unit_id`, `actionability: "harness-limitation"`) em **Desvios de Orquestração** (`ledger.json`, `checkpoint.md` e Relatório Final) e aceita o retorno do worker normalmente.
   - **Qualquer arquivo criado, modificado ou removido no working tree:**
     - **Invalida imediatamente a unidade como `failed`** (independentemente de o worker ter reportado `completed` ou testes aprovados);
     - Registra a lista exata de caminhos violadores e o desvio `readonly-shell-elevation` (`unit_id`, `actionability: "harness-limitation"`) no `ledger.json`;
     - **Bloqueia a aprovação da fase** (e a transição para `done`) até que o working tree seja reconciliado de forma segura (preservando diffs preexistentes — **nunca** `git reset --hard` cego) e a unidade seja reexecutada com integridade comprovada.

### Invariantes, Proibição de Degradação Inline e Registro Obrigatório

1. **Invariantes preservadas:** todo worker criado por `define_subagent` (ou override por harness) DEVE preservar `model: inherit` (ou override válido conforme `model-selection.md`), janela limpa não bifurcada (`cleanContextParam`), reciclagem de slot por unidade (aposentar ao concluir; nunca reutilizar entre features ou entre papéis), teto efetivo `min(max-workers, workerSlotCap)` (ou `min(max-workers, available_host_slots)` no `spec-builder`) e o contrato integral da skill (`work-unit` ou `spec-builder`), mantendo a proibição de stage/commit e de edição de `docs/prd_map_progress.json` por workers.
2. **Proibição negativa explícita:** quando `define_subagent` (ou primitiva dinâmica equivalente) estiver disponível (`dynamicSubagentFallback = disponível (define_subagent)`), é **terminantemente proibido** cair ou degradar para execução inline no orquestrador diante de Modo A (`incompatível-claude-tools`), Modo B (`silent-tool-starvation`) ou `readOnlyShellCapability = acoplado-a-write-tools`, bem como silenciar o erro ou abrir mão do paralelismo.
3. **Separação formal dos tipos de desvio e campos obrigatórios:** todo registro em **Desvios de Orquestração** — tanto no registro vivo (`<git-common-dir>/sdd-runs/<run-id>/ledger.json`) quanto em `checkpoint.md` e no Relatório Final — DEVE incluir obrigatoriamente `timestamp`, `type`, `unit_id`, `actionability` (`"user-action"` ou `"harness-limitation"`), `reason` e `requeue_opportunity`:
   - **`tool-registry-fallback`:** exclusivo para fallback acionado por Modo A (`incompatível-claude-tools`, `actionability: "user-action"`, informando o erro literal como `unknown component: tool "Read" not found in registry`) ou Modo B (`silent-tool-starvation`, `actionability: "harness-limitation"` quando estrutural do carregamento do host ou `"user-action"` quando corrigível via bundle). Para atualização do bundle Antigravity, `requeue_opportunity` DEVE conter sempre o comando executável completo: `python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force`.
   - **`readonly-shell-elevation`:** formalmente separado de `tool-registry-fallback`, obrigatório sempre que `readOnlyShellCapability = acoplado-a-write-tools` exigir `EnableWriteTools: true` em uma unidade `write_files: []` (`test-runner-worker` ou `diagnostic-shell-worker`) — ou quando `readOnlyShellCapability = indisponível` impedir shell em subagente em single-project — sempre com `actionability: "harness-limitation"`, `unit_id` da unidade afetada, diagnóstico da auditoria pré/pós-unidade (incluindo caminhos violadores em caso de mutação) e `requeue_opportunity` descrevendo a migração para `EnableWriteTools: false` quando o harness suportar `readOnlyShellCapability = desacoplado`.
   - Quando `dynamicSubagentFallback = indisponível` em single-project, registre ambos `tool-registry-fallback` e `inline-unit` (com `unit_id` e `actionability`); quando `readOnlyShellCapability = indisponível` em single-project, registre ambos `readonly-shell-elevation` (`actionability: "harness-limitation"`) e `inline-unit`.

## Contrato de Orquestrador Enxuto e Reciclagem de Slots

1. **Orquestrador Enxuto (Thin-Orchestrator Contract):** o orquestrador APENAS planeja,
   despacha, revisa retornos compactos ou diffs direcionados, executa operações Git
   (`merge`/`cherry-pick`/`stage`/`commit`), atualiza o roadmap e toma decisões finais de
   status. Ele **NÃO** edita arquivos compartilhados de integração (`.xcodeproj`, DI wiring,
   views de editor, routers, manifestos, cola entre features) inline — essas alterações vão
   para unidades exclusivas de `integration` despachadas ao especialista da stack.
2. **Proibição de fallback inline com workers disponíveis:** nunca implemente uma feature ou
   unidade inline no chat principal para contornar slots ocupados. Se todos os slots
   estiverem ocupados, enfileire a unidade/feature até que um worker termine e libere um slot.
3. **Regra Estrita de Janela Limpa:** toda `work-unit` DEVE iniciar em contexto vazio/não
   bifurcado usando o `cleanContextParam` detectado (ex.: `fork_turns=none`, `fork` omitido
   ou sessão filha limpa `sdd_dispatch`). Enviar um prompt menor em uma sessão com fork
   viola este contrato.
4. **Ciclo de Vida de Reciclagem de Slots:** `max-workers` limita apenas **slots de
   concorrência simultâneos**, nunca o total de workers criados durante a execução. Ao
   concluir uma unidade, o worker é encerrado/aposentado para que seu slot seja reciclado
   por um **novo** worker limpo na unidade seguinte.
5. **Proibição Rígida de Reutilização Entre Features e Entre Papéis:** um worker de
   `implementation` NÃO PODE ser reutilizado para `test-authoring`, `test-execution`,
   `diagnostic` ou outra feature. A única continuação permitida é uma retentativa curta e
   explícita da *mesma unidade exata* quando o host não consegue criar um substituto limpo —
   e isso DEVE ser registrado imediatamente em **Desvios de Orquestração** com o motivo e a
   próxima oportunidade de reenfileiramento.
6. **Delegação de Builds, Testes e Diagnósticos com Retorno Limitado:** builds, suítes de
   teste, comparações com ferramentas externas e análise de logs/`.xcresult` rodam em
   workers (`test-execution` via `test-runner-worker` ou `diagnostic` via
   `diagnostic-readonly-worker`/`diagnostic-shell-worker`, todos com `write_files: []`) que
   gravam logs verbosos em disco (`<git-common-dir>/sdd-runs/<run-id>/artifacts/`) e retornam
   resumo compacto (contagens pass/fail/skip, tabela TC→AC, ≤30 linhas de erro e caminho do
   artefato analisado). Quando `readOnlyShellCapability = acoplado-a-write-tools`, aplique
   obrigatoriamente a auditoria pré/pós-unidade do working tree e registre
   `readonly-shell-elevation` (`actionability: "harness-limitation"`). O orquestrador só abre
   fatias pontuais de arquivo/log ao decidir uma correção.
7. **Folga de Contexto e Registro Vivo:** no início e no fim de cada fase/lote, registre o
   estado no **Registro Vivo** (`<git-common-dir>/sdd-runs/<run-id>/ledger.json`) e verifique
   a folga de contexto (checkpoint durável em ≤30% livre; rollover para nova sessão limpa em
   ≤20% livre — detalhes em [Execução por ondas e checkpoint](wave-execution.md)).

## Decomposição da fase

O orquestrador mantém o quadro de unidades nas tarefas do host e no estado local não
rastreado da execução (`<git-common-dir>/sdd-runs/<run-id>/ledger.json`), sem criar arquivos
extras commitados em `docs/` nem alterar `plan.md` para acomodar o scheduler.

Cada unidade recebe um **Pacote Autocontido de Unidade (Self-Contained Unit Packet)** com:

- `id`, feature, fase, `role` (`implementation`, `integration`, `test-authoring`,
  `test-execution` ou `diagnostic`), objetivo e especialista da stack pertinente.
- `base_commit` (SHA verificado), `worktree_path` (ou `project_root`), `read_files`,
  `write_files` com caminhos concretos, `depends_on` e trechos de contratos estabilizados.
  Diretório amplo ou conjunto desconhecido não comprova independência.
- `resources`: build/cache, banco/schema, portas, simulador, fixtures e relatórios usados
  pelos comandos, incluindo caminhos gerados que não aparecem no Component Overview.
- Trechos relevantes de spec/plano, IDs `TC`/`AC`, convenções locais, comandos com `cwd`,
  timeout explícito (para testes/UI/builds), diretório de saída para logs/artefatos e
  critério de término. Encaminhe apenas o contexto necessário, sem histórico do chat.
- Estado `pending`, `running`, `completed`, `blocked` ou `failed`, `worker_id`, campos de
  modelo (`model_origin`, `model_requested`, `model_resolved`, `model_effective`) e campos
  de esforço de raciocínio (`reasoning_origin`, `reasoning_requested`, `reasoning_resolved`,
  `reasoning_effective` — aceitando `não suportado pelo host` ou `não informado pelo host`
  quando aplicável), `context_free_pct`, tentativas, `artifact_path`, `tested_commit` e
  retorno compacto. O worker recebe esses valores já resolvidos pelo orquestrador e é
  proibido de alterar ou simular seu próprio modelo ou nível de `reasoning` no prompt.

Separe implementação e testes. `implementation` e `integration` vão ao especialista da
tecnologia; `test-authoring`, `test-execution` e `diagnostic` vão ao `sdd-test-specialist`
(ou especialista da stack para diagnósticos específicos de toolchain), acompanhados das
convenções de teste da stack. Arquivos de produção com testes embutidos não podem ter
dois escritores: autoria aguarda a implementação e recebe autorização explícita para
editar só a seção de teste, ou o orquestrador despacha uma unidade exclusiva de `integration`.

Manifestos, lockfiles, registros DI, `.xcodeproj`, wiring de UI/editor, rotas globais,
schemas, migrações, tipos públicos e fixtures globais pertencem a unidades `integration`
exclusivas (despachadas ao especialista da stack, não editadas inline), executadas antes ou
depois do lote paralelo conforme suas dependências. Estabilize primeiro os contratos
necessários. Não isole artificialmente passos que precisam decidir uma API juntos.

## Elegibilidade e despacho

Duas unidades só podem estar ativas juntas quando **todas** as condições forem verdade:

1. Estão na mesma fase e suas dependências estão concluídas e aceitas pelo orquestrador.
2. Seus conjuntos de escrita não se intersectam, e nenhum deles intersecta as leituras
   da outra unidade. Leitura de contrato estabilizado é permitida; leitura de arquivo
   ainda sendo escrito é dependência, mesmo sem edição concorrente.
3. Não alteram arquivos compartilhados/fundacionais e não disputam recursos mutáveis.
4. Seus comandos não varrem entradas que outro worker modifica. Build/teste do projeto
   inteiro fica na barreira da fase; checks locais só com escopo e recursos isolados.

Escolha um conjunto de unidades elegíveis até o limite efetivo (`min(max-workers, workerSlotCap)`) e dispare as chamadas concorrentes pela primitiva do host, **sempre com `cleanContextParam` explícito** (contexto limpo sem histórico pai). Se a invocação de um agente pré-declarado falhar em **Modo A** (`unknown component: tool "<Nome>" not found in registry`, `subagentToolRegistry = incompatível-claude-tools`) ou apresentar **Modo B** (`silent-tool-starvation`, ausência silenciosa de ferramentas requeridas pelo papel) e `define_subagent` (ou override nativo do harness) estiver disponível (`dynamicSubagentFallback = disponível (define_subagent)`), aborte a tentativa incompleta, acione imediatamente o **Protocolo Oficial de Fallback via `define_subagent`** acima com o worker sem colisão e `EnableWriteTools` do papel correspondente e registre `tool-registry-fallback` (com `unit_id` e `actionability`) em `ledger.json`, sem degradar para inline nem perder paralelismo. Para unidades shell imutáveis (`test-runner-worker` ou `diagnostic-shell-worker`, `write_files: []`) quando `readOnlyShellCapability = acoplado-a-write-tools`, capture o snapshot pré-unidade do working tree antes do despacho, valide o snapshot pós-unidade no retorno e registre `readonly-shell-elevation` (`unit_id`, `actionability: "harness-limitation"`). Aguarde os retornos, aposente cada worker concluído para reciclar o slot, registre a unidade no `ledger.json`, inspecione os arquivos/contratos e então libere dependentes ou o próximo lote em novos workers limpos. Não cruze fronteiras de fases.
Se os slots estiverem ocupados, enfileire e aguarde os workers ativos liberarem capacidade; não
reinicie chamadas rejeitadas em loop, não implemente a unidade inline no chat principal nem aumente o limite configurado para contornar o host.
Se a independência for incerta, una os passos em uma unidade ou serialize. Um grafo
cíclico exige replanejar o agrupamento, não aguardar indefinidamente.

Autoria de teste pode acompanhar a implementação somente quando usa contratos já
estabilizados e arquivos disjuntos, sem ler a implementação em edição. A execução desses
testes sempre depende da autoria **e** da implementação concluídas. No workspace
compartilhado, espere todos os escritores da fase antes de iniciar a validação integrada.
Paralelize comandos de teste nessa barreira apenas com isolamento comprovado de recursos.

Exemplo, com interfaces existentes e estáveis:

| Unidade | Papel | Escrita | Dependências |
| --- | --- | --- | --- |
| U1 | implementation | `src/parser.py` | nenhuma |
| U2 | implementation | `src/formatter.py` | nenhuma |
| U3 | test-authoring | `tests/test_parser.py` | nenhuma; recebe contrato estável |
| U4 | test-authoring | `tests/test_formatter.py` | nenhuma; recebe contrato estável |
| U5 | test-execution | nenhuma fonte | U1, U2, U3, U4; workspace estável |

Com três slots, U1/U2/U3 podem iniciar juntas; U4 entra no próximo lote. Se U3 precisar
ler `src/parser.py`, adicione U1 a `depends_on`, eliminando essa simultaneidade.

## Convergência, falhas e retomada

- Confira cada retorno contra `write_files` e a cobertura de TC/ACs. Em unidades `write_files: []`
  sob `readOnlyShellCapability = acoplado-a-write-tools`, qualquer arquivo criado, modificado ou
  removido no working tree detectado pela auditoria pré/pós-unidade invalida imediatamente a
  unidade como `failed`, registra os caminhos violadores + `readonly-shell-elevation`
  (`unit_id`, `actionability: "harness-limitation"`) no `ledger.json` e bloqueia a aprovação
  da fase (reconcilie de forma segura sem `git reset --hard` cego). Uma unidade de autoria
  concluída entrega testes escritos, nunca evidência de que passaram.
- Pedido de ampliar escopo ou mudança de contrato: aguarde/pare os workers afetados,
  redefina as dependências e reenvie contexto mínimo. Não permita que o worker "aproveite"
  para corrigir arquivo pertencente a outra unidade.
- Falha de teste em produção volta ao worker de implementação; falha no teste volta à
  autoria. Reexecute os testes afetados e a validação integrada após qualquer correção.
  Retries usam o limite da fase; trocar worker ou modelo não zera esse limite.
- Conflito inesperado: pare e aguarde os workers envolvidos antes de editar; preserve o
  trabalho preexistente e os diffs válidos, reconcilie com um único escritor e valide
  novamente. Nunca faça reset/checkout/revert geral para "limpar" a concorrência.
- Cancelamento, timeout ou falha além do limite: pare novos despachos, encerre/aguarde
  todos os workers ativos e seus comandos antes de verificar, commitar ou reportar.
  Registre unidades pendentes/bloqueadas; não deixe writers órfãos.
- Retomada: reconstitua o quadro pelo plano e pelo estado real dos arquivos/commits.
  Preserve alterações não commitadas. Não trate retorno antigo de worker como aprovação
  do estado atual; revalide antes de concluir a fase.

Só o orquestrador executa stage, commit e escrita no roadmap. A fase inteira precisa
convergir e passar pela validação conjunta antes de receber seu commit.
