---
name: spec-builder
description: >
  Generates technical implementation spec, plan and test-case spec for one or more features
  based on the PRD, codebase analysis and iterative clarification. Supports batch mode for
  generating multiple features from the same wave in parallel. Use when: turning PRD features
  into implementation-ready specs, planning a feature before coding, or spec'ing a whole
  execution wave. Keywords: "spec", "technical spec", "implementation plan", "spec feature",
  "wave", "tests spec".
---

# Feature Specs Builder

## Contrato de execução por solução

Com pacote `mode=solution`, estas regras prevalecem sobre batch local, entrevistas,
permissões de escrita e avisos de dependência das seções seguintes. Consulte
[Contratos da solução](../solution-builder/references/contracts.md).

1. Resolva `PROJECT_ROOT`, PRD, roadmap e uma única feature do pacote. Contexto novo
   por feature, sem fan-out interno e sem herdar o chat da solução. Múltiplos IDs ou
   diretório fora do projeto retornam `blocked`. Explore padrões somente nesse projeto,
   excluindo `docs/solutions/**`; contratos externos são somente os `readFiles` concedidos.
2. Revalide hashes das entradas e de cada provider (`contractRevision` esperada, inclusive fragmento). Não invente endpoint/schema nem altere contrato externo.
3. O portão externo exige contrato validado, não implementação do provider. Dependências locais/Foundation pendentes bloqueiam liberação (sem "Continue anyway?" ou Auto-Accept).
4. Com `autoAccept=true`, aplique só decisões técnicas de batch registrando premissas; sem auto-aceite, mantenha entrevista (ou devolva perguntas se filho não interativo).
5. Gere os 3 documentos em `<PROJECT_ROOT>/docs/<ID>-<nome>/` no idioma local, registrando links/revisões consumidas e cobrindo contratos/erros externos em `tests.md`.
6. No Step 5, **não escreva no roadmap**: retorne `setSpecPath` com precondições, paths, revisões e evidências (`status` intacto). Somente o orquestrador aplica `specPath`, `contractRevision`, `docs/solutions/` e commits.

**References & Templates:**
- [feature-template.md](references/feature-template.md) — template para `spec.md` e `plan.md`.
- [tests-template.md](templates/tests-template.md) — template e regras de `tests.md` (Step 4.3).
- [batch-mode.md](references/batch-mode.md) — fluxo completo de Batch Mode (B.1–B.6 e Auto-Accept Policy).
- [edge-cases.md](references/edge-cases.md) — edge cases completos (input, PRD, batch, `MP001`–`MP005`).
- [fallback-protocol.md](../feature-builder/references/fallback-protocol.md) — protocolo oficial `define_subagent` (Modo A, Modo B, Grok Build).

Generate implementation-ready technical specifications based on the project's PRD and codebase patterns (**Step 2 of the SDD journey**). Three modes:
- **Single-feature mode (default):** one feature at a time (`F01`, `F02`...), interactive Steps 1–6.
- **Batch mode:** multiple features of the same wave in bounded parallel batches (`min(max-workers, available_host_slots)`, default `3`), auto-accepting recommendations. See [batch-mode.md](references/batch-mode.md).
- **Modo Delegado de Revisão Pré-Voo / Análise de Lacunas (Pre-flight Gap Analysis):** quando já existem PRD e specs parciais a auditar contra o código, despache workers filhos somente leitura em contexto limpo (`min(max-workers, available_host_slots)`, padrão `3`, reciclando slots), retornando (1) divergências `arquivo:linha`, (2) lacunas de contrato/AC/teste, (3) decisões propostas e (4) itens que exigem aprovação do usuário. Em incompatibilidade Modo A/B, aplique [fallback-protocol.md](../feature-builder/references/fallback-protocol.md) (`prd-reviewer-worker`, `EnableWriteTools: false`).

**Output:** 3 files in `docs/<feature-id>-<kebab-name>/`: `spec.md` (7 sections), `plan.md` (phases & steps), `tests.md` (test cases). `<kebab-name>` is derived from PRD Section 6 name (lowercase, hyphens, `[a-z0-9-]`).

## Language rule

Write all three documents in the **same language as the PRD**: (1) `lang` field in `docs/prd_map_progress.json` (authoritative); (2) detect from PRD body if roadmap missing; (3) ask in single-feature mode (or use apparent PRD language and document assumption in Batch Mode). Code identifiers, paths, HTTP verbs, SQL keywords, and library names stay original.

## Planejamento de modelos e esforço de raciocínio (`--model-plan`)

Aplique a Seção 6 de [model-selection.md](../feature-builder/references/model-selection.md) uma vez por execução, **antes de iniciar `spec`, editar arquivos, atualizar `specPath` ou marcar `in-progress`**. A Etapa 2 nunca altera `status`.

- `--model-plan` é **opt-in** (desativado por padrão). Sem a flag, não abra seletores; sem overrides/preferências, mantenha `implementation-model=inherit`, `test-model=inherit` e `reasoning=inherit`, sem perguntas obrigatórias nem bloqueio.
- Aceite `<papel>-model` e `<papel>-reasoning` para os seis papéis (`spec`, `implementation`, `integration`, `test-authoring`, `test-execution`, `diagnostic`) e atalhos `programação` (`implementation-model`/`implementation-reasoning`), `testes` (`test-model`/`test-reasoning`) e `todos` (`all-models`/`reasoning`).
- Precedência (modelo e esforço separados por papel): **papel individual > grupo específico > todos > escolha interativa confirmada > preferência aceita > `inherit`** (`explicit` / `preference` / `default`). Preserva modelo/esforço do orquestrador principal.
- Com `--model-plan`, identifique `harnessToolProfile` e descubra o catálogo na ordem: `session` (schema/enum) → `cli-local-config` (sem credenciais) → `informative-reference` (“referência informativa (acesso da conta não verificado)”).
  - **Sem canal interativo (CI/headless/batch)**, mesmo com overrides: bloqueio imediato `MP001`, sem esperar, sem criar/editar arquivos nem alterar `specPath` ou `status` em `docs/prd_map_progress.json`. Inclua harness, fonte, opções descobertas e exemplos (`spec-model=<ID> spec-reasoning=<nível>`, `implementation-model=<ID> test-model=<ID> reasoning=<nível>`).
  - **Com canal interativo** (inclusive batch): exiba harness, fonte, modelos e níveis de `reasoning` (ou limitação) e permita escolher por papel ou grupo mantendo `inherit` nos não alterados.
- Valide cada par contra o mecanismo real/nativo do harness; é proibido simular modelo ou `reasoning` no texto do prompt. `MP002`/`MP003` bloqueiam o despacho afetado informando papel, valor solicitado, motivo e alternativas reais, sem substituir silenciosamente por `inherit`. Para `MP004`/`MP005`, veja [edge-cases.md](references/edge-cases.md).
- **Feature individual:** com `spec` ≠ `inherit`, despache um `spec-worker` em contexto limpo (mediando a entrevista do Step 2, sem Auto-Accept). **Pacote delegado:** `spec-worker` consome os valores resolvidos sem repetir seleção nem alterar roadmap.

## Execution Steps (6 Steps)

### Step 1: Resolve Input and Pre-Analysis

Antes de 1.1, aplique o planejamento acima na entrada individual (`spec-worker` já despachado segue direto para 1.1).

- **1.1 Identify PRD and target feature:** aceite ID, nome, caminho ou combinação. Localize PRD (`docs/PRD.md`, `PRD.md` etc.); **PRD é obrigatório** (sem ele, oriente a usar `prd-builder`). Se múltiplos PRDs ou referência ambígua, pergunte. Leia `docs/prd_map_progress.json` (`lang` e `status`); se `done`, confirme se deseja re-spec.
- **1.2 Check dependency readiness & Foundation features:** leia Seção 8 do PRD e confirme dependências no código (fonte da verdade). Se alguma pendente, avise e peça confirmação (`Continue anyway?`). Para `Foundation Features`, classifique em `greenfield` (zero Foundations implementadas), `Partial Foundation` ou `Foundation complete` por arquivos característicos (não por scaffolding genérico). Em `greenfield`/`Partial Foundation`, alerte se o alvo não for uma Foundation pendente. *(Batch Mode: orquestrador resolve em B.2/B.3.)*
- **1.3 Codebase Pattern Discovery (two layers):** obrigatório quando codebase não vazio.
  - **Layer 1 — Baseline (piso):** runtime/linguagem, framework/layout, DB/acesso a dados, autenticação, estilo de API/erros, validação, testes, error handling, estrutura/nomenclatura.
  - **Layer 2 — Broad exploration:** decisões arquiteturais, idioms, logging/observability, config, deploy, i18n, a11y (8–15 padrões típicos).
  - Registre explicitamente a **tecnologia primária detectada** em Technical Decisions/Assumptions (lida pelo `feature-builder`).
- **1.4 Empty codebase handling:** se vazio/só scaffolding, pule discovery e pergunte stack transversal no Step 2 (Batch Mode aplica Auto-Accept bootstrap).
- **1.5 Load PRD feature data:** nome/ID, `Consumes`, `Provides`, `Core Scope`, `Full Scope additions`, `Capabilities`, `Experience`, `Error Handling`, ACs da Seção 9 e critérios *Cross-Feature Integration* relacionados.
- **1.6 Present understanding:** apresente feature, resumo técnico, padrões observados (ou empty codebase), idioma e blocos carregados. *(Batch Mode pula.)*

### Step 2: Interview

*(Batch Mode substitui pela Auto-Accept Policy em [batch-mode.md](references/batch-mode.md).)*
Entreviste **uma pergunta por vez** com resposta recomendada, caminhando pela árvore de decisões. Se `Core Scope` e `Full Scope additions` existirem, pergunte primeiro qual escopo cobrir. **Anti-redundância:** não pergunte o que já está no PRD, codebase ou specs anteriores; explore em vez de perguntar. Foque em arquitetura interna, schema/índices, assinaturas de endpoints, validações omitidas, nomes de arquivos, bibliotecas novas e edge cases.

### Step 3: Summary and Assumptions

Resuma decisões técnicas, premissas (derivadas de PRD, codebase e respostas) e rastreabilidade dos blocos do PRD. *(Batch Mode trata defaults Auto-Accept como premissas explícitas.)*

### Step 4: Generate Documents

Scaling por complexidade: `trivial` (1–2 fases, 2–4 passos), `simple` (2–3, 5–8), `medium` (3–4, 10–15), `complex` (4–5, 15–25).
- **4.1 `spec.md`** — use [references/feature-template.md](references/feature-template.md) (7 seções em `medium`/`complex`; API/DB opcionais em `trivial`/`simple`). Mapeamento PRD → SPEC:

| PRD block | `spec.md` destination |
|---|---|
| `Consumes` / `Provides` | Scope (input/output contracts) + API Contracts (se API) |
| `Core Scope` | Scope → `Included` |
| `Full Scope additions` | Scope → `Deferred` (Core only) ou `Included` (Core + Full) |
| `Capabilities` / `Experience` | Requirements / Business Rules & UX Flows |
| `Error Handling` | Error Handling section |
| Section 9 per-feature ACs | Testing Strategy → acceptance tests |
| Section 9 Cross-Feature Integration | Testing Strategy → integration tests |

- **4.2 `plan.md`** — use [references/feature-template.md](references/feature-template.md): Prerequisites + fases com passos numerados de alto nível (O QUÊ fazer, 1–3 frases; nunca COMO).
- **4.3 `tests.md`** — siga [templates/tests-template.md](templates/tests-template.md): IDs `TC01, TC02...` únicos/sequenciais; rastreie 100% dos ACs, *Cross-Feature Integration* e `Error Handling`; cubra happy path, limites e falhas; descreva comportamento (sem corpo real de teste). Omita E2E sem UI.

### Step 5: Validate and Save

Valide antes de salvar:
- **SPEC:** seções requeridas (7 para medium/complex), Component Overview com caminhos completos, exemplos JSON/SQL quando incluídos, Testing Strategy com funções específicas, `Consumes`/`Provides` e *Cross-Feature Integration* mapeados, **tecnologia primária detectada** registrada.
- **PLAN:** passos numerados `**N. Component** - <1-3 frases>`, sem detalhes de implementação/estimativas/fases de teste.
- **TESTS:** 100% dos ACs na tabela de rastreabilidade, campos completos por TC, IDs únicos/sequenciais, casos negativos/borda, consistência com Testing Strategy.
- **Todos:** idioma da Language rule.

Salve em `docs/<feature-id>-<kebab-name>/{spec.md,plan.md,tests.md}` e verifique os 3 arquivos com leitura. Atualize apenas `specPath` no roadmap via [progress-tracker](../progress-tracker/SKILL.md) (nunca altere `status`; em delegação/Batch Mode, retorne o caminho ao orquestrador).

### Step 6: Output Result

Informe os 3 caminhos, complexidade, número de fases e número de TCs. Inclua `model_origin`, `model_requested`, `model_resolved`, `model_effective`, `reasoning_origin`, `reasoning_requested`, `reasoning_resolved` e `reasoning_effective` (use `não informado pelo host` ou `não suportado pelo host` quando aplicáveis; nunca deduza do prompt).

## Batch Mode

Ativado por múltiplos IDs (`F01 F02`), referência de onda (`wave 3`) ou mistura da mesma onda. **Regra same-wave:** todas as features devem pertencer à mesma onda (Seção 8 do PRD). Leia [batch-mode.md](references/batch-mode.md) para B.1–B.6 e a Auto-Accept Policy completa.

- **B.1–B.4:** valide `--model-plan` (`MP001` sem interação), localize PRD/roadmap, classifique Foundations (B.2) e dependências (B.3), apresente plano consolidado e aguarde `"yes"` explícito.
- **B.5:** Foundations sequenciais (greenfield/Partial Foundation) e demais em paralelo até `min(max-workers, available_host_slots)` (padrão `3`), em contexto limpo não bifurcado (`cleanContextParam`) com reciclagem de slot. Cada `spec-worker` recebe no Pacote Autocontido: ID, PRD, idioma, `model_origin`, `model_requested`, `model_resolved`, `reasoning_origin`, `reasoning_requested`, `reasoning_resolved`, proibição de trocar/alterar ou simular modelo e `reasoning` (retorna `model_effective` e `reasoning_effective`), Steps 1–6, Auto-Accept Policy, proibição de escrever em `docs/prd_map_progress.json` e retorno compacto. Em Modo A (`subagentToolRegistry = incompatível-claude-tools`, erro literal `unknown component: tool "<Nome>" not found in registry`), Modo B (`silent-tool-starvation`: agente pré-declarado sem `tools:` instanciado apenas com `read_file` — aborte imediatamente a tentativa incompleta) ou Grok Build: com `dynamicSubagentFallback = disponível (define_subagent)`, crie `spec-builder-worker` (`EnableWriteTools: true`) ou `prd-reviewer-worker` (`EnableWriteTools: false`, leitura pura), preservando `model: inherit` (ou override válido); é proibido degradar para execução inline ou perder paralelismo quando `define_subagent` estiver disponível; registre `tool-registry-fallback` (separado de `readonly-shell-elevation`) em **Desvios de Orquestração** com `unit_id`, `actionability` (`user-action` | `harness-limitation`), `reason` e `requeue_opportunity` (`python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force`). Com `dynamicSubagentFallback = indisponível`: em single-project aplique degradação sequencial/inline controlada com registro em **Desvios de Orquestração** (`tool-registry-fallback` + `inline-unit`); em `mode=solution`, interrompa sem executar inline no chat da solução e retorne `blocked` com handoff estruturado para nova sessão isolada (ver [fallback-protocol.md](../feature-builder/references/fallback-protocol.md)).
- **B.6:** orquestrador é único escritor de `specPath` (um lock para o lote) e emite relatório consolidado com auditoria `model_*`/`reasoning_*` e **Desvios de Orquestração**.

## Rules

**Always:**
- Gerar 3 arquivos (`spec.md`, `plan.md`, `tests.md`) no idioma do PRD e validar antes de salvar.
- Executar Pattern Discovery em 2 camadas (baseline + broad) e registrar a tecnologia primária detectada.
- Mapear 100% dos blocos do PRD e rastrear cada AC a pelo menos 1 TC em `tests.md`.
- Manter entrevista iterativa (1 pergunta por vez, com recomendação, pulando o que já está no PRD/código).
- Atualizar `specPath` somente pelo orquestrador em delegação; preservar `inherit` sem escolhas e auditar os 8 campos de modelo/`reasoning`.

**Always (Batch Mode):**
- Validar same-wave, limitar concorrência a `min(max-workers, available_host_slots)` (padrão `3`) com contexto limpo e reciclagem, aguardar confirmação em B.4, Foundations sequenciais, aplicar Auto-Accept Policy, bloquear `--model-plan` sem interação (`MP001`) e aplicar [fallback-protocol.md](../feature-builder/references/fallback-protocol.md) nos Modos A/B (sem degradar para inline com `define_subagent` disponível).

**Never:**
- Colocar código real em `spec.md`, corpo real de testes em `tests.md`, decisões arquiteturais/estimativas/fases de teste em `plan.md` ou metadados Feature ID/Data/Versão.
- Prosseguir sem PRD, alterar `status` no roadmap ou simular modelo/`reasoning` no texto do prompt (ou substituir `MP002`/`MP003` silenciosamente por `inherit`).
- *(Batch Mode)* misturar ondas, paralelizar Foundations pendentes, compartilhar Pattern Discovery, deixar subagentes escreverem no roadmap, cancelar irmãos por falha isolada, degradar para inline com `define_subagent` disponível ou executar inline em `mode=solution` sem `define_subagent` (`blocked` com handoff estruturado).

## Edge Cases

Detalhes completos em [edge-cases.md](references/edge-cases.md). Principais códigos de bloqueio:
- **`MP001`:** `--model-plan` sem canal interativo (CI/batch) → bloqueio imediato antes de escrever ou alterar roadmap.
- **`MP002` / `MP003`:** modelo ou `reasoning` incompatível → bloqueie o despacho informando papel, valor solicitado, motivo e alternativas reais; nunca substitua silenciosamente por `inherit`.
- **`MP004` / `MP005`:** sem controle nativo de `reasoning` (`não suportado pelo host`) ou catálogo apenas informativo → exija confirmação explícita ou ajuste.
- **Modo A / Modo B / Grok Build:** siga [fallback-protocol.md](../feature-builder/references/fallback-protocol.md). Com `dynamicSubagentFallback = disponível (define_subagent)`, nunca degrade para inline; com `dynamicSubagentFallback = indisponível`, em `mode=solution` retorne `blocked` com handoff estruturado.
