# Feature Builder — Template Completo do Relatório Final

Template expandido de apoio ao Passo 10 de [SKILL.md](../SKILL.md).

Persista `run-summary.md` e `metrics.json` na **Camada 1** (`<git-common-dir>/sdd-runs/<run-id>/`) e, somente quando `save-run-report` estiver ativo, exporte a cópia sanitizada para a **Camada 2** (`docs/sdd-runs/<run-id>/` ou diretório informado).

```text
Feature F<ID> — <name>

Status: success | completed with regressions | incomplete | aborted at phase <N>
Phases: <N> committed / <M> total
Branch: <current-branch> | Final SHA: <HEAD SHA>
Specialist: <agent used, or "none — implemented inline">
Execução: <solicitada> → <efetiva> | Slots: <totais / workers> | Workers: <limite solicitado/efetivo> | Worktrees: <auto/on/off ou n/a>
Harness: <nome/variante (6 executores de model-selection.md)> | harnessToolProfile: <valor> | readOnlyShellCapability: <desacoplado | acoplado-a-write-tools | indisponível> | cleanContextParam: <valor> | contextTelemetry: <exposto/heurística> | sessionRollover: <nativo/handoff manual> | subagentToolRegistry: <nativo-compatível | incompatível-claude-tools | silent-tool-starvation | não-aplicável> | dynamicSubagentFallback: <valor>
Planejamento interativo (--model-plan): ativado (fonte: <discovery_source>) | desativado (padrão inherit)
Por papel/grupo (detalhe divergências por unit_id):
  Modelo: model_origin=<default/preference/explicit> | model_requested=<valor> → model_resolved=<valor> → model_effective=<ID ou não informado pelo host>
  Esforço: reasoning_origin=<default/preference/explicit> | reasoning_requested=<valor> → reasoning_resolved=<valor> → reasoning_effective=<nível, não suportado pelo host ou não informado pelo host>
Contexto e Checkpoint: <folga mínima observada ou heurística> | Camada 1: <git-common-dir>/sdd-runs/<run-id>/ | Camada 2: <caminho ou desativada>
Unidades: <ID, fase, papel, dependências, agente, worker_id, commit base/testado, estado, TC/ACs e artefatos analisados>
Fallbacks: <limitação de host/modelo/concorrência ou nenhum>
Roadmap: <feature> → <new status>

Acceptance Criteria (re-checked in Step 8.3):
✓ <AC text> (covered by <test case id> / <test name> @ <SHA>)
✗ <AC text> (test failed after <K> retries: <error summary>)
— <AC text> (no test covers this AC)

Cross-feature integration (if any):
✓ <criterion> (covered by <test case id>)
...

Missing from spec (from Steps 8.2 and 8.3):
- <file/export/contract/test case that was required and is missing>
...

Regressions (from Step 8.1 or 8.3):
- <test name> started failing during this run: <error>
...

Deviations:
### Adaptações de Spec/Código
- <what was adapted and why>
### Desvios de Orquestração
- <timestamp> | <unit_id> | <inline-unit | worker-reuse | missing-clean-fork | fragmented-validation | tool-registry-fallback | readonly-shell-elevation> | <actionability: user-action | harness-limitation> | <motivo> | Próximo reenfileiramento: <requeue_opportunity (ex.: python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force)>
...

Soft-fails:
- <what was skipped and why, including Step 4.2 environment findings, runtime smoke checks not exercised e, em bloqueio ambiental macOS de XCUITest (CGSSessionScreenIsLocked / com.apple.LocalAuthentication Code=-4 / elementWindow < shield), o comando xcodebuild completo e reproduzível com -derivedDataPath e -resultBundlePath>
...

Pre-existing failures:
- <test name>: failed on entry to this run; left as-is
...

Overrides applied:
- Retry limit: 3 → unlimited
...

Overrides ignored:
- "<text>" (reason)
...

Abort reason (if status is aborted): <error>
```

If aborted, list committed phases and clearly mark which phase failed and why. If `completed with regressions` or `incomplete`, make clear which checks failed so the user knows what to fix.
