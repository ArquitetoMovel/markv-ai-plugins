# Improvement Plan for `sdd-builder`

> [!NOTE]
> This is a **plan-only proposal** based on the retrospective execution log ([LOG_EXECUCAO_SDD_BUILDER.md](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md)), the resulting roadmap ([prd_map_progress.json](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/prd_map_progress.json)), and a full audit of `sdd-builder` across Claude Code, Cursor, GitHub Copilot CLI, and OpenCode. No plugin files have been modified yet.

---

## 1. Executive Summary of Execution Findings

During the Nov 21–22, 2026 run of `sdd-builder` on `flowchart-expert` (9 features across Waves 2–4 using 7 Git worktrees on a 4-slot host: 1 orchestrator + 3 workers), the run consumed **114,470,899 total tokens** and exposed severe structural bottlenecks in how `sdd-builder` specifies orchestration:

| Metric / Observation | Recorded Value | Why It Matters |
|---|---|---|
| Main orchestrator peak context | **83.02%** (394,352 / 475,000 tokens; **16% free** in UI) | Left almost no headroom for final verification, creating high risk of missed dependencies or conflated test rounds. |
| Main orchestrator cumulative spend | **64.79M tokens** (56.6% of total run; 136.4× window) | Orchestrator absorbed PRD/spec work, F12 inline, UI/Xcode integration, and XCTest runs/diagnostics. |
| Worker context accumulation | Peaks of **42.51%**, **55.93%**, **64.09%** (49.7M combined) | Workers were spawned with inherited parent history and **reused** across features and roles (even hitting an agent usage limit on F07). |
| Pre-implementation main overhead | **638,879 tokens** before branch creation | PRD review and spec gap completion ran inline in the main chat instead of isolated child contexts. |
| Validation friction | macOS unsigned hang; 5 split `.xcresult` bundles; 1 unparsed at review; missing JDK discovered late | No toolchain/signing pre-flight, no timeout rule, and no mandatory result-bundle summary contract. |
| Roadmap closure lag | All 9 features stayed `in-progress` at `5615ebe`, then updated simultaneously at `03:06:01Z` | Multi-feature wave runs lacked incremental per-feature closure and durable checkpointing. |

### Current vs. Target Orchestration Model

```mermaid
flowchart LR
    subgraph Current["Current Behavior (Observed)"]
        O1["Main Orchestrator (83% peak, 64.8M tokens)"]
        O1 -->|"Inline: PRD/Spec, F12, Xcode, XCTest"| O1
        O1 -->|"Inherited history + Reused across features & roles"| W1["Persistent Worker 1 (F04 impl+test -> F08/F09)"]
        O1 -->|"Inherited history + Reused across features & roles"| W2["Persistent Worker 2 (F07 impl+test -> F10)"]
        O1 -->|"Inherited history + Reused across features & roles"| W3["Persistent Worker 3 (F11 impl+test+diag -> F05/F06)"]
    end

    subgraph Target["Target Model (Planned)"]
        O2["Thin Orchestrator (<70% ceiling, Checkpoint @30%, Rollover @20%)"]
        O2 -->|"Fresh no-fork context, slot recycled on completion"| S1["Slot 1: Ephemeral Specialist (1 unit, 1 role)"]
        O2 -->|"Fresh no-fork context, slot recycled on completion"| S2["Slot 2: Ephemeral Test/Diag Runner (write_files: [])"]
        O2 -->|"Fresh no-fork context, slot recycled on completion"| S3["Slot 3: Ephemeral Integration / Spec-Gap Worker"]
        O2 -->|"Per-batch checkpoint + Deviation ledger"| D1["Run State & Checkpoint (.sdd/runs/<id>/)"]
    end
```

---

## 2. Prioritized Improvements & Justifications

### Improvement 1 — Enforce Clean Contexts & Ephemeral Slot Recycling per Work Unit
**Priority:** P0 (Critical)

- **Evidence from log:** [LOG_EXECUCAO_SDD_BUILDER.md](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L9-L11) & [L21-L36](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L21-L36) — All 3 workers inherited the main conversation history and were reused across features (`f07_generation` → F10; `f11_appearance` → F05/F06; `f04_runtime` → F08/F09) and across roles (implementation → test authoring → UI diagnostics), hitting 42–64% context peaks and triggering an agent usage limit during F07 fixes.
- **Root cause in `sdd-builder`:**
  - [feature-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/SKILL.md#L205) and [work-unit/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/work-unit/SKILL.md#L79-L81) state *"Use contexto novo por unidade"*, but do **not** define how to enforce clean history at the host level (e.g., `fork_turns=none`, no-fork dispatch) as [solution-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/solution-builder/SKILL.md#L153-L154) does.
  - [parallel-execution.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/references/parallel-execution.md#L29) & [L104-L108](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/references/parallel-execution.md#L104-L108) define `max-workers=3` without distinguishing **concurrency slots** from **persistent worker identities**, allowing orchestrators to keep 3 long-lived agents alive across features and roles instead of retiring completed workers and spawning fresh ones.
- **Planned changes:**
  1. Add a **Strict Clean-Window Rule** to `feature-builder`, `parallel-execution.md`, and `work-unit`: every `work-unit` MUST start in an empty/non-forked context (e.g., `fork_turns=none` or host equivalent; sending a shorter prompt into a forked session violates the contract).
  2. Define **Slot Recycling Lifecycle**: `max-workers` caps *concurrently active* workers, not total workers spawned over a run. Upon unit completion, the worker is retired/closed so its slot is reclaimed for a **new** worker on the next unit.
  3. **Hard Ban on Cross-Feature and Cross-Role Reuse**: an `implementation` worker MUST NOT be reused for `test-authoring`, `test-execution`, `diagnostic`, or another feature. The only permitted continuation of an existing worker is an explicit short retry of the *exact same unit* when the host cannot spawn a clean replacement — and even that must be logged in the Deviation Ledger (Improvement 5).
  4. Standardize the **Self-Contained Unit Packet** to always include: `base_commit` (SHA), `worktree_path` (or `project_root`), `read_files`, `write_files`, stabilized contract excerpts, `TC`/`AC` IDs, commands/cwd, and reserved resources.
- **Why it is necessary:** Eliminates ~50% of worker token bloat (49.7M tokens in this run), prevents hitting per-agent usage limits mid-fix, and restores independent verification (preventing an implementation agent from writing biased tests against its own cached assumptions).

---

### Improvement 2 — Thin-Orchestrator Boundary: Delegate Integration, Builds, Tests & Diagnostics
**Priority:** P0 (Critical)

- **Evidence from log:** [LOG_EXECUCAO_SDD_BUILDER.md](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L7) & [L15-L21](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L15-L21) — The main orchestrator implemented F12 inline, wired the editor UI and `.xcodeproj` for all 7 fronts, ran XCTest/XCUITest directly, and ingested raw terminal/test diagnostics, driving its context to **83.02% peak (16% free)** and **64.79M tokens**.
- **Root cause in `sdd-builder`:**
  - [feature-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/SKILL.md#L207) says *"O orquestrador integra, valida, commita e acompanha o progresso"*, wording that invites the orchestrator to edit shared integration files (`.xcodeproj`, views, DI wiring) directly inline instead of dispatching exclusive `integration` work-units.
  - [work-unit/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/work-unit/SKILL.md#L52-L60) defines `test-execution` with `write_files: []`, but lacks a **bounded return payload rule** (external log/bundle path + structured summary cap) and does not explicitly cover **read-only diagnostic/build-check units**.
  - [opencode/src/runtime.ts](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/opencode/src/runtime.ts#L80) returns the entire child `messages` array (`ctx.session.context({ sessionID: child.id })`) back into the orchestrator's context window!
- **Planned changes:**
  1. Reword `feature-builder/SKILL.md`, `sdd-feature-builder.md`, and `parallel-execution.md` to define a **Thin-Orchestrator Contract**: the orchestrator ONLY plans, dispatches, reviews compact returns/targeted diffs, executes `git` merge/stage/commit, updates the roadmap, and makes final status decisions.
  2. Require **exclusive `integration` units** (dispatched to the stack specialist) for shared wiring (`.xcodeproj` registration, editor/router/DI integration, cross-feature glue) rather than editing them inline in the main chat.
  3. Ban **inline feature fallback** (such as implementing F12 directly) whenever workers are available; if all slots are busy, queue the feature until a slot frees up.
  4. Expand `test-execution` (and optionally a `diagnostic` sub-role with `write_files: []`) in `work-unit/SKILL.md` and `sdd-test-specialist.md` so **all builds, test suites, external tool comparisons, and `.xcresult`/log diagnostics** run in workers that write verbose logs to disk paths and return a **strictly bounded summary** (e.g., pass/fail/skip counts, TC→AC table, ≤30 lines of error excerpt, and exact log/`.xcresult` artifact path). The orchestrator only opens specific file/log slices when deciding a fix.
  5. Update [opencode/src/runtime.ts](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/opencode/src/runtime.ts#L80) to return only the final worker response (bounded summary) instead of dumping the child's entire `ctx.session.context()` history into the parent session.
- **Why it is necessary:** Keeps the orchestrator's context lean throughout multi-wave runs, directly addressing the 64.79M-token bottleneck and ensuring the final verification pass runs with clear reasoning headroom rather than at 16% free context.

---

### Improvement 3 — Context Budget Guardrails, Durable Checkpointing (30%) & Session Rollover (20%)
**Priority:** P0 (Critical)

- **Evidence from log:** [LOG_EXECUCAO_SDD_BUILDER.md](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L13-L16) & [L54](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L54) — Main window dropped to **16% free** with no intermediate checkpoint or handoff protocol, risking lost context right before final verification.
- **Root cause in `sdd-builder`:**
  - [feature-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/SKILL.md#L103) explicitly prohibits creating local state/planning files (*"Não crie artefatos extras de planejamento no projeto alvo: o quadro de unidades e o relatório ficam nas tarefas do host/chat"*). In single-project multi-phase or multi-feature runs, this traps 100% of orchestration state inside volatile chat context.
- **Planned changes:**
  1. Introduce a **Context Headroom Protocol** in `feature-builder` (and `sdd-builder`):
     - At the start and end of every phase/batch, check and record remaining context headroom when exposed by the host (or track cumulative turns/units as a fallback heuristic when the host does not expose `%` free).
     - **At ≤30% free context (Checkpoint Trigger):** Persist a structured, compact checkpoint file (e.g., `.sdd/runs/<run-id>/checkpoint.md` or `<git-common-dir>/sdd-runs/<run-id>/checkpoint.md` — **strictly untracked/excluded from git commits**) capturing: current branch & commit SHA, active/completed worktrees, architectural decisions, unit status table, verified test bundles + commit SHAs, deviations, and pending work.
     - **At ≤20% free context (Rollover Trigger):** Stop dispatching new phases/features, wait for active units to converge, refresh the checkpoint, and instruct/trigger a clean continuation in a **new orchestrator session** initialized solely from that checkpoint (plus `prd_map_progress.json`).
  2. Relax the blanket prohibition in `feature-builder/SKILL.md` L103 to distinguish between **committed project artifacts** (never pollute `docs/` or git history by default with operational scratchpads or raw logs) and **local untracked run state** (persisted under `<git-common-dir>/sdd-runs/<run-id>/` or gitignored `.sdd/runs/<run-id>/`, never staged by default).
- **Why it is necessary:** Prevents context degradation during long runs and turns final review/verification from a fragile end-of-context scramble into a deterministic, resumable handoff.

---

### Improvement 4 — Multi-Feature / Wave Execution Protocol for Single-Project Runs (with Worktrees & Incremental Closure)
**Priority:** P1 (High)

- **Evidence from log:** [LOG_EXECUCAO_SDD_BUILDER.md](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L7), [L28-L39](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L28-L39), & [L47](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L47); [prd_map_progress.json](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/prd_map_progress.json#L39-L127) — The run executed **9 features across 3 waves** using 7 Git worktrees under `/private/tmp/flowchart-expert-sdd.NBPtV4/`, yet all 9 features remained `in-progress` until a single bulk roadmap update at `03:06:01Z`.
- **Root cause in `sdd-builder`:**
  - [prd-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/prd-builder/SKILL.md#L295) promises *"Features within the same wave can be built in parallel"* and [spec-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/spec-builder/SKILL.md#L354) supports Batch Mode per wave, **but `feature-builder` has NO wave/multi-feature mode!** It only defines single-feature execution on the current branch with *"Never: Create or switch branches"* ([feature-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/SKILL.md#L437)).
  - Because no single-project wave protocol exists, agents improvise worktrees ad-hoc, skip per-feature Step 8/9 closure, and accumulate massive unclosed state across waves.
  - Meanwhile, [opencode/src/runtime.ts](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/opencode/src/runtime.ts#L62-L64) locks on `--git-common-dir`, which serializes even **separate worktrees** of the same repository.
- **Planned changes:**
  1. Add a **Wave / Multi-Feature Execution Mode** (`references/wave-execution.md` referenced from `feature-builder/SKILL.md` and `sdd-builder.md`) for single-project runs when the user requests multiple features or a wave:
     - **Worktree isolation per feature** (optional when user/host authorizes worktrees; fallback to sequential features otherwise): standardize creation from a verified base commit, naming convention, and mandatory cleanup after merge.
     - **Dependency gating**: a feature in Wave N+1 (like F12) enters the worker queue as soon as its specific contract dependencies stabilize, instead of waiting or falling back to inline execution.
     - **Integration barrier**: merge/cherry-pick each completed feature worktree into the integration branch using an exclusive `integration` unit for shared files (`.xcodeproj`, app shell, registries).
     - **Incremental Feature Closure**: run Step 8 verification and Step 9 (`prd_map_progress.json` update) **per feature or per wave** immediately upon convergence — never leave 9 features unclosed until the very end of the session.
  2. In [opencode/src/runtime.ts](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/opencode/src/runtime.ts#L58-L65), refine Git locking so concurrent workers in *distinct* worktrees lock on their own `gitRoot` (working tree), while only shared repo-level operations (`worktree add/remove`, `branch`, `merge` on the integration root) serialize on `--git-common-dir`.
- **Why it is necessary:** Closes the architectural gap between PRD waves, `spec-builder` batch mode, and `feature-builder`. Makes parallel multi-feature runs safe, reproducible, and resilient to mid-run interruptions.

---

### Improvement 5 — Real-Time Execution Ledger & Protocol Deviation Tracking
**Priority:** P1 (High)

- **Evidence from log:** [LOG_EXECUCAO_SDD_BUILDER.md](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L3) & [L55](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L55) — The execution log had to be reconstructed retrospectively from git history and local `token_count` logs; protocol deviations (inline F12, reused workers, inherited history) were never logged when they occurred.
- **Root cause in `sdd-builder`:**
  - `feature-builder`'s `Deviations` section ([feature-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/SKILL.md#L247) & [L383](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/SKILL.md#L383)) only tracks **spec-to-code adaptations** (e.g., renamed column), NOT **orchestration/protocol deviations** (e.g., inline execution, worker reuse, missing clean-fork parameter, slot contention).
  - There is no live per-unit ledger capturing `(unit_id, feature, role, worker_id, worktree, base_commit, attempt, model_requested/resolved/effective, context_free_pct, artifact_path, status)`.
- **Planned changes:**
  1. Add a **Live Execution & Deviation Ledger** schema (persisted inside the untracked run directory alongside the checkpoint from Improvement 3, and summarized in Step 10's final report).
  2. Split `Deviations` in Step 10 into two clear subsections:
     - **Spec/Code Adaptations** (existing behavior)
     - **Orchestration Deviations** — mandatory immediate entry whenever: (a) a unit runs inline in the orchestrator, (b) an existing worker window is reused, (c) clean context isolation (`fork_turns=none`) is unavailable, or (d) a validation check is split/deferred. Each entry MUST state **reason** and **next re-queue opportunity** to return work to clean workers.
  3. Adopt a **Two-Tier Run History Model (Local Retention + Opt-In Sanitized Export)**:
     - **Tier 1 — Full local run record (default, untracked in Git):** retain lightweight structured files (`ledger.json`, `checkpoint.md`, `run-summary.md`, `metrics.json`) locally under `<git-common-dir>/sdd-runs/<run-id>/` after completion (preserving structured history rather than deleting it; optional cleanup only for heavy logs/bundles such as `.xcresult`), staying invisible to `git status`, writable inside agent sandboxes, and shared across worktrees. This builds structured historical evidence across runs for retrospectives and plugin improvements without polluting the target product repo or causing merge conflicts.
     - **Tier 2 — Sanitized summary report (opt-in for versioning):** when explicitly enabled by the user (e.g., `save-run-report` flag), export a compact sanitized summary (`run-summary.md` + lean `metrics.json` — stripping raw logs, secrets, and local machine paths) to `docs/sdd-runs/` or an external plugin benchmark directory, enabling versioned audit trails when desired (e.g., pilot projects or regulated environments).
- **Why it is necessary:** Eliminates silent drift from the `work-unit` contract (forcing immediate justification for every protocol deviation) and preserves structured execution history as empirical input for future plugin improvements — without dirtying the product repository's Git history, PRs, or future agent search context by default.

---

### Improvement 6 — Distribute Pre-Implementation Work (PRD Review & Spec Gap Analysis) + Fix Batch Concurrency Cap
**Priority:** P1 (High)

- **Evidence from log:** [LOG_EXECUCAO_SDD_BUILDER.md](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L7), [L19](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L19), & [L51](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L51) — The main session burned **638,879 tokens** on initial PRD review and spec gap completion before implementation even began.
- **Root cause in `sdd-builder`:**
  - [sdd-builder.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/agents/sdd-builder.md#L90-L124) routes full PRD/spec creation, but provides no delegated **read-only review / gap-analysis** pattern when a project already has a PRD and partial specs that need auditing against the codebase before launching waves.
  - **Concrete bug found in [spec-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/spec-builder/SKILL.md#L433):** Batch Mode instructs: *"dispatch all remaining sub-agents in a single message with multiple Agent tool calls, **no concurrency cap**."* On a host capped at 3 worker slots (like the 4-slot host in this log), unbounded fan-out causes rejected calls or slot starvation!
- **Planned changes:**
  1. Add a **Delegated Pre-Flight Review / Spec-Gap Mode** in `sdd-builder.md`, `prd-builder/SKILL.md`, and `spec-builder/SKILL.md`: when reviewing an existing PRD or auditing spec gaps across a wave, dispatch clean-context child workers per wave/feature to return **compact structured outputs** (proposed decisions, codebase-vs-spec divergences with file/line evidence, and user-approval items) rather than reading all docs and source files in the main orchestrator.
  2. Fix [spec-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/spec-builder/SKILL.md#L433) (and `sdd-spec-builder.md` / `copilot-agents/sdd-spec-builder.agent.md`) to replace *"no concurrency cap"* with **`min(max-workers, available_host_slots)`** (default `3`), dispatching in bounded batches and recycling slots with clean contexts (`fork_turns=none`) as sub-agents complete.
- **Why it is necessary:** Cuts over 600k tokens of upfront bloat from the orchestrator before implementation starts, and eliminates a direct spec bug where `spec-builder` Batch Mode violates host concurrency limits.

---

### Improvement 7 — Validation Environment Pre-Flight, Command Timeouts & Split-Round Evidence Reconciliation
**Priority:** P2 (Medium-High)

- **Evidence from log:** [LOG_EXECUCAO_SDD_BUILDER.md](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L42-L45) —
  - First macOS XCTest run without code signing **hung indefinitely** before the test runner connected.
  - Java external verification stayed pending because **no local JDK** was installed (discovered late).
  - macOS and iPadOS validations fragmented into **5 separate `.xcresult` bundles** (`retry-mac`, `runtime-mac`, `landscape-ipad`, `polish-ipad`, `final-ipad-runtime`), with `final-ipad-runtime.xcresult` still lacking a parsed summary at review time.
- **Root cause in `sdd-builder`:**
  - [feature-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/SKILL.md#L164-L171) Step 4 checks PRD feature dependencies, but performs **zero environment/toolchain pre-flight**.
  - [sdd-swift-specialist.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/agents/sdd-swift-specialist.md#L66-L87) lists raw `xcodebuild` commands with no guidance on macOS local signing requirements, test-runner timeouts, `-resultBundlePath` organization, or `xcrun xcresulttool` summary extraction.
  - [feature-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/SKILL.md#L286-L318) Step 8 lacks a rule for **reconciling split test rounds** (ensuring all combined rounds ran against the exact same final commit SHA and have parsed summaries before counting toward `success`).
- **Planned changes:**
  1. Add **Step 4.2 — Validation Environment Pre-Flight** (delegated as a quick read-only probe unit when needed): verify required external toolchains (`javac`, `python3`, `xcodebuild`, simulators, signing identities) *upfront* and immediately classify unavailable external runtimes as known `Soft-fails` before implementation starts.
  2. Update `sdd-test-specialist.md` and `work-unit/SKILL.md`:
     - Require explicit **command timeouts** on test/UI runners so hung runners fail fast with diagnostics instead of stalling a worker slot.
     - Require every `test-execution` unit that produces a structured bundle (`.xcresult`, JUnit XML, TRX, coverage report) to **parse and return its summary before completing**; an unparsed bundle is NOT valid evidence.
     - Pin every test result to the exact **HEAD commit SHA** tested.
  3. Update **Step 8.3** in `feature-builder/SKILL.md`: allow combining targeted split rounds (e.g., core suite + UI retry round) ONLY when **all combined rounds reference the exact same final commit SHA** (zero intervening code edits), cover 100% of required TC/ACs without unparsed bundles, and have no unresolved failures.
  4. Update [sdd-swift-specialist.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/agents/sdd-swift-specialist.md#L66-L87) (and its Copilot mirror) with macOS signing pre-check (`security find-identity` / local signing configuration to prevent unsigned test-runner hangs), `-resultBundlePath` convention, and `xcrun xcresulttool` summary extraction.
- **Why it is necessary:** Eliminates wasted cycles from hung runners and late toolchain surprises, and closes the loophole where unparsed or cross-commit `.xcresult` bundles obscure whether a feature truly passed Step 8.

---

### Improvement 8 — Host Capability Detection for Context Isolation & Telemetry
**Priority:** P2 (Medium)

- **Evidence from log:** [LOG_EXECUCAO_SDD_BUILDER.md](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L11), [L19](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L19), & [L52](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L52) — The host supported `fork_turns` (defaulting to inherited history), exposed 4 total slots (1 + 3), and did not expose `effectiveModel` per unit.
- **Root cause in `sdd-builder`:**
  - [model-selection.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/references/model-selection.md#L32-L41) already has a capability-detection step (harness, delegation, concurrency, depth, native model selection), **but omits two critical capabilities:**
    1. **Clean-context isolation parameter** (e.g., `fork_turns=none`, `fork` omitted, fresh session API) — whether the host defaults to inheriting parent history and which exact parameter disables it.
    2. **Context headroom & rollover capability** — whether the host exposes remaining context `%` and supports checkpoint-based continuation in a fresh session.
- **Planned changes:**
  1. Extend Section 2 of [model-selection.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/references/model-selection.md#L32-L41) (or rename/cross-link with a dedicated harness capability table) to detect and record:
     - `cleanContextParam` (how to spawn a zero-history worker, e.g., `fork_turns=none` on hosts with forkable threads, omitted `fork` on swarm/subagent hosts, `sdd_dispatch` fresh session on OpenCode)
     - `workerSlotCap` (distinguishing total host slots vs. available worker slots, e.g., `4 total = 1 orchestrator + 3 workers`)
     - `contextTelemetry` & `sessionRollover` availability
  2. Include these detected capabilities in the Initial Plan (Step 5.1) and Final Report (Step 10).
- **Why it is necessary:** Makes clean-context isolation work reliably across heterogeneous hosts (Codex, Claude Code, Cursor, Copilot CLI, Antigravity, OpenCode) without hardcoding host-specific flags inside generic rules.

---

## 3. Target Files & Multi-Platform Sync Matrix

Per [AGENTS.md](file:///Users/alexandre/Developer/markv-ai-plugins/AGENTS.md), all agent edits must stay synchronized between `agents/*.md` and `copilot-agents/*.agent.md`, shared knowledge belongs in `skills/`, OpenCode's `dist/` is rebuilt from canonical sources, and version/metadata bumps (if released as `1.6.0`) must be updated in lockstep across all manifests.

| Area | Files to Modify / Add | Improvements Covered |
|---|---|---|
| **Core Skills** | [sdd-builder/skills/feature-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/SKILL.md) | #1, #2, #3, #4, #5, #7 |
| | [sdd-builder/skills/feature-builder/references/parallel-execution.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/references/parallel-execution.md) | #1, #2, #3, #5 |
| | [sdd-builder/skills/feature-builder/references/model-selection.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/references/model-selection.md) | #8 |
| | *New:* `sdd-builder/skills/feature-builder/references/wave-execution.md` | #3, #4, #5 |
| | [sdd-builder/skills/work-unit/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/work-unit/SKILL.md) | #1, #2, #5, #7 |
| | [sdd-builder/skills/spec-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/spec-builder/SKILL.md) | #6 |
| | [sdd-builder/skills/prd-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/prd-builder/SKILL.md) | #6 |
| **Claude/Cursor Agents** | [sdd-builder/agents/sdd-builder.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/agents/sdd-builder.md) | #2, #3, #4, #6 |
| | [sdd-builder/agents/sdd-feature-builder.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/agents/sdd-feature-builder.md) | #1, #2, #3, #4, #5, #7 |
| | [sdd-builder/agents/sdd-spec-builder.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/agents/sdd-spec-builder.md) | #6 |
| | [sdd-builder/agents/sdd-test-specialist.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/agents/sdd-test-specialist.md) | #1, #2, #7 |
| | [sdd-builder/agents/sdd-swift-specialist.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/agents/sdd-swift-specialist.md) | #7 |
| **Copilot CLI Mirrors** | `sdd-builder/copilot-agents/sdd-builder.agent.md` | Mirror of `agents/sdd-builder.md` |
| | `sdd-builder/copilot-agents/sdd-feature-builder.agent.md` | Mirror of `agents/sdd-feature-builder.md` |
| | `sdd-builder/copilot-agents/sdd-spec-builder.agent.md` | Mirror of `agents/sdd-spec-builder.md` |
| | `sdd-builder/copilot-agents/sdd-test-specialist.agent.md` | Mirror of `agents/sdd-test-specialist.agent.md` |
| | `sdd-builder/copilot-agents/sdd-swift-specialist.agent.md` | Mirror of `agents/sdd-swift-specialist.agent.md` |
| **OpenCode Adapter** | [sdd-builder/opencode/src/runtime.ts](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/opencode/src/runtime.ts) & `tests/runtime.test.mjs` | #2 (bounded return instead of full `messages`), #4 (per-worktree lock refinement) |
| | [sdd-builder/opencode/adapter.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/opencode/adapter.md) | #1, #2, #3 |
| **Docs & Manifests** | [sdd-builder/README.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/README.md) + plugin & marketplace manifests (only if bumping version to `1.6.0`) | Document wave execution, clean-window recycling, context checkpoints |

---

## 4. Suggested Implementation Phases & Verification

1. **Phase 1 — Context Hygiene & Thin Orchestrator (Improvements #1, #2, #8):**
   - Update `work-unit`, `parallel-execution.md`, `model-selection.md`, `feature-builder/SKILL.md`, `sdd-feature-builder`, `sdd-test-specialist`, and their Copilot mirrors.
2. **Phase 2 — Checkpointing, Wave Mode, Deviation Ledger & Two-Tier History (Improvements #3, #4, #5):**
   - Author `references/wave-execution.md`, wire into `feature-builder` and `sdd-builder`, define the 30%/20% context checkpoint + rollover protocol, real-time deviation ledger, local untracked retention, and opt-in sanitized report export.
3. **Phase 3 — Pre-Implementation Delegation & Validation Hardening (Improvements #6, #7):**
   - Fix `spec-builder` Batch Mode concurrency cap, add delegated PRD/spec gap-analysis mode, add Step 4.2 environment pre-flight, split-round commit-SHA reconciliation, and Swift/Xcode signing + `xcresulttool` rules.
4. **Phase 4 — OpenCode Adapter & Multi-Platform Verification:**
   - Update `opencode/src/runtime.ts` + unit tests, run `npm ci && npm run check && npm test` (and `npm run test:integration` if OpenCode 2.2.6 is available), verify zero drift between `agents/` and `copilot-agents/`, and update `README.md` (plus version bump across all 7 manifests if desired).

---

## 5. Open Decisions Before Implementation

1. **Tier 1 (Local Retention) Location & Tier 2 (Opt-In Export) Target:** Confirm `<git-common-dir>/sdd-runs/<run-id>/` as the default Tier 1 location (automatically invisible to `git status`, zero `.gitignore` edits required, and shared across worktrees) instead of `.sdd/runs/<run-id>/`, and confirm whether the default opt-in export (`save-run-report`) destination should be `docs/sdd-runs/` in the target project.
2. **Wave Worktree Mode Default:** When executing multiple features in a single project, should worktree-per-feature be opt-in (`worktrees=on`) or the default whenever Git worktrees are available and the user requests a wave?
3. **Version Bump:** Should these changes ship as `sdd-builder` **v1.6.0** (updating all 3 plugin manifests, all 4 marketplace manifests, and `opencode/package.json`) or stay on `1.5.0` while iterating?
