# Feature Builder — Edge Cases

Referência detalhada para casos de borda em [SKILL.md](../SKILL.md).

## Entrada, Artefatos e Roadmap
- **No PRD found:** abort before starting.
- **No `spec.md` or `plan.md`:** abort before starting.
- **No `tests.md`:** proceed, note under soft-fails, derive test expectations from the spec's Testing Strategy.
- **No roadmap file:** proceed with implementation, note under soft-fails, inform user progress is not being tracked. Do not create the roadmap from scratch (belongs to `prd-builder`).
- **Feature already `done` in the roadmap:** report and ask whether to re-implement before touching any file.
- **Dependency feature not implemented:** abort at Step 4 with a clear message.
- **PRD sem dependências:** pule apenas o Passo 4.1.
- **PRD has no AC content for this feature:** proceed with empty AC checklist and note under soft-fails.
- **Ambiguous feature reference:** list candidates, abort asking which.
- **Roadmap locked by another agent:** retry per [progress-tracker](../../progress-tracker/SKILL.md). If the lock is stale, report and ask before removing. Never bypass silently.

## Stack, Delegação e Concorrência
- **Stack not covered by any specialist:** implement inline following the spec's recorded patterns; state it in the report.
- **Feature poliglota:** escolha o especialista por unidade; o relatório lista a relação fase/unidade/stack e os agentes usados.
- **Host sem despacho de subagentes:** apresente a alternativa inline no plano inicial e use a herança padrão quando não houver preferência incompatível. Preserve a seleção de modelos já aceita e registre a limitação no relatório.
- **Host sem concorrência ou sem delegação aninhada:** mantenha a orquestração na sessão principal quando possível; caso contrário, ofereça sequência/inline e registre o modo efetivo. Mudança de modelo/esforço exige resolução conforme [model-selection.md](model-selection.md). Testes e verificação final continuam obrigatórios.
- **Incompatibilidade de ferramentas (Modo A / Modo B / Grok Build):** siga integralmente [fallback-protocol.md](fallback-protocol.md). Com `dynamicSubagentFallback = disponível (define_subagent)`, nunca degrade para inline nem perca paralelismo; com `indisponível` ou `readOnlyShellCapability = indisponível`, aplique degradação controlada em single-project ou retorne `blocked` com handoff estruturado em `mode=solution`.
- **Conflitos inesperados entre unidades:** pare e aguarde os workers envolvidos, preserve alterações preexistentes e diffs válidos, reconcilie com um único escritor e revalide. Não faça reset/revert geral. Registre em `Deviations` e reagende em sequência.

## Modelo e Esforço (`MP001`–`MP005`)
Sem canal de interação, retorne `blocked` imediatamente sem aguardar resposta. É proibido simular modelo ou esforço no texto do prompt.
- **`MP001`:** `--model-plan` em CI/batch sem interação → bloqueie no Passo 1 antes de qualquer escrita.
- **`MP002` / `MP003`:** modelo ou `reasoning` incompatível → bloqueie o despacho informando papel, valor solicitado, motivo e alternativas reais. Só retome com ajuste ou fallback autorizado e validado.
- **`MP004`:** sem controle nativo de esforço → informe no plano e registre `reasoning_effective: "não suportado pelo host"`. Para nível diferente de `inherit`, bloqueie até confirmação explícita ou ajuste para `inherit`.
- **`MP005`:** sem catálogo consultável → rotule como “referência informativa (acesso da conta não verificado)”. Bloqueie override não verificável até confirmação explícita ou ajuste.
- **Sem seleção por worker, sem preferência incompatível:** informe a herança efetiva e prossiga sem pergunta de modelo.

## Git, Retries, Validação e Overrides
- **Working tree has unrelated changes at start:** proceed anyway; commits stage only the specific files each phase touched.
- **Phase name contains special characters:** fall back to `feat(F<ID>): implement phase <N>`.
- **Commit-message style inconsistent in recent history:** fall back to `feat(F<ID>): <phase name>`.
- **Re-invocation after a partial run:** Step 7.1 detects already-committed phases by commit-message match and skips them. Uncommitted working-tree changes stay as-is.
- **Hard fail past the retry limit on a step not part of any AC:** abort anyway (unless overridden, e.g. `skip tests`).
- **External tool emits warnings, not errors:** warnings are not failures; only non-zero exit codes count.
- **Validation commands not discoverable:** log each missing command under `Soft-fails` and proceed.
- **Override contradicts the core contract** (e.g., `simplify the spec, drop requirements`): ignore, log under `Overrides ignored`, proceed with full spec.
