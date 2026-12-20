# PRD Builder — Validation Checklist and Edge Cases

Reference for Phase 4 and edge-case handling in [SKILL.md](../SKILL.md).

## Phase 4: Internal Validation Checklist

Run BEFORE saving `{PRD_PATH}` and `{ROADMAP_PATH}`:

Structural consistency:
- [ ] Does each functionality from Section 6 appear exactly once in the Section 8 table (and vice-versa)?
- [ ] Does each feature in Section 6 have stories in Section 5?
- [ ] Does each feature in Section 6 have acceptance criteria in Section 9?
- [ ] No contradictions between Section 6 and Section 7 (Out of Scope)?
- [ ] Each objective (Section 4) has metrics with numbers?
- [ ] Problems (Section 2) have corresponding solutions (Section 6)?

Dependency graph integrity:
- [ ] No orphan dependencies — every ID in the Dependencies column exists in the `#` column
- [ ] No circular dependencies — the graph is a DAG (directed acyclic graph)
- [ ] Topological order — no row references a dependency that appears below it in the table
- [ ] Topological tie-breaking — when multiple features are eligible for the same position, lower ID comes first
- [ ] Mermaid consistency — edges in the Mermaid diagram match exactly the Dependencies column
- [ ] Consumes consistency — every feature ID referenced in a Consumes block appears as a dependency in the Section 8 table (Dependencies is a superset of Consumes)

Execution Waves integrity:
- [ ] Wave coverage — every feature from the dependency table appears in exactly one wave
- [ ] Wave calculation — each feature's wave equals `max(wave of each dependency) + 1`; Wave 1 contains exactly the features with no dependencies
- [ ] Wave ordering — within a wave, features are listed by priority ascending (1, 2, 3) with tie-break by feature ID (lower first)

Foundation Features integrity (only when the subsection is present):
- [ ] Every feature listed under Foundation Features exists in the dependency table
- [ ] Foundation features are listed in the same topological order as the dependency table
- [ ] Each foundation feature has a short description of what it contributes to shared infrastructure
- [ ] The Execution Waves "Note:" about foundation serialization is included

Integration contracts:
- [ ] Every Consumes declaration has at least one corresponding criterion in the Cross-Feature Integration block of Section 9
- [ ] Provides references match — features listed in `(used by FXX)` in Provides blocks actually have corresponding Consumes entries
- [ ] Field-level consistency — every data item named in a Consumes entry is explicitly covered by the corresponding Provides entry. "Covered" means the same name appears, OR the Provides entry uses a clearly broader term that the Consumes name falls under (e.g., Provides says "metadata (duration, format)" and Consumes says "duration"). If a Consumes name has no explicit match, expand the Provides entry to name it directly instead of relying on implicit coverage.

Core Scope / Full Scope consistency:
- [ ] Full Scope additions block only appears in features that also have a Core Scope block
- [ ] Core Scope is only used for features with mixed-priority capabilities
- [ ] Priority in dependency table reflects Core Scope (not Full Scope) for features with both blocks

**Validation loop:** Run the checklist once. If any item fails, correct the PRD and re-run the checklist. Repeat up to 3 iterations. If issues persist after 3 iterations, stop, report the remaining issues to the user, and ask for guidance before saving.

## Edge Cases

**Empty/minimal PRODUCT_DESCRIPTION:**
- If description is < 20 words: Ask user for more context before starting.
- If description is vague (e.g., "a tool for managing things"): Ask for specific domain/use case.

**OUTPUT_FOLDER does not exist:**
- If you don't know the output folder, ask the user for it.
- Attempt to create folder: `mkdir -p {OUTPUT_FOLDER}`.
- If creation fails: Return error `"Cannot create output folder: {OUTPUT_FOLDER}"`.

**PROJECT_NAME contains special characters:**
- Sanitize for filename: Replace spaces with hyphens, remove special chars.
- Keep original name in PRD title.

**Existing project with no documentation at all (code only):**
- Derive everything from the code, present the derived product summary to the user for confirmation before Phase 3, and emit the missing-documentation warning.

**Existing project whose code contradicts the user's description:**
- Present both readings and ask which one is authoritative. Never silently prefer one.

**Features with no dependencies and no dependents (isolated nodes):**
- Still include in the dependency table with `"None"` in Dependencies.
- Still include in the Mermaid diagram as a standalone node.
- Question during Phase 2 whether the feature truly has no relationship to others.

**Circular dependency detected during construction:**
- Re-examine the features involved and break the cycle by identifying which dependency is actually a "soft" relationship (e.g., a UI convenience, not a data requirement).
- If the cycle cannot be broken, flag it to the user during Phase 2.

**Features with many dependencies (4+):**
- Verify each dependency is a genuine functional data requirement, not just a logical "nice to have before".
- Keep only dependencies where the feature cannot function without the other's output.
