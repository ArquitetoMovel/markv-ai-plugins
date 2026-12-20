---
name: feature-builder
description: >
  Implementa uma feature a partir de spec, plano e casos de teste, dividindo cada fase
  em unidades independentes de implementação e testes, com contexto mínimo e plano
  inicial com herança de modelo e esforço de raciocínio ou overrides por papel.
  Detecta a stack, coordena especialistas em paralelo ou em
  sequência, commita por fase e atualiza o roadmap após a verificação dos critérios de
  aceite. Use para implementar feature, executar plan.md ou retomar implementação.
---

# Feature Builder

## Contrato de execução por solução

Com `mode=solution`, estas regras prevalecem sobre fallback inline, descoberta global, soft-fail de pré-condições e escrita no roadmap. Leia [Contratos da solução](../solution-builder/references/contracts.md) e respeite a concessão de slots/Git.

- Fixe `PROJECT_ROOT`, `GIT_ROOT`, PRD, roadmap e pasta da única feature; PRD, roadmap, `spec.md`, `plan.md` e `tests.md` são obrigatórios (se faltarem, retorne `blocked`). Descoberta restrita ao projeto; leituras externas só dos contratos concedidos.
- Antes de escrever (e a cada barreira de fase), valide dependências locais no código e providers externos em `done` com contrato/hash/fragmento da revisão do pacote (divergência → `blocked`; proibido stub de produção).
- Preserve escolhas de modelo/`reasoning` (`inherit` quando sem preferência); em modo aninhado, use apenas `workerSlotsGranted` (contando a própria janela).
- `stage=feature-plan`: devolva plano + `startFeature` (sem implementar/commitar/escrever status). `stage=feature-review`: nova janela aplica Step 8, devolve evidências + `finishFeature` (sem alterar produção). Em `stage=feature`, o root aplica `startFeature`; Steps 6 e 9 só propõem mudanças — o orquestrador grava roadmap e `docs/solutions/`.
- Etapas mutáveis usam a concessão exclusiva de `GIT_ROOT`; build/testes rodam com `cwd=PROJECT_ROOT`; stage/commit com `git -C <GIT_ROOT>` e paths explícitos (excluindo `docs/solutions/` e diffs alheios). Retomada verifica feature/projeto, paths, revisão e evidências. Encerre workers antes de liberar o lock; sem contexto isolado, retorne handoff `blocked`.

**References & Templates:**
- [parallel-execution.md](references/parallel-execution.md) — unidades independentes, janela limpa, reciclagem de slots e despacho.
- [wave-execution.md](references/wave-execution.md) — Wave Mode multi-feature, worktrees, checkpoints (30%/20%) e Camada 1/2.
- [model-selection.md](references/model-selection.md) — 6 harnesses executores, descoberta de catálogo, `--model-plan` e `MP001`–`MP005`.
- [fallback-protocol.md](references/fallback-protocol.md) — protocolo oficial `define_subagent` (Modo A, Modo B, Grok Build) e auditoria shell pré/pós.
- [xcode-validation.md](references/xcode-validation.md) — pré-checagem Apple/Xcode, `-derivedDataPath`, `LocalAuthentication` e `.xcresult`.
- [edge-cases.md](references/edge-cases.md) — casos de borda.
- [final-report-template.md](templates/final-report-template.md) — template completo.
- Workers usam apenas [work-unit](../work-unit/SKILL.md).

**Etapa 3 da jornada SDD:** implementa a feature a partir de `spec.md`, `plan.md` e `tests.md`, com herança de modelo/`reasoning` por padrão (nenhum especialista fixa modelo) e overrides opcionais por papel.

## INPUT

Entrada livre: ID/nome (`F09`), onda (`wave 2`, `F04 F05`), pasta (`docs/F09-.../`), arquivo (`spec.md`), PRD (`@docs/PRD.md`) e instruções/opções (`execution=parallel|sequential`, `max-workers=N`, `implementation-model=inherit`, `test-model=inherit`, `worktrees=auto|on|off`, `save-run-report[=<caminho>]`, `--model-plan` opt-in desativado por padrão, `<papel>-model`/`<papel>-reasoning` e atalhos de **Overrides**). Sem `--model-plan`, preserve herança sem perguntas obrigatórias nem bloqueio. Localize `spec.md` + `plan.md` (obrigatórios), `tests.md` (esperado; se ausente, derive da Testing Strategy e registre soft-fail) e PRD (auto-descoberta: `docs/PRD.md` → `PRD.md` → `*.md`).

## OUTPUT

- **Commits:** 1 por fase (branch atual em single-feature; worktrees isolados + merge + limpeza em Wave Mode com `worktrees=auto|on`).
- **Roadmap:** `in-progress` no Step 6; `done` só após Step 8.5 `success` (fechamento incremental em Wave Mode).
- **Camada 1 (não rastreada):** `<git-common-dir>/sdd-runs/<run-id>/` (`ledger.json`, `checkpoint.md`, `run-summary.md`, `metrics.json`, `artifacts/`), invisível ao `git status` e nunca adicionada ao stage. **Camada 2** (`docs/sdd-runs/<run-id>/` ou `<caminho>`) só com `save-run-report`.
- **Plano inicial e Relatório Final** com capacidades, modelos/`reasoning`, desvios separados, soft-fails, falhas pré-existentes, overrides e checklist de ACs.

## EXECUTION STEPS

### Step 1: Resolve Input

Com `--model-plan` em execução não interativa (CI, batch ou headless), retorne imediatamente `blocked` (`MP001`), mesmo com overrides, sem esperar, sem criar/editar arquivos e sem marcar `in-progress` ou alterar o roadmap (payload da Seção 6.5 de `model-selection.md` com exemplos `implementation-model=<ID> test-model=<ID> reasoning=<nível>`, `spec-model=<ID> spec-reasoning=<nível>` e demais `*-reasoning`).

Extraia referência da feature, PRD e instruções extras (Step 3). Se faltar `spec.md`/`plan.md`, PRD ausente, múltiplos PRDs ou referência ambígua, aborte com mensagem clara.

### Step 2: Load Context

Leia integralmente `spec.md`, `plan.md`, `tests.md`, ACs do PRD (localizados semanticamente, nunca por número fixo de seção, incluindo critérios cross-feature) e `docs/prd_map_progress.json` (se `done`, confirme antes de re-implementar; se ausente, siga e registre soft-fail). Não varra o repositório antecipadamente — abra arquivos sob demanda.

### Step 3: Apply Overrides

Interprete overrides em linguagem natural/chaves (retry limit=3, `pause between phases`, `single commit at the end`/`no commits`, `skip tests`/`lint`/`typecheck`, `only phases 1 and 2`, `stub missing services` **só em testes**, `don't use subagents`/`use the X specialist`, `execution=parallel|sequential`, `max-workers=3`, `--model-plan`, `worktrees=auto|on|off`, `save-run-report[=<caminho>]`, e chaves de **Overrides**). Registre antes/depois.

**Núcleo imutável:** checklist de ACs com rastreabilidade ao PRD e atualização do roadmap não podem ser desativados (`Overrides ignored`). Instruções ambíguas mantêm o padrão — **exceto modelo/`reasoning`**, que exigem resolução conforme `model-selection.md` (nunca herança silenciosa). `skip tests` não dispensa o Step 8.

### Step 4: Pre-flight Dependency and Environment Check

**4.1 — Feature Dependency Check:** localize dependências semanticamente no PRD e confirme no código. Qualquer dependência ausente (não satisfeita antes na mesma onda) → aborte antes de implementar.

**4.2 — Validation Environment Pre-flight Check**

Antes de sondar, antecipe a identificação da stack (Step 5) e a validação do Plano Inicial (Step 5.1). Sondagem em unidade `diagnostic` somente leitura (`write_files: []`, contexto limpo; em fallback: `diagnostic-shell-worker` para CLI ou `diagnostic-readonly-worker` para inspeção pura — ver [fallback-protocol.md](references/fallback-protocol.md)). Toolchains/serviços indisponíveis viram `Soft-fail` ambiental conhecido no Plano Inicial e no `ledger.json`.

**Projetos Apple/macOS (`*.xcodeproj` / `*.xcworkspace`):** siga [xcode-validation.md](references/xcode-validation.md): além de `xcodebuild -list`, `xcrun simctl list devices available` e `security find-identity -v -p codesigning`, execute pré-checagem não destrutiva de sessão gráfica macOS desbloqueada (`CGSSessionScreenIsLocked` via `CGSessionCopyCurrentDictionary` ou `SecurityAgent`) e defina `derived_data_path` (`<git-common-dir>/sdd-runs/<run-id>/artifacts/DerivedData`, ou `<git-common-dir>/sdd-runs/<run-id>/artifacts/DerivedData-<feature-id>` em Wave Mode) e `ui_test_env_status` (`ready` | `soft-fail:local-auth-shield`). Diante de `CGSSessionScreenIsLocked`, `com.apple.LocalAuthentication Code=-4` (`"System authentication is running."`) ou `elementWindow < shield`, classifique apenas `XCUITest` como `Soft-fail` ambiental, preserve integralmente a execução das suítes unitárias e de integração (`Swift Testing` / `XCTest` não-UI), registre comando `xcodebuild` reproduzível (`-derivedDataPath` e `-resultBundlePath`) para execução posterior em sessão gráfica desbloqueada e nunca marque casos E2E (`XCUITest`) não executados como `passed` nem critérios de aceite dependentes de E2E como `✓`.

### Step 5: Stack Detection and Specialist Selection

Ordem de detecção: tecnologia registrada na spec → marcadores abaixo → extensões no Component Overview.

| Stack | Marcadores | Especialista |
|---|---|---|
| .NET / C# | `*.sln`, `*.csproj`, `*.fsproj`, `global.json`, `Directory.Build.props` | `sdd-dotnet-specialist` |
| Python | `pyproject.toml`, `requirements.txt`, `setup.py`, `Pipfile`, `*.py` | `sdd-python-specialist` |
| Node / Angular / TS | `package.json`, `angular.json`, `tsconfig.json`, `nx.json` | `sdd-node-angular-specialist` |
| PL/SQL / Oracle | `*.pks`, `*.pkb`, `*.plb`, `CREATE OR REPLACE PACKAGE`, liquibase/flyway Oracle | `sdd-plsql-specialist` |
| Java | `pom.xml`, `build.gradle`, `build.gradle.kts`, `settings.gradle` | `sdd-java-specialist` |
| Go | `go.mod`, `go.work` | `sdd-go-specialist` |
| Swift / SwiftUI | `Package.swift`, `*.xcodeproj`, `*.xcworkspace`, `Project.swift`, `project.yml` | `sdd-swift-specialist` |

Poliglotas: selecione por unidade (nunca pela maioria do repo). Sem especialista/ambígua: inline seguindo a spec (conta como writer). Override explícito do usuário prevalece. Use `sdd-test-specialist` para `test-authoring`, `test-execution` e `diagnostic`.

**5.1: Apresentar plano e aplicar a política de modelos**

Siga [model-selection.md](references/model-selection.md) para os **6 harnesses executores** (**Antigravity Agy CLI**, **Codex**, **Claude Code**, **OpenCode**, **Pi**, **Agent do Grok Build / antigo Cursor**). Detecte as 8 capacidades: `harnessToolProfile`, `readOnlyShellCapability` (`desacoplado` | `acoplado-a-write-tools` | `indisponível`), `workerSlotCap`, `cleanContextParam`, `contextTelemetry`, `sessionRollover`, `subagentToolRegistry` (`nativo-compatível` | `incompatível-claude-tools` | `silent-tool-starvation` | `não-aplicável`), `dynamicSubagentFallback`.

Conclua o **Plano Inicial** antes de iniciar `spec`, editar arquivos ou marcar `in-progress` (também antes de Step 4.2, worktrees e Camada 1):
1. Com `--model-plan`, consulte catálogo na ordem `session` → `cli-local-config` (sem credenciais) → `informative-reference`. Exiba harness, fonte, modelos e níveis de `reasoning`.
2. Só com `--model-plan` interativo, exiba os seis papéis (`spec`, `implementation`, `integration`, `test-authoring`, `test-execution`, `diagnostic`) com padrão `inherit` e overrides pré-preenchidos (por papel ou grupo: `programação`, `testes`, `todos`). Etapa 3 consome spec existente.
3. Com ou sem a flag, valide cada par pelo mecanismo real/nativo do harness; é proibido simular modelo ou `reasoning` no texto do prompt. `MP002`/`MP003` bloqueiam o despacho afetado informando papel, valor solicitado, motivo e alternativas reais, sem substituir silenciosamente por `inherit` ([edge-cases.md](references/edge-cases.md)).
4. Exiba fases, unidades, dependências, paralelismo (`min(max-workers, workerSlotCap)`), worktrees, validações, capacidades e matriz abaixo; prossiga com escolhas válidas e incorpore soft-fails do Step 4.2 antes do Step 6:

```text
Planejamento interativo (--model-plan): ativado (fonte: <session|cli-local-config|informative-reference>) | desativado (padrão inherit)
<papel/grupo> | modelo=<model_origin/model_requested/model_resolved/model_effective> | reasoning=<reasoning_origin/reasoning_requested/reasoning_resolved/reasoning_effective>
```

**Fallback `define_subagent` (Modo A / Modo B / Grok Build):** siga [fallback-protocol.md](references/fallback-protocol.md). Gatilho Modo A: `unknown component: tool "<Nome>" not found in registry` (`incompatível-claude-tools`); Modo B: `silent-tool-starvation` (agente sem `tools:` instanciado só com `read_file` — aborte imediatamente a tentativa incompleta). Com `dynamicSubagentFallback = disponível (define_subagent)`, crie workers sem colisão (`spec-builder-worker`, `<stack>-specialist-worker`, `test-author-worker` → `EnableWriteTools: true`; `prd-reviewer-worker`, `diagnostic-readonly-worker` → `EnableWriteTools: false`, `write_files: []`; `test-runner-worker`, `diagnostic-shell-worker` → `write_files: []` e, sob `readOnlyShellCapability = acoplado-a-write-tools`, `EnableWriteTools: true` + auditoria pré/pós-unidade `git status --porcelain=v1` + checksum/stat; arquivo criado, modificado ou removido no working tree invalida imediatamente a unidade como `failed`, registra caminhos violadores e bloqueia a aprovação da fase sem `git reset --hard` cego), preservando `model: inherit` e `min(max-workers, workerSlotCap)`. É proibido degradar para execução inline ou perder paralelismo quando `define_subagent` estiver disponível. Registre `tool-registry-fallback` separado de `readonly-shell-elevation` em **Desvios de Orquestração** (`unit_id`, `actionability`: `user-action` | `harness-limitation`, `reason`, `requeue_opportunity`: `python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force`). Com `dynamicSubagentFallback = indisponível` ou `readOnlyShellCapability = indisponível`: em single-project aplique degradação controlada com registro em **Desvios de Orquestração** (`tool-registry-fallback` + `inline-unit`); em `mode=solution`, interrompa sem executar inline no chat da solução e retorne `blocked` com handoff estruturado para nova sessão isolada.

**Orquestrador Enxuto, Janela Limpa e Reciclagem:** toda `work-unit` inicia em `cleanContextParam` não bifurcado, recebe pacote autocontido (`unit_id`, papel, `base_commit`, `worktree_path`/`project_root`, `read_files`/`write_files`, contratos, `TC`/`AC`, comandos/`cwd`/timeout, artefatos, `derived_data_path`/`ui_test_env_status`, `model_origin`/`model_requested`/`model_resolved`, `reasoning_origin`/`reasoning_requested`/`reasoning_resolved`, retries) e é aposentada ao concluir (proibido reusar entre features/papéis). Exija retorno com `model_effective`/`reasoning_effective` (`não informado pelo host` / `não suportado pelo host`). Workers não commitem, não escrevem roadmap e não delegam. Orquestrador não edita arquivos compartilhados inline — usa unidade exclusiva `integration`.

### Step 6: Mark the feature in progress

Após validar o Plano Inicial (sem incompatibilidade pendente de modelo/`reasoning`), marque `in-progress` via [progress-tracker](../progress-tracker/SKILL.md) uma única vez (se roadmap ausente, soft-fail).

### Step 7: Execute Phases

> **Wave Mode:** com múltiplas features/ondas, siga [wave-execution.md](references/wave-execution.md) (worktrees a partir de `base_commit`, dependency gating, integração exclusiva, fechamento incremental Passos 8–9). Atualize `ledger.json` e verifique contexto: **≤30% livre** → `checkpoint.md`; **≤20% livre** → pare despachos, convirja, checkpoint e rollover.

Para cada fase de `plan.md`:
- **7.1 Skip if already done:** confira os últimos ~20 commits (feature ID + nome/índice); se já commitada, pule (`— already committed`).
- **7.2 Plan parallelism:** monte unidades disjuntas (`implementation`, `integration`, `test-authoring`, `test-execution`) conforme [parallel-execution.md](references/parallel-execution.md). Em `parallel`, até `min(max-workers, slots disponíveis)`; em `sequential`, 1 por vez. Em falha Modo A/B, aplique [fallback-protocol.md](references/fallback-protocol.md).
- **7.3 Implement:** cada especialista escreve só seus `write_files`; `sdd-test-specialist` escreve testes em unidade separada (aguarde convergência antes de executar). Uma fase só está "done" quando todos os arquivos e contratos existem, TCs existem e passam (ou soft-fail honesto), 7.4 passou e superfícies de runtime foram exercitadas (ou soft-fail). Adapte divergências menores e registre em `Deviations`. Aborte apenas por dependência ausente ou hard fail acima do limite de retries.
- **7.4 Validate:** após convergência dos writers, despache novas unidades `test-execution` (`write_files: []`, timeout explícito, artefatos na Camada 1; em fallback, `test-runner-worker` conforme [fallback-protocol.md](references/fallback-protocol.md) com auditoria pré/pós sob `acoplado-a-write-tools`, invalidando como `failed` se houver mutação no working tree). Em projetos Xcode, compartilhe o mesmo `-derivedDataPath` ([xcode-validation.md](references/xcode-validation.md)). **Exija parse completo** de bundles estruturados (`.xcresult`, JUnit XML, TRX, cobertura) vinculado a `tested_commit` SHA. Runner nunca edita fontes; falha em produção volta à implementação e em teste à autoria (`test-author-worker`). Classifique: **Hard fail** (retry até limite, padrão 3), **Soft fail** (pula e registra), **Pre-existing** (registra sem consumir retries).
- **7.5 Commit:** stage explícito apenas dos arquivos da fase (nunca `git add -A`/`.`), sem pular hooks, seguindo estilo dos últimos ~10 commits (fallback: `feat(F<ID>): <phase name>`). Preserve diffs preexistentes; nunca commite com workers ativos.
- **7.6 Proceed:** siga à próxima fase. Em abort/cancelamento/timeout, encerre/aguarde workers ativos antes de ir ao Step 8.

### Step 8: Final Verification

Com workspace estável, delegue a novas unidades `test-execution` (nenhum passo é opcional):
- **8.1 Full-suite validation:** lint, typecheck e suíte completa do repo. Novas falhas = regressões (corrigir até retry limit; senão `completed with regressions`).
- **8.2 Component Overview walk-through:** confirme existência, papel e contratos de cada arquivo da spec; faltas vão para `Missing from spec`.
- **8.3 Test-case and AC re-check:** rode os testes frescos contra `tests.md` e marque ACs (✓ / ✗ / —). **Reconciliação de rodadas segmentadas** só vale com: (1) **mesmo `tested_commit` SHA**, (2) **parse completo** de todo bundle estruturado e (3) **cobertura integral sem falhas abertas** (registre fragmentação em Desvios de Orquestração).
- **8.4 Environment smoke check:** exercite superfícies de runtime (UI, rota HTTP, migration, CLI) ou registre em `Soft-fails`.
- **8.5 Status decision:** `success` (tudo verde, mesmo SHA, bundles parsed, smoke checks ok/soft-failed) | `completed with regressions` | `incomplete` (itens em `Missing from spec`, pendentes/bloqueados ou testes/ACs sem evidência) | `aborted at phase <N>`.

### Step 9: Roadmap Update

Via [progress-tracker](../progress-tracker/SKILL.md) (única vez, escritor único; em modo solução devolva proposta): `success` → `done`; demais status → `in-progress` com motivo em `note`. Anexe decisões transversais em `decisions`.

### Step 10: Final Report

Persista `run-summary.md` e `metrics.json` na Camada 1 (Camada 2 só com `save-run-report`) e emita o relatório ([final-report-template.md](templates/final-report-template.md)):

```text
Feature F<ID> — <name>
Status: success | completed with regressions | incomplete | aborted at phase <N>
Phases: <N>/<M> | Branch: <branch> | Final SHA: <SHA> | Specialist: <agente>
Execução: <solicitada> → <efetiva> | Slots: <totais/workers> | Worktrees: <auto/on/off|n/a>
Harness: <6 executores> | harnessToolProfile: <v> | readOnlyShellCapability: <desacoplado|acoplado-a-write-tools|indisponível> | cleanContextParam: <v> | contextTelemetry: <v> | sessionRollover: <v> | subagentToolRegistry: <nativo-compatível|incompatível-claude-tools|silent-tool-starvation|não-aplicável> | dynamicSubagentFallback: <v>
Planejamento interativo (--model-plan): ativado (fonte: <discovery_source>) | desativado (padrão inherit)
Por papel: model_origin=<o> | model_requested=<r> | model_resolved=<s1> | model_effective=<ID|não informado pelo host>
           reasoning_origin=<o> | reasoning_requested=<r> | reasoning_resolved=<s1> | reasoning_effective=<nível|não suportado pelo host|não informado pelo host>
Contexto: <folga> | Camada 1: <git-common-dir>/sdd-runs/<run-id>/ | Camada 2: <caminho|desativada>
Roadmap: <feature> → <status>
Acceptance Criteria: ✓/✗/— (<TC> @ <SHA>) | Missing from spec: <...> | Regressions: <...>
Deviations:
### Adaptações de Spec/Código
- <adaptação>
### Desvios de Orquestração
- <timestamp> | <unit_id> | <inline-unit|worker-reuse|missing-clean-fork|fragmented-validation|tool-registry-fallback|readonly-shell-elevation> | <actionability: user-action|harness-limitation> | <motivo> | requeue_opportunity: <comando>
Soft-fails: <incluindo bloqueio ambiental macOS de XCUITest (CGSSessionScreenIsLocked / com.apple.LocalAuthentication Code=-4 / elementWindow < shield) com comando xcodebuild reproduzível com -derivedDataPath e -resultBundlePath>
Pre-existing failures: <...> | Overrides applied/ignored: <...>
```

## RULES

**Always:** exigir `spec.md` + `plan.md`; carregar `tests.md`; localizar ACs/deps semanticamente; detectar stack/especialista por unidade; janela limpa + reciclagem de slot + orquestrador enxuto; Step 4.2 + timeouts + parse de bundles + mesmo SHA em 8.3; Apple/Xcode via [xcode-validation.md](references/xcode-validation.md); fechar incrementalmente em Wave Mode; Plano Inicial (8 capacidades) antes de Step 4.2/6; `MP001` imediato sem interação; aplicar [fallback-protocol.md](references/fallback-protocol.md) nos Modos A/B (sem degradar para inline com `define_subagent` disponível, separando `readonly-shell-elevation` de `tool-registry-fallback` com auditoria pré/pós); 1 commit/fase com stage explícito; Step 8 completo e status exclusivo de 8.5; roadmap único no Step 9.

**Never:** simular modelo ou `reasoning` no texto do prompt ou substituir silenciosamente por `inherit`; reportar `success` com pendências/regressões/bundles não analisados/SHAs distintos; pular AC/traceability, Step 8 ou Step 9; deixar worker commitar, escrever roadmap ou delegar; paralelizar arquivos compartilhados ou reusar worker; aprovar mutação em `write_files: []` ou fazer `git reset --hard` cego; reaproveitar `DerivedData` distinto; usar `git add -A`/`.`, pular hooks, commitar Camada 1 ou pôr stubs em produção.

## Overrides

| Escopo | Modelo (`inherit` ou ID) | Esforço (`inherit` ou nível) |
| --- | --- | --- |
| `spec` | `spec-model` | `spec-reasoning` |
| `implementation` e grupo programação (`integration`; `spec` só no pipeline contínuo) | `implementation-model` | `implementation-reasoning` |
| `integration` | `integration-model` | `integration-reasoning` |
| `test-authoring` | `test-authoring-model` | `test-authoring-reasoning` |
| `test-execution` | `test-execution-model` | `test-execution-reasoning` |
| `diagnostic` | `diagnostic-model` | `diagnostic-reasoning` |
| testes (`test-authoring`, `test-execution`, `diagnostic`) | `test-model` | `test-reasoning` |
| todos (seis papéis) | `all-models` | `reasoning` |

**Precedência por campo:** papel individual > grupo específico > todos > escolha interativa confirmada (`explicit`) > preferência aceita (`preference`) > `inherit` (`default`). Papéis sem escolha permanecem em `inherit`. Nenhum override nem `--model-plan` altera o modelo ou o esforço de raciocínio do orquestrador principal. **Immutable core:** AC/traceability e atualização do roadmap.

## Edge Cases

Veja todos os casos em [edge-cases.md](references/edge-cases.md) (incluindo `MP001`–`MP005`, falta de PRD/spec/roadmap, dependências, stack/poliglota, conflitos e retomada).
