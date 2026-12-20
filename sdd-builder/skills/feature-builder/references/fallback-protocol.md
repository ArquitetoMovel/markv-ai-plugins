# Protocolo Oficial de Fallback Dinâmico (`define_subagent`) e Auditoria Shell

Fonte canônica detalhada para `feature-builder`, `spec-builder` e `orchestrator-builder`.
Complementa [parallel-execution.md](parallel-execution.md) e [model-selection.md](model-selection.md).

> **Invariante de modelos:** revalide o par `(modelo, reasoning)` do papel antes de
> qualquer fallback. A troca de mecanismo de ferramentas nunca autoriza descartar
> overrides nem simular sua aplicação via texto no prompt.

## 1. Gatilhos determinísticos em runtime

| Modo | Capacidade / Sinal | Padrão de detecção | Classificação |
| --- | --- | --- | --- |
| **Modo A** — Rejeição explícita no registro | `subagentToolRegistry = incompatível-claude-tools` | Erro ao instanciar agente pré-declarado contendo `unknown component: tool "<Nome>" not found in registry` (ex.: `Read`, `Glob`, `Grep`, `Write`, `Edit`, `Bash`, `Task` em harnesses como Antigravity CLI). | `tool-registry-fallback`, `actionability: "user-action"` |
| **Modo B** — Ausência silenciosa de ferramentas | `subagentToolRegistry = silent-tool-starvation` | Agente pré-declarado sem `tools:` (ex.: `antigravity-agents/sdd-*.md`) instanciado sem erro, porém apenas com `read_file`, sem `write_file`/`edit_file`/`run_command` exigidos pelo papel — detectado no pré-voo ou no primeiro retorno `blocked`. | Aborte imediatamente a tentativa incompleta; `tool-registry-fallback`, `actionability: "harness-limitation"` (estrutural) ou `"user-action"` (corrigível pelo bundle) |
| **Grok Build** — Recusa por tools Copilot | `subagentToolRegistry = incompatível-claude-tools` | `Agent refused to start` / `would start with zero tools` com lista `bash, edit, view`. | `tool-registry-fallback`; despache worker nativo da sessão (`generalPurpose` / `Task`) com o pacote `work-unit` ou `spec-worker`. `requeue_opportunity`: `grok plugin update sdd-builder-plugin`. |

Comando executável de `requeue_opportunity` para atualização do bundle Antigravity:

```bash
python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force
```

## 2. Mapeamento de workers dinâmicos sem colisão

Quando `dynamicSubagentFallback = disponível (define_subagent)` (ou override nativo equivalente do harness), acione imediatamente `define_subagent` com os nomes abaixo — **nunca** use nomes legados colididos:

| Worker dinâmico | Papel(éis) | `EnableWriteTools` | `write_files` | Etapa / Contrato |
| --- | --- | --- | --- | --- |
| `spec-builder-worker` | `spec-worker` | `true` | `docs/<ID>-<kebab>/{spec,plan,tests}.md` | Etapa 2 Batch / DAG (`spec-builder` Steps 1–6 + Auto-Accept Policy; proibido tocar em `docs/prd_map_progress.json` ou commitar) |
| `<stack>-specialist-worker` | `implementation`, `integration` | `true` | Escopo autorizado da unidade | Etapa 3 / DAG (`work-unit`) |
| `test-author-worker` | `test-authoring` | `true` | Arquivos de teste autorizados | Etapa 3 / DAG (`work-unit`, exclusivo; sem colisão com `test-runner-worker`) |
| `prd-reviewer-worker` | Revisão pré-voo / Gap Analysis | `false` | `[]` | Etapa 1 / 2 (leitura pura sem shell, retorno compacto `arquivo:linha`) |
| `diagnostic-readonly-worker` | `diagnostic` (inspeção pura) | `false` | `[]` | Inspeção de arquivos/logs/bundles em disco sem comandos shell |
| `test-runner-worker` | `test-execution` | Depende de `readOnlyShellCapability` | `[]` | Execução de testes/suítes (grava logs/bundles apenas em `<git-common-dir>/sdd-runs/<run-id>/artifacts/`) |
| `diagnostic-shell-worker` | `diagnostic` (CLI / Passo 4.2) | Depende de `readOnlyShellCapability` | `[]` | Sondagens CLI / Passo 4.2 |

## 3. Regra de `EnableWriteTools` e auditoria pré/pós-unidade para shell imutável

Aplica-se a `test-runner-worker` e `diagnostic-shell-worker` (`write_files: []`):

- **`readOnlyShellCapability = desacoplado`:** use `EnableWriteTools: false` (sem elevação de escrita).
- **`readOnlyShellCapability = acoplado-a-write-tools`:** use `EnableWriteTools: true` **estritamente** sob contrato `write_files: []` **e auditoria pré/pós-unidade obrigatória do working tree**:
  1. Imediatamente antes do despacho e após o retorno, capture `git status --porcelain=v1` + checksum/stat do working tree (excluindo o diretório externo de artefatos `<git-common-dir>/sdd-runs/<run-id>/artifacts/` fora do working tree).
  2. **Working tree intacto (zero divergências):** registre o desvio **`readonly-shell-elevation`** (estritamente separado de `tool-registry-fallback`) no `ledger.json` e em **Desvios de Orquestração** com `unit_id`, `actionability: "harness-limitation"`, `reason` e `requeue_opportunity`, e aceite o retorno.
  3. **Qualquer arquivo criado, modificado ou removido no working tree:** **invalide imediatamente a unidade como `failed`** (mesmo que os testes tenham reportado aprovação), registre os caminhos violadores e `readonly-shell-elevation` (`unit_id`, `actionability: "harness-limitation"`) no `ledger.json`, **bloqueie a aprovação da fase** (isolada ao ramo da feature no DAG) e reconcilie o working tree preservando diffs preexistentes — **nunca** execute `git reset --hard` cego.

## 4. Invariantes obrigatórios com `define_subagent` disponível

- Preserve `model: inherit` (ou override válido nativamente), os campos `model_*` e `reasoning_*` no pacote, janela limpa não bifurcada (`cleanContextParam`), reciclagem de slot por unidade, teto `min(max-workers, workerSlotCap)` (padrão `3`) e o contrato integral de `spec-builder` / `work-unit`.
- **Proibição explícita:** NÃO degrade para execução inline, NÃO silencie o erro (Modo A) nem a ausência silenciosa de ferramentas (Modo B / `silent-tool-starvation`), e NÃO abra mão do paralelismo quando `define_subagent` estiver disponível.
- **Separação formal de desvios:** registre `tool-registry-fallback` e `readonly-shell-elevation` como entradas distintas no `ledger.json` e na seção **Desvios de Orquestração** do relatório final, sempre com `timestamp`, `unit_id`, `type`, `actionability` (`user-action` | `harness-limitation`), `reason` literal/diagnóstico e `requeue_opportunity`.

## 5. Quando `define_subagent` ou shell read-only estiver indisponível

Quando `dynamicSubagentFallback = indisponível` ou `readOnlyShellCapability = indisponível`:

- **Single-project** (incluindo `orchestrator-builder`, que é exclusivamente single-project): aplique degradação sequencial/inline controlada com ciência das restrições **somente se puder preservar o modelo e o esforço validados**, registrando **`tool-registry-fallback` + `inline-unit`** (ou **`readonly-shell-elevation` + `inline-unit`** quando `readOnlyShellCapability = indisponível`) com `unit_id`, `actionability` (`user-action` | `harness-limitation`), `reason` e `requeue_opportunity` em **Desvios de Orquestração**. Preserve integralmente checklists Step 5 da spec, validação final (Passo 8), critérios de aceite e protocolo do roadmap (Passo 9). Se o par de modelo/esforço for incompatível com execução inline, bloqueie o despacho afetado antes da escrita.
- **`mode=solution`:** interrompa imediatamente **sem executar inline no chat da solução** e retorne `blocked` com handoff estruturado para nova sessão isolada, preservando o isolamento obrigatório do Contrato de execução por solução.
