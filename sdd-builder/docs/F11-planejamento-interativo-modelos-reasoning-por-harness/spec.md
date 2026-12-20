# Especificação Técnica: Planejamento Interativo de Modelos e Esforço de Raciocínio por Harness (`--model-plan`)

## 1. Visão Técnica Geral

### O quê

Esta especificação define a introdução da flag opt-in **`--model-plan`** e do contrato unificado de **descoberta dinâmica, seleção interativa, validação real e auditoria de modelos e esforço de raciocínio (`reasoning`) por papel/fase** no `sdd-builder-plugin`, cobrindo integralmente os **6 harnesses executores** já padronizados na F10 (**Antigravity Agy CLI**, **Codex**, **Claude Code**, **OpenCode 2.2.6**, **Pi** e **Agent do Grok Build / antigo Cursor**) sem alterar o comportamento padrão quando a flag está ausente.

A entrega estrutura-se em cinco pilares integrados:

1. **Opt-in com 100% de retrocompatibilidade:** suporte à flag `--model-plan` no prompt inicial de `orchestrator-builder`, `feature-builder`, `spec-builder` e no roteamento de entrada `sdd-builder` (e respectivos espelhos multi-host). Na ausência de `--model-plan`, o comportamento atual (`implementation-model=inherit`, `test-model=inherit`, `reasoning=inherit`, sem perguntas obrigatórias nem bloqueios) permanece integralmente inalterado.
2. **Descoberta dinâmica em três níveis por harness:** reutilizando a detecção de harness de F10 (`harnessToolProfile`), o orquestrador consulta o catálogo de modelos e níveis de `reasoning` estritamente na ordem: (1) schema/enum e capacidades expostas pelas ferramentas da sessão ativa → (2) comando CLI ou configuração local documentada do harness instalado (ex.: `sdd_models` no OpenCode, perfis/config locais sem expor credenciais) → (3) matriz de referência por família de modelos do harness marcada explicitamente como **informativa** (sem presumir acesso da conta sem verificação).
3. **Planejamento interativo por papel/fase e por grupo:** exibição dos modelos e níveis de `reasoning` descobertos com indicação da fonte de descoberta, permitindo configurar **modelo + `reasoning`** individualmente para os **6 papéis canônicos** (`spec`, `implementation`, `integration`, `test-authoring`, `test-execution`, `diagnostic`), aplicar atalhos por grupo (programação, testes ou todos) ou manter `inherit` em qualquer papel não alterado — sempre antes de iniciar `spec`, editar arquivos ou marcar `in-progress`.
4. **Validação estrita contra o mecanismo real do harness e bloqueio não interativo determinístico:** proibição absoluta de simular troca de modelo ou esforço de raciocínio apenas inserindo instruções no texto do prompt do worker; bloqueio imediato com motivo e alternativas reais quando um modelo ou `reasoning` for incompatível (ou quando o host não suportar `reasoning`, registrando `não suportado pelo host`); e bloqueio imediato sem espera indefinida quando `--model-plan` for informado em ambiente não interativo / CI / batch, listando as opções descobertas e a sintaxe de overrides explícitos por papel/grupo.
5. **Propagação no Pacote Autocontido e observabilidade Camada 1:** propagação dos campos de modelo e `reasoning` resolvidos nos pacotes de `work-unit` e `spec-worker`, e registro dos 4 campos de auditoria — **`reasoning_origin`**, **`reasoning_requested`**, **`reasoning_resolved`** e **`reasoning_effective`** (aceitando `não suportado pelo host` ou `não informado pelo host`) — ao lado dos campos de modelo no Plano Inicial, no `ledger.json` (extensão aditiva 100% retrocompatível), no `checkpoint.md` e no Relatório Final.

### Por quê

Atualmente, o `sdd-builder-plugin` resolve modelos via herança padrão (`inherit`) ou overrides textuais de dois grupos amplos (`implementation-model` e `test-model`), sem oferecer um ponto de planejamento interativo guiado pelo catálogo real do harness nem controle granular de esforço de raciocínio (`reasoning`, ex.: `Low` / `Medium` / `High` / `XHigh`) por papel/fase.

Sem um contrato formal para `--model-plan`:

- Usuários que desejam ajustar combinações de modelo + `reasoning` entre especificação, implementação, integração, autoria/execução de testes e diagnóstico precisam adivinhar identificadores por harness e não dispõem de granularidade pelos 6 papéis canônicos.
- Tentativas ad-hoc de controlar esforço de raciocínio apenas escrevendo frases no prompt do subagente criam falsa sensação de controle sem efetivação real no mecanismo do host.
- O `ledger.json`, `checkpoint.md`, Pacote Autocontido e Relatório Final registram apenas a trilha `model_origin`/`model_requested`/`model_resolved`/`model_effective`, deixando a configuração de `reasoning` invisível para auditoria e retomada após rollover.
- Invocações interativas mal tratadas em pipelines CI/batch poderiam travar indefinidamente aguardando entrada do usuário.

### Escopo

**Incluído (escopo integral de F11 — sem divisão Core/Full no PRD):**

- **Contratos consumidos:**
  - **F01:** estrutura canônica de 13 agentes sincronizados nas 3 árvores (`agents/`, `copilot-agents/`, `antigravity-agents/`) e 7 skills compartilhadas (`skills/`).
  - **F03:** fluxo de `spec-builder` (single, batch e `spec-worker`) para suporte a `--model-plan` e propagação de modelo + `reasoning` do papel `spec`.
  - **F04:** política de modelos (`model-selection.md`), agendamento (`parallel-execution.md`), contrato `work-unit`, persistência da Camada 1 (`wave-execution.md`, `ledger.json`, `checkpoint.md`) e fluxo de `feature-builder` (Plano Inicial e Relatório Final).
  - **F05:** entrada única e roteamento da jornada SDD em `sdd-builder` (nas 3 árvores), encaminhando `--model-plan` e overrides por papel sem perda.
  - **F08:** empacotamento determinístico multi-host validado (`antigravity_packaging.py --check --json`, `tests/test_packaging.py`, `tests/test_contracts.py`) e preservação dos 5 empacotamentos físicos.
  - **F09:** pipeline contínuo `orchestrator-builder` (`SKILL.md` e `references/dag-scheduler.md`) para suporte a `--model-plan`, propagação unificada no pool único e persistência aditiva em `ledger.json`/`checkpoint.md`/Relatório Final.
  - **F10:** matriz unificada de detecção dos **6 harnesses executores** (`Antigravity Agy CLI`, `Codex`, `Claude Code`, `OpenCode`, `Pi`, `Agent do Grok Build / antigo Cursor`), `harnessToolProfile`, `readOnlyShellCapability` e protocolo de workers dinâmicos sem colisão.
- Evolução dos documentos de skills e referências (`model-selection.md`, `parallel-execution.md`, `wave-execution.md`, `work-unit/SKILL.md`, `spec-builder/SKILL.md`, `feature-builder/SKILL.md`, `orchestrator-builder/SKILL.md`, `orchestrator-builder/references/dag-scheduler.md`).
- Sincronização em lockstep dos 4 agentes afetados (`sdd-builder`, `sdd-spec-builder`, `sdd-feature-builder`, `sdd-test-specialist`) nas 3 árvores (`agents/`, `copilot-agents/`, `antigravity-agents/`), preservando exatamente 13 agentes totais.
- Atualização de `sdd-builder/README.md` com a documentação completa da flag `--model-plan`, descoberta por harness, overrides explícitos de modelo + `reasoning` por papel/grupo e campos de auditoria `reasoning_*`.
- Nova suíte determinística de testes contratuais `sdd-builder/tests/test_model_plan.py` (Python 3.9+, `stdlib` pura + `unittest`), mantendo 100% dos 39 testes Python existentes e 20 testes OpenCode verdes sem regressão.

**Excluído (Fora do escopo):**

- Consultar APIs remotas proprietárias com credenciais do usuário para sondar permissões de conta fora das ferramentas de sessão e da configuração local documentada do harness.
- Simular seleção de modelo ou esforço de raciocínio (`reasoning`) apenas inserindo instruções em texto no prompt do subagente quando o harness não oferecer suporte nativo.
- Criar 14º agente, 8ª skill compartilhada ou diretórios físicos dedicados para Codex ou Pi.
- Alterar o schema `1.0` de `docs/prd_map_progress.json` ou quebrar a assinatura do SDK fixado `@opencode/plugin` 2.2.6 em `sdd-builder/opencode/src/`.
- Tornar `--model-plan` obrigatório ou alterar o comportamento padrão (`inherit`, sem perguntas) quando a flag não é informada.

---

## 2. Impacto Arquitetural

A arquitetura estende de forma estritamente aditiva e retrocompatível a camada declarativa de seleção de modelos e observabilidade da Camada 1 construída sobre F04, F08, F09 e F10. Nenhum agente novo, nenhuma skill extra e nenhum empacotamento físico novo são adicionados: o planejamento interativo `--model-plan` opera como uma fase pré-despacho opt-in em `model-selection.md`, consumida uniformemente por `sdd-builder`, `spec-builder`, `feature-builder` e `orchestrator-builder` e propagada aos workers folha (`spec-worker` e `work-unit`).

### Componentes afetados

- **Skills e referências compartilhadas (`sdd-builder/skills/`):**
  - `sdd-builder/skills/feature-builder/references/model-selection.md` (Modificado)
  - `sdd-builder/skills/feature-builder/references/parallel-execution.md` (Modificado)
  - `sdd-builder/skills/feature-builder/references/wave-execution.md` (Modificado)
  - `sdd-builder/skills/work-unit/SKILL.md` (Modificado)
  - `sdd-builder/skills/spec-builder/SKILL.md` (Modificado)
  - `sdd-builder/skills/feature-builder/SKILL.md` (Modificado)
  - `sdd-builder/skills/orchestrator-builder/SKILL.md` (Modificado)
  - `sdd-builder/skills/orchestrator-builder/references/dag-scheduler.md` (Modificado)
- **Agentes sincronizados nas 3 árvores (`agents/`, `copilot-agents/`, `antigravity-agents/`):**
  - `sdd-builder`, `sdd-spec-builder`, `sdd-feature-builder`, `sdd-test-specialist` (4 slugs × 3 árvores = 12 arquivos sincronizados em lockstep; os outros 9 agentes permanecem intactos mantendo exatamente 13 agentes totais).
- **Documentação:**
  - `sdd-builder/README.md` (Modificado)
- **Suítes automatizadas de testes:**
  - `sdd-builder/tests/test_model_plan.py` (Novo)
  - `sdd-builder/tests/{test_packaging,test_contracts,test_orchestrator_contracts,test_harness_adaptation}.py` (Inalterados — validados integralmente como suíte de regressão)
  - `sdd-builder/opencode/tests/{install,runtime}.test.mjs` (Inalterados — validados integralmente como suíte de regressão)

### Fluxo de ativação, descoberta, validação e propagação de `--model-plan`

```mermaid
graph TD
    Entry["Invocação (sdd-builder / spec-builder / feature-builder / orchestrator-builder)"] --> HasFlag{"Flag --model-plan presente?"}
    HasFlag -->|"Não"| DefaultFlow["Fluxo padrão preservado (inherit em todos os papéis, sem perguntas)"]
    HasFlag -->|"Sim"| DetectHarness["Detectar Harness Ativo (6 executores / harnessToolProfile de F10)"]
    DetectHarness --> Discover1["1. Consultar schema/enum das ferramentas da sessão"]
    Discover1 -->|"Encontrado"| CatalogReady["Catálogo + Fonte (sessão)"]
    Discover1 -->|"Ausente/Parcial"| Discover2["2. Consultar CLI ou config local documentada (ex.: sdd_models, sem credenciais)"]
    Discover2 -->|"Encontrado"| CatalogReady2["Catálogo + Fonte (cli/config local)"]
    Discover2 -->|"Ausente"| Discover3["3. Carregar Matriz de Referência do Harness (origem: informativa, sem presumir conta)"]
    CatalogReady --> InterCheck{"Sessão interativa?"}
    CatalogReady2 --> InterCheck
    Discover3 --> InterCheck
    InterCheck -->|"Não (batch / CI / headless)"| NonInterBlock["Bloqueio imediato sem espera: listar catálogo e sintaxe de overrides explícitos; 0 mutações"]
    InterCheck -->|"Sim"| AskUser["Exibir modelos + reasoning + fonte; coletar escolhas por 6 papéis, grupo ou inherit"]
    AskUser --> RealCheck{"Validar contra mecanismo real do harness (zero simulação textual)"}
    RealCheck -->|"Modelo ou reasoning incompatível / não verificável"| IncompBlock["Bloquear despacho afetado: informar papel, valor, motivo e alternativas reais"]
    RealCheck -->|"Host sem controle nativo de reasoning"| NoReasoningCheck{"Usuário pediu reasoning explícito?"}
    NoReasoningCheck -->|"Sim"| ConfirmHost["Exigir confirmação ou ajuste; registrar reasoning_effective='não suportado pelo host'"]
    NoReasoningCheck -->|"Não (inherit/default)"| PlanReady["Plano Inicial com modelos + reasoning_* (reasoning_effective='não suportado pelo host')"]
    RealCheck -->|"Válido"| PlanReady
    ConfirmHost -->|"Confirmado"| PlanReady
    DefaultFlow --> Dispatch["Propagar Pacote Autocontido (spec-worker / work-unit) com model_* e reasoning_*"]
    PlanReady --> Dispatch
    Dispatch --> Layer1["Persistir em ledger.json + checkpoint.md + Relatório Final (reasoning_origin/requested/resolved/effective)"]
```

---

## 3. Decisões Técnicas e Premissas

### Tecnologia primária detectada

Pelo Pattern Discovery em duas camadas sobre o `HEAD` atual (`f2143f17aeae92367060e6e6dd6af91b6dde70f6`, pós-F10), a tecnologia primária da base do `sdd-builder-plugin` é:

1. **Artefatos declarativos Markdown/YAML + JSON multi-host** (`skills/*/SKILL.md`, `skills/*/references/*.md`, `agents/sdd-*.md`, `copilot-agents/sdd-*.agent.md`, `antigravity-agents/sdd-*.md`, 4 manifests de plugin e 4 manifests de marketplace).
2. **Python 3.9+ (`stdlib` pura + `unittest`, zero dependências externas)** em `sdd-builder/scripts/antigravity_packaging.py` e `sdd-builder/tests/` (preservando a decisão `D02` do roadmap: `from __future__ import annotations`, sem `tomllib` nem `match/case`, compatível com o Python nativo do macOS/Xcode).
3. **Node.js 22+ / TypeScript ESM (`node:test`)** em `sdd-builder/opencode/` (SDK `@opencode/plugin` 2.2.6 fixado; validado integralmente por `npm run check && npm test` como regressão multi-host).

### Padrões observados no Pattern Discovery (Camadas 1 e 2)

- **Restrição estrutural na Seção 2 de `model-selection.md`:** `tests/test_harness_adaptation.py` (`test_six_harnesses_and_new_capabilities_in_model_selection`) extrai a subseção `### Matriz unificada de detecção` dentro da Seção 2 exigindo **exatamente 6 linhas**, e extrai a tabela de capacidades antes de `### Matriz` validando exatamente as 8 capacidades operacionais (`cleanContextParam`, `workerSlotCap`, `contextTelemetry`, `sessionRollover`, `subagentToolRegistry`, `dynamicSubagentFallback`, `harnessToolProfile`, `readOnlyShellCapability`). Portanto, a Seção 2 e sua tabela de 6 linhas permanecem estruturalmente intocadas, enquanto a especificação completa de `--model-plan` e a matriz informativa de famílias de modelos/`reasoning` são adicionadas em nova Seção 6 dedicada de `model-selection.md`.
- **Parse JSON estrito em todos os blocos ` ```json ` de `wave-execution.md` e `dag-scheduler.md`:** `tests/test_harness_adaptation.py` (`test_deviation_taxonomy_separates_readonly_shell_elevation`) e `tests/test_orchestrator_contracts.py` (`test_unified_state_machine_layer1_ledger_and_rollover`) executam `json.loads` em **todos** os blocos ` ```json ` desses dois documentos exigindo em cada bloco `capabilities.{harnessToolProfile, readOnlyShellCapability, subagentToolRegistry}` e `orchestration_deviations` com ambos `tool-registry-fallback` (`actionability: "user-action"` + comando `requeue_opportunity` completo) e `readonly-shell-elevation` (`actionability: "harness-limitation"`). Portanto, os novos campos `reasoning_*` (e o bloco opcional `model_plan`) são adicionados **diretamente nos blocos ` ```json ` existentes de `ledger.json`**, sem introduzir blocos ` ```json ` parciais soltos nesses dois arquivos.
- **Proteção contra nomes colididos e comandos truncados:** `tests/test_harness_adaptation.py` varre todos os `.md` do plugin proibindo `test-specialist-worker` e `diagnostic-worker` e exigindo que toda ocorrência de `--export-bundle` use o comando completo `python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force`.
- **Sincronização de 13 agentes e 7 skills:** `tests/test_packaging.py` exige paridade byte-a-byte dos corpos Markdown entre `agents/sdd-*.md`, `copilot-agents/sdd-*.agent.md` e `antigravity-agents/sdd-*.md`, ausência da chave `tools:` e de nomes Claude Code no frontmatter de `antigravity-agents/`, exatamente 13 agentes e 7 skills compartilhadas.
- **Runtime OpenCode 2.2.6 (`opencode/src/runtime.ts`):** expõe `sdd_models` (consultando `ctx.model.list()` e `ctx.model.default()`) e `sdd_dispatch` (validando `providerID/modelID` real e retornando `requestedModel`, `resolvedModel`, `effectiveModel`), sem parâmetro de `reasoning` na assinatura de `ctx.session.create` do SDK 2.2.6. Os 20 testes (`install.test.mjs` + `runtime.test.mjs`) garantem que `opencode/` continue compilando e passando sem alterar o contrato fixado do SDK.

### Decisões técnicas

| Decisão | Abordagem Escolhida | Alternativa Considerada | Trade-off |
| --- | --- | --- | --- |
| Localização do contrato canônico de `--model-plan` | Adicionar a Seção `## 6. Planejamento interativo de modelos e esforço de raciocínio (--model-plan)` em `skills/feature-builder/references/model-selection.md` e referenciá-la em `spec-builder`, `feature-builder`, `orchestrator-builder`, `parallel-execution.md`, `wave-execution.md`, `dag-scheduler.md`, `work-unit` e nos 4 agentes afetados. | Criar uma 8ª skill compartilhada `model-plan` ou expandir a tabela de 6 harnesses dentro da Seção 2 de `model-selection.md`. | Mantém exatamente as 7 skills compartilhadas (0 impacto em `test_packaging.py` e nos 8 recursos do OpenCode), preserva intacta a tabela de 6 linhas da Seção 2 validada por `test_harness_adaptation.py` e centraliza toda a política de modelos e `reasoning` em uma única fonte canônica de verdade. |
| Granularidade dos papéis e sintaxe de overrides explícitos | Suportar os **6 papéis canônicos** (`spec`, `implementation`, `integration`, `test-authoring`, `test-execution`, `diagnostic`) com overrides individuais (`<papel>-model=<ID\|inherit>`, `<papel>-reasoning=<nível\|inherit>`) **e** preservar integralmente os atalhos de grupo existentes (`implementation-model`, `test-model`) acrescidos de `implementation-reasoning`, `test-reasoning` e `reasoning` (todos os papéis), com precedência clara: papel específico > grupo > preferência aceita > `inherit`. | Substituir `implementation-model` e `test-model` pelos 6 nomes individuais ou limitar `--model-plan` a apenas 2 grupos. | Garante 100% de retrocompatibilidade com todas as invocações, docs e testes existentes (F04/F09/F10), atende ao requisito de granularidade pelos 6 papéis em `--model-plan` e oferece uma sintaxe uniforme para o bloqueio não interativo/CI. |
| Evolução retrocompatível da Camada 1 (`ledger.json` e `checkpoint.md`) | Adicionar em cada objeto de `units[]` os 4 campos aditivos `reasoning_origin`, `reasoning_requested`, `reasoning_resolved` e `reasoning_effective` ao lado de `model_*`, além de um bloco aditivo opcional `model_plan` na raiz de `ledger.json` (indicando `enabled`, `discovery_source` e mapa por papel). Quando ausentes em ledgers antigos, equivalem a `default` / `inherit` / `inherit` / `não informado pelo host`. | Criar um arquivo separado `model-plan.json` fora do `ledger.json` ou alterar chaves existentes de `model_*`. | Preserva 100% de compatibilidade com os validadores JSON de F08/F09/F10 (`test_contracts.py`, `test_orchestrator_contracts.py`, `test_harness_adaptation.py`), mantém toda a auditoria da unidade co-localizada no mesmo registro de `ledger.json` e simplifica a retomada pós-rollover via `checkpoint.md`. |
| Tratamento do adaptador OpenCode 2.2.6 (`opencode/src/runtime.ts`) | Preservar `opencode/src/runtime.ts` intacto sobre o SDK fixado 2.2.6, documentando em `model-selection.md` o uso de `sdd_models` como fonte de nível 2 para catálogo `providerID/modelID` e parâmetros suportados pelo provedor, e aplicando `reasoning_effective: "não suportado pelo host"` quando o runtime OpenCode/provedor não expuser parâmetro nativo de `reasoning` por chamada. | Alterar a interface de `sdd_dispatch` ou forçar campos não suportados em `ctx.session.create` do SDK 2.2.6. | Evita quebra de tipagem TypeScript (`npm run check`) e regressão nos 20 testes do pacote `opencode-sdd-builder`, mantendo honestidade total sobre suporte nativo de `reasoning` sem simulação em texto de prompt. |
| Organização da suíte de testes de F11 | Criar o arquivo dedicado `sdd-builder/tests/test_model_plan.py` (Python 3.9+, stdlib pura + `unittest`), sem alterar os 39 testes existentes em `test_packaging.py`, `test_contracts.py`, `test_orchestrator_contracts.py` e `test_harness_adaptation.py`. | Anexar novos testes dentro de `tests/test_contracts.py` ou `tests/test_harness_adaptation.py`. | Segue o padrão limpo de modularidade de F09 (`test_orchestrator_contracts.py`) e F10 (`test_harness_adaptation.py`), mantém foco claro por feature e garante comprovação independente de 0 regressão nas suítes anteriores. |

### Premissas e rastreabilidade (Auto-Accept Policy)

Todas as premissas abaixo foram aplicadas seguindo a **Auto-Accept Policy** (sem entrevista interativa), com rastreabilidade direta ao PRD (`docs/PRD.md`, F11) e ao Pattern Discovery:

1. **Escopo integral de F11** *(Política: Feature sem divisão Core/Full)* — F11 não possui blocos `Core Scope` / `Full Scope additions` no PRD; todas as capacidades, tratamentos de erro, os 6 critérios de aceitação da Seção 9 e o critério de integração cross-feature (`F01/F03/F04/F05/F08/F09/F10 → F11`) estão incluídos.
2. **Nomenclatura canônica dos 6 papéis e aliases de overrides** *(Política: Especificação parcial no PRD — PRD cita os 6 papéis `spec`, `implementation`, `integration`, `test-authoring`, `test-execution`, `diagnostic` e cita exemplos de overrides `implementation-model`, `test-model`, `spec`/`reasoning`)* — Adotados os nomes exatos `<papel>-model` (`spec-model`, `implementation-model`, `integration-model`, `test-authoring-model`, `test-execution-model`, `diagnostic-model`) e `<papel>-reasoning` (`spec-reasoning`, `implementation-reasoning`, `integration-reasoning`, `test-authoring-reasoning`, `test-execution-reasoning`, `diagnostic-reasoning`), preservando `implementation-model` como grupo (`spec` no `orchestrator-builder`, `implementation` e `integration`), `test-model` como grupo (`test-authoring`, `test-execution`, `diagnostic`) e introduzindo `implementation-reasoning`, `test-reasoning` e `reasoning` (global para todos os papéis) como atalhos de grupo compatíveis.
3. **Valores canônicos de `reasoning_origin` e literais de ausência/indisponibilidade** *(Política: Consistência com `model_origin` e PRD F11)* — `reasoning_origin` aceita exatamente `"explicit" | "preference" | "default"`; quando o harness não suporta controle nativo de `reasoning` por chamada/perfil, `reasoning_effective` registra o literal exato `"não suportado pelo host"`; quando o harness suporta ou herda mas não informa o nível efetivamente aplicado, `reasoning_effective` registra `"não informado pelo host"`.
4. **Valores padrão dos campos `reasoning_*` quando `--model-plan` não é informado** *(Política: Melhor prática técnica com 100% de retrocompatibilidade)* — Sem `--model-plan` e sem override explícito de `reasoning`, cada unidade assume `reasoning_origin: "default"`, `reasoning_requested: "inherit"`, `reasoning_resolved: "inherit"` e `reasoning_effective: "não informado pelo host"` (ou `"não suportado pelo host"` quando o harness comprovadamente não expõe parâmetro de `reasoning`, ou o valor real informado pelo host).
5. **Relação com `sdd-test-specialist` além dos coordenadores** *(Política: Padrão observado em F08/F10 no `work-unit`)* — Além dos 3 agentes coordenadores single-project (`sdd-builder`, `sdd-spec-builder`, `sdd-feature-builder`), `sdd-test-specialist` (nas 3 árvores) é atualizado de forma leve para mencionar explicitamente o consumo e reporte dos campos `reasoning_*` definidos em `work-unit/SKILL.md`, mantendo `sdd-solution-builder` e os 7 especialistas de linguagem inalterados (total de 13 agentes preservado com paridade byte-a-byte).
6. **Idioma de saída `pt-BR`** *(Política: Regra de idioma via `docs/prd_map_progress.json` `lang: "pt-BR"`)* — Toda a prosa técnica, contratos, exemplos e casos de teste são redigidos em `pt-BR`, preservando flags, nomes de campos JSON, literais de enum, comandos e nomes de funções de teste na forma original.

---

## 4. Visão Geral de Componentes

### Skills e Referências Compartilhadas

| Caminho do Arquivo | Novo/Modificado | Propósito | Responsabilidades Principais |
| --- | --- | --- | --- |
| `sdd-builder/skills/feature-builder/references/model-selection.md` | Modificado | Contrato canônico de modelos, descoberta dinâmica e `--model-plan` | Preservar integralmente as Seções 1 e 2 (incluindo a tabela de 8 capacidades e a matriz de 6 linhas de F10); atualizar Seção 3 (Plano Inicial com campos `reasoning_*`) e Seção 4 (proibição absoluta de simulação textual de modelo/`reasoning` e registro de `reasoning_origin`/`reasoning_requested`/`reasoning_resolved`/`reasoning_effective`); adicionar **Seção 6 dedicada** cobrindo `--model-plan` opt-in, ordem de descoberta em 3 níveis, matriz informativa dos 6 harnesses, fluxo interativo pelos 6 papéis + grupos + `inherit`, validação real + `não suportado pelo host` e bloqueio imediato não interativo/CI/batch com sintaxe de overrides explícitos. |
| `sdd-builder/skills/feature-builder/references/parallel-execution.md` | Modificado | Opções da invocação, precedência de overrides e Pacote Autocontido | Adicionar `--model-plan` e a tabela completa de overrides explícitos de modelo e `reasoning` (por papel individual e por grupo) com regra de precedência e bloqueio não interativo; incluir `reasoning_origin`, `reasoning_requested`, `reasoning_resolved` e `reasoning_effective` no Pacote Autocontido de Unidade e na validação pré-despacho (zero simulação textual). |
| `sdd-builder/skills/feature-builder/references/wave-execution.md` | Modificado | Schema da Camada 1 (`ledger.json` e `checkpoint.md`) | Estender os 2 blocos JSON existentes de `ledger.json` (sem criar blocos JSON parciais soltos) com `reasoning_origin`, `reasoning_requested`, `reasoning_resolved` e `reasoning_effective` em `units[]` e o campo aditivo opcional `model_plan` na raiz; atualizar o template de `checkpoint.md` (Seção 2.2) para registrar a política de modelos e `reasoning` por papel. |
| `sdd-builder/skills/work-unit/SKILL.md` | Modificado | Contrato curto de entrada e retorno dos workers folha | Incluir `reasoning_origin`, `reasoning_requested` e `reasoning_resolved` na entrada obrigatória do Pacote Autocontido; reforçar que o worker não escolhe, não troca nem simula modelo ou `reasoning` via texto; atualizar o bloco **Retorno obrigatório** com `Origem do reasoning`, `Reasoning solicitado`, `Reasoning resolvido` e `Reasoning efetivo` (incluindo `não suportado pelo host` / `não informado pelo host`). |
| `sdd-builder/skills/spec-builder/SKILL.md` | Modificado | Suporte a `--model-plan` na Etapa 2 (single e Batch Mode) e propagação em `spec-worker` | Documentar a flag opt-in `--model-plan` e overrides explícitos (`spec-model`, `spec-reasoning`) mantendo 100% de retrocompatibilidade sem a flag; aplicar descoberta/validação de `model-selection.md` antes de iniciar `spec` ou gravar arquivos; tratar bloqueio imediato de `--model-plan` em Batch Mode / execução não interativa; propagar modelo + `reasoning` resolvidos no pacote de cada `spec-worker` (inclusive via `define_subagent`). |
| `sdd-builder/skills/feature-builder/SKILL.md` | Modificado | Suporte a `--model-plan` na Etapa 3 (INPUT, Overrides, Step 5.1, Step 10, Rules e Edge Cases) | Incluir `--model-plan` e overrides de modelo/`reasoning` por papel/grupo em INPUT, Step 3 e Overrides; integrar o fluxo interativo e validação real no Step 5.1 antes de marcar `in-progress` ou alterar arquivos; incluir campos `reasoning_*` no Pacote Autocontido (Step 5.1) e no Relatório Final (Step 10); cobrir bloqueio não interativo/CI e proibição de simulação textual em Rules e Edge Cases. |
| `sdd-builder/skills/orchestrator-builder/SKILL.md` | Modificado | Suporte a `--model-plan` no pipeline contínuo `Spec + Dev` | Incluir `--model-plan` e overrides de modelo/`reasoning` pelos 6 papéis/grupos na tabela de Opções Suportadas; integrar descoberta em 3 níveis, fluxo interativo e bloqueio não interativo nas Seções 1.3 e 1.4 antes de qualquer despacho mutável; propagar modelo + `reasoning` para `spec-worker` e `work-unit` no Passo 2; exibir `reasoning_origin`, `reasoning_requested`, `reasoning_resolved` e `reasoning_effective` no Relatório Final (Passo 4) e nas Regras. |
| `sdd-builder/skills/orchestrator-builder/references/dag-scheduler.md` | Modificado | Extensão aditiva de `ledger.json` e `checkpoint.md` do pipeline contínuo | Estender o bloco JSON existente de `ledger.json` (Seção 6.1) com `model_plan` opcional e os 4 campos `reasoning_*` em todas as unidades (`spec` e `dev`), preservando 100% da retrocompatibilidade e dos campos validados por F09/F10; atualizar a tabela da Seção 6.1 e o template de `checkpoint.md` (Seção 6.2) com a trilha de `reasoning_*`. |

### Agentes Sincronizados nas 3 Árvores (Preservando Exatamente 13 Agentes Totais)

| Caminho do Arquivo (Canônico + Espelhos) | Novo/Modificado | Propósito | Responsabilidades Principais |
| --- | --- | --- | --- |
| `sdd-builder/agents/sdd-builder.md` + `copilot-agents/sdd-builder.agent.md` + `antigravity-agents/sdd-builder.md` | Modificado | Entry-point e roteador da jornada SDD | Encaminhar `--model-plan` e overrides de modelo/`reasoning` por papel/grupo sem perda para `sdd-spec-builder`, `sdd-feature-builder` e `orchestrator-builder`; preservar comportamento padrão (`inherit`, sem perguntas) quando `--model-plan` estiver ausente; manter bloqueio claro em ambiente não interativo/CI; garantir paridade byte-a-byte nas 3 árvores. |
| `sdd-builder/agents/sdd-spec-builder.md` + `copilot-agents/sdd-spec-builder.agent.md` + `antigravity-agents/sdd-spec-builder.md` | Modificado | Agente da Etapa 2 (`spec-builder`) | Documentar suporte opt-in a `--model-plan` e overrides (`spec-model`, `spec-reasoning`), bloqueio imediato não interativo/batch e propagação de modelo + `reasoning` no pacote `spec-worker`, mantendo paridade byte-a-byte nas 3 árvores. |
| `sdd-builder/agents/sdd-feature-builder.md` + `copilot-agents/sdd-feature-builder.agent.md` + `antigravity-agents/sdd-feature-builder.md` | Modificado | Agente da Etapa 3 (`feature-builder`) | Documentar `--model-plan` opt-in, overrides pelos 6 papéis/grupos, validação contra mecanismo real (zero simulação textual), bloqueio não interativo/CI, propagação de `reasoning_*` no Pacote Autocontido e reporte no Plano Inicial e Relatório Final, mantendo paridade byte-a-byte nas 3 árvores. |
| `sdd-builder/agents/sdd-test-specialist.md` + `copilot-agents/sdd-test-specialist.agent.md` + `antigravity-agents/sdd-test-specialist.md` | Modificado | Worker especialista de testes e diagnóstico | Receber `reasoning_origin`, `reasoning_requested` e `reasoning_resolved` no Pacote Autocontido sem alterar nem simular seu próprio modelo/`reasoning`, e devolver `reasoning_effective` (ou `não suportado pelo host` / `não informado pelo host`) no formato de retorno de `work-unit`, mantendo paridade byte-a-byte nas 3 árvores. |

### Documentação e Testes

| Caminho do Arquivo | Novo/Modificado | Propósito | Responsabilidades Principais |
| --- | --- | --- | --- |
| `sdd-builder/README.md` | Modificado | Documentação de uso do plugin | Documentar a flag opt-in `--model-plan`, a preservação 100% padrão sem a flag, a ordem de descoberta em 3 níveis com a matriz informativa dos 6 harnesses, exemplos de invocação com `--model-plan` e overrides explícitos por papel/grupo, comportamento não interativo/CI, auditoria `reasoning_*` e a nova suíte `tests/test_model_plan.py`. |
| `sdd-builder/tests/test_model_plan.py` | Novo | Suíte contratual determinística da F11 (Python 3.9+, stdlib + `unittest`) | Validar todos os 6 critérios de aceitação da F11, cenários negativos e de borda (não interativo/CI, modelo/`reasoning` incompatível, `não suportado pelo host`, catálogo apenas informativo), parse `json.loads` estrito de `ledger.json` com `reasoning_*`, paridade byte-a-byte dos 4 agentes nas 3 árvores, 13 agentes + 7 skills + 5 empacotamentos físicos e coerência cross-feature em `README.md`. |

---

## 5. Contratos de Interface e Protocolos

Como o `sdd-builder-plugin` é um plugin multi-host baseado em skills declarativas e agentes, os contratos de interface especificam a sintaxe de invocação, o protocolo de descoberta de catálogo em 3 níveis, o fluxo interativo por papel/grupo, a validação contra o mecanismo real do harness e os formatos estruturados de bloqueio e relatório.

### 5.1 Contrato de Invocação (`--model-plan` e Overrides Explícitos)

São instruções interpretadas no prompt inicial de `sdd-builder`, `spec-builder`, `feature-builder` e `orchestrator-builder` (não alteram configuração global do host nem criam estado permanente fora da Camada 1).

#### Flag opt-in

| Opção | Padrão | Semântica |
| --- | --- | --- |
| `--model-plan` | desativado | Ativa o planejamento interativo de modelo e esforço de raciocínio (`reasoning`) antes de iniciar `spec`, alterar arquivos ou marcar `in-progress`. **Quando omitida:** 100% do comportamento padrão atual é preservado (`inherit` em todos os papéis, sem perguntas obrigatórias nem bloqueio). |

#### Overrides explícitos por papel e por grupo (alternativa não interativa / CI / batch)

| Escopo | Chave de Modelo | Chave de `reasoning` | Papéis Cobertos |
| --- | --- | --- | --- |
| **Individual** | `spec-model=inherit\|<ID>` | `spec-reasoning=inherit\|<nível>` | `spec` (`spec-worker`) |
| **Individual** | `implementation-model` (ou papel `implementation`) | `implementation-reasoning=inherit\|<nível>` | `implementation` (ou grupo de programação quando sem override individual de `integration`/`spec`) |
| **Individual** | `integration-model=inherit\|<ID>` | `integration-reasoning=inherit\|<nível>` | `integration` |
| **Individual** | `test-authoring-model=inherit\|<ID>` | `test-authoring-reasoning=inherit\|<nível>` | `test-authoring` |
| **Individual** | `test-execution-model=inherit\|<ID>` | `test-execution-reasoning=inherit\|<nível>` | `test-execution` |
| **Individual** | `diagnostic-model=inherit\|<ID>` | `diagnostic-reasoning=inherit\|<nível>` | `diagnostic` |
| **Grupo — Programação** | `implementation-model=inherit\|<ID>` | `implementation-reasoning=inherit\|<nível>` | `implementation`, `integration` (e `spec` no `orchestrator-builder` quando `spec-model`/`spec-reasoning` não for informado) |
| **Grupo — Testes** | `test-model=inherit\|<ID>` | `test-reasoning=inherit\|<nível>` | `test-authoring`, `test-execution`, `diagnostic` |
| **Grupo — Todos** | `all-models=inherit\|<ID>` (ou seleção de grupo no prompt interativo) | `reasoning=inherit\|<nível>` | Todos os 6 papéis canônicos sem override mais específico |

**Precedência determinística por papel (do mais específico para o mais genérico):**

1. Override explícito do **papel individual** na invocação atual (ex.: `test-authoring-model`, `test-authoring-reasoning`) → `origin: "explicit"`.
2. Override explícito de **grupo** na invocação atual (`implementation-model`/`test-model`, `implementation-reasoning`/`test-reasoning`, `reasoning`) → `origin: "explicit"`.
3. Escolha confirmada no **fluxo interativo `--model-plan`** da execução atual → `origin: "explicit"`.
4. Preferência já aceita no escopo da execução/projeto/solução → `origin: "preference"`.
5. Padrão **`inherit`** para qualquer papel não alterado → `origin: "default"`.

**Invariantes:**
- Um override altera **exclusivamente** os papéis de seu escopo; qualquer papel não informado permanece `inherit` (`origin: "default"`).
- Nenhum override de papel ou `--model-plan` altera o modelo ou o esforço de raciocínio do orquestrador principal.
- Quando `--model-plan` é combinado com overrides explícitos em sessão interativa, os overrides informados são exibidos como valores pré-preenchidos para revisão/complementação; em sessão não interativa, a presença de `--model-plan` ainda exige o bloqueio explícito (Seção 5.5) porque a flag solicita interação com o usuário.

### 5.2 Protocolo de Descoberta Dinâmica de Catálogo e `reasoning` (Ordem Estrita 1 → 2 → 3)

Com `--model-plan` ativo, o orquestrador primeiro detecta o harness ativo entre os **6 harnesses executores** usando a matriz de F10 (`harnessToolProfile`), e então consulta o catálogo de modelos e níveis de `reasoning` **estritamente** nesta ordem:

1. **Nível 1 — Schema/enum e capacidades expostas pelas ferramentas da sessão ativa (`discovery_source: "session"`):**
   - Inspecionar enums, parâmetros e metadados de modelo e `reasoning` expostos pelas ferramentas de delegação/subagente ou sessão disponíveis no runtime ativo (ex.: parâmetro `model`, parâmetro de `reasoning`/`effort`/`variant` no schema real das ferramentas da sessão).
2. **Nível 2 — CLI ou configuração local documentada do harness instalado (`discovery_source: "cli-local-config"`):**
   - Executar comandos de consulta locais documentados ou ler somente os arquivos de configuração/perfil locais relevantes do harness instalado (por exemplo, ferramenta `sdd_models` no OpenCode 2.2.6, lista de perfis/config local do harness), **sem jamais ler, imprimir ou expor credenciais, tokens ou chaves de API** e **sem chamar APIs remotas proprietárias fora das ferramentas do harness**.
3. **Nível 3 — Matriz de referência por família de modelos do harness (`discovery_source: "informative-reference"`):**
   - Utilizada exclusivamente como **fallback informativo** quando os Níveis 1 e 2 não retornarem catálogo consultável.
   - Deve ser apresentada com o rótulo explícito **"referência informativa (acesso da conta não verificado)"** — **nunca presumindo que a conta do usuário possui acesso ativo aos modelos listados**.

#### Matriz de referência informativa por harness (6 harnesses executores)

| Harness Executor | `harnessToolProfile` (F10) | Famílias de Modelos de Referência (Fallback Informativo) | Níveis / Parâmetros de `reasoning` de Referência | Fonte Primária Esperada (Níveis 1–2) |
| --- | --- | --- | --- | --- |
| **Antigravity Agy CLI** | `antigravity-agy-cli` | `Gemini 4 Neon`, `Hydrogen`, `Helium`, `Opus 5.5` | `Low`, `Medium`, `High`, `XHigh` | Schema/enum das ferramentas da sessão (`define_subagent` / `invoke_subagent` / catálogo da CLI local) |
| **Codex** | `codex-native` | `GPT Astra 6.3`, `GPT Sol 6.2` | Níveis de `reasoning` effort (`low`, `medium`, `high`, `xhigh` conforme catálogo da sessão) | Schema/enum das ferramentas da sessão e config local do Codex (sem credenciais) |
| **Claude Code** | `claude-code-native` | `Opus 5.5`, `Sonnet 5.5` | Níveis de effort / thinking expostos pelo harness | Schema da ferramenta `Task`/subagentes e config local documentada do Claude Code |
| **OpenCode (2.2.6)** | `opencode-adapter` | `providerID/modelID` obtidos dinamicamente (sem lista fixa hardcoded) | Parâmetros de raciocínio / variant suportados pelo provedor no catálogo da sessão | Ferramenta local `sdd_models` (`ctx.model.list()` e `ctx.model.default()`) |
| **Pi** | `pi-native` | Catálogo/famílias expostas dinamicamente pela sessão Pi | Níveis de `reasoning` expostos dinamicamente pela sessão Pi | Schema das ferramentas da sessão e config local documentada do Pi |
| **Agent do Grok Build (antigo Cursor)** | `grok-build-cursor-native` | Catálogo/famílias expostas pelo ambiente Grok Build / Cursor | Níveis de `reasoning` / thinking expostos pelo ambiente Grok Build / Cursor | Schema de subagentes da sessão e config local documentada do Grok Build / Cursor |

### 5.3 Protocolo Interativo por Papel/Fase e Grupo

Em sessão interativa com `--model-plan`:

1. **Apresentação do catálogo descoberto:** antes de iniciar `spec`, editar arquivos ou marcar `in-progress`, o orquestrador exibe:
   - Harness detectado (`harness` + `harnessToolProfile`);
   - Fonte de descoberta (`session` | `cli-local-config` | `informative-reference`);
   - Lista de modelos disponíveis e níveis de `reasoning` suportados (ou indicação explícita de que o host não expõe controle nativo de `reasoning` por chamada/perfil);
   - Resumo dos 6 papéis canônicos (`spec`, `implementation`, `integration`, `test-authoring`, `test-execution`, `diagnostic`), todos iniciando em `inherit`.
2. **Coleta de escolhas:** o usuário pode responder de forma concisa escolhendo:
   - **Individualmente por papel:** informar modelo e/ou `reasoning` para qualquer subconjunto dos 6 papéis (`spec`, `implementation`, `integration`, `test-authoring`, `test-execution`, `diagnostic`);
   - **Por grupo:** aplicar um par modelo + `reasoning` a um grupo (`programação` = `implementation` + `integration` [+ `spec` no pipeline contínuo], `testes` = `test-authoring` + `test-execution` + `diagnostic`, ou `todos` = os 6 papéis);
   - **Manter `inherit`:** confirmar `inherit` (ou omitir qualquer papel não alterado), que permanece com `model_origin: "default"` e `reasoning_origin: "default"`.
3. **Confirmação pré-despacho:** após validar todas as escolhas contra o mecanismo real do harness (Seção 5.4), o orquestrador apresenta o Plano Inicial consolidado com a matriz completa de modelo + `reasoning` por papel e inicia o despacho.

### 5.4 Validação Estrita Contra o Mecanismo Real do Harness (Zero Simulação Textual)

Antes de despachar qualquer `spec-worker` ou `work-unit`, o orquestrador valida cada par `(modelo, reasoning)` resolvido contra o mecanismo real de invocação do harness ativo:

1. **Proibição absoluta de simulação textual:** é **terminantemente proibido** simular troca de modelo ou controle de esforço de raciocínio (`reasoning`) escrevendo instruções no texto do prompt do subagente (por exemplo, *"pense com nível XHigh"* ou *"atue como modelo X"* como substituto do parâmetro real do harness). Apenas o mecanismo nativo do host (parâmetro por chamada ou perfil real validado) comprova aplicação.
2. **Modelo ou `reasoning` incompatível com o mecanismo real:** bloquear imediatamente o despacho afetado (sem editar arquivos nem marcar `in-progress`), informar:
   - Papel afetado (`spec` | `implementation` | `integration` | `test-authoring` | `test-execution` | `diagnostic`);
   - Valor solicitado (`model_requested` e/ou `reasoning_requested`);
   - Motivo objetivo da incompatibilidade;
   - Alternativas reais suportadas pelo harness.
   - **Proibição de substituição silenciosa:** nunca substituir um override incompatível por `inherit` em silêncio, por timeout ou por opção preselecionada.
3. **Harness com seleção de modelo mas sem parâmetro nativo de `reasoning`:**
   - Informar explicitamente no planejamento interativo que o harness não expõe controle nativo de `reasoning` por chamada/perfil;
   - Registrar `reasoning_effective: "não suportado pelo host"`;
   - Se o usuário tiver solicitado um nível explícito de `reasoning` diferente de `inherit`, **bloquear até confirmação explícita** de prosseguir sem controle nativo de `reasoning` (ou ajuste para `inherit`).
4. **Catálogo exclusivamente informativo (Níveis 1 e 2 indisponíveis):**
   - Marcar claramente a lista exibida como **"referência informativa (acesso da conta não verificado)"**;
   - Bloquear qualquer override explícito cujo ID ou nível de `reasoning` não possa ser verificado contra o mecanismo real do harness até confirmação ou ajuste pelo usuário (sem executar trabalho descartável para "sondar" disponibilidade).

### 5.5 Contrato de Bloqueio em Execução Não Interativa / CI / Batch (`--model-plan`)

Quando `--model-plan` for informado em execução não interativa, CI, headless ou Batch Mode sem canal de pergunta ao usuário:

- **Comportamento obrigatório:** retornar **bloqueio imediato e claro**, **sem entrar em espera indefinida**, **sem criar/editar arquivos** e **sem alterar `docs/prd_map_progress.json` (`status` ou `specPath`)**.
- **Payload estruturado do bloqueio:** deve informar o código de bloqueio, harness detectado, opções descobertas (com fonte de descoberta) e exemplos prontos de overrides explícitos por papel/grupo para reexecução não interativa.

**Exemplo de payload estruturado de bloqueio não interativo (`MP001`):**

```json
{
  "status": "blocked",
  "code": "MP001",
  "reason": "Flag --model-plan exige sessão interativa; execução atual é não interativa/CI/batch. Nenhuma espera foi iniciada e nenhum arquivo ou roadmap foi modificado.",
  "harness": "Antigravity Agy CLI",
  "harnessToolProfile": "antigravity-agy-cli",
  "discovery_source": "session",
  "discovered_options": {
    "models": ["Gemini 4 Neon", "Hydrogen", "Helium", "Opus 5.5"],
    "reasoning_levels": ["Low", "Medium", "High", "XHigh"],
    "account_access_verified": true
  },
  "explicit_override_examples": [
    "implementation-model=<ID> test-model=<ID>",
    "spec-model=<ID> spec-reasoning=<nível> implementation-model=<ID> implementation-reasoning=<nível> test-model=<ID> test-reasoning=<nível>",
    "integration-model=<ID> integration-reasoning=<nível> test-authoring-model=<ID> test-authoring-reasoning=<nível> test-execution-model=<ID> test-execution-reasoning=<nível> diagnostic-model=<ID> diagnostic-reasoning=<nível>",
    "reasoning=<nível>"
  ]
}
```

**Tabela de códigos determinísticos de bloqueio de `--model-plan`:**

| Código | Cenário | Efeitos Colaterais Permitidos | Ação Exigida |
| --- | --- | --- | --- |
| `MP001` | `--model-plan` informado em execução não interativa / CI / batch | Nenhuma escrita; roadmap intacto | Retornar bloqueio imediato listando opções descobertas e sintaxe de overrides explícitos por papel/grupo |
| `MP002` | Modelo solicitado incompatível com o mecanismo real do harness | Nenhuma escrita no despacho afetado | Bloquear despacho afetado, informar papel, valor solicitado, motivo e alternativas reais; nunca substituir silenciosamente por `inherit` |
| `MP003` | Nível de `reasoning` solicitado incompatível com o catálogo/mecanismo real do harness | Nenhuma escrita no despacho afetado | Bloquear despacho afetado, informar papel, nível solicitado, motivo e níveis reais suportados; zero simulação em texto de prompt |
| `MP004` | Harness não expõe controle nativo de `reasoning` e usuário solicitou `reasoning` explícito | Nenhuma escrita no despacho afetado | Informar limitação, registrar `reasoning_effective: "não suportado pelo host"` e exigir confirmação explícita ou ajuste para `inherit` |
| `MP005` | Catálogo indisponível na sessão e na CLI/config local (apenas matriz informativa) e override não verificável | Nenhuma escrita no despacho afetado | Apresentar matriz marcada como informativa (sem presumir acesso da conta) e bloquear override não verificável até confirmação/ajuste |

---

## 6. Modelo de Dados e Schemas Persistidos

Não há banco de dados relacional. Os modelos persistidos correspondem à extensão aditiva e 100% retrocompatível do **Pacote Autocontido** (`work-unit` / `spec-worker`), do **`ledger.json`** (Camada 1), do **`checkpoint.md`** (Camada 1), do **Plano Inicial** e do **Relatório Final**.

### 6.1 Extensão do Pacote Autocontido e Retorno de Worker (`work-unit` e `spec-worker`)

| Campo | Tipo | Obrigatório | Default (sem `--model-plan`) | Valores Permitidos / Restrições | Descrição |
| --- | --- | --- | --- | --- | --- |
| `model_origin` | `string` | Sim | `"default"` | `"explicit" \| "preference" \| "default"` | Origem da escolha de modelo do papel (já existente). |
| `model_requested` | `string` | Sim | `"inherit"` | `"inherit"` ou ID/nome solicitado | Modelo solicitado para o papel (já existente). |
| `model_resolved` | `string` | Sim | `"inherit"` | `"inherit"` ou ID real resolvido no harness | Modelo resolvido contra o mecanismo do host (já existente). |
| `model_effective` | `string` | Sim (no retorno) | `"não informado pelo host"` | ID real informado pelo host ou `"não informado pelo host"` | Modelo efetivamente aplicado na execução (já existente). |
| `reasoning_origin` | `string` | Sim | `"default"` | `"explicit" \| "preference" \| "default"` | Origem da configuração de esforço de raciocínio do papel. |
| `reasoning_requested` | `string` | Sim | `"inherit"` | `"inherit"` ou nível solicitado (ex.: `Low`, `Medium`, `High`, `XHigh`) | Nível de esforço de raciocínio solicitado para o papel. |
| `reasoning_resolved` | `string` | Sim | `"inherit"` | `"inherit"`, nível real resolvido no harness ou `"não suportado pelo host"` | Nível de raciocínio resolvido contra o mecanismo real do host. |
| `reasoning_effective` | `string` | Sim (no retorno) | `"não informado pelo host"` | Nível real informado pelo host, `"não suportado pelo host"` ou `"não informado pelo host"` | Nível de raciocínio efetivamente aplicado pelo host; nunca inferido de texto de prompt. |

### 6.2 Extensão Aditiva Retrocompatível de `ledger.json` (Camada 1)

Aplicada nos schemas existentes em `skills/feature-builder/references/wave-execution.md` (Seções 3.1 e 3.1.1) e `skills/orchestrator-builder/references/dag-scheduler.md` (Seção 6.1).

| Local em `ledger.json` | Campo | Tipo | Obrigatório | Retrocompatibilidade |
| --- | --- | --- | --- | --- |
| Raiz (opcional) | `model_plan` | `object` | Não (aditivo) | Quando ausente em ledgers legados ou execuções sem `--model-plan`, equivale a `{ "enabled": false, "discovery_source": null, "roles": {} }`. |
| `model_plan` | `enabled` | `boolean` | Sim (se `model_plan` presente) | `false` sem `--model-plan`; `true` quando ativado via `--model-plan`. |
| `model_plan` | `discovery_source` | `string \| null` | Sim (se `model_plan` presente) | `"session" \| "cli-local-config" \| "informative-reference" \| null`. |
| `model_plan` | `roles` | `object` | Sim (se `model_plan` presente) | Mapa opcional dos 6 papéis canônicos (`spec`, `implementation`, `integration`, `test-authoring`, `test-execution`, `diagnostic`) com `model_*` e `reasoning_*`. |
| `units[]` | `reasoning_origin` | `string` | Sim (em novas execuções) | Enum: `"explicit" \| "preference" \| "default"`. Se ausente em ledger legado, equivale a `"default"`. |
| `units[]` | `reasoning_requested` | `string` | Sim (em novas execuções) | String não vazia (ex.: `"inherit"`, `"High"`, `"XHigh"`). Se ausente em ledger legado, equivale a `"inherit"`. |
| `units[]` | `reasoning_resolved` | `string` | Sim (em novas execuções) | String não vazia (nível real do host, `"inherit"` ou `"não suportado pelo host"`). Se ausente em ledger legado, equivale a `"inherit"`. |
| `units[]` | `reasoning_effective` | `string` | Sim (em novas execuções) | String não vazia (nível efetivo informado pelo host, `"não suportado pelo host"` ou `"não informado pelo host"`). Se ausente em ledger legado, equivale a `"não informado pelo host"`. |

**Exemplo JSON estritamente válido de `ledger.json` estendido (compatível com F08, F09, F10 e F11):**

```json
{
  "run_id": "20261219T030000Z-pipeline",
  "pipeline_mode": "continuous-spec-dev",
  "project_root": "/abs/path/to/repo",
  "integration_branch": "main",
  "started_at": "2026-12-19T03:00:00Z",
  "updated_at": "2026-12-19T03:18:00Z",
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
        "reasoning_resolved": "Medium"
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
      "worktree": "/tmp/repo-sdd-20261219T030000Z-pipeline/F02",
      "blocked_reason": null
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
      "started_at": "2026-12-19T03:02:00Z",
      "finished_at": "2026-12-19T03:08:00Z"
    },
    {
      "unit_id": "F02-P1-U1",
      "feature": "F02",
      "stage": "dev",
      "phase": "1",
      "role": "implementation",
      "worker_id": "w-dev-02",
      "worktree": "/tmp/repo-sdd-20261219T030000Z-pipeline/F02",
      "base_commit": "2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c",
      "tested_commit": null,
      "attempt": 1,
      "model_origin": "explicit",
      "model_requested": "Gemini 4 Neon",
      "model_resolved": "Gemini 4 Neon",
      "model_effective": "não informado pelo host",
      "reasoning_origin": "explicit",
      "reasoning_requested": "Medium",
      "reasoning_resolved": "Medium",
      "reasoning_effective": "não suportado pelo host",
      "context_free_pct": 74,
      "artifact_path": null,
      "status": "running",
      "started_at": "2026-12-19T03:10:00Z",
      "finished_at": null
    }
  ],
  "orchestration_deviations": [
    {
      "timestamp": "2026-12-19T03:02:05Z",
      "type": "tool-registry-fallback",
      "unit_id": "F02-SPEC-U1",
      "actionability": "user-action",
      "reason": "unknown component: tool \"Read\" not found in registry",
      "requeue_opportunity": "python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force"
    },
    {
      "timestamp": "2026-12-19T03:15:10Z",
      "type": "readonly-shell-elevation",
      "unit_id": "F02-P1-U2",
      "actionability": "harness-limitation",
      "reason": "readOnlyShellCapability=acoplado-a-write-tools exigiu EnableWriteTools=true em test-runner-worker (write_files=[]); auditoria pré/pós-unidade do working tree aprovada sem mutações",
      "requeue_opportunity": "migrar test-runner-worker para EnableWriteTools=false quando o harness expuser readOnlyShellCapability=desacoplado"
    }
  ]
}
```

### 6.3 Extensão do Plano Inicial, `checkpoint.md` e Relatório Final

- **Plano Inicial (`model-selection.md` Seção 3, `feature-builder/SKILL.md` Passo 5.1, `orchestrator-builder/SKILL.md` Seção 1.4):** exibe `Planejamento interativo (--model-plan): ativado (fonte: <session|cli-local-config|informative-reference>) | desativado (padrão inherit)` e, para cada papel/grupo configurado, registra `modelo=<origem/solicitado/resolvido>` e `reasoning=<reasoning_origin/reasoning_requested/reasoning_resolved/reasoning_effective>`.
- **`checkpoint.md` (`wave-execution.md` Seção 2.2 e `dag-scheduler.md` Seção 6.2):** estende a linha `Política de modelos` para incluir explicitamente `Política de modelos e reasoning (--model-plan: on|off)` com os campos `reasoning_origin`, `reasoning_requested`, `reasoning_resolved` e `reasoning_effective` por papel/grupo, permitindo retomada limpa pós-rollover sem perder preferências aceitas.
- **Relatório Final (`feature-builder/SKILL.md` Passo 10 e `orchestrator-builder/SKILL.md` Passo 4):** ao lado das linhas de modelo por papel/grupo, registra obrigatoriamente `reasoning_origin`, `reasoning_requested`, `reasoning_resolved` e `reasoning_effective` (incluindo os literais `não suportado pelo host` ou `não informado pelo host` quando aplicável).

---

## 7. Estratégia de Testes

Todos os testes determinísticos novos utilizam **Python 3.9+ (`stdlib` pura + `unittest`, zero dependências externas)** seguindo a decisão `D02` do roadmap e o padrão de `tests/test_harness_adaptation.py` e `tests/test_orchestrator_contracts.py`. Os 39 testes Python pré-existentes e os 20 testes OpenCode são executados integralmente como gate de regressão.

### Estrutura de Arquivos de Teste

| Arquivo de Teste | Tipo | Alvo | Meta de Cobertura |
| --- | --- | --- | --- |
| `sdd-builder/tests/test_model_plan.py` | Unitário, Integração e E2E contratual | Contratos de `--model-plan`, descoberta de catálogo em 3 níveis nos 6 harnesses, fluxo interativo por 6 papéis/grupos, validação real (zero simulação), bloqueio não interativo/CI, propagação `work-unit`/`spec-worker`, parse JSON da Camada 1 (`reasoning_*`), paridade de agentes e `README.md` | 100% dos 6 critérios de aceitação da F11 + 4 cenários de erro + integração cross-feature |
| `sdd-builder/tests/test_packaging.py` | Regressão / Integração | 13 agentes sincronizados, 7 skills compartilhadas, 5 empacotamentos físicos, `--check --json` | 100% verde sem alteração |
| `sdd-builder/tests/test_contracts.py` | Regressão / Integração | Contratos F08 (capacidades, fallback `define_subagent`, Apple/Xcode) | 100% verde sem alteração |
| `sdd-builder/tests/test_orchestrator_contracts.py` | Regressão / Integração | Contratos F09 (Passo 0, DAG plano, Camada 1, single-writer) | 100% verde sem alteração |
| `sdd-builder/tests/test_harness_adaptation.py` | Regressão / Integração | Contratos F10 (6 harnesses, Modo A/B, workers sem colisão, auditoria shell) | 100% verde sem alteração |
| `sdd-builder/opencode/tests/{install,runtime}.test.mjs` | Regressão / Integração | Adaptador OpenCode 2.2.6 (`npm run check && npm test`: `sdd_models`, `sdd_dispatch`, 13 agentes, 8 recursos) | 100% verde sem alteração |

### Funções de Teste em `sdd-builder/tests/test_model_plan.py` (`TestModelPlanContracts`)

| Função de Teste | Casos (`tests.md`) | Descrição | Asserções Principais |
| --- | --- | --- | --- |
| `test_default_behavior_preserved_without_model_plan` | `TC01` | Retrocompatibilidade 100% quando `--model-plan` está ausente | Verifica em `model-selection.md`, `parallel-execution.md`, `feature-builder/SKILL.md`, `spec-builder/SKILL.md`, `orchestrator-builder/SKILL.md` e agentes `sdd-builder`/`sdd-spec-builder`/`sdd-feature-builder` que `--model-plan` é opt-in e que sem a flag prevalecem `implementation-model=inherit`, `test-model=inherit`, sem perguntas obrigatórias nem bloqueio. |
| `test_dynamic_catalog_discovery_order_and_six_harnesses_reference` | `TC02` | Ordem estrita 1 → 2 → 3 de descoberta e matriz informativa dos 6 harnesses | Verifica na Seção 6 de `model-selection.md` a precedência exata (sessão → CLI/config local sem credenciais → matriz informativa sem presumir acesso da conta) e as famílias/níveis de `reasoning` de todos os 6 harnesses (`Antigravity Agy CLI`: `Gemini 4 Neon`, `Hydrogen`, `Helium`, `Opus 5.5` + `Low`/`Medium`/`High`/`XHigh`; `Codex`: `GPT Astra 6.3`, `GPT Sol 6.2` + `reasoning` effort; `Claude Code`: `Opus 5.5`, `Sonnet 5.5` + effort; `OpenCode`: `providerID/modelID` via `sdd_models`; `Pi`; `Agent do Grok Build` / `Cursor`). |
| `test_interactive_role_group_selection_and_inherit_preservation` | `TC03` | Seleção interativa pelos 6 papéis canônicos, atalhos de grupo e `inherit` pré-mutação | Verifica em `model-selection.md`, `feature-builder/SKILL.md`, `spec-builder/SKILL.md` e `orchestrator-builder/SKILL.md` a exibição de catálogo + fonte, suporte aos 6 papéis (`spec`, `implementation`, `integration`, `test-authoring`, `test-execution`, `diagnostic`), atalhos por grupo, preservação de `inherit` nos papéis não alterados e execução estritamente antes de iniciar `spec`, editar arquivos ou marcar `in-progress`. |
| `test_strict_harness_validation_and_zero_prompt_simulation` | `TC04` | Validação contra mecanismo real do harness e proibição de simulação textual | Verifica em `model-selection.md`, `parallel-execution.md`, `feature-builder/SKILL.md`, `spec-builder/SKILL.md`, `orchestrator-builder/SKILL.md` e `work-unit/SKILL.md` o bloqueio em modelo/`reasoning` incompatível (informando papel, valor solicitado, motivo e alternativas reais, sem substituir silenciosamente por `inherit`) e a proibição absoluta de simular modelo ou `reasoning` no texto do prompt. |
| `test_unsupported_reasoning_host_and_informative_only_fallback` | `TC05` | Cenários de fronteira: host sem `reasoning` nativo e catálogo somente informativo | Verifica em `model-selection.md` e `work-unit/SKILL.md` o literal `não suportado pelo host` com confirmação obrigatória diante de `reasoning` explícito, e o tratamento de catálogo exclusivamente informativo (sem presumir conta, bloqueando override não verificável até confirmação/ajuste). |
| `test_noninteractive_ci_batch_blocks_immediately_with_explicit_overrides` | `TC06` | Cenário negativo: `--model-plan` em execução não interativa / CI / batch | Verifica em `model-selection.md`, `parallel-execution.md`, `feature-builder/SKILL.md`, `spec-builder/SKILL.md`, `orchestrator-builder/SKILL.md` e `sdd-builder` o bloqueio imediato (`MP001`) sem espera indefinida nem mutação de arquivos/roadmap, listando a sintaxe de overrides explícitos (`implementation-model`, `test-model`, `spec-model`, `reasoning`, `*-reasoning`). |
| `test_self_contained_packet_propagates_model_and_reasoning` | `TC07` | Propagação no Pacote Autocontido (`work-unit` e `spec-worker`) e retorno do worker | Verifica em `work-unit/SKILL.md`, `parallel-execution.md`, `spec-builder/SKILL.md`, `orchestrator-builder/SKILL.md` e `sdd-test-specialist` (3 árvores) os campos `reasoning_origin`, `reasoning_requested`, `reasoning_resolved` e `reasoning_effective` na entrada/retorno, além da proibição de o worker alterar ou simular seu próprio modelo/`reasoning`. |
| `test_layer1_ledger_checkpoint_plan_and_report_reasoning_audit_fields` | `TC08` | Auditoria `reasoning_*` em `ledger.json` (parse `json.loads`), `checkpoint.md`, Plano Inicial e Relatório Final | Faz `json.loads` estrito de TODOS os blocos ` ```json ` em `wave-execution.md` e `dag-scheduler.md` validando `reasoning_origin` ∈ `{explicit, preference, default}`, `reasoning_requested`, `reasoning_resolved` e `reasoning_effective` em cada unidade (e retrocompatibilidade com F08/F09/F10), e valida Plano Inicial, `checkpoint.md` e Relatório Final. |
| `test_override_syntax_precedence_and_group_granularity_rules` | `TC09` | Precedência de overrides individuais vs. grupos e preservação do orquestrador | Verifica em `model-selection.md`, `parallel-execution.md`, `feature-builder/SKILL.md` e `orchestrator-builder/SKILL.md` a precedência papel individual > grupo > preferência > `inherit`, o isolamento de override (outros papéis permanecem `inherit`) e a preservação do modelo/`reasoning` do orquestrador. |
| `test_cross_feature_coherence_agents_skills_and_readme` | `TC10` | Integração ponta a ponta `F01/F03/F04/F05/F08/F09/F10 → F11`, paridade nas 3 árvores e `README.md` | Valida paridade byte-a-byte nas 3 árvores dos 4 agentes atualizados (`sdd-builder`, `sdd-spec-builder`, `sdd-feature-builder`, `sdd-test-specialist`), ausência de `tools:` em `antigravity-agents/`, manutenção de 13 agentes + 7 skills + 5 empacotamentos físicos (0 diretórios extras), zero nomes legados colididos e documentação completa em `README.md`. |
| `test_full_multihost_validation_and_model_plan_contract_e2e` | `TC14` | Validação E2E contratual e CLI `--check --json` contra o repositório real | Executa `scripts/antigravity_packaging.py --check --json` via subprocesso confirmando exit code `0`, `status: "ok"`, 13 agentes, 7 skills e 0 ferramentas proibidas, e valida a cadeia completa `sdd-builder` → `model-selection.md` → `spec-builder`/`work-unit`/`parallel-execution.md` → `wave-execution.md`/`dag-scheduler.md` → `feature-builder`/`orchestrator-builder` → `README.md`. |

**Comandos de verificação de regressão e integração (TC11, TC12, TC13):**
- `python3 -m unittest discover -s sdd-builder/tests -v` (39 testes pré-existentes + 11 testes de `test_model_plan.py` = 50 testes verdes)
- `python3 sdd-builder/scripts/antigravity_packaging.py --check --json`
- `cd sdd-builder/opencode && npm run check && npm test` (20/20 testes verdes)
