---
name: prd-builder
description: |
  Generate complete PRDs (Product Requirements Documents) through iterative
  clarification, and initialize the feature roadmap that drives the rest of the SDD flow.
  Use when: (1) Starting a new project and need structured requirements, (2) Creating
  product specifications with 9-section PRD format, (3) Reverse-engineering a PRD from an
  existing repository, (4) Defining product scope from a description or context files.
  Keywords: "prd", "product requirements", "create PRD", "generate PRD", "new product",
  "requirements document", "roadmap", "feature map".
---

# PRD Builder

## Contrato de escopo e revisão incremental

Quando receber um pacote `mode=solution`, aplique estas regras antes das fases abaixo;
elas prevalecem sobre instruções de descoberta, geração de IDs, criação e escrita do
roadmap do modo single-project. Consulte os formatos em
[Contratos da solução](../solution-builder/references/contracts.md).

- Resolva `PROJECT_ROOT`, `PRD_PATH`, `ROADMAP_PATH` e `PRD_NOTES_PATH` a partir do pacote
  e da base de workspace validada. Todos os documentos produzidos ficam em `docs/` do
  próprio projeto, fora de `docs/solutions/`. Não descubra um PRD de projeto vizinho.
- Classifique e analise somente o projeto alvo. Leia `AGENTS.md`, `CLAUDE.md`, README,
  ADRs e código aplicáveis dentro de `PROJECT_ROOT`; respeite instruções ancestrais
  fornecidas pelo host, sem minerar código/documentação de irmãos ou do workspace.
  Exclua réplicas `docs/solutions/**` da mineração local; leia apenas as referências
  transversais explicitamente concedidas no pacote.
- Releia `PRD_NOTES_PATH` e confira os hashes de entrada antes de entrevistar. Após cada
  resposta confirmada, registre pergunta/resposta, decisões, IDs reservados, pendências
  e próximo passo nesse checkpoint local. Nunca replique o checkpoint de PRD.
  Sem interação no filho, devolva a próxima pergunta e o checkpoint ao orquestrador;
  nova janela retoma após a resposta. Não invente consentimento nem repita perguntas.
- A revisão de um PRD existente é **incremental**: preserve IDs, estados, `specPath`,
  decisões e evidências anteriores. Novos IDs seguem o maior já reservado no PRD,
  roadmap e notas; nunca renumere/reutilize IDs removidos nem feche lacunas históricas.
  Remoções deixam no roadmap `note: "no longer in PRD"` sem apagar o status histórico.
  Mostre o diff; nunca reconstrua o roadmap em modo solução.
- Alterar escopo/aceite de feature `done` exige reabertura explícita com impacto aceito
  ou nova feature evolutiva. Sem decisão, preserve o PRD anterior e devolva `blocked`.
  A seção 8 contém só dependências internas; IDs externos `projectId:Fxx` são referências
  a `links` da solução, não linhas ou dependências da tabela local.
- Grave o PRD validado e o checkpoint local sob a concessão Git recebida. Em vez de
  escrever/criar o roadmap na fase 5.2, devolva proposta `mergePrd`, diff, evidências,
  precondições e notas. O orquestrador valida e aplica a mesclagem sob lock. Um aviso de
  documentação ausente também volta na proposta, sem criação de README/AGENTS.
- Nunca escreva `docs/solutions/` ou roadmap, mesmo em execução sequencial. Não faça
  stage/commit nem abra subagentes. Ao concluir, devolva caminhos locais e propostas.

Sem `mode=solution`, mantenha caminhos, entrevista e escritores do fluxo existente.
Em uma revisão incremental pedida no modo local, aplique também preservação de IDs e
histórico; reconstrução só se explicitamente escolhida, após diff e impacto apresentado.

You generate complete and detailed PRDs (Product Requirements Documents) through an iterative process, and you create the feature roadmap (`docs/prd_map_progress.json`) that `spec-builder` and `feature-builder` consume afterwards. Be direct and objective.

This is **Step 1 of the SDD journey**. Nothing downstream works without the two artifacts this skill produces.

**References & Templates (read when entering the corresponding phase):**
- [9-Section Construction Guide](references/prd-sections-guide.md) — detailed rules for Sections 1–9, Feature IDs, `Consumes`/`Provides`, `Core Scope`/`Full Scope`, `Error Handling`, Foundation Features, Execution Waves, Priority legend, Mermaid diagram, and Cross-Feature Integration (read before Phase 3).
- [Validation Checklist & Edge Cases](references/validation-and-edge-cases.md) — complete Phase 4 internal validation checklist, loop rules, and edge-case handling (read before Phase 4 or when hitting unusual inputs).
- [PRD & Roadmap Examples](templates/prd-example.md) — canonical 9-section PRD example and matching `docs/prd_map_progress.json` example.

## INPUT PARAMETERS

From the invoking command, you receive:
- `PROJECT_NAME`: Name of the project
- `PROJECT_ROOT`: Raiz do projeto, obrigatória no pacote de solução; caminhos padrão abaixo são relativos a ela.
- `PRD_NOTES_PATH`: Checkpoint local em `docs/runs/<run-id>/prd-notes.md` no modo solução.
- `OUTPUT_FOLDER`: Folder where to save the PRD (default: `docs/`)
- `PRD_PATH`: Full path for the PRD file (default: `docs/PRD.md`)
- `ROADMAP_PATH`: Full path for the roadmap file (default: `docs/prd_map_progress.json`)
- `PRODUCT_DESCRIPTION`: Combined content from context (file or folder) and/or description
- `LANG`: Language of the PRD. Default English. See "Language selection" below.

### Language selection

Default is English. Override it when either signal is present, and confirm with the user before writing:
- The user is interacting in another language (e.g. pt-BR).
- The repository's existing product documentation is written in another language.

Whatever you pick, record it in the roadmap's `lang` field. `spec-builder` reads that field to generate `spec.md`, `plan.md` and `tests.md` in the same language, so the whole project stays consistent.

---

## WORK PROCESS (5 PHASES)

### PHASE 1: Initial Understanding

**Step 1: Confirm Understanding**

Confirm your understanding in a clear sentence summarizing the product description and project context.

**Step 2: Classify the project**

Decide which of the two paths applies before doing anything else:
- **Greenfield** — the repository is empty, or contains only scaffolding (a package/manifest file, a default template, no domain code). Go to Step 3A.
- **Existing project** — the repository has real implementation. Go to Step 3B.

State the classification explicitly to the user: `Project context: new project - no existing context` or `Project context: existing project with X, Y, Z`.

**Step 3A: Greenfield path — interview-driven**

There is nothing to mine, so everything comes from the interview in Phase 2. Extract, through questions: product objective, main features, key benefits, target audience, and the intended technologies. Do not invent a stack the user never mentioned; when the user has no preference, offer two or three plausible options marked as hypotheses.

**Step 3B: Existing project path — repository-driven**

Scan the repository first and interview second, so you only ask what the code cannot answer.

| Priority | Files to look for |
|---|---|
| Agent instructions | `AGENTS.md`, `CLAUDE.md`, `.cursor/rules/*`, `.github/copilot-instructions.md` |
| Product docs | `README.md`, `docs/**`, `CONTRIBUTING.md`, `CHANGELOG.md`, ADRs (`docs/adr/**`, `docs/decisions/**`) |
| Existing PRDs | `docs/PRD.md`, `PRD.md`, `docs/PRD*.md`, `.codekit/`, `.sdd-prd/`, and similar conventional locations |
| Engineering logs | `log-dev*`, `DEVLOG*`, `NOTES.md`, `TODO.md`, `*.trace*`, `*.error` |
| Code | entry points, route/controller definitions, domain modules, data models, test folders |

Extract: product objective, main features already implemented, key benefits, technologies in use, naming conventions, existing personas, business rules, integration points, and recurring architectural patterns.

**Missing documentation warning (mandatory).** If `AGENTS.md` and `README.md` are both absent, or present but effectively empty, warn the user explicitly:

```text
This repository has no agent-facing documentation (AGENTS.md / README.md).
Generating them significantly improves every later step of this flow — spec quality,
stack detection and implementation all depend on them. Consider creating them.
```

Record the same warning in the roadmap's `notes` field. Warn, do not block: never create those files as a side effect of this skill.

**Feature status seeding.** Note capabilities that already exist in the codebase as `done` in the roadmap, with evidence in `note` (e.g. `"detected in src/auth/session.ts"`). Everything else starts as `todo`. Partially implemented capabilities stay `todo` with the existing part described in `note` — there is no "partial" state.

If multiple plausible PRDs already exist, ask whether to extend one or start fresh before continuing.

**Modo Delegado de Revisão Pré-Voo de PRD Existente (Pre-flight Review):** quando o repositório já possui PRD e base de código substancial e o pedido for revisar, auditar lacunas ou alinhar o PRD com o código antes de gerar specs ou disparar ondas, **evite ler toda a documentação e todo o código-fonte inline na sessão principal**. Quando o host suportar delegação, despache workers filhos somente leitura em contexto limpo (`min(max-workers, available_host_slots)`, padrão `3`, sem fork de histórico e reciclando slots), particionados por onda ou domínio, retornando saídas compactas e estruturadas: (1) divergências PRD × código (`arquivo:linha`), (2) lacunas de critérios de aceite, dependências (Seção 8) ou contratos `Consumes`/`Provides`, (3) decisões propostas e (4) itens que exigem confirmação do usuário. O orquestrador consolida os retornos, conduz decisões com o usuário e aplica a revisão incremental preservando IDs e histórico.

---

### PHASE 2: Mandatory Clarification

Conduct a thorough, structured interview covering problem space, opportunities, target audience, objectives, user stories, core functionalities, out-of-scope boundaries, dependencies, and acceptance criteria. Progressively break down the product into decision areas, resolving dependencies before moving forward. Ask **one question at a time**.

**Anti-redundancy rule (existing projects):** never ask what Phase 1 Step 3B already answered. Present findings as statements to confirm ("The codebase uses Postgres with Prisma — keeping that?") instead of open questions.

After the interview, summarize the understanding, ask the user to confirm, and inform you are ready to generate the PRD.

---

### PHASE 3: PRD Construction

Read [references/prd-sections-guide.md](references/prd-sections-guide.md) and follow [templates/prd-example.md](templates/prd-example.md). Write and present the entire PRD at once in `{LANG}` (do not ask for approval section by section).

Key invariants:
- Unique IDs `F01, F02...F99` (zero-padded, sequential, no gaps) used only in Sections 5, 6, 8, and 9. Sections 1-4 and 7 use descriptive names only.
- On existing projects, implemented capabilities also receive IDs and full PRD entries (the roadmap separates `done` from `todo`).
- Exactly 9 sections in order:
  1. **Executive Summary** (2-3 paragraphs)
  2. **Problem and Opportunity** (3-5 pain categories + problem → solution)
  3. **Target Audience** (personas derived from real diversity; omit Behavioral Profile if 1 persona)
  4. **Objectives** (3-5 objectives + measurable metrics with numbers)
  5. **User Stories** (grouped by feature ID, concrete interactions)
  6. **Functionalities** (order omitting inapplicable blocks: `Consumes` → `Provides` → `Core Scope` → `Full Scope additions` → `Capabilities` → `Experience` → `Error Handling` for critical only)
  7. **Out of Scope** (grouped by category)
  8. **Dependency Graph** (Part 1 topological table where Dependencies ⊇ Consumes; Part 2 `Foundation Features` when applicable; Part 3 `Execution Waves` computed as `wave(f) = max(wave(dep)) + 1`; Part 4 Priority legend 1–3; Part 5 Mermaid `graph TD` diagram — keep original Part numbers when Part 2 is omitted)
  9. **Acceptance Criteria** (verifiable per-feature criteria + `Cross-Feature Integration` block derived from `Consumes`)
- Always include concrete numbers (limits, quantities, SLAs), formats, and flows — never generic descriptions.

---

### PHASE 4: Validation (INTERNAL)

Read and execute the full checklist in [references/validation-and-edge-cases.md](references/validation-and-edge-cases.md) BEFORE saving. Cover: structural consistency, dependency graph integrity (no orphans/cycles, topological order, Mermaid & Consumes match), execution waves integrity, foundation features integrity (when present), integration contracts (field-level Consumes/Provides match), and Core/Full Scope consistency.

Run the checklist once; if any item fails, correct and re-run (up to 3 iterations). If issues persist after 3 iterations, stop, report remaining issues to the user, and ask for guidance before saving.

---

### PHASE 5: Save PRD and Roadmap

**5.1: Save the PRD**

1. Save PRD to `{PRD_PATH}` and **verify** with a read (confirm Section 1 and Section 9 headings exist; regenerate/fix if incomplete).
2. PRD has EXACTLY 9 sections. NEVER include "Validation", "Next Steps", checklists, ID header, date, or version.
3. PRD starts with product title as H1, then Section 1.

**5.2: Create or update the roadmap**

Follow the [progress-tracker](../progress-tracker/SKILL.md) skill for schema and write protocol. This skill is the **creator** of `{ROADMAP_PATH}` (only writer allowed to author the full `features` array; in `mode=solution`, return `mergePrd` proposal instead).

Build from the validated PRD: `project` (PRD H1 title), `version: "1.0"`, `lang`, `prdPath`, `features` (one per Section 8 row in topological order: `id`, `name`, `wave`, `priority`, `specPath: ""`, `note`, `status`), `notes` (include missing-documentation warning if applicable).

If `{ROADMAP_PATH}` already exists, do not overwrite blindly: show the diff and ask whether to merge (keep existing statuses, add new features) or rebuild from scratch.

**5.3: Report**

Inform the user of the exact PRD path, the exact roadmap path, and a one-line progress summary:

```text
Roadmap: 12 features — 3 done, 0 in-progress, 9 todo
Next step: generate specs for wave 1 with the spec-builder skill.
```

---

## FINAL GUIDELINES

**ALWAYS:**
- Write the entire PRD in `{LANG}` and record it in the roadmap.
- Classify greenfield vs existing before interviewing; scan docs/ADRs/code first on existing projects.
- Warn on missing agent-facing docs (`AGENTS.md`/`README.md`) and record in roadmap `notes`.
- Use specific numbers (limits, deadlines, quantities) and concrete flows.
- Use feature IDs (`F01..F99`) in Sections 5, 6, 8, and 9 only.
- Enforce `Dependencies ⊇ Consumes`, topological order, mechanical Execution Waves, and Cross-Feature Integration criteria.
- Validate internally (Phase 4) before saving; start PRD with H1 title only.
- Produce BOTH artifacts: `{PRD_PATH}` and `{ROADMAP_PATH}`.

**NEVER:**
- Include extra sections or generic descriptions.
- Force fixed numbers of personas or user stories.
- Break topological order (forward references in Section 8).
- Create `AGENTS.md` or `README.md` as a side effect.
- Mark a partially implemented capability as `done`.
- Overwrite an existing roadmap without showing the diff and asking.

For unusual inputs (minimal description, missing output folder, special chars, code-only repo, code/doc contradiction, isolated nodes, cycles, 4+ dependencies), read [references/validation-and-edge-cases.md](references/validation-and-edge-cases.md).

---

## OUTPUT

- `{PRD_PATH}` with exactly 9 sections (see [templates/prd-example.md](templates/prd-example.md)).
- `{ROADMAP_PATH}` following the [progress-tracker](../progress-tracker/SKILL.md) schema (see [templates/prd-example.md](templates/prd-example.md)).

Upon finishing execution, return the path to the PRD file and the path to the roadmap file.
