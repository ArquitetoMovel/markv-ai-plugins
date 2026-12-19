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
2. Revalide os hashes das entradas e de cada provider. A SPEC fornecedora precisa estar
   validada e o contrato presente na `contractRevision` esperada, inclusive fragmento.
   Não invente endpoint/schema enquanto aguarda o fornecedor. Não mude o contrato externo.
3. O portão externo da SPEC exige contrato validado, não implementação do provider.
   Dependências locais/Foundation ainda não implementadas bloqueiam a liberação;
   não use "Continue anyway?" nem Auto-Accept para contornar esse portão. Foundations
   greenfield seguem a sequência de especificação/implementação antes de dependentes.
4. Se `autoAccept=true` tiver sido autorizado pelo orquestrador para a onda da solução,
   aplique apenas a política de decisões técnicas do batch, registrando premissas.
   Uma janela continua tratando uma feature. Sem auto-aceite, mantenha entrevista;
   se o filho não puder interagir, devolva perguntas/decisões pendentes para handoff.
5. Gere os três documentos em `<PROJECT_ROOT>/docs/<ID>-<nome>/`, no idioma local.
   Registre links, caminhos e revisões consumidas na SPEC e cubra os contratos/erros
   externos em `tests.md`. Use os checklists normais; revalide contratos antes do retorno.
6. No Step 5, **não escreva no roadmap**. Retorne `setSpecPath` com precondições, paths,
   revisões e evidências de validação. `status` permanece intacto. A SPEC fornecedora
   retorna também path/fragmento e hash candidato para o root validar e publicar no link.

Somente o orquestrador aplica `specPath` e `contractRevision`. Nenhum filho edita
`docs/solutions/`, faz stage/commit ou despacha outras features. Sem esse pacote,
single e batch por onda local mantêm os contratos atuais.

Generate implementation-ready technical specifications based on the project's PRD and existing codebase patterns. The skill has three modes:

- **Single-feature mode (default):** operates on one feature at a time, identified by its PRD feature ID (F01, F02...), with an interactive interview (Steps 1–6 below).
- **Batch mode:** operates on multiple features from the same wave in bounded parallel batches (`min(max-workers, available_host_slots)`, default `3`), auto-accepting all interview recommendations. Activated automatically when the input contains multiple IDs, a wave reference, or a mix. See the **Batch Mode** section near the end of this file.
- **Modo Delegado de Revisão Pré-Voo / Análise de Lacunas (Pre-flight Gap Analysis):** ativado quando o projeto já possui PRD e specs existentes/parciais que precisam ser auditadas contra a base de código antes de disparar ondas de implementação. Em vez de ler toda a documentação e o código-fonte inline no orquestrador principal, despache workers filhos somente leitura em contexto limpo por onda/feature (respeitando `min(max-workers, available_host_slots)`, padrão `3`, reciclando slots ao concluir) para retornar saídas estruturadas e compactas: (1) divergências entre código e spec com evidência exata `arquivo:linha`, (2) lacunas de contrato/AC/teste, (3) decisões técnicas propostas e (4) itens que exigem aprovação do usuário. Se a invocação do agente pré-declarado falhar no **Modo A** por rejeição explícita no registro de ferramentas (`unknown component: tool "<Nome>" not found in registry`, `subagentToolRegistry = incompatível-claude-tools`) ou no **Modo B** por ausência silenciosa de ferramentas requeridas pelo papel (`subagentToolRegistry = silent-tool-starvation`, ex.: agente pré-declarado sem `tools:` instanciado apenas com `read_file`, sem as capacidades mínimas do papel), aborte a tentativa incompleta e acione imediatamente `define_subagent` (ou override equivalente do harness) com `prd-reviewer-worker` (`EnableWriteTools: false`, leitura pura) conforme o protocolo oficial de fallback em B.5, sem degradar para leitura inline quando a primitiva dinâmica estiver disponível e registrando `tool-registry-fallback` com `unit_id`, `actionability` (`user-action` | `harness-limitation`), `reason` e `requeue_opportunity`. O orquestrador consolida os retornos compactos e decide com o usuário antes de regenerar specs ou iniciar a etapa 3.

This is **Step 2 of the SDD journey**: it reads the PRD produced by `prd-builder`, consumes the roadmap to know which features are still `todo`, and produces the inputs that `feature-builder` implements.

**Output:** THREE files are required:
1. `spec.md` - Technical specification (7 sections)
2. `plan.md` - Implementation plan (phases and steps)
3. `tests.md` - Test case specification for the feature

**Output location:** `docs/<feature-id>-<kebab-name>/spec.md`, `.../plan.md` and `.../tests.md`
- The `<kebab-name>` is derived from the feature's name in the PRD Section 6 (lowercase, spaces → hyphens, special characters removed). Example: `F03. Session Control to File Transfer` → `docs/F03-session-control-file-transfer/`.

## Language rule

The three output documents are written in the **same language as the PRD**. Resolve the language in this order:

1. The `lang` field of `docs/prd_map_progress.json` (authoritative — written by `prd-builder`).
2. If the roadmap is missing or has no `lang`, detect the language from the PRD body text.
3. If detection is inconclusive, ask the user in single-feature mode; in Batch Mode default to the PRD's apparent language and record the assumption.

If the PRD is in pt-BR, `spec.md`, `plan.md` and `tests.md` are in pt-BR. Code identifiers, file paths, HTTP verbs, SQL keywords and library names stay in their original form regardless of the document language — only prose is translated.

---

## Planejamento de modelos e esforço de raciocínio (`--model-plan`)

O orquestrador aplica a seção 6 de [model-selection.md](../feature-builder/references/model-selection.md)
uma vez por execução, **antes de iniciar `spec`, editar arquivos, atualizar `specPath` ou marcar
`in-progress`**. A Etapa 2 nunca altera o `status` da feature.

### Entrada e precedência

- `--model-plan` é opt-in, desativado por padrão. Sem a flag, não abra seletores interativos.
  Sem overrides nem preferências, mantenha `implementation-model=inherit`, `test-model=inherit`
  e `reasoning=inherit`, sem perguntas obrigatórias nem bloqueio por seleção de modelos.
  Mesmo sem a flag, valide e aplique overrides explícitos e preferências aceitas.
- Aceite `spec-model=inherit|<ID>` e `spec-reasoning=inherit|<nível>` para `spec`. Os seis papéis
  (`spec`, `implementation`, `integration`, `test-authoring`, `test-execution`, `diagnostic`)
  aceitam `<papel>-model` e `<papel>-reasoning`. Os atalhos são `programação`
  (`implementation-model` e `implementation-reasoning` para implementação e integração,
  incluindo `spec` apenas no pipeline contínuo), `testes` (`test-model` e `test-reasoning`
  para autoria, execução e diagnóstico) e `todos` (`all-models` e `reasoning`).
- Resolva modelo e esforço separadamente, por papel, nesta ordem de precedência
  **papel individual > grupo específico > todos > escolha interativa confirmada > preferência aceita > `inherit`**.
  Registre `explicit` para overrides e escolhas confirmadas, `preference` para preferências e
  `default` para campos não alterados. Preserve o modelo e o esforço do orquestrador principal.

### Seleção interativa e bloqueio não interativo

Com `--model-plan`, identifique o harness e o `harnessToolProfile`. Descubra modelos e níveis
de `reasoning` em três níveis. Consulte a fonte de descoberta (`discovery_source`) nesta ordem,
começando pelo schema/enum da sessão
(`session`), CLI/configuração local documentada sem credenciais (`cli-local-config`) e,
na falta de catálogo, matriz por família (`informative-reference`) rotulada como
**referência informativa (acesso da conta não verificado)**.

- Sem canal interativo (CI, headless ou batch), mesmo com overrides, retorne imediatamente
  `blocked` (`MP001`), sem espera indefinida, sem criar ou editar arquivos e sem marcar `in-progress`
  ou alterar `specPath` em `docs/prd_map_progress.json`. Inclua harness, fonte, opções descobertas
  e exemplos de overrides explícitos para reexecutar sem a flag, como
  `spec-model=<ID> spec-reasoning=<nível>`, `implementation-model=<ID> implementation-reasoning=<nível>`,
  `test-model=<ID> test-reasoning=<nível>` e `all-models=<ID> reasoning=<nível>`.
- Com canal interativo, inclusive em batch, exiba harness, fonte, modelos e níveis de
  `reasoning` suportados ou a limitação do host. Mostre os seis papéis com overrides
  pré-preenchidos. Permita escolher modelo e/ou esforço por papel ou grupo, mantendo
  `inherit` nos papéis não alterados. Após validar, exiba a matriz no Plano Inicial.

### Validação e despacho com ou sem a flag

Valide cada par resolvido contra o mecanismo real do harness antes do despacho.
Consulte o catálogo sem a flag apenas se necessário. Aplique os valores no parâmetro
nativo da chamada ou no perfil validado, inclusive via `define_subagent`. É proibido
simular modelo ou esforço de raciocínio no texto do prompt. Os campos do pacote servem
para auditoria. Em caso de incompatibilidade, aplique `MP002`–`MP005` em **Edge Cases**.

- **Feature individual:** mantenha o fluxo direto com herança. Se a escolha de `spec`
  exigir um modelo ou esforço diferente de `inherit`, despache um único `spec-worker` em contexto limpo,
  com os metadados de auditoria de B.5. Preserve a entrevista do Step 2, mediada pelo
  orquestrador se necessário, sem Auto-Accept de batch. Apenas o orquestrador atualiza
  `specPath` após validar o retorno. Se o host não puder aplicar a escolha, bloqueie
  antes da escrita, inclusive em qualquer fallback inline.
- **Pacote delegado** (individual, batch, pipeline ou solução): o `spec-worker` consome os
  valores resolvidos, sem repetir a seleção, abrir outro worker ou alterar o roadmap.
  Se o host informar divergência não autorizada, retorne `blocked` antes da escrita.

---

## Execution Steps (6 Steps)

Note: These are internal agent execution steps. The OUTPUT plan document will have 1-5 phases based on feature complexity.

### Step 1: Resolve Input and Pre-Analysis

**Antes de 1.1:** aplique o planejamento acima na entrada individual. Um `spec-worker`
já despachado usa o pacote recebido e segue diretamente para 1.1.

**1.1: Identify the PRD and the target feature**

Accept free-form input from the user. The user may reference the feature by ID (`F03`), by name (`Video Upload`), by path (`docs/PRD.md F03`), or any combination. Resolve the reference:

- Locate the PRD file from the user's reference or look for `docs/PRD.md`, `PRD.md`, or similar conventional locations. If multiple plausible PRDs exist, ask the user which one.
- Identify the target feature within the PRD by ID or name.
- If the input is ambiguous (e.g., "upload" matches multiple features), confirm with the user before proceeding.
- If the referenced feature does not exist in the PRD, list available features from Section 8 and ask the user to clarify.

**PRD is mandatory.** If no PRD is found in the project, stop and instruct the user to generate one first with the `prd-builder` skill. Do not fall back to an unstructured interview.

Also read `docs/prd_map_progress.json` when it exists: use `lang` for the language rule and `status` to detect features already marked `done`. If the target feature is `done`, tell the user and ask whether to re-spec it before continuing.

**1.2: Check dependency readiness and Foundation features (greenfield)**

Read the PRD's Section 8 (Dependency Graph). For every feature in the target feature's `Dependencies` column, check whether it appears to be implemented in the codebase (source files exist matching the feature's scope). The roadmap's `status` is a useful hint, but the codebase is the source of truth. If any dependency is not yet implemented, warn the user: "F<X> depends on F<Y> (not yet implemented). Continue anyway?" Proceed only if confirmed.

If the PRD contains a **Foundation Features** subsection in Section 8, apply these additional checks based on the implementation state of each Foundation feature:

- **Foundation state detection (the correct greenfield signal):** for each feature listed in Foundation Features, check whether it appears implemented in the codebase by looking for one or more characteristic output files that the feature is supposed to create — for example, an ORM schema or migration file for a database Foundation, a session/middleware module for an auth Foundation, a root layout/template file for a layout Foundation, or any equivalent artifact in the stack being used (web framework, backend service, mobile app, etc.). Do NOT rely on the mere presence of generic project markers such as a source folder or a package/manifest file — any scaffolding tool (`create-next-app`, `rails new`, `django-admin startproject`, etc.) already creates those, yet the PRD's Foundation features may still be unimplemented.
  - **Greenfield** = zero Foundation features are implemented yet.
  - **Partial Foundation** = some Foundation features are implemented, others are still pending.
  - **Foundation complete** = every Foundation feature is implemented.
- **Scenario 1 — greenfield + target feature IS a Foundation feature:** proceed without extra warning. This is the expected path for a greenfield project.
- **Scenario 2 — greenfield + target feature is NOT in Foundation Features:** warn the user: "This appears to be a greenfield project (no Foundation feature is implemented yet). F<target> is not a Foundation feature. Foundation features (F<ID>, ...) set up the shared infrastructure and should be implemented first. Recommend starting with F<first-foundation>. Continue with F<target> anyway?" Proceed only if confirmed.
- **Scenario 3 — Partial Foundation (some Foundation features implemented, others pending) and target is not one of the remaining Foundations:** list the pending Foundation features and warn: "Foundation features F<ID1>, F<ID2>... are not yet implemented. Implementing F<target> before these may create file conflicts in the scaffolding. Continue anyway?" Proceed only if confirmed.
- **Foundation complete (mature codebase for Foundation purposes):** skip all Foundation-specific checks. The normal dependency readiness check above is enough.

**Batch Mode note:** In Batch Mode, the orchestrator performs these dependency and Foundation checks once across the whole batch (B.2 and B.3) and filters features before dispatch. Sub-agents skip every "warn the user / Continue anyway?" prompt in this step — assume the check was already resolved by the orchestrator and proceed.

**1.3: Codebase Pattern Discovery (two layers)**

Explore the codebase before writing the spec (before the interview in single-feature mode; before applying the Auto-Accept Policy in Batch Mode) to extract patterns. This is mandatory whenever the codebase is non-empty — do not wait for the user to provide paths.

**Layer 1 — Baseline (floor, not ceiling):** at minimum, extract observable patterns in these categories. Examples are illustrative across multiple stacks — the categories are the stack-agnostic intent.
- Runtime and language (any — Node, Python, Ruby, Go, Java, .NET, Rust, Swift, PL/SQL, etc.)
- Framework and project layout (any — Next.js/Remix, Angular, Django/Flask/FastAPI, Rails, Spring, ASP.NET Core, SwiftUI/UIKit, etc.)
- Database and data access (any — Postgres/MySQL/Mongo/SQLite/Oracle; Prisma/SQLAlchemy/ActiveRecord/GORM/Entity Framework; raw SQL)
- Authentication strategy and library
- API or entry-point style (REST, GraphQL, RPC, CLI, job queue, event handler — whatever the project uses) and response/error format
- Validation approach (typed schemas, runtime validators, manual checks — whatever the codebase prefers)
- Testing framework and style (unit and integration)
- Error handling (exceptions, Result types, error codes, panic/recover, etc.)
- Folder structure and naming conventions

**Layer 2 — Broad exploration (also mandatory):** beyond the baseline, capture any additional pattern you observe that could inform implementation — architectural decisions, codebase idioms, recurring abstractions, logging/observability, config management, deploy conventions, internationalization, accessibility, anything. Do not restrict yourself to the baseline list. A thorough report in a medium project typically has 8-15 patterns.

Record the detected primary technology explicitly in the spec's Technical Decisions or Assumptions section. `feature-builder` reads it to pick the right technology specialist, so an accurate detection here saves a re-detection later.

**1.4: Empty codebase handling**

If the codebase is empty or only has scaffolding (e.g., only `package.json` with defaults, no `src/` implementation yet), skip Layer 1/Layer 2 discovery and instead plan to ask transversal stack questions inline during Step 2 (these questions will only be asked once — on the first feature. Subsequent features will find the answers in the codebase).

**Batch Mode note:** In Batch Mode there is no Step 2 interview. Apply the "Empty codebase bootstrap" row of the Auto-Accept Policy: fall back to industry best practices for the detected stack (or for the scaffolding that exists, if any), and document every bootstrap choice explicitly under the spec's Assumptions/Decisions section.

**1.5: Read the PRD feature data**

Extract the target feature's full definition from the PRD and load it as context for the spec (used by the interview in single-feature mode, and by the Auto-Accept Policy in Batch Mode):
- Feature name and ID
- Consumes block (if present)
- Provides block (if present)
- Core Scope block (if present)
- Full Scope additions block (if present)
- Capabilities
- Experience
- Error Handling (if present)
- Section 9 per-feature acceptance criteria
- Section 9 Cross-Feature Integration criteria that reference this feature (either as the consumer or the provider)

**1.6: Present understanding to the user**

```
Based on my analysis, I understand you want to implement:

**Feature:** F<ID>. <Name>
**Technical Summary:** [1-2 sentences derived from PRD Capabilities + Experience]
**Observed codebase patterns:** [summary of Layer 1 + Layer 2 findings, or "empty codebase — will bootstrap"]
**Output language:** [resolved per the Language rule]
**PRD context loaded:** Consumes, Provides, Core Scope, Full Scope, Capabilities, Experience, Error Handling, acceptance criteria

I need to clarify some technical decisions that the PRD and codebase don't already answer.
```

**Batch Mode note:** Sub-agents skip this step — there is no interactive user to present to. The orchestrator's consolidated plan (B.4) covers shared understanding for the batch.

### Step 2: Interview

**Batch Mode override:** In Batch Mode, this entire step is replaced by the Auto-Accept Policy (see Batch Mode section). Sub-agents skip Step 2 and proceed directly to Step 3 with the Auto-Accept defaults applied. Every "ask the user" instruction below becomes "apply the Auto-Accept default and document the choice in the spec's assumptions".

Interview the user relentlessly about every aspect of this plan until we reach a shared understanding. Walk down each branch of the design tree, resolving dependencies between decisions one-by-one. For each question, provide your recommended answer.

Ask the questions one at a time.

If a question can be answered by exploring the codebase or reading the PRD, explore or read instead of asking.

**Scope question (ask first, when applicable):** If the feature has both `Core Scope` and `Full Scope additions` blocks in the PRD, ask: "Should the spec cover Core Scope only, or Core + Full Scope additions?". If only one of the blocks is present, or neither is present, skip this question and assume the full feature scope.

**Anti-redundancy rule:** Do NOT ask about anything already observable in:
- The PRD's feature definition (Consumes, Provides, Core Scope, Capabilities, Experience, Error Handling)
- The PRD's acceptance criteria for this feature
- The codebase patterns discovered in Step 1.3
- A previously generated `spec.md`, `plan.md` or `tests.md` for another feature in the same project (when those exist and are relevant)

Focus the interview on decisions the PRD and codebase **do not** already answer: internal architecture, database schema details (columns, indexes, constraints), endpoint signatures, validation rules not specified in Capabilities, naming of new files, choice between libraries when patterns aren't established, edge cases not covered by Error Handling.

**Partial PRD specifications:** When the PRD mentions a capability but omits a specific detail (e.g., "chunked upload" without chunk size), ask for the missing detail rather than assuming a default.

**Empty codebase bootstrap:** If Step 1.4 flagged empty codebase, ask transversal stack questions inline during this step (framework, ORM, auth, API style, validation, testing, error handling, folder structure). Once the first feature is implemented, the codebase becomes the reference for subsequent features.

### Step 3: Summary and Assumptions

After receiving answers:
- Summarize technical decisions made
- List assumptions derived from PRD, codebase patterns, and interview answers
- Explicitly note which PRD blocks informed which parts of the spec (traceability)

**Batch Mode note:** In Batch Mode there are no interview answers. Treat each Auto-Accept default that was applied as if it were an interview answer — list it under assumptions, name the policy row that produced it, and flag it so the user can review and override later. Traceability to PRD blocks works the same way as in single-feature mode.

### Step 4: Generate Documents

**Announce:** "Generating THREE documents: SPEC, PLAN and TESTS..."

**Scaling guidance by complexity:**
- trivial: 1-2 phases, 2-4 steps
- simple: 2-3 phases, 5-8 steps
- medium: 3-4 phases, 10-15 steps
- complex: 4-5 phases, 15-25 steps

Note: SPEC document depth (schemas, indexes, migrations) scales with complexity. PLAN steps are always high-level regardless of complexity.

**4.1: Generate SPEC**:
- Scale sections based on COMPLEXITY_LEVEL:
  - trivial/simple: Skip API Contracts and Data Model if not applicable
  - medium/complex: All 7 sections required
- Scale depth within sections based on complexity
- Include JSON examples, SQL migrations, test specifications
- **If FEATURE_CROSS_CUTTING exists:** Include integrated cross-cutting concerns in the Scope section:
  ```
  **Included:**
  - Core feature functionality
  - Integrated from cross-cutting concerns:
  ```

**PRD → SPEC mapping (apply consistently across all specs):**

| PRD block | Spec.md destination |
|-----------|---------------------|
| Consumes | Scope (input contracts) + API Contracts (when the input arrives via API) |
| Provides | Scope (output contracts) + API Contracts (when the output is exposed via API) |
| Core Scope | Scope → "Included" |
| Full Scope additions | Scope → "Deferred" (when user picked Core only) or "Included" (when user picked Core + Full) |
| Capabilities | Requirements / Business Rules |
| Experience | Requirements / UX Flows |
| Error Handling | Error Handling section |
| Section 9 per-feature acceptance criteria | Testing Strategy → acceptance tests |
| Section 9 Cross-Feature Integration criteria (referencing this feature) | Testing Strategy → integration tests |

**4.2: Generate PLAN**:
- Prerequisites section
- Phases with numbered steps (1-3 sentences each, high-level)
- Describe WHAT to do, reference spec for HOW

**4.3: Generate TESTS**:

`tests.md` is the executable-minded companion of the spec's Testing Strategy: the spec says which test files and functions exist, `tests.md` says what each test actually proves. It is the contract `feature-builder` checks the implementation against.

Rules:
- Every acceptance criterion from PRD Section 9 for this feature maps to at least one test case. No orphan criteria.
- Every Cross-Feature Integration criterion referencing this feature maps to an integration test case.
- Every Error Handling scenario in the spec maps to a negative test case.
- Test case IDs are `TC01, TC02, ...`, zero-padded, sequential, unique within the feature.
- Cover happy path, boundary values and failure paths. A feature with only happy-path cases is incomplete.
- Describe behaviour, never implementation code. No code blocks with real test bodies — the test function name plus its assertions is enough.

Structure:

````markdown
# Test Cases: F<ID> <Feature Name>

## Coverage summary

| Type | Cases | Target |
|---|---|---|
| Unit | N | 90% of business rules |
| Integration | N | every Consumes/Provides contract |
| E2E | N | main user flows |

## Traceability

| Acceptance criterion (PRD Section 9) | Test cases |
|---|---|
| User can register with valid email and password | TC01, TC02 |
| Login fails with generic error on wrong credentials | TC05 |

## Unit test cases

### TC01 — <short title>
- **Target:** `<module/function under test>`
- **Type:** unit
- **Preconditions:** <state required before running>
- **Steps:** <what the test does, 1-3 lines>
- **Expected result:** <observable outcome and assertions>
- **Covers:** <acceptance criterion or business rule>

## Integration test cases

### TC10 — <short title>
- **Target:** `<boundary being crossed, e.g. API → service → database>`
- **Type:** integration
- **Preconditions:** <fixtures, seeded data, running dependencies>
- **Steps:** <request or invocation performed>
- **Expected result:** <status, payload shape, persisted state>
- **Covers:** <cross-feature integration criterion>

## E2E test cases (when the feature has a user-facing flow)

### TC20 — <short title>
- **Target:** <user journey>
- **Type:** e2e
- **Preconditions:** <environment and authenticated state>
- **Steps:** <user actions in order>
- **Expected result:** <what the user sees and what changed in the system>
- **Covers:** <acceptance criterion>

## Out of automated scope

- <checks that must stay manual, and why>
````

Omit the E2E section for features with no user-facing surface. Omit the "Out of automated scope" section when everything is automatable.

Use the following template to generate `spec.md` and `plan.md`: `references/feature-template.md`

**Announce:** "All three documents ready. Proceeding to save..."

### Step 5: Validate and Save

**Validate before saving:**

SPEC document:
- [ ] Required sections present (all 7 for medium/complex, skip API/DB if N/A for trivial/simple)
- [ ] Component overview has complete file paths
- [ ] API contracts have JSON examples (if included)
- [ ] Data model has column types, indexes, constraints (if included)
- [ ] Testing strategy has specific test functions
- [ ] PRD blocks mapped correctly per the PRD → SPEC table
- [ ] Consumes/Provides from PRD are reflected in Scope or API Contracts
- [ ] Cross-Feature Integration criteria from PRD Section 9 that reference this feature appear as integration tests
- [ ] Detected primary technology is recorded in Technical Decisions or Assumptions

PLAN document:
- [ ] Numbered steps across phases
- [ ] Format: **N. Component** - High-level paragraph (1-3 sentences)
- [ ] Steps describe WHAT, not HOW (spec has details)

TESTS document:
- [ ] Every acceptance criterion of this feature appears in the traceability table
- [ ] Every test case has target, type, preconditions, steps, expected result and coverage link
- [ ] Test case IDs are unique and sequential
- [ ] Negative and boundary cases exist, not only happy path
- [ ] Test function names referenced in the spec's Testing Strategy are consistent with the cases here

All three documents:
- [ ] Written in the language resolved by the Language rule

**Save the three files to `docs/<feature-id>-<kebab-name>/spec.md`, `.../plan.md` and `.../tests.md`.** Create the folder if it doesn't exist. Verify all three with the Read tool.

**Update the roadmap.** Following the `progress-tracker` skill, set `specPath` of this feature to the generated folder. Do NOT change `status` — spec generation does not start implementation, so the feature stays `todo`. In Batch Mode this update is performed once by the orchestrator after all sub-agents return; sub-agents never write to the roadmap.
Em qualquer despacho delegado, devolva o caminho ao orquestrador para a atualização.

### Step 6: Output Result

Inform the paths of the spec, plan and tests files, the complexity level of the feature, how many phases are in the plan, and how many test cases were specified.

No retorno do papel `spec`, inclua `model_origin`, `model_requested`, `model_resolved`,
`model_effective`, `reasoning_origin`, `reasoning_requested`, `reasoning_resolved` e
`reasoning_effective`. Use apenas valores efetivos reportados pelo host ou
`não informado pelo host`. Sem controle nativo de esforço, registre
`reasoning_effective: "não suportado pelo host"`. Nunca deduza valores do prompt.

---

## Batch Mode

Generate specs for multiple features of the same wave in parallel, auto-accepting all interview recommendations. This mode is a thin orchestration wrapper on top of Steps 1–6: sub-agents run the full single-feature flow; the orchestrator only resolves input, validates, dispatches, updates the roadmap, and reports.

### Activation

The skill enters Batch Mode automatically when the input matches any of these shapes:
- Multiple feature IDs: `F01 F02 F03`
- Wave reference: `wave 3`
- Mix within the same wave: `wave 3 F04`
- Multiple feature names, or names mixed with IDs, as long as all resolve to the same wave

Single-feature input (e.g., `F03`, `Video Upload`) continues to use the interactive flow (Steps 1–6).

### Same-wave rule

All features in a single batch must belong to the same wave (per PRD Section 8).

- Cross-wave input (e.g., `wave 3 wave 4`, or `F04 F05` where F04 is wave 3 and F05 is wave 4) is rejected. Message: "Features from different waves cannot be generated in the same batch. Later-wave specs are richer when generated after earlier waves are implemented, so the codebase has more patterns to observe. Run wave N first."
- Mixing `wave N` with extra feature names/IDs is allowed only if every listed feature belongs to wave N. Any outlier triggers the same rejection.
- Unknown wave number → reject, listing available waves from Section 8.
- Unknown feature ID/name → reject, listing available features.

### Orchestration flow

Step 1 (Resolve Input and Pre-Analysis) is adapted for the batch context as described below. Steps 2–6 are NOT executed by the orchestrator — they run inside each sub-agent, one per feature, per the Auto-Accept Policy.

**B.1: Resolve the batch**

- **Antes de resolver o lote**, aplique o planejamento acima uma vez, inclusive a validação dos overrides sem `--model-plan`. Com a flag e sem canal interativo, retorne `MP001` antes de B.4/B.5. A política de Auto-Accept não autoriza escolhas de modelo ou esforço.
- **Locate the PRD** using Step 1.1 rules (user-provided path, `docs/PRD.md`, `PRD.md`, or similar). If no PRD is found, stop and direct the user to `prd-builder`. If multiple plausible PRDs exist, ask the user which one BEFORE continuing — this is the first possible interactive pause in the orchestrator.
- Read the roadmap for `lang` and current statuses. Pass the resolved language to every sub-agent.
- Parse input into a list of target features (expand waves, merge lists, deduplicate).
- If the PRD has no `Execution Waves` subsection in Section 8 and the input references a wave (e.g., `wave 3`), reject with: "Wave references require a 'Execution Waves' subsection in Section 8 of the PRD, which this PRD does not have. Use feature IDs directly or update the PRD." Do not attempt to synthesize waves.
- If any feature name in the input is ambiguous (matches multiple features in the PRD, e.g., "upload" matches F03 and F11), list the candidates to the user and ask for disambiguation BEFORE proceeding to the rest of B.1. This is the second possible interactive pause before the consolidated plan.
- If any feature ID or name does not exist in the PRD, reject with the list of available features.
- Validate the same-wave rule.
- For each target, check whether `docs/<feature-id>-<kebab-name>/spec.md` already exists. Mark such features as "already has spec".

**B.2: Greenfield and Foundation classification**

Apply the Foundation state detection from Step 1.2 once for the whole batch. Classify each target feature as:
- **Foundation, not implemented** → must run sequentially (shared scaffolding prevents parallelism).
- **Non-Foundation, or Foundation already implemented** → eligible for the parallel pool.

**B.3: Dependency readiness**

For each target feature, check its PRD dependencies (Section 8). If a dependency is not implemented AND is not itself in the current batch, mark the feature as "dependency missing — will abort". Dependencies satisfied by other features in the same batch are acceptable (they'll be spec'd together; implementation order is the user's decision).

**B.4: Present consolidated plan and await confirmation**

Show the plan and await explicit confirmation. Default template:

```
Batch plan for <input>:
- F04 Video Library (Core only) — new
- F07 Background Processing Pipeline (full scope) — already has spec (skip / regenerate?)
- F12 Administration Panel (full scope — no Core/Full split) — new

Mode: parallel (up to min(max-workers, available_host_slots), default 3; slots recycled per feature)   # or "sequential (Foundation detected)" when applicable
Codebase state: Foundation complete   # or greenfield / Partial Foundation
Output language: en   # resolved from the roadmap's lang field
Modelo e esforço (spec) | --model-plan=<on|off> | discovery_source=<fonte ou n/a>
model_origin=<origem> | model_requested=<pedido> | model_resolved=<resolvido> | model_effective=<efetivo>
reasoning_origin=<origem> | reasoning_requested=<pedido> | reasoning_resolved=<resolvido> | reasoning_effective=<efetivo>
Auto-accept: all spec-builder recommendations will be applied
Destination: docs/F04-video-library/, docs/F07-background-processing-pipeline/, docs/F12-administration-panel/

OK to proceed? (yes/no)
```

Per-feature scope tag (choose the right one per PRD shape):
- `(Core only)` — feature PRD has both `Core Scope` and `Full Scope additions` blocks (Auto-Accept picks Core).
- `(full scope)` — feature PRD has only one of the scope blocks, so Core and Full are the same.
- `(full scope — no Core/Full split)` — feature PRD has neither block; entire feature is in scope.

Per-feature status tags: `new`, `already has spec (skip / regenerate?)`, `dependency missing — will abort`, `Foundation, will run sequentially`, `already implemented (Foundation), skipping`.

Proceed only on explicit "yes". On "no" or any negative/ambiguous response, abort cleanly without dispatching sub-agents and without creating any files. If the user wants to change the plan, they re-invoke the skill with updated input. Features marked "already has spec" are skipped by default; the user can request regeneration in the confirmation response (e.g., "yes, regenerate F07").

**B.5: Dispatch sub-agents**

- **Sequential phase (Foundations only, when greenfield or Partial Foundation):** dispatch Foundation sub-agents one at a time in clean, non-forked contexts, waiting for each to complete before starting the next, in the order they appear in PRD Section 8.
- **Parallel phase (bounded concurrency + clean slot recycling):** dispatch remaining sub-agents in bounded batches up to **`min(max-workers, available_host_slots)`** (default **`3`**). Every sub-agent MUST start in a clean, non-forked context (`cleanContextParam`, e.g., `fork_turns=none`, omitted `fork`, or `sdd_dispatch`). As each sub-agent finishes, retire it and recycle its slot for the next queued feature — never fan out unboundedly past host slot limits and never reuse a sub-agent across features.
- No despacho nativo de cada `spec-worker`, aplique o par validado do papel `spec`. Inclua no Pacote Autocontido:
  - The target feature ID and the PRD path
  - The resolved output language
  - Metadados de auditoria de `spec` (`model_origin`, `model_requested`, `model_resolved`, `reasoning_origin`, `reasoning_requested`, `reasoning_resolved`)
  - Proibição de o worker escolher, trocar ou simular seu próprio modelo ou nível de `reasoning`. Retorne `model_effective` e `reasoning_effective` conforme o Step 6, sem repetir o planejamento.
  - Instruction to execute Steps 1–6 of this SKILL.md for that feature
  - The Auto-Accept Policy below, replacing the interactive interview (Step 2)
  - Reminder to save `spec.md`, `plan.md` and `tests.md` per Step 5
  - Explicit instruction NOT to write to `docs/prd_map_progress.json`
  - Devolva somente o resumo compacto com caminhos, complexidade, número de fases e casos de teste, premissas e os oito campos de auditoria do Step 6.

Each sub-agent performs its own Pattern Discovery (Step 1.3) independently — no sharing between sub-agents.

**Protocolo oficial de adaptação e fallback via `define_subagent` (Modo A — rejeição de registro — e Modo B — ausência silenciosa de ferramentas):**

- **Gatilhos determinísticos em runtime:**
  - **Modo A — Rejeição explícita no registro (`subagentToolRegistry = incompatível-claude-tools`):** erro de construção de executor ou resolução de ferramentas ao invocar um agente pré-declarado do plugin, contendo o padrão literal `unknown component: tool "<Nome>" not found in registry` (por exemplo, ferramentas Claude Code `Read`, `Glob`, `Grep`, `Write`, `Edit`, `Bash`, `Task` em harnesses como Antigravity CLI). Classificado como `tool-registry-fallback` com `actionability: "user-action"`.
  - **Modo B — Ausência silenciosa de ferramentas requeridas pelo papel (`subagentToolRegistry = silent-tool-starvation`):** o agente pré-declarado é instanciado sem erro de registro, porém **sem as ferramentas mínimas exigidas pelo papel** (por exemplo, agente pré-declarado em `antigravity-agents/sdd-*.md` sem campo `tools:` instanciado apenas com `read_file`, sem `write_file`/`edit_file`/`run_command`), detectado via pré-voo/introspecção de capacidades do harness ou no primeiro retorno `blocked` do worker por impossibilidade de gravar `spec.md`/`plan.md`/`tests.md` ou executar as ações mínimas do papel.
  - **Grok Build — recusa por tools Copilot:** `Agent refused to start` / `would start with zero tools` com lista `bash, edit, view`. Classifique `tool-registry-fallback`. Despache worker nativo da sessão (`generalPurpose` / Task) com o pacote `spec-worker`. `requeue_opportunity`: `grok plugin update sdd-builder-plugin`. Mantenha também o comando Antigravity `python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force` quando o desvio for de bundle.
- **Quando `define_subagent` (ou override nativo do harness) estiver disponível (`dynamicSubagentFallback = disponível (define_subagent)`):**
  - No **Modo B**, aborte imediatamente a tentativa incompleta; em ambos os modos (**Modo A** e **Modo B**), acione imediatamente `define_subagent` (ou override equivalente por harness) para criar workers dinâmicos sem colisão com o perfil completo do papel:
    - Etapa 2 Batch (`spec-builder`): `spec-builder-worker` (`EnableWriteTools: true`) carregando integralmente os Steps 1–6 de `spec-builder`, a Auto-Accept Policy, `write_files` restrito a `docs/<ID>-<kebab>/{spec,plan,tests}.md`, a proibição explícita de editar `docs/prd_map_progress.json` ou commitar e a instrução de retorno compacto.
    - Revisão Pré-Voo (PRD / Spec Gap Analysis): `prd-reviewer-worker` (`EnableWriteTools: false`, leitura pura, `write_files: []`), operando estritamente em modo somente leitura sem shell, com retorno compacto `arquivo:linha`.
  - Preserve obrigatoriamente `model: inherit` (ou override validado nativamente de modelo e esforço), os campos `model_origin`/`model_requested`/`model_resolved` e `reasoning_origin`/`reasoning_requested`/`reasoning_resolved` propagados ao pacote do worker, janela limpa não bifurcada (`cleanContextParam`), reciclagem de slot por feature/unidade, teto `min(max-workers, available_host_slots)` (padrão `3`) e o contrato completo de `spec-builder`.
  - **Proibição explícita:** **NÃO** caia nem degrade para execução inline no orquestrador, **NÃO** silencie a rejeição de registro (Modo A) nem a ausência silenciosa de ferramentas (`silent-tool-starvation`, Modo B) e **NÃO** abra mão do paralelismo quando `define_subagent` (ou primitiva dinâmica equivalente) estiver disponível.
  - **Registro obrigatório em Desvios de Orquestração:** registre imediatamente o desvio `tool-registry-fallback` (mantido formalmente separado de `readonly-shell-elevation`, reservado a workers shell imutáveis sob `readOnlyShellCapability = acoplado-a-write-tools`) no `ledger.json` (quando houver execução rastreada) e no relatório final do batch, exigindo obrigatoriamente `timestamp`, `unit_id` (ex.: `<ID>-SPEC` ou `<ID>-PREFLIGHT`), `type` (`tool-registry-fallback`), `actionability` (`user-action` no Modo A ou quando resolúvel por atualização do bundle; `harness-limitation` no Modo B quando estrutural do carregamento de agentes do host), `reason` (o erro literal retornado pelo host no Modo A ou o diagnóstico de `silent-tool-starvation` no Modo B) e `requeue_opportunity` com o comando completo executável: `python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force`.
- **Quando `define_subagent` estiver indisponível (`dynamicSubagentFallback = indisponível`):**
  - Em **single-project**, só aplique degradação sequencial/inline controlada se puder preservar o modelo e o esforço validados, registrando o desvio em **Desvios de Orquestração** (`tool-registry-fallback` + `inline-unit`, contendo obrigatoriamente `unit_id`, `actionability` — `user-action` ou `harness-limitation` —, `reason` e `requeue_opportunity`), com ciência das restrições e preservando a validação completa dos três documentos (`spec.md`, `plan.md`, `tests.md`), a rastreabilidade de critérios de aceite e o protocolo de atualização única do roadmap (`docs/prd_map_progress.json`). Se o par for incompatível com a execução inline, bloqueie o despacho afetado antes da escrita.
  - Em **`mode=solution`**: interrompa imediatamente sem executar inline no chat da solução e retorne `blocked` com handoff estruturado para nova sessão isolada, preservando o isolamento obrigatório do Contrato de execução por solução.

**B.6: Update the roadmap and report**

Wait for all sub-agents. Then, as the single writer, update `specPath` for every feature that succeeded, following the `progress-tracker` write protocol — one lock, one read-modify-write for the whole batch. Report consolidated result (incluindo a seção **Desvios de Orquestração** sempre que `tool-registry-fallback` ou outro desvio tiver ocorrido, exigindo `timestamp`, `unit_id`, `type`, `actionability` — `user-action` | `harness-limitation` —, `reason` e `requeue_opportunity`):

```
Batch complete: 3/4 features generated successfully
✓ F04 → docs/F04-session-control-file-transfer/
✓ F07 → docs/F07-background-processing-pipeline/
✓ F12 → docs/F12-administration-panel/
✗ F05 → failed: <reason>
Roadmap updated: specPath set for F04, F07, F12
Auditoria de spec por feature | --model-plan=<on|off> | discovery_source=<fonte ou n/a>
<ID> | model_origin=<origem> | model_requested=<pedido> | model_resolved=<resolvido> | model_effective=<efetivo>
     | reasoning_origin=<origem> | reasoning_requested=<pedido> | reasoning_resolved=<resolvido> | reasoning_effective=<efetivo>
Desvios de Orquestração: <nenhum, ou lista com timestamp | unit_id | type (ex.: tool-registry-fallback) | actionability (user-action|harness-limitation) | reason | requeue_opportunity>
```

Sub-agent failures are isolated — other sub-agents continue. Failed features can be re-run individually.

### Auto-Accept Policy

Each sub-agent skips the interactive interview (Step 2) and applies these defaults for the decisions the interview would have surfaced:

| Decision | Default |
|---|---|
| Scope (Core vs Core+Full, when both blocks exist) | Core only |
| Technical decisions with a clear recommendation from the skill | Apply the recommendation |
| Dependency not yet implemented (Step 1.2 warning) | Orchestrator handles in B.3 — sub-agent never receives a feature with an unmet external dependency; skip the Step 1.2 warning entirely |
| Greenfield Foundation warnings (Step 1.2 Scenarios 2/3) | Orchestrator handles in B.2 — sub-agent skips these scenarios |
| Feature requires new technology not present in the codebase | Auto-confirm; document the new dependency in the spec's decisions/assumptions |
| Multiple conflicting patterns in the codebase | Pick the most frequent (or most recent when tied); document the choice |
| Ambiguous feature reference | Cannot occur — orchestrator asks the user to disambiguate in B.1 before dispatch |
| Empty codebase bootstrap (Step 1.4) | Fall back to industry best practices for the detected stack; document assumptions explicitly |
| Partial PRD specifications (Step 2 — capability mentioned but a technical detail omitted, e.g., "chunked upload" without chunk size) | Apply an industry-standard default for the missing detail; document it as an explicit assumption in the spec. Do NOT block. |
| Description too vague (feature definition leaves many decisions open) | Apply best-practice defaults for each open decision and document them as explicit assumptions in the spec; never silently infer |
| No codebase patterns found (codebase non-empty but Pattern Discovery returned nothing) | Fall back to industry best practices for the detected stack; document as an explicit assumption |
| Output language inconclusive | Use the PRD's apparent language; document the assumption |

All other rules of this skill (PRD-driven content, codebase pattern adherence, SPEC/PLAN/TESTS validation, kebab-case naming, file structure) apply unchanged.

**Documentation requirement:** every time a sub-agent applies an Auto-Accept default for a decision the PRD did not answer, it MUST record that decision under an "Assumptions" or "Decisions" subsection of the spec, so the user can review and correct later.

---

## Rules

**Precedence:** When a feature is running in Batch Mode, the `(Batch Mode)` rule groups below override any conflicting rule in the general `Always`/`Never` lists — notably, Batch Mode overrides the interview-related rules ("Preserve the iterative interview style", "Skip interview questions...", etc.). All non-conflicting rules still apply.

**Always:**
- Generate THREE files (spec, plan and tests) in `docs/<feature-id>-<kebab-name>/`
- Write all three documents in the language resolved by the Language rule
- Validate all three documents before saving
- Run Codebase Pattern Discovery in two layers (baseline + broad) before the interview
- Record the detected primary technology in the spec, for `feature-builder` to reuse
- Read the target feature from the PRD and use Consumes/Provides/Core Scope/Full Scope/Capabilities/Experience/Error Handling/acceptance criteria as primary context
- Trace every acceptance criterion to at least one test case in `tests.md`
- Skip interview questions whose answers are already in the PRD, the codebase, or previous specs
- Apply the PRD → SPEC mapping consistently across all features
- Preserve the iterative interview style: one question at a time, walk down the decision tree, provide a recommended answer
- Atualizar `specPath` após salvar, exclusivamente pelo orquestrador em caso de delegação.
- Preservar o padrão `inherit` sem escolhas e validar overrides com ou sem `--model-plan`. Registrar modelo e esforço conforme o Step 6.

**Never:**
- Put actual code in spec (describe structure only)
- Put real test bodies in `tests.md` (describe behaviour and assertions only)
- Put architecture decisions in plan
- Include time estimates
- Create testing phases in plan document
- Include Feature ID/Date/Version metadata
- Include implementation details in plan steps (data types, columns, methods)
- Proceed without a PRD — always require one and direct the user to `prd-builder` if absent
- Change a feature's `status` in the roadmap
- Re-ask questions whose answers are observable in the codebase or already stated in the PRD
- Restrict codebase exploration to the baseline checklist — the baseline is a floor, not a ceiling
- Generate documents in a language different from the PRD
- Simular seleção de modelo ou esforço de raciocínio (`reasoning`) escrevendo instruções no texto do prompt do worker, ou substituir silenciosamente um override incompatível (`MP002`/`MP003`) por `inherit`

**Always (Batch Mode):**
- Validate the same-wave rule before dispatch; reject cross-wave batches
- Cap concurrent sub-agents at `min(max-workers, available_host_slots)` (default `3`), using clean non-forked contexts and recycling slots as sub-agents complete
- Present a consolidated plan and await explicit confirmation before dispatching sub-agents
- Skip features whose `spec.md` already exists unless the user explicitly requests regeneration
- Run Foundation features sequentially when the codebase is greenfield or Partial Foundation
- Apply the Auto-Accept Policy inside each sub-agent instead of running the interactive interview
- Write the roadmap only from the orchestrator, once, after the whole batch returns
- Bloquear `--model-plan` sem canal interativo (`MP001`). Propagar o pacote de auditoria em B.5 e consolidar o retorno por feature em B.6.
- Diante de incompatibilidade de ferramentas ao invocar agente pré-declarado — **Modo A** (`unknown component: tool "<Nome>" not found in registry`, `incompatível-claude-tools`) ou **Modo B** (`silent-tool-starvation`: agente pré-declarado sem `tools:` instanciado apenas com `read_file`, sem escrita/shell) — com `define_subagent` (ou override por harness) disponível (`dynamicSubagentFallback = disponível (define_subagent)`), abortar a tentativa incompleta e acionar imediatamente `define_subagent` (`spec-builder-worker` com `EnableWriteTools: true` no batch; `prd-reviewer-worker` com `EnableWriteTools: false`, leitura pura, na Revisão Pré-Voo), preservando `model: inherit` (ou override válido), janela limpa, reciclagem de slot, teto `min(max-workers, available_host_slots)` e registrando `tool-registry-fallback` (separado de `readonly-shell-elevation`) em **Desvios de Orquestração** com `unit_id`, `actionability` (`user-action` | `harness-limitation`), `reason` e `requeue_opportunity` (`python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force`)

**Never (Batch Mode):**
- Mix features from different waves in the same batch
- Fan out sub-agents without a concurrency cap or reuse a sub-agent across features
- Dispatch Foundation features in parallel when any Foundation is still unimplemented
- Cancel running sub-agents because another sub-agent failed
- Share a single Pattern Discovery across sub-agents — each runs its own
- Let sub-agents write to `docs/prd_map_progress.json`
- Cair ou degradar para execução inline, silenciar erro de registro de ferramentas (Modo A) ou ausência silenciosa de ferramentas (`silent-tool-starvation`, Modo B), ou abrir mão do paralelismo quando `define_subagent` (ou primitiva dinâmica equivalente) estiver disponível
- Executar inline no chat da solução em `mode=solution` quando `define_subagent` estiver indisponível — interrompa imediatamente e devolva `blocked` com handoff estruturado para nova sessão isolada
- Entrar em espera indefinida quando `--model-plan` for informado em batch/CI/execução não interativa, ou permitir que o `spec-worker` troque/simule seu próprio modelo ou nível de `reasoning` via texto

---

## Edge Cases

**Batch Mode precedence:** In Batch Mode, any edge case below that instructs the sub-agent to "ask the user", "confirm with the user", or "go deeper in the interview" is overridden by the corresponding row of the Auto-Accept Policy (Batch Mode section). Sub-agents never pause to ask; orchestrator-level edge cases ("Multiple PRD files", "Ambiguous feature reference", dependency warnings) are resolved once in B.1–B.3 before dispatch.

**No PRD found:** Stop and instruct the user to generate one first with `prd-builder`. Do not run the skill without a PRD.

**No roadmap found:** Proceed using the PRD alone, detect the language from the PRD body, and warn the user that the roadmap is missing so `feature-builder` will not be able to track progress.

**Feature not found in PRD:** List the available features from PRD Section 8 and ask the user which one was intended.

**Ambiguous feature reference:** If the user's input matches multiple features (e.g., "upload" matches F03 and F11), list the candidates and ask the user to disambiguate.

**Multiple PRD files in the project:** Ask the user which PRD to use.

**Feature already marked `done` in the roadmap:** Report it and ask whether to re-spec before doing any work.

**Dependency not yet implemented:** Warn the user (e.g., "F08 depends on F07, which is not yet implemented. Continue anyway?") and proceed only if confirmed. The spec can still be generated — implementation order is the user's decision.

**Empty/scaffolded-only codebase (first feature):** Skip Pattern Discovery and ask transversal stack questions inline in Step 2. Subsequent features will read the codebase instead.

**PRD has no Core Scope / Full Scope blocks for the feature:** Skip the scope question; assume full feature scope.

**PRD only has Core Scope (no Full Scope additions):** Assume scope = Core; do not ask.

**Description too vague:** If the PRD's feature definition is unusually thin and leaves many decisions open, go deeper in the interview — do not assume defaults silently.

**No codebase patterns found (but codebase non-empty):** Ask the user to confirm using industry best practices or provide a reference.

**Feature requires new technologies not present in the codebase:** List the new dependencies, ask the user to confirm, document in decisions.

**Multiple conflicting patterns in the codebase:** Present both, ask which to follow, document the choice.

**Feature has no user-facing surface:** Omit the E2E section of `tests.md` instead of inventing UI cases.

**PRD acceptance criteria are untestable as written** (e.g., "the app feels fast"): translate them into a measurable case in `tests.md` and record the interpretation in the spec's assumptions.

**Sanitizing feature name to kebab-case:** lowercase the name, replace spaces with hyphens, strip characters outside `[a-z0-9-]`. Example: `F07. Background Video Processing Pipeline` → `F07-background-video-processing-pipeline`.

**Cross-wave batch input:** Reject with a message pointing to Section 8 of the PRD and explaining that waves run sequentially so the codebase accumulates patterns between waves. Do not auto-split into two batches — the user should run the earlier wave first, implement it, then run the next.

**Unknown wave reference:** List available waves from PRD Section 8 and ask the user to clarify.

**Batch contains a feature already spec'd:** The consolidated plan flags it as "already has spec"; default is skip. User can request regeneration explicitly in the confirmation response.

**Batch contains a feature whose external dependency is not implemented:** Mark the feature as "dependency missing — will abort" in the plan; generate specs for the remaining features and report the aborted one in the final result. Dependencies satisfied by another feature in the same batch do not count as missing.

**Batch with multiple Foundation features in a greenfield project:** Foundations run sequentially in the order they appear in PRD Section 8. The plan states this explicitly ("Mode: sequential (Foundation detected)"). Non-Foundation features in the same batch still run in parallel after the Foundations finish.

**Sub-agent failure in batch:** Other sub-agents continue to completion. Final report lists successes and failures with reasons. Failed features can be re-run individually or as a smaller batch.

**PRD without "Execution Waves" subsection in batch mode:** Wave references (`wave N`) require this subsection to expand into features. Reject with: "Wave references require a 'Execution Waves' subsection in Section 8 of the PRD. This PRD does not have one. Use feature IDs directly or update the PRD." Do not attempt to synthesize waves.

**User declines the consolidated plan (responds "no" at B.4):** Abort cleanly. No sub-agents dispatched, no files created, no partial state left behind. User re-invokes the skill with adjusted input.

**Batch com canal interativo:** a seleção de `--model-plan` precede a confirmação de B.4. Sem canal interativo, a flag exige o bloqueio imediato `MP001`, mesmo com overrides. Sem a flag, aplique os overrides válidos sem abrir o seletor.

**Modelo ou nível de `reasoning` incompatível (`MP002` / `MP003`):** bloqueie o despacho afetado antes de gravar artefatos ou atualizar `specPath`, informando papel afetado, valor solicitado, motivo objetivo e alternativas reais suportadas pelo harness — nunca simule por texto no prompt nem substitua silenciosamente por `inherit`.

**Harness sem controle nativo de `reasoning` (`MP004`):** informe a limitação e registre `reasoning_effective: "não suportado pelo host"`. Se o nível solicitado diferir de `inherit`, bloqueie até confirmação explícita de prosseguir sem esse controle ou ajuste para `inherit`. Sem canal de confirmação, retorne `blocked` imediatamente.

**Catálogo apenas informativo (`MP005`):** quando Níveis 1 e 2 não retornarem catálogo consultável, apresente a matriz de referência explicitamente marcada como informativa (sem presumir acesso da conta) e bloqueie override não verificável até confirmação explícita ou ajuste pelo usuário. Sem canal de confirmação, retorne `blocked` imediatamente.

**Incompatibilidade de ferramentas ao invocar agente pré-declarado — Modo A (`unknown component: tool "<Nome>" not found in registry`, `incompatível-claude-tools`) ou Modo B (`silent-tool-starvation`: agente pré-declarado sem `tools:` instanciado apenas com `read_file`, sem escrita/shell):** se `define_subagent` (ou override nativo do harness) estiver disponível (`dynamicSubagentFallback = disponível (define_subagent)`), aborte a tentativa incompleta e acione imediatamente `define_subagent` para criar `spec-builder-worker` (`EnableWriteTools: true`) no batch ou `prd-reviewer-worker` (`EnableWriteTools: false`, leitura pura) na Revisão Pré-Voo, preservando `model: inherit` (ou override válido), janela limpa, reciclagem de slot, teto `min(max-workers, available_host_slots)` e o contrato completo de `spec-builder`, registrando `tool-registry-fallback` (formalmente separado de `readonly-shell-elevation`) em **Desvios de Orquestração** com `unit_id`, `actionability` (`user-action` no Modo A / bundle desatualizado ou `harness-limitation` no Modo B estrutural), `reason` literal/diagnóstico e `requeue_opportunity` (`python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force`) — sem degradar para execução inline nem perder paralelismo. Se `define_subagent` estiver indisponível (`dynamicSubagentFallback = indisponível`), em **single-project**, só aplique degradação sequencial/inline controlada se puder preservar o modelo e o esforço validados, registrando o desvio em **Desvios de Orquestração** como `tool-registry-fallback` + `inline-unit` (com `unit_id`, `actionability`, `reason` e `requeue_opportunity`) e preservando validação dos documentos, critérios de aceite e protocolo do roadmap. Se o par for incompatível com a execução inline, bloqueie o despacho afetado antes da escrita. Em **`mode=solution`**, interrompa imediatamente sem executar inline no chat da solução e retorne `blocked` com handoff estruturado para nova sessão isolada.
