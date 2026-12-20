# Spec Builder — Edge Cases

Reference for edge-case handling in [SKILL.md](../SKILL.md).

**Batch Mode precedence:** In Batch Mode, any edge case below that instructs the sub-agent to "ask the user", "confirm with the user", or "go deeper in the interview" is overridden by the corresponding row of the Auto-Accept Policy in [batch-mode.md](batch-mode.md). Orchestrator-level edge cases are resolved once in B.1–B.3 before dispatch.

## Input, PRD, and Roadmap
- **No PRD found:** Stop and instruct the user to generate one first with `prd-builder`. Do not run the skill without a PRD.
- **No roadmap found:** Proceed using the PRD alone, detect the language from the PRD body, and warn the user that the roadmap is missing so `feature-builder` will not be able to track progress.
- **Feature not found in PRD:** List available features from PRD Section 8 and ask which one was intended.
- **Ambiguous feature reference:** If input matches multiple features (e.g., `"upload"` matches F03 and F11), list candidates and ask the user to disambiguate.
- **Multiple PRD files in the project:** Ask the user which PRD to use.
- **Feature already marked `done` in the roadmap:** Report it and ask whether to re-spec before doing any work.
- **Dependency not yet implemented:** Warn the user (`"F08 depends on F07, which is not yet implemented. Continue anyway?"`) and proceed only if confirmed.

## Codebase & Scope
- **Empty/scaffolded-only codebase (first feature):** Skip Pattern Discovery and ask transversal stack questions inline in Step 2.
- **PRD has no Core Scope / Full Scope blocks for the feature:** Skip the scope question; assume full feature scope.
- **PRD only has Core Scope (no Full Scope additions):** Assume scope = Core; do not ask.
- **Description too vague:** Go deeper in the interview — do not assume defaults silently.
- **No codebase patterns found (but codebase non-empty):** Ask user to confirm using industry best practices or provide a reference.
- **Feature requires new technologies not present in the codebase:** List new dependencies, ask user to confirm, document in decisions.
- **Multiple conflicting patterns in the codebase:** Present both, ask which to follow, document the choice.
- **Feature has no user-facing surface:** Omit the E2E section of `tests.md` instead of inventing UI cases.
- **PRD acceptance criteria untestable as written:** Translate into a measurable case in `tests.md` and record interpretation in spec assumptions.
- **Sanitizing feature name to kebab-case:** lowercase, replace spaces with hyphens, strip characters outside `[a-z0-9-]`. Example: `F07. Background Video Processing Pipeline` → `F07-background-video-processing-pipeline`.

## Batch Mode
- **Cross-wave batch input:** Reject with message pointing to Section 8 of the PRD; do not auto-split into two batches.
- **Unknown wave reference:** List available waves from PRD Section 8 and ask to clarify.
- **Batch contains a feature already spec'd:** Flag `"already has spec"`; default is skip unless regeneration is requested in confirmation.
- **Batch contains a feature with unmet external dependency:** Mark `"dependency missing — will abort"`; proceed with the rest. Dependencies inside the same batch are fine.
- **Batch with multiple Foundation features (greenfield):** Foundations run sequentially in PRD Section 8 order; non-Foundations run in parallel afterward.
- **Sub-agent failure in batch:** Other sub-agents continue; report successes and failures.
- **PRD without `Execution Waves` subsection in batch mode:** Reject wave references with explicit message; do not synthesize waves.
- **User declines consolidated plan (B.4):** Abort cleanly with no sub-agents dispatched and no files created.

## Model Plan & Reasoning (`MP001`–`MP005`)
- **Batch com canal interativo:** a seleção de `--model-plan` precede B.4. Sem canal interativo, a flag exige bloqueio imediato `MP001`, mesmo com overrides. Sem a flag, aplique overrides válidos sem abrir seletor.
- **`MP002` (modelo) / `MP003` (`reasoning`) incompatíveis:** bloqueie o despacho afetado antes de gravar artefatos ou atualizar `specPath`, informando papel, valor solicitado, motivo objetivo e alternativas reais — nunca simule por texto nem substitua silenciosamente por `inherit`.
- **`MP004` (sem controle nativo de `reasoning`):** informe a limitação e registre `reasoning_effective: "não suportado pelo host"`. Para nível diferente de `inherit`, bloqueie até confirmação explícita ou ajuste para `inherit`.
- **`MP005` (catálogo apenas informativo):** rotule como referência informativa (acesso da conta não verificado) e bloqueie override não verificável até confirmação explícita ou ajuste.

## Tool Registry Fallback (Modo A / Modo B / Grok Build)
Siga integralmente [fallback-protocol.md](../../feature-builder/references/fallback-protocol.md). Com `dynamicSubagentFallback = disponível (define_subagent)`, crie `spec-builder-worker` (`EnableWriteTools: true`) ou `prd-reviewer-worker` (`EnableWriteTools: false`, leitura pura) sem degradar para inline nem perder paralelismo. Com `dynamicSubagentFallback = indisponível`: degradação controlada em single-project (se preservar modelo/esforço validados) ou `blocked` com handoff estruturado em `mode=solution`.
