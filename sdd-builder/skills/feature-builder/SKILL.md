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

Quando `mode=solution`, as regras abaixo prevalecem sobre fallback inline, descoberta
global, soft-fail de pré-condições e escrita no roadmap das seções seguintes. Leia os
[Contratos da solução](../solution-builder/references/contracts.md) e respeite a
concessão de slots/Git recebida. Sem pacote, o fluxo single-project permanece igual.

- Fixe `PROJECT_ROOT`, `GIT_ROOT`, PRD, roadmap e pasta da única feature a partir do
  pacote. PRD, roadmap e os três documentos `spec.md`, `plan.md`, `tests.md` são
  obrigatórios nesse modo. Se faltarem, devolva `blocked`; não sintetize nem prossiga
  sem rastreamento. Descoberta de código é restrita ao projeto, com leituras externas
  apenas dos contratos explicitamente concedidos.
- Antes de qualquer escrita, verifique dependências da seção 8 do PRD local no código
  e nos estados verificados, e cada provider externo em `done`, com evidência conferida,
  contrato presente e hash/fragmento iguais à revisão do pacote. Repita em cada barreira
  de fase. Revisão diferente retorna `blocked`; não aceite stub de produção para liberar
  dependência. Mudança detectada interrompe novos despachos e aguarda os writers afetados.
- Preserve as escolhas de modelo e `reasoning` já aceitas e use `inherit` nos papéis sem preferência.
  Sem interação em filhos, devolva incompatibilidades de seleção ao root. A
  ausência de override não bloqueia a execução. No modo aninhado, só use os
  `workerSlotsGranted` reservados globalmente, nunca um teto de 3 adicional por feature.
  Considere também a própria janela no orçamento global.
- `stage=feature-plan`: devolva plano de fases/unidades `work-unit`, recursos, modelo e
  `reasoning` por papel e proposta `startFeature`, sem implementar, commitar ou escrever status. Sem delegação
  aninhada, o root encerra essa janela e despacha os workers diretamente sob este
  contrato. `stage=feature-review`: nova janela de leitura/validação final aplica o
  Step 8, retorna evidências e `finishFeature`; não faz alterações de produção. Sem
  delegação aninhada, ela verifica evidências novas de `test-execution` despachadas pelo
  root contra os mesmos hashes/commits finais; se faltar algum check, devolve as
  unidades de execução necessárias para o root e aguarda uma nova janela de revisão.
  Não abre netos nem dispensa a suíte, TC/ACs ou smoke checks obrigatórios do Step 8.
- Em `stage=feature`, o root já aplica `startFeature` após pré-voo e validação do plano de modelos e `reasoning`.
  Confirme `in-progress` e a tentativa autorizada antes de liberar implementação.
  Steps 6 e 9 produzem propostas, não escritas diretas. Só o orquestrador da solução
  aplica `status`, `note`, `decisions` e timestamps, após verificar o retorno no disco.
  A obrigação de acompanhar progresso continua, com escrita delegada ao root.
- Etapas mutáveis usam a concessão exclusiva do `gitRoot` canônico. Workers subordinados
  recebem o mesmo token e não readquirem o lock. Outra feature/projeto no mesmo Git
  aguarda; paralelismo interno só para unidades disjuntas da mesma fase.
- Rode build/testes/suíte com cwd em `PROJECT_ROOT`. No monorepo, use o comando que
  valida o projeto alvo; suíte da raiz Git apenas se exigida pela configuração e com
  recursos reservados, nunca uma varredura arbitrária de projetos irmãos.
- Faça stage e commit com `git -C <GIT_ROOT>` e paths explícitos pertencentes à fase do
  projeto. Confira o índice: stage alheio bloqueia o commit até isolamento, sem reset
  ou inclusão no commit. Exclua `docs/solutions/` e alterações preexistentes. No modo
  flat, o root assumindo este papel faz os commits; especialistas nunca commitam.
- A retomada de fase não usa só mensagem de commit: confira feature/projeto, paths,
  revisão de entrada e evidências. IDs `F01` iguais em projetos do mesmo monorepo não
  autorizam pular a fase de outro projeto.
- Aguarde/encerre workers e comandos antes de devolver a concessão e o resultado ao
  root. Retorne `finishFeature` com desfecho do Step 8, commits, TC/ACs, revisões e
  decisões; não espere publicação da proposta enquanto segura Git. Nenhum filho
  escreve `docs/solutions/`. Sem mecanismo de contexto isolado, devolva handoff `blocked`;
  execução inline no chat da solução não substitui uma janela isolada.

Implemente a feature a partir de `spec.md` + `plan.md` + `tests.md`. Antes de iniciar, apresente o plano com herança de modelos para programação e testes e aplique overrides opcionais conforme o harness. Sem incompatibilidades, execute autonomamente as fases, delegue aos especialistas, valide, commite, atualize o roadmap e reporte contra os critérios de aceite do PRD.

A execução usa unidades delimitadas: implementação e integração compartilhada com o especialista da stack, e autoria, execução de testes e diagnóstico com `sdd-test-specialist` (ou especialista da stack quando específico de toolchain). Leia [Execução por unidades independentes](references/parallel-execution.md) para opções, janela limpa, reciclagem de slots, dependências e despacho, e [Execução por ondas e checkpoint](references/wave-execution.md) para execuções multi-feature/por onda com worktrees, folga de contexto (30%/20%), registro vivo de desvios e histórico em duas camadas. Workers usam apenas o contrato da skill [work-unit](../work-unit/SKILL.md), sem carregar este fluxo completo.

A escolha por harness segue [Plano de execução e escolha de modelos](references/model-selection.md). Todos os perfis herdam o modelo quando não há override nativo; nenhum especialista fixa Sonnet, Sol ou outro provedor. A herança é o padrão documentado para cada papel sem preferência, sem confirmação obrigatória. O mesmo modelo pode atender a todos os papéis.

Esta é a **etapa 3 da jornada SDD**. No modo single-project, esta skill escreve os estados
`in-progress` e `done`; no modo solução, propõe essas mudanças ao escritor global.

## INPUT

Free-form. The skill figures out what was passed. Any combination works:

- A feature identifier: `F09`, `Session Control`, or similar — or multiple features / a wave reference (`wave 2`, `F04 F05 F06`), activating the single-project Wave Mode ([wave-execution.md](references/wave-execution.md)).
- A feature folder: `docs/F09-session-control-file-transfer/`, `./F09/`, etc.
- A file inside the feature folder: `docs/F09-session-control-file-transfer/spec.md`.
- A PRD path: `@docs/PRD.md`, `docs/PRD.md`, `@PRD.md`.
- Extra natural-language instructions appended anywhere (see **Overrides**).
- Opções por execução: `execution=parallel|sequential`, `max-workers=N`, `implementation-model=inherit|<ID>`, `test-model=inherit|<ID>`, `worktrees=auto|on|off` e `save-run-report[=<caminho>]`, conforme o catálogo do harness. São instruções da skill, não flags de CLI.
- `--model-plan` é opt-in (desativado por padrão). Sem a flag, os padrões `implementation-model=inherit`, `test-model=inherit` e `reasoning=inherit` valem sem seletor, sem perguntas obrigatórias e sem bloqueio.
- Com ou sem a flag, aceite `<papel>-model=inherit|<ID>` e `<papel>-reasoning=inherit|<nível>` para os seis papéis e atalhos de grupo da tabela em **Overrides**.

The skill only needs to locate three files and one reference source:

1. **`spec.md` and `plan.md`** for the target feature. If the input points to a folder, look inside. If it points to a file, look in its parent folder. If it points to an ID or name, search under `docs/` for a folder matching `<ID>-*` or whose name kebab-cases to the given name.
2. **`tests.md`** in the same folder. Optional but expected: when absent, note it under soft-fails and derive tests from the spec's Testing Strategy instead.
3. **The PRD**. If explicitly passed, use it. Otherwise, auto-discover: `docs/PRD.md` → `PRD.md` → any top-level `*.md` whose content reads like a product spec. If none found, abort. If multiple are plausible, abort and list them.

## OUTPUT

- **Commits**: one per phase of `plan.md`, on the current branch in single-feature runs (no branch creation, no branch switching). In single-project Wave Mode with `worktrees=auto|on`, isolated feature worktrees are created from a verified `base_commit`, merged back into the integration branch without switching the main checkout's branch, and removed after convergence.
- **Roadmap update**: the feature's `status` in `docs/prd_map_progress.json` moves to `in-progress` when work starts and to `done` only when Step 8 says the run succeeded. In Wave Mode, close each feature (Steps 8 and 9) incrementally as it converges — never leave all features open until the end of the session.
- **Chat report** at the end: the feature's acceptance-criteria checklist marked ✓ / ✗ / — against actual test results, plus sections for Deviations (split into Spec/Code Adaptations and Orchestration Deviations), Soft-fails, Pre-existing failures, Overrides applied, Overrides ignored, Context Headroom/Checkpoints, and Phase status.
- **Plano inicial**: fases/unidades, harness (entre os 6 executores mapeados em `model-selection.md`), capacidades (`harnessToolProfile`, `readOnlyShellCapability` [`desacoplado` | `acoplado-a-write-tools` | `indisponível`], `workerSlotCap`, `cleanContextParam`, `contextTelemetry`, `sessionRollover`, `subagentToolRegistry` [`nativo-compatível` | `incompatível-claude-tools` | `silent-tool-starvation` | `não-aplicável`], `dynamicSubagentFallback`), concorrência, worktrees (se aplicável), especialistas, modelo e `reasoning` por papel com origem `default`, `preference` ou `explicit`. Mostre o plano e prossiga com os padrões válidos; aguarde somente para resolver incompatibilidades sem fallback autorizado.
- **Resumo de execução**: modos solicitado/efetivo, unidades por fase, limite de workers, origem e valores solicitado/resolvido/efetivo de modelo e `reasoning` por papel e fallbacks autorizados.

**Separação entre artefatos do projeto e estado local da execução:** nunca polua `docs/` ou o histórico Git com rascunhos operacionais, quadros de agendamento ou logs brutos por padrão. O estado operacional não rastreado da execução (Camada 1: `ledger.json`, `checkpoint.md`, `run-summary.md`, `metrics.json` e `artifacts/`) fica em `<git-common-dir>/sdd-runs/<run-id>/` — invisível ao `git status`, compartilhado entre worktrees e **nunca adicionado ao stage Git**. A exportação sanitizada para `docs/sdd-runs/<run-id>/` (ou diretório externo informado) ocorre somente sob ativação explícita de `save-run-report` (Camada 2, ver [wave-execution.md](references/wave-execution.md)). Comandos de build/teste podem gerar seus artefatos usuais nos diretórios autorizados; não os inclua no commit por padrão.

---

## EXECUTION STEPS

### Step 1: Resolve Input

Verifique primeiro o canal de interação. Com `--model-plan` em execução não interativa (CI, batch ou headless), retorne imediatamente `blocked` (`MP001`), mesmo com overrides. Sem espera indefinida, sem criar ou editar arquivos e sem marcar `in-progress` ou alterar o roadmap. Siga o payload da seção 6.5 de `model-selection.md` com harness, fonte, opções descobertas quando disponíveis e exemplos para reexecutar sem a flag, como `implementation-model=<ID> test-model=<ID> reasoning=<nível>`, `spec-model=<ID> spec-reasoning=<nível>` e os demais `*-reasoning` de **Overrides**.

Parse the entire input as free-form. Extract:

- **Feature reference**: the first token that resolves to a folder containing `spec.md` + `plan.md`. Matches: ID patterns like `F\d+`, folder paths, file paths (parent folder = target), feature names (kebab-case + fuzzy match to folder names under `docs/`).
- **PRD reference**: an explicit `*.md` path prefixed with `@` or written literally; if it looks like a PRD (product spec content at the top), accept it. Otherwise auto-discover.
- **Extra instructions**: any remaining text that isn't a path/ID/name — treat as natural-language overrides (Step 3).

If resolution fails:

- No `spec.md` or `plan.md` in the resolved folder → abort: "spec.md/plan.md missing in `<folder>`."
- No PRD found → abort: "No PRD found. Pass the path explicitly."
- Multiple plausible PRDs → abort and list candidates.
- Ambiguous feature reference (multiple folders match) → abort and list candidates.

### Step 2: Load Context

Read in full:

- `spec.md` of the target feature — Component Overview, Data Model, API Contracts, Business Rules, UX Flows, Error Handling, Testing Strategy, Assumptions/Decisions.
- `plan.md` — phases and steps in order.
- `tests.md` — test cases, their traceability table and their expected results. This is the contract the implementation must satisfy; the AC report in Step 9 is built on top of it.
- **The PRD's acceptance-criteria content for this feature** — locate it semantically, not by section number. Typical headings: "Acceptance Criteria", "Critérios de Aceitação", "AC". Typical shape: a checkbox list `- [ ]` scoped to the feature (by ID or name). Also locate any cross-feature/integration checklist that references this feature. Do NOT assume a fixed section number — find content by its shape.
- `docs/prd_map_progress.json` — the roadmap. If the target feature is already `done`, report it and ask whether to re-implement before doing anything. If the roadmap is missing, continue and note it under soft-fails; progress simply will not be tracked.

If the PRD has no acceptance-criteria content for this feature, proceed with an empty AC checklist and note it under soft-fails.

Do NOT explore the codebase eagerly. Open files lazily as each phase requires them.

### Step 3: Apply Overrides

Interpret extra instructions as natural-language overrides on the defaults:

| Default | Example overrides |
|---|---|
| Hard-fail retry limit = 3 | "no retry limit", "max 5 tries" |
| Autonomia com herança de modelos por padrão | "pause between phases"; overrides incompatíveis exigem resolução |
| 1 commit per phase | "single commit at the end", "no commits, just implement" |
| Run lint + typecheck + tests | "skip tests", "skip lint", "skip typecheck" |
| Implement all phases | "only phases 1 and 2", "skip phase 3" — phase positions are ordinal; labels like `A/B/C` map to `1/2/3` |
| Abort tests on external dep missing | "stub missing services", "assume empty response for missing APIs" — substitutes stubs **ONLY in test code**, never in production modules |
| Dispatch the detected specialist | "don't use subagents", "implement it yourself", "use the python specialist" |
| `execution=parallel` | `execution=sequential`, "modo sequencial", "no parallel" |
| `max-workers=3` | `max-workers=2`, "no máximo 2 agentes" |
| Planejamento interativo desativado | `--model-plan` |
| `reasoning=inherit` | `reasoning=<nível>`, `test-reasoning=<nível>` ou override individual da tabela em **Overrides** |
| `implementation-model=inherit` | `implementation-model=<ID-disponível>` |
| `test-model=inherit` | `test-model=<ID-disponível>` |
| `worktrees=auto` (Wave Mode) | `worktrees=off`, "sem worktrees", `worktrees=on` |
| Camada 2 desativada (apenas Camada 1 local) | `save-run-report`, `save-run-report=<caminho>` |

For each recognized override, record before/after for the final report's "Overrides applied" section.

**Immutable core (cannot be overridden):** the final AC checklist and its traceability to the PRD, and the roadmap update. Instructions that would disable either are logged under "Overrides ignored" with the reason.

Para instruções ambíguas/contraditórias, mantenha o padrão e registre em Overrides ignored, **exceto escolhas de modelo ou `reasoning`**: siga `model-selection.md`, usando somente fallback autorizado ou resolução antes de despachar o papel afetado. Sem interação, retorne bloqueio claro. Nunca substitua uma escolha ambígua por herança automática.

Para as opções de execução, aplique a precedência e os fallbacks da [referência](references/parallel-execution.md): proibição explícita de subagentes/paralelismo prevalece; seleção de modelo e `reasoning` só vale quando aplicada pelo host. Resolva cada campo por papel conforme **Overrides**, inclusive sem `--model-plan`. `skip tests` limita a execução por fase, mas não dispensa a verificação final obrigatória do Step 8.

### Step 4: Pre-flight Dependency and Environment Check

**4.1 — Feature Dependency Check**

Locate the dependency content in the PRD semantically (typical headings: "Dependency Graph", "Dependencies"; typical shape: a table or list pairing each feature with its prerequisites). For each listed dependency of the target feature, verify it appears implemented in the codebase (look for the characteristic files described in that dependency's own `spec.md` Component Overview, or obvious source-level markers).

- Any dependency missing (and not satisfied earlier in the same single-project wave run) → **abort before any implementation**. Report: "F<target> depends on F<N>, which is not implemented yet."
- All dependencies present → proceed to Step 4.2.

If the PRD has no dependency content, skip Step 4.1.

**4.2 — Validation Environment Pre-flight Check**

Antes de qualquer sondagem, antecipe a identificação da stack (Passo 5) e a validação do Plano Inicial (Passo 5.1). Só execute o diagnóstico após liberar essa barreira, inclusive em modo inline. Ao terminar, acrescente os resultados ao plano sem repetir a seleção.

Antes de iniciar a implementação, verifique as toolchains externas, runtimes, simuladores e requisitos de assinatura exigidos pela spec/plano e pelos testes (ex.: `javac`, `python3`, `xcodebuild -list`, `xcrun simctl list devices available`, identidades de assinatura no macOS via `security find-identity -v -p codesigning`, bancos/serviços locais).

- Delegue essa sondagem como uma unidade rápida somente leitura (`role=diagnostic`, `write_files: []`, contexto limpo) quando exigir múltiplos comandos ou saída verbosa, para manter o orquestrador enxuto. Em fallback via `define_subagent` (ou override por harness), use `diagnostic-shell-worker` para sondagens com comandos CLI (`diagnostic-readonly-worker` com `EnableWriteTools: false` apenas para inspeção pura de arquivos/logs sem shell). Se `readOnlyShellCapability = desacoplado`, use `EnableWriteTools: false`; se `readOnlyShellCapability = acoplado-a-write-tools`, habilite `EnableWriteTools: true` sob contrato estrito `write_files: []` **com auditoria pré/pós-unidade do working tree** (`git status --porcelain=v1` + checksum/stat antes e depois, excluindo artefatos fora do working tree na Camada 1): zero divergências registra `readonly-shell-elevation` (`unit_id`, `actionability: harness-limitation`), enquanto qualquer arquivo criado, modificado ou removido no working tree **invalida imediatamente a unidade como `failed`**, registra os caminhos violadores e bloqueia a aprovação da fase (sem `git reset --hard` cego). Se `readOnlyShellCapability = indisponível`, aplique degradação sequencial/inline controlada em single-project ou retorne `blocked` com handoff estruturado em `mode=solution` (nunca inline).
- Classifique imediatamente qualquer runtime/toolchain externo indisponível como `Soft-fail` conhecido no plano inicial e no `ledger.json`, evitando descobertas tardias na verificação final.
- **Projetos Apple/macOS (`*.xcodeproj` / `*.xcworkspace`):** além de `xcodebuild -list`, `xcrun simctl list devices available` e `security find-identity -v -p codesigning` (para confirmar assinatura local e evitar travamentos indefinidos de runners sem assinatura, veja `sdd-swift-specialist`), execute uma **pré-checagem não destrutiva de sessão gráfica macOS desbloqueada** — inspecionando, por exemplo, `CGSSessionScreenIsLocked` via `CGSessionCopyCurrentDictionary` ou a presença de `SecurityAgent`/prompt de autenticação ativo — e defina os campos do pacote `work-unit`:
  - `derived_data_path`: caminho explícito e compartilhado em `-derivedDataPath` (padrão canônico: `<git-common-dir>/sdd-runs/<run-id>/artifacts/DerivedData`, ou `<git-common-dir>/sdd-runs/<run-id>/artifacts/DerivedData-<feature-id>` em Wave Mode). Todas as execuções de `xcodebuild build` / `xcodebuild build-for-testing` e `xcodebuild test-without-building` da feature DEVEM compartilhar exatamente o mesmo `-derivedDataPath` explícito, sendo proibido reaproveitar silenciosamente um `DerivedData` distinto.
  - `ui_test_env_status`: `ready` quando a sessão gráfica estiver desbloqueada e livre de bloqueio de autenticação, ou `soft-fail:local-auth-shield` quando houver tela bloqueada (`CGSSessionScreenIsLocked`), `SecurityAgent`/autenticação ativa ou ocorrência em runtime de `com.apple.LocalAuthentication Code=-4` (`"System authentication is running."`) ou `elementWindow < shield`.
- **Comportamento obrigatório diante de bloqueio ambiental macOS (`CGSSessionScreenIsLocked`, `com.apple.LocalAuthentication Code=-4` / `"System authentication is running."`, `elementWindow < shield`):**
  - Classifique **apenas `XCUITest`** como `Soft-fail` ambiental conhecido no Plano Inicial, no `ledger.json` e no relatório final (Passo 10), evitando disparo cego de UI tests sob tela bloqueada.
  - Preserve integralmente a execução das suítes unitárias e de integração (`Swift Testing` / `XCTest` não-UI), que não dependem de sessão gráfica desbloqueada.
  - Registre o comando `xcodebuild` completo e reproduzível — incluindo `-derivedDataPath` e `-resultBundlePath` — para execução posterior em sessão gráfica desbloqueada.
  - **Nunca** marque casos E2E não executados como `passed` nem critérios de aceite dependentes de E2E como `✓`.

### Step 5: Stack Detection and Specialist Selection

Detect the technology of the files this feature will touch, then pick the specialist that owns it. Detection order: the spec's recorded technology first (`spec-builder` writes it under Technical Decisions or Assumptions), then the repository markers below, then the file extensions listed in the spec's Component Overview.

| Detected stack | Repository markers | Specialist |
|---|---|---|
| .NET / C# | `*.sln`, `*.csproj`, `*.fsproj`, `global.json`, `Directory.Build.props` | `sdd-dotnet-specialist` |
| Python | `pyproject.toml`, `requirements.txt`, `setup.py`, `Pipfile`, `*.py` | `sdd-python-specialist` |
| Node / Angular / TypeScript | `package.json`, `angular.json`, `tsconfig.json`, `nx.json` | `sdd-node-angular-specialist` |
| PL/SQL / Oracle | `*.pks`, `*.pkb`, `*.plb`, `.sql` files with `CREATE OR REPLACE PACKAGE`, `liquibase`/`flyway` Oracle changelogs | `sdd-plsql-specialist` |
| Java | `pom.xml`, `build.gradle`, `build.gradle.kts`, `settings.gradle` | `sdd-java-specialist` |
| Go | `go.mod`, `go.work` | `sdd-go-specialist` |
| Swift / SwiftUI | `Package.swift`, `*.xcodeproj`, `*.xcworkspace`, `Project.swift` (Tuist), `project.yml` (XcodeGen) | `sdd-swift-specialist` |

Rules:

- **Repositórios poliglotas:** selecione por unidade dentro da fase, não pela maioria dos arquivos do repositório. Registre fase/unidade → especialista; testes recebem as convenções da stack correspondente.
- **Stack ambígua ou sem especialista:** planeje a unidade inline seguindo a spec e apresente essa limitação no plano inicial. A unidade inline também conta como writer para conflitos e barreiras.
- **Marcadores de mesmo peso:** escolha a stack que realmente possui os arquivos da unidade e documente a decisão; se a unidade mistura stacks independentes, divida-a.
- **User override:** an explicit "use the X specialist" instruction wins over detection.
- **Host sem delegação:** inclua a execução inline no plano e aplique a herança padrão conforme `model-selection.md`; não substitua um modelo selecionado apenas emitindo aviso.

Selecione `sdd-test-specialist` para autoria, execução de testes e diagnóstico. Aplique a cada unidade o par de modelo e `reasoning` do seu papel conforme **Overrides**.

**5.1: Apresentar plano e aplicar a política de modelos**

Siga integralmente [Plano de execução e escolha de modelos por harness](references/model-selection.md) para os **6 harnesses executores** suportados (**Antigravity Agy CLI**, **Codex**, **Claude Code**, **OpenCode**, **Pi** e **Agent do Grok Build / antigo Cursor**). Identifique as capacidades reais do harness — incluindo `harnessToolProfile`, `readOnlyShellCapability` (`desacoplado` | `acoplado-a-write-tools` | `indisponível`), `workerSlotCap` (slots totais vs. slots de worker), `cleanContextParam`, `contextTelemetry`, `sessionRollover`, `subagentToolRegistry` (`nativo-compatível` | `incompatível-claude-tools` | `silent-tool-starvation` | `não-aplicável`) e `dynamicSubagentFallback`.

Conclua o **Plano Inicial** uma única vez antes de iniciar `spec`, editar arquivos ou marcar `in-progress`. Essa barreira também precede o diagnóstico do Passo 4.2 e a criação de arquivos, worktrees e artefatos da Camada 1. Em execução coordenada, reutilize o plano validado pelo root sem reabrir o seletor.

1. Com `--model-plan`, siga a seção 6 de `model-selection.md` na ordem estrita de descoberta. Consulte schema/enum da sessão, depois CLI/config local documentada sem credenciais e, apenas se ambos falharem, a matriz informativa. Exiba harness, `harnessToolProfile`, fonte de descoberta, modelos e níveis de `reasoning` disponíveis por modelo ou a limitação do host. Sem a flag, consulte o catálogo somente para resolver overrides, restrições ou pedido de opções.
2. Somente com `--model-plan` interativo, apresente `spec`, `implementation`, `integration`, `test-authoring`, `test-execution` e `diagnostic` com padrão `inherit` e overrides pré-preenchidos. Aceite escolhas de modelo e/ou esforço de raciocínio por papel ou grupo (`programação`, `testes`, `todos`). A Etapa 3 consome a spec existente, sem disparar `spec-worker`.
3. Com ou sem a flag, valide cada par contra o mecanismo real do harness (parâmetro nativo por chamada ou perfil existente validado). Bloqueie o despacho afetado em caso de incompatibilidade conforme **Edge Cases**. Enquanto houver pendência, limite-se a leituras e planejamento em memória.
4. Apresente o Plano Inicial com fases, unidades, dependências, paralelismo, worktrees, validações e capacidades. Inclua a matriz por papel/grupo abaixo. Prossiga sem confirmação adicional com escolhas válidas e incorpore os soft-fails do Passo 4.2 antes do Passo 6.

```text
Planejamento interativo (--model-plan): ativado (fonte: <session|cli-local-config|informative-reference>) | desativado (padrão inherit)
<papel/grupo> | modelo=<model_origin/model_requested/model_resolved/model_effective> | reasoning=<reasoning_origin/reasoning_requested/reasoning_resolved/reasoning_effective>
```

Sem seleção por worker, informe a herança efetiva e prossiga se compatível. Nos modos que permitem execução inline, use-a apenas a pedido do usuário ou na ausência de delegação (inclusive sem `define_subagent`). Mantenha a coordenação na sessão principal quando possível e respeite as escolhas aceitas em qualquer fallback.

**Protocolo oficial de resolução/override e fallback via `define_subagent` (Modo A e Modo B):**

- **Gatilhos determinísticos:**
  - **Modo A — rejeição explícita no registro (`subagentToolRegistry = incompatível-claude-tools`):** erro de construção de executor ou resolução de ferramentas ao invocar um agente pré-declarado do plugin, como `unknown component: tool "<Nome>" not found in registry` (por exemplo, ferramentas Claude Code `Read`, `Glob`, `Grep`, `Write`, `Edit`, `Bash`, `Task` em harnesses como Antigravity CLI).
  - **Modo B — ausência silenciosa de ferramentas requeridas pelo papel (`subagentToolRegistry = silent-tool-starvation`):** o agente pré-declarado é instanciado sem erro de registro, porém sem as ferramentas mínimas exigidas pelo papel (por exemplo, agente pré-declarado sem `tools:` instanciado apenas com `read_file`, sem `write_file`/`edit_file`/`run_command`), detectado no pré-voo ou no retorno `blocked` do worker por ausência de ferramenta. Aborte imediatamente a tentativa incompleta.
  - **Grok Build — recusa por tools Copilot:** `Agent refused to start` / `would start with zero tools` com lista `bash, edit, view`. Classifique `tool-registry-fallback`. Despache worker nativo da sessão (`generalPurpose` / Task) com o pacote `work-unit`. `requeue_opportunity`: `grok plugin update sdd-builder-plugin`.
- **Quando `define_subagent` (ou override equivalente do harness) estiver disponível (`dynamicSubagentFallback = disponível (define_subagent)`):** acione imediatamente `define_subagent` conforme a tabela sem colisão em [parallel-execution.md](references/parallel-execution.md):
  - **Escritores (`EnableWriteTools: true`):** `spec-builder-worker` (etapa 2), `<stack>-specialist-worker` (`implementation`/`integration`) e `test-author-worker` (exclusivo para `test-authoring`).
  - **Leitura pura (`EnableWriteTools: false`, `write_files: []`):** `prd-reviewer-worker` (etapa 2) e `diagnostic-readonly-worker` (`diagnostic` sem comandos shell).
  - **Execução shell imutável (`write_files: []`):** `test-runner-worker` (exclusivo para `test-execution`, gravando logs/bundles via redirecionamento/flags de comando no diretório de artefatos da Camada 1) e `diagnostic-shell-worker` (exclusivo para `diagnostic` com comandos CLI / Passo 4.2). Use `EnableWriteTools: false` quando `readOnlyShellCapability = desacoplado`; quando `readOnlyShellCapability = acoplado-a-write-tools`, use `EnableWriteTools: true` **somente** sob contrato `write_files: []` + **auditoria pré/pós-unidade do working tree** (`git status --porcelain=v1` + checksum/stat antes e depois, excluindo o diretório externo de artefatos da Camada 1), invalidando imediatamente a unidade como `failed` e bloqueando a aprovação da fase diante de qualquer arquivo criado, modificado ou removido no working tree (sem `git reset --hard` cego).
  - Preserve obrigatoriamente `model: inherit` (ou override válido), janela limpa não bifurcada, reciclagem de slot por unidade, teto `min(max-workers, workerSlotCap)` e o contrato completo de `work-unit`. **NÃO** caia nem degrade para execução inline, **NÃO** silencie o erro/ausência e **NÃO** abra mão do paralelismo quando `define_subagent` estiver disponível.
  - **Registro obrigatório em Desvios de Orquestração (`ledger.json` e relatório final):** separe formalmente `tool-registry-fallback` (com `unit_id`, `actionability: user-action` no Modo A ou `harness-limitation`/`user-action` no Modo B, `reason` literal/diagnóstico e `requeue_opportunity`: `python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force`) de `readonly-shell-elevation` (com `unit_id`, `actionability: harness-limitation`, `reason` e evidência da auditoria pré/pós-unidade).
- **Quando `define_subagent` estiver indisponível (`dynamicSubagentFallback = indisponível`) ou `readOnlyShellCapability = indisponível`:**
  - Em **single-project**: aplique degradação sequencial/inline controlada com ciência das restrições e registre o bloqueio em **Desvios de Orquestração** (`tool-registry-fallback` + `inline-unit`, ou `readonly-shell-elevation` + `inline-unit` quando `readOnlyShellCapability = indisponível`) com `unit_id` e `actionability`, preservando integralmente a validação final (Passo 8), os critérios de aceite e o protocolo do roadmap (Passo 9).
  - Em **`mode=solution`**: interrompa imediatamente sem executar inline no chat da solução e retorne `blocked` com handoff estruturado para nova sessão isolada (preservando o isolamento obrigatório).

**Contrato de Orquestrador Enxuto, Janela Limpa e Reciclagem de Slots:**

- **Janela limpa obrigatória:** toda `work-unit` DEVE iniciar em contexto vazio/não bifurcado via `cleanContextParam` (ex.: `fork_turns=none`, `fork` omitido ou sessão limpa `sdd_dispatch`). Enviar um prompt menor em sessão com fork viola o contrato.
- **Reciclagem de slots e proibição de reutilização:** `max-workers` limita slots simultaneamente ativos (`min(max-workers, workerSlotCap)`), não o total de workers criados. Ao concluir uma unidade, aposente o worker e recicle o slot para um **novo** worker limpo. É proibido reutilizar um worker entre features ou entre papéis (`implementation` → `test-authoring` / `test-execution` / `diagnostic`). A única exceção é retentativa curta da *mesma unidade exata* quando o host não consegue criar substituto limpo, exigindo registro imediato em **Desvios de Orquestração**.
- **Pacote Autocontido de Unidade:** cada worker recebe o contrato `work-unit` completo: `unit_id`, objetivo, papel, `base_commit` (SHA), `worktree_path` (ou `project_root`), `read_files`, `write_files`, dependências e contratos estabilizados, recursos, trechos relevantes da spec/plano, IDs `TC`/`AC`, convenções locais e da stack, comandos/cwd/timeout explícito, diretório de artefatos (`<git-common-dir>/sdd-runs/<run-id>/artifacts/`), campos Apple/Xcode quando aplicável (`derived_data_path` obrigatório e `ui_test_env_status` opcional), critério de término, harness, `model_origin`, `model_requested`, `model_resolved`, `reasoning_origin`, `reasoning_requested` e `reasoning_resolved` do papel, fallbacks autorizados e tentativas restantes. Sem encaminhar PRD completo, roadmap, outras fases ou histórico inteiro do chat.
- **Auditoria por unidade:** exija no retorno os mesmos campos mais `model_effective` e `reasoning_effective`. Do plano ao relatório, use somente valores efetivos reportados ou `não informado pelo host` se ausentes. Sem controle nativo de esforço, use `não suportado pelo host` para `reasoning_effective`. Preserve a trilha em `ledger.json` e `checkpoint.md` conforme `wave-execution.md`.
- **Orquestrador Enxuto:** o orquestrador APENAS planeja, despacha, revisa retornos compactos/diffs direcionados, executa `git` merge/stage/commit, atualiza o roadmap e decide o status final. **Não** edite arquivos compartilhados (`.xcodeproj`, DI wiring, editor shell, routers, cola entre features) inline — despache unidades exclusivas de `integration` ao especialista da stack. **Não** implemente features inline quando houver workers disponíveis; se todos os slots estiverem ocupados, enfileire até liberar slot.
- **Retorno limitado de testes e diagnósticos:** builds, suítes de teste, comparações externas e diagnósticos de logs/`.xcresult` rodam em workers (`test-execution` / `diagnostic`, `write_files: []`) que gravam logs verbosos em disco e retornam resumo limitado (contagens, tabela TC→AC, ≤30 linhas de erro, caminho do artefato analisado e `tested_commit` SHA). Só abra fatias específicas de log ao decidir uma correção.

Workers não fazem stage/commit, não escrevem no roadmap e não delegam novamente. O orquestrador coordena a integração via unidades exclusivas, confere evidências, commita, mantém o registro vivo (`ledger.json`) e checkpoints (30%/20%) e acompanha o progresso.

### Step 6: Mark the feature in progress

Após aplicar padrões/overrides e resolver eventuais incompatibilidades do plano inicial, siga `progress-tracker` para marcar `in-progress` antes da primeira fase, com nota curta sobre a execução. Enquanto houver incompatibilidade de modelo ou `reasoning` sem fallback autorizado, preserve o roadmap. Se ele não existir, registre o soft-fail e prossiga sem rastreamento, conforme o comportamento existente.

Do this once, not per phase. Keep the locked window short.

### Step 7: Execute Phases

> **Modo por Ondas / Multi-Feature (projeto único):** se a invocação incluir múltiplas features ou uma onda, aplique [wave-execution.md](references/wave-execution.md) em conjunto com os subpassos abaixo: isole cada feature em um Git worktree a partir do `base_commit` verificado (`worktrees=auto`, ou sequencial com `worktrees=off`), use dependency gating para enfileirar features dependentes assim que seus contratos estabilizarem (nunca inline), consolide arquivos compartilhados na barreira de integração via unidade exclusiva `integration`, e feche cada feature incrementalmente (Passos 8 e 9) ao convergir.

No início e no fim de cada fase/lote, atualize `<git-common-dir>/sdd-runs/<run-id>/ledger.json` e verifique a folga de contexto conforme [wave-execution.md](references/wave-execution.md): **≤30% livre** → grave/atualize `checkpoint.md`; **≤20% livre** → pare novos despachos, aguarde convergência, atualize checkpoint e acione rollover para nova sessão limpa de orquestrador.

For each phase of `plan.md`, in order:

**7.1 — Skip if already done**

Inspect the last ~20 commits on the current branch. If any commit message indicates this exact phase already ran (same feature ID + phase name or ordinal), skip the phase with status `— already committed` and move on. Detection is best-effort: match on feature ID plus normalized phase name or phase index.

**7.2 — Plan the parallelism inside the phase**

Monte o quadro de unidades seguindo [Execução por unidades independentes](references/parallel-execution.md). Separe `implementation`, `integration`, `test-authoring` e `test-execution`, com IDs, arquivos concretos, dependências, recursos e critérios de término. Confira que todo passo e caso de teste da fase tem dono. Observe o estado inicial do working tree para preservar mudanças preexistentes.

Estabilize contratos e arquivos compartilhados em unidades de integração exclusivas. Unidades paralelas precisam ter escritas disjuntas, nenhuma leitura de arquivo em alteração por outra unidade e recursos isolados. Comandos que leem o projeto inteiro aguardam a barreira de validação.

Em `parallel`, despache lotes elegíveis até `min(max-workers, slots disponíveis)`; em `sequential`, apenas uma unidade por vez. Aguarde e confira os retornos antes de liberar dependentes. Não paralelize fases nem inicie workers além da capacidade do host. Se houver dúvida sobre independência, serialize ou reagrupe.

Se a invocação de um agente pré-declarado do plugin falhar por **Modo A** (`subagentToolRegistry = incompatível-claude-tools`, erro literal `unknown component: tool "<Nome>" not found in registry`) ou **Modo B** (`subagentToolRegistry = silent-tool-starvation`: agente pré-declarado sem `tools:` instanciado apenas com `read_file`, sem escrita/shell exigida pelo papel):
- Com `dynamicSubagentFallback = disponível (define_subagent)`: aborte a tentativa incompleta (no Modo B) e acione imediatamente `define_subagent` criando o worker sem colisão do papel (`<stack>-specialist-worker` com `EnableWriteTools: true` para `implementation`/`integration`; `test-author-worker` com `EnableWriteTools: true` exclusivo para `test-authoring`; `diagnostic-readonly-worker` com `EnableWriteTools: false` + `write_files: []` para leitura pura; `test-runner-worker` exclusivo para `test-execution` e `diagnostic-shell-worker` exclusivo para `diagnostic` CLI, ambos com `write_files: []`, `EnableWriteTools: false` se `readOnlyShellCapability = desacoplado` ou `EnableWriteTools: true` + auditoria pré/pós-unidade do working tree se `readOnlyShellCapability = acoplado-a-write-tools`), preservando `model: inherit` (ou override válido), janela limpa, reciclagem de slot, teto `min(max-workers, workerSlotCap)` e o contrato completo `work-unit`. **NÃO** degrade para inline nem perca paralelismo; registre imediatamente `tool-registry-fallback` em `ledger.json` e em **Desvios de Orquestração** do relatório final com `unit_id`, `actionability` (`user-action` ou `harness-limitation`), `reason` e `requeue_opportunity` (`python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force`), formalmente separado de `readonly-shell-elevation` (`unit_id`, `actionability: harness-limitation`). Sob `readOnlyShellCapability = acoplado-a-write-tools`, capture `git status --porcelain=v1` + checksum/stat do working tree antes e depois da unidade (excluindo artefatos da Camada 1); qualquer arquivo criado, modificado ou removido invalida imediatamente a unidade como `failed` e bloqueia a aprovação da fase (sem `git reset --hard` cego).
- Com `dynamicSubagentFallback = indisponível` ou `readOnlyShellCapability = indisponível`: em **single-project**, aplique degradação sequencial/inline controlada e registre o desvio (`tool-registry-fallback` + `inline-unit`, ou `readonly-shell-elevation` + `inline-unit`) com `unit_id` e `actionability` em **Desvios de Orquestração**, preservando validação final (Passo 8), critérios de aceite e roadmap (Passo 9); em **`mode=solution`**, interrompa imediatamente sem executar inline no chat da solução e retorne `blocked` com handoff estruturado para nova sessão isolada.

**7.3 — Implement**

O especialista implementa somente os arquivos da sua unidade. `sdd-test-specialist` escreve os testes em unidades separadas. Use o modelo e o esforço resolvidos para cada papel. A autoria pode acompanhar a implementação apenas quando se apoia em contratos já estabilizados e não lê o código em edição. Testes embutidos no arquivo de produção exigem autoria sequencial com escopo limitado à seção de testes.

Testes escritos ficam pendentes de execução. Aguarde implementação, autoria e integração antes de executá-los contra o estado conjunto. Pedidos de mudança de contrato ou escopo voltam ao orquestrador para reagendamento; workers não editam arquivos pertencentes a outra unidade.

**What counts as "done" for a phase** — all of the following, not just "I wrote the code":

- Every file listed for this phase in the spec's Component Overview exists and contains the described content.
- Every contract (API, schema, function signature) described for this phase matches what was written.
- Every test case in `tests.md` scoped to this phase exists and passes, or is honestly soft-failed.
- Validation in 7.4 passes (hard fails resolved).
- If the phase produces runtime behavior that isn't covered by unit tests (UI pages, server routes, migrations, CLI commands), actually exercise it before claiming done: run the dev server / build / migration / command against a local environment and confirm it behaves. If the environment can't be brought up in this run, log the runtime-check under `Soft-fails` — do NOT silently claim the phase is done.

Writing code without running it is not "done". Declaring completion without meeting the checklist above is a violation of the skill's contract.

Adapt when reality diverges from the spec (column named `pinned` in DB vs `isPinned` in spec, different component file name, slightly different path, structurally compatible types). Specs are never 100% faithful to reality — adaptation is expected. Record every adaptation in a `Deviations` list for the final report. Do NOT abort on minor divergences.

**Abort the entire run only on:**

- Dependency feature missing (usually caught in Step 4; if discovered mid-phase, abort here).
- Hard fail past the retry limit in Step 7.4 below.

Missing external dependencies needed only by *tests* (e.g., `OPENAI_API_KEY` unavailable) do NOT abort the run — they soft-fail the affected test. The implementation code that calls the service is still written.

**7.4 — Validate**

Discover validation commands at runtime: inspect `package.json` `scripts`, or for non-Node stacks inspect the equivalent (`Makefile`, `pyproject.toml`, `*.csproj`, `pom.xml`, `build.gradle`, `go.mod`, `Cargo.toml`, `vitest.config.*`, `jest.config.*`). The technology specialist knows the canonical commands for its stack — use them. Run the available ones.

Depois que todos os writers retornarem, confira os diffs contra os escopos autorizados e despache novas unidades `test-execution` (janela limpa, `write_files: []`, modelo e esforço resolvidos para o papel). Em fallback via `define_subagent`, use exclusivamente `test-runner-worker` com `write_files: []`, gravação de logs/bundles via redirecionamento ou flags de comando no diretório de artefatos da Camada 1, `EnableWriteTools: false` quando `readOnlyShellCapability = desacoplado` ou `EnableWriteTools: true` sob `readOnlyShellCapability = acoplado-a-write-tools` **com auditoria pré/pós-unidade obrigatória do working tree**. Quando `readOnlyShellCapability = acoplado-a-write-tools`, capture `git status --porcelain=v1` + checksum/stat do working tree imediatamente antes e depois da unidade (excluindo o diretório externo de artefatos da Camada 1): zero divergências registra `readonly-shell-elevation` (`unit_id`, `actionability: harness-limitation`) em `ledger.json` e no relatório final; qualquer arquivo criado, modificado ou removido no working tree **invalida imediatamente a unidade como `failed`** (mesmo se os testes tiverem passado), registra os caminhos violadores e `readonly-shell-elevation` (`actionability: harness-limitation`) no `ledger.json` e **bloqueia a aprovação da fase** até reconciliação segura preservando diffs preexistentes (nunca `git reset --hard` cego) e reexecução com integridade comprovada. Inclua comandos, `cwd`, **timeout explícito**, diretório de artefatos (`<git-common-dir>/sdd-runs/<run-id>/artifacts/`), `derived_data_path` (e `ui_test_env_status`, quando aplicável em projetos Xcode) e recursos exclusivos. Em projetos `*.xcodeproj` / `*.xcworkspace`, garanta que `xcodebuild build` / `build-for-testing` e `test-without-building` compartilhem o mesmo `-derivedDataPath` explícito (proibindo reaproveitamento silencioso de DerivedData distinto ou `test-without-building` sem `.xctestrun` válido para o commit atual); diante de `com.apple.LocalAuthentication Code=-4` (`"System authentication is running."`) ou `elementWindow < shield`, classifique apenas `XCUITest` como `Soft-fail` ambiental, execute integralmente `Swift Testing` / `XCTest` não-UI, registre o comando `xcodebuild` reproduzível (com `-derivedDataPath` e `-resultBundlePath`) e nunca marque casos E2E não executados como `passed`. O runner grava logs/bundles em disco, **faz o parse obrigatório** de bundles estruturados (`.xcresult`, JUnit XML, TRX, cobertura) antes de concluir e retorna resumo limitado vinculado ao `tested_commit` SHA. Um bundle não analisado NÃO é evidência válida. O runner não corrige código: falha em produção volta à implementação (em novo worker limpo); falha no teste volta à autoria (em novo worker limpo, `test-author-worker` no fallback `define_subagent`). Aguarde cada correção e reexecute os checks afetados e a validação integrada. A contagem de retries pertence à fase e não reinicia ao trocar de worker/modelo.

- **Hard fail** = non-zero exit from lint, typecheck, or unit tests, where the failure is attributable to code this run changed. Retry up to the configured limit (default 3). Each retry reads the error, adjusts the code, re-runs. After the limit, abort the whole run and go to Step 8.
- **Soft fail** = validation cannot execute in this environment (e2e requiring browser/server not present; integration test requiring an external credential not set; suite explicitly marked non-runnable; command not found). Skip, log under `Soft-fails`, proceed.
- **Pre-existing failure** = validation fails but the failure is not attributable to code this run changed (touched unrelated files, existed on the branch before this run). Log under `Pre-existing failures`, do NOT count against the retry budget, proceed.

Warnings without non-zero exit are never failures.

Valide a fase inteira após a convergência, mesmo que checks locais tenham passado. Testes sobre o mesmo banco, cache de build, simulador ou relatórios compartilhados rodam em sequência, salvo isolamento comprovado. Registre comandos/códigos de saída e TC → AC → teste → resultado; zero casos executados, casos pulados ou mera autoria não comprovam aprovação.

**7.5 — Commit**

If validation passed (all hard fails resolved; only soft fails and pre-existing failures remain), stage only the files this phase touched and commit with a message summarizing the phase. Match the project's commit style by inspecting the last ~10 commit messages. Fallback: `feat(F<ID>): <phase name>`.

Stage specific files only (no `git add -A` / `git add .`). Commit on the current branch. Do not skip hooks. Specialists never commit — the commit is always performed here, after the whole phase converges.

Não commite enquanto houver worker ou comando ativo da fase. Preserve e exclua do stage alterações preexistentes não pertencentes à fase, inclusive quando compartilham um arquivo com a implementação.

If an override disabled commits, skip this sub-step and keep working-tree changes.

**7.6 — Proceed**

Move to the next phase. A run-level abort (hard fail past retry limit, dependency missing mid-phase) stops execution and goes to Step 8 with whatever phases already committed.

Em abort, cancelamento ou timeout, pare novos despachos e encerre/aguarde todos os workers e comandos ativos antes de verificar ou reportar. Liste unidades bloqueadas e pendentes; não deixe escritores em execução após o retorno do orquestrador.

### Step 8: Final Verification

After the last phase commits (or when the run aborted), run an independent verification pass over the whole feature before writing the report. This step exists because per-phase checks can miss regressions, and because AI commonly claims "done" when it isn't.

Com o workspace estável, delegue os comandos de testes a novas unidades `test-execution` com o modelo e o esforço resolvidos para esse papel, inclusive nesta verificação final. O orquestrador continua responsável por conferir arquivos, rastreabilidade, evidências e decidir o status. Falha não autoriza o runner a editar fontes. Após correção, descarte evidências anteriores dos checks afetados e valide novamente; comandos da suíte completa podem comprovar os casos de 8.3 se identificarem cada caso no mesmo estado final.

Perform all of the following — no step is optional:

**8.1 — Full-suite validation**

Run the full validation suite on the entire repo (not just touched files): lint, typecheck, and the complete test suite as defined by the project. Do NOT filter to files this run changed.

- If failures appear that weren't flagged per-phase → they count as **regressions**. Attempt to fix up to the retry limit (same as hard-fail policy). If still failing, do NOT declare success — status becomes `completed with regressions` and the failures are listed under `Regressions` in the report.
- Pre-existing failures already logged in Step 7.4 stay categorized as pre-existing; they do not become regressions.

**8.2 — Component Overview walk-through**

Read the spec's Component Overview (or equivalent file-list section) and, for every file listed, verify: the file exists, its described role is visible in the content, and its contracts (exports, routes, schemas) match the spec within the adaptation rules of Step 7.3.

Any missing file, missing export, or missing contract → add to `Missing from spec` in the report. Do NOT claim success if this list is non-empty.

**8.3 — Test-case and AC re-check (com reconciliação de rodadas fragmentadas)**

For each test case in `tests.md`, confirm a real test implements it and run it fresh right now (not just trusting that it passed in a prior phase). Then, for each acceptance criterion loaded in Step 2, use the traceability table of `tests.md` (falling back to the spec's Testing Strategy) to find the covering test cases. Mark the AC ✓ only if every covering test passes in this final re-check. If a test no longer passes → mark ✗, add to `Regressions`, and do not claim success.

**Reconciliação de rodadas segmentadas:** combinar resultados de múltiplas rodadas de teste (ex.: suíte principal + rodada de retentativa de UI ou plataformas distintas) só é válido quando **todas** as condições abaixo forem verdadeiras:
1. **Mesmo SHA final:** todas as rodadas combinadas referenciam exatamente o mesmo `tested_commit` SHA de `HEAD` final, com zero edições de código entre elas.
2. **Parse completo obrigatório:** todo bundle estruturado gerado (`.xcresult`, JUnit XML, TRX, cobertura) foi analisado e resumido antes da decisão; um bundle não analisado **invalida** a rodada e bloqueia `success`.
3. **Cobertura integral sem falhas abertas:** a união das rodadas cobre 100% dos TC/ACs exigidos sem nenhuma falha em aberto (qualquer fragmentação é registrada em **Desvios de Orquestração**).

Test cases in `tests.md` with no implemented test count as `Missing from spec`. ACs with no covering test remain `—` (no test).

**8.4 — Environment smoke check (when applicable)**

If the feature produces runtime surfaces that per-phase validation couldn't exercise (UI page, HTTP endpoint, migration, CLI command), do one final exercise of each against a local environment (dev server, ephemeral DB, etc.). A quick load-and-interact is enough — the goal is to catch things unit tests don't.

If the environment cannot be brought up in this run, log each skipped smoke check under `Soft-fails` — do NOT upgrade status to `success` unless every smoke check either passed or was honestly soft-failed.

**8.5 — Status decision**

The run's final status is determined by this step, not by whether phases committed:

- `success` — full suite green, every Component Overview item present, every test case implemented, every AC's test passes in 8.3 (with matching final commit SHA and all generated test bundles parsed), every smoke check passed or soft-failed.
- `completed with regressions` — phases committed but 8.1 or 8.3 uncovered failures that the skill couldn't resolve.
- `incomplete` — há itens em `Missing from spec` (8.2 ou 8.3), unidades obrigatórias pendentes/bloqueadas ou testes/ACs sem evidência de aprovação no estado final. Registre checks pulados ou indisponíveis em Soft-fails; eles não equivalem a testes aprovados. Smoke checks seguem a exceção explícita de 8.4.
- `aborted at phase <N>` — run stopped during Step 7 before reaching here.

Never report `success` when any of the checks above has an unresolved failure, even if every phase individually committed clean.

### Step 9: Roadmap Update

Following the `progress-tracker` skill, write the outcome of Step 8.5 to `docs/prd_map_progress.json`:

| Status from 8.5 | Roadmap `status` | Roadmap `note` |
|---|---|---|
| `success` | `done` | empty, or the deviations summary when relevant |
| `completed with regressions` | `in-progress` | the failing tests and why |
| `incomplete` | `in-progress` | what is missing from the spec |
| `aborted at phase <N>` | `in-progress` | the abort reason and the last committed phase |

Append any cross-cutting decision taken during implementation to `decisions`, so later features inherit the context.

No modo single-project, esta skill é a única escritora dos estados de implementação.
Em execuções multi-feature / por onda, feche cada feature incrementalmente logo após a convergência (nunca acumule todas as features em `in-progress` até o fim da sessão).
No modo solução, devolve a proposta ao root. Especialistas nunca escrevem neste arquivo;
os resultados paralelos convergem antes de qualquer atualização do escritor autorizado.

### Step 10: Final Report

Persista `run-summary.md` e `metrics.json` na Camada 1 (`<git-common-dir>/sdd-runs/<run-id>/`) e, somente quando `save-run-report` estiver ativo, exporte a cópia sanitizada da Camada 2 (`docs/sdd-runs/<run-id>/` ou diretório informado). Em seguida, output the report to chat. Status comes from Step 8.5, never from "I think I finished":

```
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

If aborted, the report still lists whatever committed phases achieved and clearly marks which phase failed and why. If `completed with regressions` or `incomplete`, the report makes clear which checks failed so the user knows what to fix.

---

## RULES

**Always:**
- Require `spec.md` + `plan.md` in the target folder; abort without them.
- Load `tests.md` when present and treat its cases as the implementation contract.
- Locate AC and dependency content in the PRD semantically, never by fixed section number.
- Detect the stack and dispatch the matching technology specialist before writing code.
- Separar implementação, integração compartilhada, autoria, execução de testes e diagnóstico em unidades com **janela limpa obrigatória** (`cleanContextParam`), pacote autocontido e **reciclagem de slot** ao concluir; paralelizar somente quando não há conflito de escrita/leitura ou recurso e as dependências estão concluídas.
- Manter o orquestrador enxuto: delegar integrações compartilhadas (`.xcodeproj`, wiring de UI/DI, rotas), builds, testes e diagnósticos a workers com payload de retorno limitado; monitorar folga de contexto (checkpoint ≤30%, rollover ≤20%) e manter o registro vivo em `<git-common-dir>/sdd-runs/<run-id>/`.
- Executar pré-checagem de ambiente no Passo 4.2, usar timeouts explícitos em runners, exigir parse completo de bundles estruturados e reconciliar rodadas fragmentadas pelo mesmo SHA final no Passo 8.3.
- Em projetos Apple/Xcode (`*.xcodeproj` / `*.xcworkspace`), exigir `-derivedDataPath` explícito e idêntico compartilhado entre `xcodebuild build` / `build-for-testing` e `test-without-building`, realizar pré-checagem não destrutiva de sessão gráfica macOS (`CGSSessionScreenIsLocked` / `SecurityAgent`) no Passo 4.2 e, diante de `com.apple.LocalAuthentication Code=-4` (`"System authentication is running."`) ou `elementWindow < shield`, classificar apenas `XCUITest` como `Soft-fail` ambiental (mantendo `Swift Testing` / `XCTest` não-UI) com registro do comando `xcodebuild` reproduzível (`-derivedDataPath` e `-resultBundlePath`).
- Em execuções por onda/multi-feature, fechar cada feature incrementalmente (Passos 8 e 9) ao convergir e limpar worktrees temporários após merge.
- Apresentar o plano inicial (com referência aos 6 harnesses executores de `model-selection.md` e capacidades detectadas do host, incluindo `harnessToolProfile`, `readOnlyShellCapability`, `subagentToolRegistry` e `dynamicSubagentFallback`) e aplicar herança nos papéis sem preferência; validar overrides conforme o harness e resolver incompatibilidades antes de iniciar. Não perguntar por modelos ausentes nem repetir escolhas válidas.
- Diante de **Modo A** (`unknown component: tool "<Nome>" not found in registry`, `incompatível-claude-tools`) ou **Modo B** (`silent-tool-starvation`: agente pré-declarado sem `tools:` instanciado apenas com `read_file`) com `define_subagent` disponível (`dynamicSubagentFallback = disponível (define_subagent)`), acionar imediatamente `define_subagent` com os workers sem colisão (`spec-builder-worker`, `<stack>-specialist-worker`, `test-author-worker`, `prd-reviewer-worker`, `diagnostic-readonly-worker`, `test-runner-worker`, `diagnostic-shell-worker`), preservando `model: inherit` (ou override válido), janela limpa, reciclagem de slot, teto `min(max-workers, workerSlotCap)` e contrato `work-unit`, e registrar `tool-registry-fallback` (separado de `readonly-shell-elevation`) em **Desvios de Orquestração** (`ledger.json` e relatório final) com `unit_id`, `actionability` (`user-action` | `harness-limitation`), `reason` e `requeue_opportunity` completo (`python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force`).
- Quando `readOnlyShellCapability = acoplado-a-write-tools` em unidades `write_files: []` (`test-runner-worker` e `diagnostic-shell-worker` com `EnableWriteTools: true`), executar obrigatoriamente **auditoria pré/pós-unidade do working tree** (`git status --porcelain=v1` + checksum/stat antes e depois, excluindo Camada 1), registrar `readonly-shell-elevation` (`unit_id`, `actionability: harness-limitation`) e, diante de qualquer mutação, invalidar imediatamente a unidade como `failed` e bloquear a aprovação da fase sem `git reset --hard` cego.
- Bloquear imediatamente `--model-plan` sem interação (`MP001`, Passo 1). Revalidar e aplicar o par do papel pelo mecanismo nativo a cada despacho, inclusive diagnóstico, fallback dinâmico, retries e verificação final.
- Commit 1 per phase (default), staging only the files that phase touched.
- Match the project's recent commit-message style.
- Adapt to minor spec/code divergences; log every adaptation under `Deviations`.
- Run validation after each phase; differentiate hard-fail (retry ≤ limit) from soft-fail (skip + log) from pre-existing failure (log, don't retry).
- Before claiming a phase is "done": confirm every file listed for that phase exists with the described content AND validation has passed. Writing code without running it is never "done".
- For phases that produce runtime surfaces (UI, HTTP route, migration, CLI), actually exercise them against a local environment before claiming done, or soft-fail the runtime check.
- Execute Step 8 (Final Verification) in full before reporting — full-suite re-run, Component Overview walk-through, test-case and AC re-check, environment smoke check.
- Derive the final status exclusively from Step 8.5. Report `success` only when every Step 8 check is green.
- Update the roadmap exactly once at Step 9, through the `progress-tracker` write protocol.

**Never:**
- Simular modelo ou esforço de raciocínio (`reasoning`) via texto no prompt, alterar perfis compartilhados ou substituir silenciosamente uma escolha por `inherit`, inclusive por timeout.
- Claim the run is `success` when Step 8 found regressions, missing-from-spec items, or unresolved failures — even if every phase individually committed clean.
- Skip the AC report or its traceability (immutable core).
- Skip Step 8 (Final Verification) or Step 9 (Roadmap Update).
- Deixar qualquer worker fazer stage/commit, escrever no roadmap, ampliar seu escopo ou despachar outros agentes.
- Parallelize steps that touch shared files (manifests, DI registration, migrations, global config) or that cross a phase boundary.
- Reutilizar um worker entre features ou entre papéis (`implementation` → `test-authoring` / `test-execution` / `diagnostic`), ou despachar unidades em sessões bifurcadas quando `cleanContextParam` estiver disponível.
- Implementar features inline ou editar arquivos compartilhados de integração inline no orquestrador quando houver workers disponíveis; com slots ocupados, enfileire.
- Cair ou degradar para execução inline, silenciar erro de registro de ferramentas (`unknown component: tool "<Nome>" not found in registry`) ou ausência silenciosa de ferramentas (`silent-tool-starvation`), ou perder paralelismo quando `define_subagent` estiver disponível (`dynamicSubagentFallback = disponível (define_subagent)`).
- Executar inline no chat da solução em `mode=solution` quando `define_subagent` (`dynamicSubagentFallback = indisponível`) ou shell em subagentes (`readOnlyShellCapability = indisponível`) estiver indisponível — interrompa imediatamente e retorne `blocked` com handoff estruturado para nova sessão isolada.
- Aprovar uma unidade `write_files: []` ou fase sob `readOnlyShellCapability = acoplado-a-write-tools` quando a auditoria pré/pós-unidade detectar qualquer criação, edição ou remoção no working tree, ou executar `git reset --hard` cego para limpar mutações.
- Tratar um bundle estruturado não analisado (`.xcresult`, JUnit XML, TRX) ou rodadas de SHAs distintos como evidência válida no Passo 8.
- Reaproveitar silenciosamente um `DerivedData` distinto entre `xcodebuild build` / `build-for-testing` e `test-without-building`, ou marcar casos E2E (`XCUITest`) não executados por bloqueio ambiental macOS como `passed` ou critérios de aceite dependentes de E2E como `✓`.
- Deixar múltiplas features abertas em `in-progress` para fechar em lote no fim da sessão, ou incluir `<git-common-dir>/sdd-runs/` em commits Git.
- Mark a feature `done` when the run ended in regressions, incomplete or aborted.
- Create or switch branches in single-feature runs (in Wave Mode with `worktrees=auto|on`, temporary worktrees are created without switching the main checkout's integration branch and removed after merge).
- Abort on name/path/type cosmetic divergences.
- Abort on external dependency missing for a test — soft-fail the test, keep implementing.
- Use `git add -A` or `git add .`.
- Skip git hooks.
- Count pre-existing test failures against the retry budget.
- Re-run phases already committed on the branch (detected by commit-message match).
- Insert service stubs in production modules — stubs are allowed only in test files.
- Explore the codebase upfront with a broad sweep — read files lazily as phases require.
- Declare a phase complete based only on "I wrote the files". The completion checklist in 7.3 must hold.

---

## Overrides

Free-form instructions at the end of the invocation override defaults. Examples:

- **Retry limit**: `no retry limit`, `max 5 tries`.
- **Autonomy**: `pause between phases` — waits for user reply (`ok`, `continue`, `segue`, `yes`, etc.) after each phase.
- **Commit strategy**: `no commits, just implement`; `single commit at the end`.
- **Validation**: `skip tests`, `skip lint`, `skip typecheck`.
- **Phase selection**: `only phases 1 and 2`, `skip phase 3` — phase positions are ordinal; labels `A/B/C` map to `1/2/3`.
- **Specialist**: `use the java specialist`, `don't use subagents`.
- **Execução**: `execution=parallel`, `execution=sequential`, `run everything sequentially`.
- **Concorrência**: `max-workers=2`, `no máximo 2 agentes` (inteiro positivo; padrão 3).
- **Modelo e esforço de raciocínio** por papel ou grupo, por `--model-plan` ou diretamente pelas chaves abaixo.
- **Worktrees (Wave Mode)**: `worktrees=auto` (padrão automático em ondas/múltiplas features), `worktrees=on`, `worktrees=off` / `sem worktrees`.
- **Relatório sanitizado opt-in (Camada 2)**: `save-run-report` (exporta para `docs/sdd-runs/<run-id>/`) ou `save-run-report=<caminho>`.
- **External services**: `stub OpenAI`, `assume empty response for missing APIs` — stubs apply ONLY in test code; production modules keep the real call.

| Escopo | Modelo (`inherit` ou ID) | Esforço (`inherit` ou nível) |
| --- | --- | --- |
| `spec` | `spec-model` | `spec-reasoning` |
| `implementation` e grupo programação (inclui `integration` e, só no pipeline contínuo, `spec`) | `implementation-model` | `implementation-reasoning` |
| `integration` | `integration-model` | `integration-reasoning` |
| `test-authoring` | `test-authoring-model` | `test-authoring-reasoning` |
| `test-execution` | `test-execution-model` | `test-execution-reasoning` |
| `diagnostic` | `diagnostic-model` | `diagnostic-reasoning` |
| testes (`test-authoring`, `test-execution`, `diagnostic`) | `test-model` | `test-reasoning` |
| todos (seis papéis) | `all-models` | `reasoning` |

**Precedência por campo** — papel individual > grupo específico > todos > escolha interativa confirmada (origem `explicit` nos quatro casos) > preferência aceita (`preference`) > `inherit` (`default`). Cada override afeta somente seu escopo. Papéis sem escolha ou preferência permanecem em `inherit`. Nenhum override nem `--model-plan` altera o modelo ou o esforço de raciocínio do orquestrador principal. Siga o Passo 3 para conflitos e registre opções desconhecidas em `Overrides ignored`.

**Immutable core**: the AC checklist with its traceability to the PRD, and the roadmap update, cannot be overridden.

---

## Edge Cases

**No PRD found**: abort before starting.

**No spec.md or plan.md**: abort before starting.

**No tests.md**: proceed, note under soft-fails, and derive the test expectations from the spec's Testing Strategy.

**No roadmap file**: proceed with implementation, note under soft-fails, and tell the user progress is not being tracked. Do not create the roadmap from scratch — that belongs to `prd-builder`.

**Feature already `done` in the roadmap**: report it and ask whether to re-implement before touching any file.

**Dependency feature not implemented**: abort at Step 4 with a clear message.

**Ambiguous feature reference**: list candidates, abort asking which.

**Stack not covered by any specialist**: implement inline following the spec's recorded patterns; state it in the report.

**Feature poliglota**: escolha o especialista por unidade; o relatório lista a relação fase/unidade/stack e os agentes usados.

**Host sem despacho de subagentes**: apresente a alternativa inline no plano inicial e use a herança padrão quando não houver preferência incompatível. Preserve a seleção de modelos já aceita e registre a limitação no relatório.

**Incompatibilidade de registro ou ausência silenciosa de ferramentas ao invocar agente pré-declarado (Modo A: `unknown component: tool "<Nome>" not found in registry` / `incompatível-claude-tools`; Modo B: `silent-tool-starvation`, agente pré-declarado sem `tools:` instanciado apenas com `read_file`)**: quando `define_subagent` estiver disponível (`dynamicSubagentFallback = disponível (define_subagent)`), aborte a tentativa incompleta (no Modo B) e acione imediatamente `define_subagent` criando o worker sem colisão do papel (`<stack>-specialist-worker` com `EnableWriteTools: true`; `test-author-worker` com `EnableWriteTools: true` exclusivo para `test-authoring`; `diagnostic-readonly-worker` com `EnableWriteTools: false` + `write_files: []` para leitura pura; `test-runner-worker` exclusivo para `test-execution` e `diagnostic-shell-worker` exclusivo para `diagnostic` CLI, ambos com `write_files: []`, `EnableWriteTools: false` se `readOnlyShellCapability = desacoplado` ou `EnableWriteTools: true` + auditoria pré/pós-unidade do working tree via `git status --porcelain=v1` + checksum/stat se `readOnlyShellCapability = acoplado-a-write-tools`), preservando `model: inherit` (ou override válido), janela limpa, reciclagem de slot, teto `min(max-workers, workerSlotCap)` e contrato `work-unit`, sem degradar para execução inline nem perder paralelismo; registre `tool-registry-fallback` (formalmente separado de `readonly-shell-elevation`) em **Desvios de Orquestração** (`ledger.json` e relatório final) com `unit_id`, `actionability` (`user-action` | `harness-limitation`), `reason` e `requeue_opportunity` (`python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force`). Sob `readOnlyShellCapability = acoplado-a-write-tools`, qualquer arquivo criado, modificado ou removido no working tree (excluindo artefatos da Camada 1) invalida imediatamente a unidade como `failed` e bloqueia a aprovação da fase (sem `git reset --hard` cego). Quando `define_subagent` estiver indisponível (`dynamicSubagentFallback = indisponível`) ou `readOnlyShellCapability = indisponível`, em **single-project** aplique degradação sequencial/inline controlada e registre o desvio (`tool-registry-fallback` + `inline-unit`, ou `readonly-shell-elevation` + `inline-unit`) com `unit_id` e `actionability`, preservando Passos 8 e 9; em **`mode=solution`**, interrompa imediatamente sem executar inline no chat da solução e retorne `blocked` com handoff estruturado para nova sessão isolada.

**Conflitos inesperados entre unidades**: pare e aguarde os workers envolvidos, preserve alterações preexistentes e diffs válidos, reconcilie com um único escritor e revalide. Não faça reset/revert geral. Registre o incidente em `Deviations` e reagende as unidades afetadas em sequência.

**Bloqueios de modelo e `reasoning`** — se houver pendência sem canal de interação, retorne `blocked` ao solicitante sem aguardar resposta. É proibido simular modelo ou esforço de raciocínio no texto do prompt.

- `MP001` — com `--model-plan` em CI/batch sem interação, aplique o Passo 1 antes de qualquer escrita.
- `MP002` (modelo) ou `MP003` (`reasoning`) — bloqueie imediatamente o despacho incompatível e informe papel, valor solicitado, motivo e alternativas reais. Só retome com ajuste ou fallback autorizado e validado.
- `MP004` — informe no plano a ausência de controle nativo de esforço. Para nível diferente de `inherit`, bloqueie até confirmação explícita de prosseguir sem controle ou ajuste para `inherit`.
- `MP005` — sem catálogo consultável, rotule a matriz como “referência informativa (acesso da conta não verificado)”. Bloqueie override não verificável até confirmação explícita ou ajuste, sem dispensar a validação real nem executar trabalho de sondagem.

**Sem seleção por worker, sem preferência incompatível**: informe a herança efetiva e prossiga sem pergunta de modelo, respeitando as restrições de isolamento/execução do fluxo.

**Host sem concorrência ou sem delegação aninhada**: mantenha a orquestração na sessão principal quando possível; caso contrário, ofereça execução em sequência/inline e registre o modo efetivo. Mudança de modelo ou esforço em relação à escolha aceita exige resolução conforme `model-selection.md`. Testes e verificação final continuam obrigatórios.

**Roadmap locked by another agent**: retry per the `progress-tracker` protocol. If the lock is stale, report it and ask before removing. Never bypass the lock silently.

**Working tree has unrelated changes at start**: proceed anyway — the skill is designed to be invokable anywhere (typically from a worktree). Commits stage only the specific files each phase touched.

**Phase name contains special characters**: fall back to `feat(F<ID>): implement phase <N>`.

**Re-invocation after a partial run**: Step 7.1 detects already-committed phases by commit-message match and skips them. Uncommitted working-tree changes from a prior interrupted run stay as-is; the skill does not clean them up.

**Hard fail past the retry limit on a step that isn't part of any AC**: abort anyway — the skill cannot judge which failures are "acceptable". User can override with `skip tests` or similar.

**External tool emits warnings, not errors**: warnings are not failures. Only non-zero exit codes count.

**Override contradicts the core contract** (e.g., `simplify the spec, drop requirements`): ignore it, log under `Overrides ignored`, proceed with the full spec.

**Validation commands not discoverable**: if the project's config files don't reveal lint/typecheck/test commands, log each missing command under `Soft-fails` and proceed.

**PRD has no AC content for this feature**: proceed with empty AC checklist and note under soft-fails.

**PRD sem dependências** — pule apenas o Passo 4.1.

**Commit-message style is inconsistent in recent history**: fall back to `feat(F<ID>): <phase name>`.
