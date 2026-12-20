# Spec Builder — Batch Mode

Detailed orchestration guide for Batch Mode in [SKILL.md](../SKILL.md).
Generate specs for multiple features of the same wave in parallel, auto-accepting all interview recommendations. This mode is a thin orchestration wrapper on top of Steps 1–6: sub-agents run the full single-feature flow; the orchestrator only resolves input, validates, dispatches, updates the roadmap, and reports.

## Activation

The skill enters Batch Mode automatically when the input matches any of these shapes:
- Multiple feature IDs: `F01 F02 F03`
- Wave reference: `wave 3`
- Mix within the same wave: `wave 3 F04`
- Multiple feature names, or names mixed with IDs, as long as all resolve to the same wave

Single-feature input (e.g., `F03`, `Video Upload`) continues to use the interactive flow (Steps 1–6).

## Same-wave rule

All features in a single batch must belong to the same wave (per PRD Section 8).

- Cross-wave input (e.g., `wave 3 wave 4`, or `F04 F05` where F04 is wave 3 and F05 is wave 4) is rejected. Message: `"Features from different waves cannot be generated in the same batch. Later-wave specs are richer when generated after earlier waves are implemented, so the codebase has more patterns to observe. Run wave N first."`
- Mixing `wave N` with extra feature names/IDs is allowed only if every listed feature belongs to wave N. Any outlier triggers the same rejection.
- Unknown wave number → reject, listing available waves from Section 8.
- Unknown feature ID/name → reject, listing available features.

## Orchestration flow

Step 1 is adapted for the batch context below. Steps 2–6 run inside each sub-agent, one per feature, per the Auto-Accept Policy.

### B.1: Resolve the batch

- **Antes de resolver o lote**, aplique o planejamento `--model-plan` uma vez, inclusive validação dos overrides sem `--model-plan`. Com a flag e sem canal interativo, retorne `MP001` antes de B.4/B.5. A política de Auto-Accept não autoriza escolhas de modelo ou esforço.
- **Locate the PRD** using Step 1.1 rules (`docs/PRD.md`, `PRD.md`, or passed path). If no PRD is found, stop and direct the user to `prd-builder`. If multiple plausible PRDs exist, ask the user which one BEFORE continuing.
- Read the roadmap for `lang` and current statuses. Pass the resolved language to every sub-agent.
- Parse input into a list of target features (expand waves, merge lists, deduplicate).
- If the PRD has no `Execution Waves` subsection in Section 8 and the input references a wave (e.g., `wave 3`), reject with: `"Wave references require a 'Execution Waves' subsection in Section 8 of the PRD, which this PRD does not have. Use feature IDs directly or update the PRD."` Do not synthesize waves.
- If any feature name in the input is ambiguous (matches multiple features), list candidates and ask for disambiguation BEFORE proceeding.
- If any feature ID or name does not exist in the PRD, reject with the list of available features.
- Validate the same-wave rule.
- For each target, check whether `docs/<feature-id>-<kebab-name>/spec.md` already exists. Mark such features as `"already has spec"`.

### B.2: Greenfield and Foundation classification

Apply the Foundation state detection from Step 1.2 once for the whole batch. Classify each target feature as:
- **Foundation, not implemented** → must run sequentially (shared scaffolding prevents parallelism).
- **Non-Foundation, or Foundation already implemented** → eligible for the parallel pool.

### B.3: Dependency readiness

For each target feature, check its PRD dependencies (Section 8). If a dependency is not implemented AND is not itself in the current batch, mark the feature as `"dependency missing — will abort"`. Dependencies satisfied by other features in the same batch are acceptable (they'll be spec'd together; implementation order is the user's decision).

### B.4: Present consolidated plan and await confirmation

```text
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

Per-feature scope tags:
- `(Core only)` — feature PRD has both `Core Scope` and `Full Scope additions` blocks (Auto-Accept picks Core).
- `(full scope)` — feature PRD has only one of the scope blocks, so Core and Full are the same.
- `(full scope — no Core/Full split)` — feature PRD has neither block; entire feature is in scope.

Per-feature status tags: `new`, `already has spec (skip / regenerate?)`, `dependency missing — will abort`, `Foundation, will run sequentially`, `already implemented (Foundation), skipping`.

Proceed only on explicit `"yes"`. On `"no"` or negative/ambiguous response, abort cleanly without dispatching sub-agents or creating files. Features marked `"already has spec"` are skipped by default; user can request regeneration in the confirmation reply (e.g., `"yes, regenerate F07"`).

### B.5: Dispatch sub-agents

- **Sequential phase (Foundations only, when greenfield or Partial Foundation):** dispatch Foundation sub-agents one at a time in clean, non-forked contexts, waiting for each to complete before starting the next, in PRD Section 8 order.
- **Parallel phase (bounded concurrency + clean slot recycling):** dispatch remaining sub-agents in bounded batches up to **`min(max-workers, available_host_slots)`** (default **`3`**). Every sub-agent MUST start in a clean, non-forked context (`cleanContextParam`, e.g., `fork_turns=none`, omitted `fork`, or `sdd_dispatch`). As each sub-agent finishes, retire it and recycle its slot for the next queued feature.
- No despacho nativo de cada `spec-worker`, aplique o par validado do papel `spec`. Inclua no Pacote Autocontido:
  - Target feature ID and PRD path
  - Resolved output language
  - Audit metadata: `model_origin`, `model_requested`, `model_resolved`, `reasoning_origin`, `reasoning_requested`, `reasoning_resolved`
  - Proibição de o worker escolher, trocar ou simular seu próprio modelo ou nível de `reasoning`; retornar `model_effective` e `reasoning_effective` conforme Step 6
  - Instruction to execute Steps 1–6 of `spec-builder/SKILL.md` for that feature
  - Auto-Accept Policy below, replacing Step 2
  - Reminder to save `spec.md`, `plan.md` and `tests.md` per Step 5
  - Explicit instruction NOT to write to `docs/prd_map_progress.json`
  - Compact return with paths, complexity, phases/TC counts, assumptions, and the 8 audit fields

Each sub-agent performs its own Pattern Discovery (Step 1.3) independently — no sharing between sub-agents.

**Fallback `define_subagent` (Modo A / Modo B / Grok Build):** siga integralmente [fallback-protocol.md](../../feature-builder/references/fallback-protocol.md) (`spec-builder-worker` com `EnableWriteTools: true` no batch; `prd-reviewer-worker` com `EnableWriteTools: false` na Revisão Pré-Voo; `tool-registry-fallback` separado de `readonly-shell-elevation`; `requeue_opportunity` completo). Em `mode=solution`, se `define_subagent` estiver indisponível, interrompa imediatamente sem executar inline e devolva `blocked` com handoff estruturado.

### B.6: Update the roadmap and report

Wait for all sub-agents. Then, as the single writer, update `specPath` for every feature that succeeded following `progress-tracker` — one lock, one read-modify-write for the whole batch. Report:

```text
Batch complete: 3/4 features generated successfully
✓ F04 → docs/F04-session-control-file-transfer/
✓ F07 → docs/F07-background-processing-pipeline/
✓ F12 → docs/F12-administration-panel/
✗ F05 → failed: <reason>
Roadmap updated: specPath set for F04, F07, F12
Auditoria de spec por feature | --model-plan=<on|off> | discovery_source=<fonte ou n/a>
<ID> | model_origin=<origem> | model_requested=<pedido> | model_resolved=<resolvido> | model_effective=<efetivo>
     | reasoning_origin=<origem> | reasoning_requested=<pedido> | reasoning_resolved=<resolvido> | reasoning_effective=<efetivo>
Desvios de Orquestração: <nenhum, ou lista com timestamp | unit_id | type | actionability (user-action|harness-limitation) | reason | requeue_opportunity>
```

Sub-agent failures are isolated — other sub-agents continue. Failed features can be re-run individually.

## Auto-Accept Policy

| Decision | Default |
|---|---|
| Scope (Core vs Core+Full, when both blocks exist) | Core only |
| Technical decisions with a clear recommendation from the skill | Apply the recommendation |
| Dependency not yet implemented (Step 1.2 warning) | Orchestrator handles in B.3 — skip Step 1.2 warning |
| Greenfield Foundation warnings (Step 1.2 Scenarios 2/3) | Orchestrator handles in B.2 — skip these scenarios |
| Feature requires new technology not present in the codebase | Auto-confirm; document in decisions/assumptions |
| Multiple conflicting patterns in the codebase | Pick most frequent (or most recent when tied); document |
| Ambiguous feature reference | Cannot occur — orchestrator disambiguates in B.1 |
| Empty codebase bootstrap (Step 1.4) | Fall back to industry best practices; document explicitly |
| Partial PRD specifications (detail omitted) | Apply industry-standard default; document as assumption |
| Description too vague | Apply best-practice defaults; document assumptions; never silently infer |
| No codebase patterns found (non-empty codebase) | Fall back to industry best practices; document as assumption |
| Output language inconclusive | Use PRD's apparent language; document the assumption |

**Documentation requirement:** every Auto-Accept default applied for a decision the PRD did not answer MUST be recorded under an `"Assumptions"` or `"Decisions"` subsection of the spec.
