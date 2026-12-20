# Orchestrator Builder — Template do Relatório Final Consolidado

Template de apoio ao Passo 4 de [SKILL.md](../SKILL.md).

Ao drenar o DAG (todas as features em `done` ou `blocked`), persista na **Camada 1**:
- `<git-common-dir>/sdd-runs/<run-id>/run-summary.md`
- `<git-common-dir>/sdd-runs/<run-id>/metrics.json`

Somente quando `save-run-report[=<caminho>]` estiver informado, exporte a cópia sanitizada para a **Camada 2** (`docs/sdd-runs/<run-id>/` ou `<caminho>` informado).

```markdown
# Relatório Consolidado — Pipeline Contínuo (<run-id>)

## 1. Resumo do Pipeline
- **Alvo:** <IDs / ondas / all>
- **Branch de integração:** <branch> | **HEAD final:** <SHA>
- **Execução:** <parallel|sequential> | **max-workers / workerSlotCap:** <N / cap>
- **Worktrees:** <auto|on|off>
- **Camada 1:** `<git-common-dir>/sdd-runs/<run-id>/`
- **Camada 2:** `<caminho ou desativada>`
- **Contexto / Checkpoints / Rollovers:** <folga mínima, qtd checkpoints, qtd rollovers>

## 2. Capacidades do Harness e Modelos
- **harnessToolProfile:** <valor>
- **readOnlyShellCapability:** <desacoplado | acoplado-a-write-tools | indisponível>
- **workerSlotCap:** <valor>
- **cleanContextParam:** <valor>
- **contextTelemetry:** <exposto | heurística>
- **sessionRollover:** <nativo | handoff manual>
- **subagentToolRegistry:** <nativo-compatível | incompatível-claude-tools | silent-tool-starvation | não-aplicável>
- **dynamicSubagentFallback:** <valor>
- **Planejamento interativo (`--model-plan`):** <ativado (fonte: <session|cli-local-config|informative-reference>) | desativado (padrão inherit)>

| Papel | `model_origin` | `model_requested` | `model_resolved` | `model_effective` | `reasoning_origin` | `reasoning_requested` | `reasoning_resolved` | `reasoning_effective` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `spec` | <origem> | <pedido> | <resolvido> | <efetivo ou não informado pelo host> | <origem> | <pedido> | <resolvido> | <efetivo, não suportado pelo host ou não informado pelo host> |
| `implementation` | ... | ... | ... | ... | ... | ... | ... | ... |
| `integration` | ... | ... | ... | ... | ... | ... | ... | ... |
| `test-authoring` | ... | ... | ... | ... | ... | ... | ... | ... |
| `test-execution` | ... | ... | ... | ... | ... | ... | ... | ... |
| `diagnostic` | ... | ... | ... | ... | ... | ... | ... | ... |

*(Distinga tentativas com resultados diferentes por `unit_id`.)*

## 3. Status por Feature

| ID | DAG | Roadmap | `specPath` | Commit Spec | Commit Impl | ACs (✓/✗/—) | `tested_commit` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F01 | done | done | `docs/F01-.../` | `<sha>` | `<sha>` | 4/0/0 | `<sha>` |

## 4. Desvios
### Adaptações de Spec/Código
- <divergências estruturais legítimas absorvidas>

### Desvios de Orquestração
- `<timestamp>` | `<unit_id>` | `<tool-registry-fallback | readonly-shell-elevation | inline-unit | worker-reuse | missing-clean-fork | fragmented-validation>` | `actionability: <user-action | harness-limitation>` | `<reason literal>` | `requeue_opportunity: <comando>`
*(Separe formalmente `readonly-shell-elevation` de `tool-registry-fallback`. Use `python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force` quando aplicável ao bundle Antigravity.)*

## 5. Soft-fails e Falhas Pré-existentes
- <achados do Passo 4.2, checks pulados, comando `xcodebuild` reproduzível em bloqueio macOS de `XCUITest`, falhas pré-existentes da branch>

## 6. Ramos Bloqueados e Causa-Raiz
- <features que falharam em `spec` ou `dev`, dependentes transitivos bloqueados, consumidores bloqueados por `scope=local-only` e próximo passo recomendado>
```
