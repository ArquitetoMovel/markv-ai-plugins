# Execução por Ondas, Checkpoint de Contexto e Histórico em Duas Camadas

Referência canônica do `feature-builder` para execuções multi-feature / por onda em
projeto único, guardrails de orçamento de contexto (checkpoint 30% / rollover 20%),
registro vivo de execução e desvios de orquestração, e retenção de histórico em duas
camadas. Em `mode=solution`, prevalecem os contratos de [solution-builder](../../solution-builder/SKILL.md).

---

## 1. Modo de Execução por Ondas / Multi-Feature (Projeto Único)

Ativado quando o usuário solicita múltiplas features ou uma onda inteira no modo
single-project (ex.: `Implemente a onda 2`, `Implemente F04 F05 F06`).

### 1.1 Isolamento por Worktree por Feature (padrão automático)

- **Padrão:** `worktrees=auto`. Sempre que o usuário solicitar múltiplas features ou uma
  onda e o ambiente Git suportar `git worktree`, cada feature recebe um worktree isolado
  criado a partir de um `base_commit` SHA verificado na branch de integração atual — sem
  trocar a branch do checkout principal.
- **Desativação ou fallback:** o usuário pode passar `worktrees=off` para executar as
  features em sequência na branch atual. Se o ambiente/host não suportar ou não autorizar
  worktrees, faça fallback automático para execução sequencial por feature, registrando o
  motivo em `Fallbacks` e em **Desvios de Orquestração**.
- **Convenção de criação e nomes:**
  - Base verificada: registre `base_commit=$(git rev-parse HEAD)` da branch de integração.
  - Caminho isolado: `<tmpdir>/<repo-name>-sdd-<run-id>/<feature-id>` (ou caminho de
    worktree autorizado pelo host).
  - Branch temporária do worktree: `sdd/<run-id>/<feature-id>` (criada a partir de
    `base_commit` via `git worktree add -b sdd/<run-id>/<feature-id> <worktree_path> <base_commit>`).
  - **Regra de branch:** em execução de **feature única**, o `feature-builder` nunca cria
    nem troca branches. A criação de branches/worktrees temporários é permitida
    exclusivamente neste Modo por Ondas e o checkout principal permanece na branch de
    integração durante toda a execução.
- **Limpeza obrigatória:** após o merge bem-sucedido na branch de integração e a validação
  da convergência, remova o worktree (`git worktree remove <worktree_path>`) e a branch
  temporária (`git branch -d sdd/<run-id>/<feature-id>`). Nunca deixe worktrees órfãos ao
  encerrar a execução (em caso de aborto, preserve worktrees com trabalho não integrado e
  registre seus caminhos no `checkpoint.md` para retomada).

### 1.2 Controle de Dependências (Dependency Gating) e Concorrência

- **Teto de slots:** o limite efetivo `min(max-workers, workerSlotCap)` é compartilhado
  por todos os workers ativos de todas as features da onda. Cada unidade consome 1 slot em
  janela limpa (`cleanContextParam`) e libera o slot ao concluir.
- **Foundation Features:** em projeto greenfield ou com Foundation parcial, features de
  fundação continuam rodando em sequência até estabilizar a base compartilhada.
- **Dependency Gating entre ondas:** quando o usuário solicita múltiplas ondas ou features
  com dependências parciais (ex.: F12 na Onda N+1 dependendo apenas de contratos de F04 e
  F07), a feature dependente entra na fila de workers assim que **suas dependências
  específicas de contrato** estiverem estabilizadas e integradas — sem precisar esperar
  features não relacionadas e **nunca** caindo em execução inline no orquestrador.
- **Worktrees paralelos:** workers atuando em worktrees *distintos* têm árvores de trabalho
  independentes e podem rodar em paralelo até o teto de slots. Operações compartilhadas de
  repositório (`git worktree add/remove`, `git merge`, `git branch` na raiz de integração)
  são sempre serializadas pelo orquestrador.

### 1.3 Barreira de Integração

Quando uma feature conclui suas fases no worktree:

1. O orquestrador garante que não há workers ativos naquele worktree.
2. O orquestrador faz `git merge --no-ff` (ou `cherry-pick` limpo, conforme histórico da
   branch) na branch de integração atual.
3. Se houver arquivos compartilhados que conectam features (`.xcodeproj`, registro de DI,
   shell de UI/editor, rotas globais, registries, manifestos), o orquestrador **NÃO** os
   edita inline: despacha uma **unidade exclusiva de `integration`** ao especialista da
   stack na branch de integração (após convergir os writers pendentes), com `write_files`
   explícito e janela limpa.

### 1.4 Fechamento Incremental de Features

- Execute o **Step 8 (Verificação Final)** e o **Step 9 (`docs/prd_map_progress.json`)**
  **por feature** (ou imediatamente ao fechar cada sub-onda acoplada) logo após a
  convergência na branch de integração.
- **Proibido acumular features abertas:** nunca mantenha múltiplas features em
  `in-progress` para atualizar o roadmap em bloco apenas no fim da sessão. Cada feature
  verificada com `success` transita imediatamente para `done`, com commit verificado e
  checkpoint atualizado.

---

## 2. Protocolo de Folga de Contexto (Context Headroom), Checkpoint e Rollover

Para impedir a degradação da janela do orquestrador em execuções longas:

### 2.1 Verificação contínua

No início e no fim de cada fase, lote ou barreira de integração:

- **Quando `contextTelemetry=exposto`:** leia a `%` de contexto livre informada pelo host e
  registre `context_free_pct` no `ledger.json`.
- **Quando `contextTelemetry=heurística`:** acompanhe o acumulado de unidades despachadas e
  turnos do orquestrador na sessão atual. Acione o gatilho de checkpoint preventivamente a
  cada **6 unidades concluídas ou ao fim de cada onda/2 fases**, e o gatilho de rollover
  antes de ultrapassar **12–15 unidades orquestradas na mesma sessão** (ou antes de iniciar
  uma nova onda após uma onda pesada).

### 2.2 Gatilho de Checkpoint (≤30% de contexto livre)

Ao atingir **≤30% de contexto livre** (ou o limiar heurístico equivalente), persista ou
atualize imediatamente `<git-common-dir>/sdd-runs/<run-id>/checkpoint.md` contendo:

```markdown
# SDD Run Checkpoint — <run-id>

- **Timestamp (UTC):** <ISO-8601>
- **Branch de integração:** <branch> | **HEAD SHA:** <sha>
- **Folga de contexto:** <XX% livre ou heurística: N unidades>
- **Harness / Capacidades:** <harness, harnessToolProfile, readOnlyShellCapability, workerSlotCap, cleanContextParam, contextTelemetry, sessionRollover, subagentToolRegistry, dynamicSubagentFallback>
- **Política de modelos e reasoning:** `--model-plan`=<ativo|inativo> (`on|off`, fonte=<session|cli-local-config|informative-reference|n/a>) | programação=<model_origin/model_requested/model_resolved/model_effective; reasoning_origin/reasoning_requested/reasoning_resolved/reasoning_effective>, testes=<model_origin/model_requested/model_resolved/model_effective; reasoning_origin/reasoning_requested/reasoning_resolved/reasoning_effective> | papéis configurados (`spec`, `implementation`, `integration`, `test-authoring`, `test-execution`, `diagnostic`): `<papel>`=modelo:`<origem/solicitado/resolvido/efetivo>`, reasoning:`<reasoning_origin/reasoning_requested/reasoning_resolved/reasoning_effective>` (usar `não suportado pelo host` ou `não informado pelo host` quando aplicável)

## Features e Worktrees
| Feature | Status Roadmap | Worktree / Branch | Base Commit | Último Commit | Próxima Ação |
| --- | --- | --- | --- | --- | --- |

## Quadro de Unidades (Resumo)
| Unit ID | Feature | Fase | Papel | Status | Commit Testado | Artefato Analisado |
| --- | --- | --- | --- | --- | --- | --- |

## Evidências de Teste Verificadas
- `<caminho-do-artefato>` | SHA `<tested_commit>` | `<passed/failed/skipped>` | Parsed: sim

## Decisões Arquiteturais e Adaptações
- <decisão curta>

## Desvios de Orquestração Registrados
- <timestamp> | <unit_id> | <tipo> | <actionability: user-action|harness-limitation> | <motivo> | <requeue_opportunity>

## Trabalho Pendente (Ordem Exata de Retomada)
1. <próximo passo concreto>
```

> **Nota (extensão aditiva para `orchestrator-builder`):** quando a execução é conduzida
> pelo `orchestrator-builder` em modo pipeline contínuo (`pipeline_mode: "continuous-spec-dev"`),
> a tabela `## Features e Worktrees` inclui opcionalmente as colunas `Estado DAG`
> (`queued | spec_running | spec_ready | dev_running | integrating | verifying | done | blocked`)
> e `Spec Commit` (SHA do commit da spec na branch de integração). Consulte o template completo
> e as regras de retomada em [dag-scheduler.md](../../orchestrator-builder/references/dag-scheduler.md).

### 2.3 Gatilho de Rollover (≤20% de contexto livre)

Ao atingir **≤20% de contexto livre** (ou o limiar heurístico de rollover):

1. **Pare imediatamente** de despachar novas fases ou novas features.
2. Aguarde a convergência de todas as unidades atualmente ativas (nunca abandone writers).
3. Persista a versão final de `checkpoint.md` e `ledger.json` em
   `<git-common-dir>/sdd-runs/<run-id>/` e certifique-se de que features já verificadas
   foram fechadas em `docs/prd_map_progress.json`.
4. Acione ou instrua o usuário a iniciar uma **nova sessão limpa de orquestrador**
   inicializada **apenas** com:
   - `<git-common-dir>/sdd-runs/<run-id>/checkpoint.md`
   - `docs/prd_map_progress.json`
   - As specs/planos estritamente necessários para a próxima unidade pendente.

---

## 3. Registro Vivo de Execução e Desvios de Orquestração

### 3.1 Ledger por Unidade (`ledger.json`)

Persistido em `<git-common-dir>/sdd-runs/<run-id>/ledger.json` e atualizado a cada despacho,
conclusão, falha ou desvio:

```json
{
  "run_id": "20261122T213000Z-wave2",
  "project_root": "/abs/path/to/repo",
  "integration_branch": "main",
  "started_at": "2026-11-22T21:30:00Z",
  "updated_at": "2026-11-22T21:45:00Z",
  "capabilities": {
    "harness": "Antigravity Agy CLI",
    "harnessToolProfile": "antigravity-agy-cli",
    "readOnlyShellCapability": "acoplado-a-write-tools",
    "workerSlotCap": 3,
    "cleanContextParam": "fork_turns=none",
    "contextTelemetry": "exposto",
    "sessionRollover": "handoff manual",
    "subagentToolRegistry": "silent-tool-starvation",
    "dynamicSubagentFallback": "disponível (define_subagent)"
  },
  "model_plan": {
    "enabled": false,
    "harness": "Antigravity Agy CLI",
    "discovery_source": null,
    "roles": {
      "spec": {
        "model_origin": "default",
        "model_requested": "inherit",
        "model_resolved": "inherit",
        "reasoning_origin": "default",
        "reasoning_requested": "inherit",
        "reasoning_resolved": "inherit"
      },
      "implementation": {
        "model_origin": "default",
        "model_requested": "inherit",
        "model_resolved": "inherit",
        "reasoning_origin": "default",
        "reasoning_requested": "inherit",
        "reasoning_resolved": "inherit"
      },
      "integration": {
        "model_origin": "default",
        "model_requested": "inherit",
        "model_resolved": "inherit",
        "reasoning_origin": "default",
        "reasoning_requested": "inherit",
        "reasoning_resolved": "inherit"
      },
      "test-authoring": {
        "model_origin": "default",
        "model_requested": "inherit",
        "model_resolved": "inherit",
        "reasoning_origin": "default",
        "reasoning_requested": "inherit",
        "reasoning_resolved": "inherit"
      },
      "test-execution": {
        "model_origin": "default",
        "model_requested": "inherit",
        "model_resolved": "inherit",
        "reasoning_origin": "default",
        "reasoning_requested": "inherit",
        "reasoning_resolved": "inherit"
      },
      "diagnostic": {
        "model_origin": "default",
        "model_requested": "inherit",
        "model_resolved": "inherit",
        "reasoning_origin": "default",
        "reasoning_requested": "inherit",
        "reasoning_resolved": "inherit"
      }
    }
  },
  "units": [
    {
      "unit_id": "F04-P1-U1",
      "feature": "F04",
      "phase": "1",
      "role": "implementation",
      "worker_id": "w-01",
      "worktree": "/tmp/repo-sdd-run/F04",
      "base_commit": "abc1234",
      "tested_commit": null,
      "attempt": 1,
      "model_origin": "default",
      "model_requested": "inherit",
      "model_resolved": "inherit",
      "model_effective": "não informado pelo host",
      "reasoning_origin": "default",
      "reasoning_requested": "inherit",
      "reasoning_resolved": "inherit",
      "reasoning_effective": "não informado pelo host",
      "context_free_pct": 78,
      "artifact_path": null,
      "status": "completed",
      "started_at": "2026-11-22T21:31:00Z",
      "finished_at": "2026-11-22T21:36:00Z"
    }
  ],
  "orchestration_deviations": [
    {
      "timestamp": "2026-11-22T21:40:00Z",
      "type": "tool-registry-fallback",
      "unit_id": "F04-P1-U1",
      "actionability": "user-action",
      "reason": "silent-tool-starvation detectado em agente pré-declarado sem tools: (instanciado apenas com read_file); fallback acionado via define_subagent (python-specialist-worker, EnableWriteTools=true)",
      "requeue_opportunity": "python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force"
    },
    {
      "timestamp": "2026-11-22T21:43:00Z",
      "type": "readonly-shell-elevation",
      "unit_id": "F04-P1-U2",
      "actionability": "harness-limitation",
      "reason": "readOnlyShellCapability=acoplado-a-write-tools exigiu EnableWriteTools=true em test-runner-worker (write_files=[]); auditoria pré/pós-unidade do working tree (git status --porcelain=v1 + checksum/stat) aprovada sem mutações",
      "requeue_opportunity": "migrar test-runner-worker para EnableWriteTools=false quando o harness expuser readOnlyShellCapability=desacoplado"
    }
  ]
}
```

Valores válidos em `capabilities`:
- `harnessToolProfile` aceita `antigravity-agy-cli`, `codex-native`, `claude-code-native`,
  `opencode-adapter`, `pi-native` ou `grok-build-cursor-native`;
- `readOnlyShellCapability` aceita `desacoplado`, `acoplado-a-write-tools` ou
  `indisponível`;
- `subagentToolRegistry` aceita `nativo-compatível`, `incompatível-claude-tools`,
  `silent-tool-starvation` ou `não-aplicável`;
- `dynamicSubagentFallback` aceita `disponível (define_subagent)`, `disponível (<primitiva>)`
  ou `indisponível`.

Campos aditivos de modelo e esforço de raciocínio (`--model-plan` e `reasoning_*`, 100% retrocompatíveis):
- **`model_plan`** (raiz, opcional): objeto `{ enabled, harness, discovery_source, roles }` com
  `enabled` (`true` quando ativado via `--model-plan`; `false` sem a flag — quando ausente em
  ledgers legados, equivale a `enabled: false`, `discovery_source: null` e `roles: {}`),
  `discovery_source` (`session`, `cli-local-config`, `informative-reference` ou `null`) e
  `roles` cobrindo os 6 papéis canônicos (`spec`, `implementation`, `integration`,
  `test-authoring`, `test-execution`, `diagnostic`).
- **`units[].reasoning_origin`**: `default`, `preference` ou `explicit` (quando ausente em
  ledger legado, equivale a `default`).
- **`units[].reasoning_requested`**: `inherit` ou nível solicitado (ex.: `Low`, `Medium`,
  `High`, `XHigh`; quando ausente, equivale a `inherit`).
- **`units[].reasoning_resolved`**: `inherit`, nível real resolvido no mecanismo do host ou
  `não suportado pelo host` (quando ausente, equivale a `inherit`).
- **`units[].reasoning_effective`**: nível efetivamente aplicado pelo host,
  `não suportado pelo host` ou `não informado pelo host` (quando ausente, equivale a
  `não informado pelo host`; nunca inferido de texto de prompt).

### 3.1.1 Extensão Aditiva para Pipeline Contínuo (orchestrator-builder)

Quando o ledger é mantido pelo `orchestrator-builder`, três campos aditivos opcionais e
100% retrocompatíveis podem ser incluídos no `ledger.json` (consulte os detalhes completos em
[dag-scheduler.md](../../orchestrator-builder/references/dag-scheduler.md)):

- **`pipeline_mode`** (raiz): `"continuous-spec-dev"` | `"wave-dev-only"`. Quando ausente em
  ledgers do `feature-builder`, equivale a `"wave-dev-only"`.
- **`feature_states`** (raiz): mapa `feature_id -> { state, depends_on, spec_commit, worktree, blocked_reason }`,
  em que `state` assume um dos 8 estados válidos do DAG (`queued`, `spec_running`, `spec_ready`,
  `dev_running`, `integrating`, `verifying`, `done`, `blocked`).
- **`units[].stage`** (por unidade): `"spec"` | `"dev"`. Distingue unidades de geração/validação
  de spec (`spec-worker`) de unidades `work-unit` de desenvolvimento no mesmo pool de slots
  (quando ausente, equivale a `"dev"`).

No exemplo de `ledger.json` estendido em modo `"continuous-spec-dev"`, o perfil de
`implementation` não oferece controle nativo de esforço. O usuário confirmou prosseguir
sem esse controle (`MP004`). O pedido `Medium` permanece no histórico.

```json
{
  "run_id": "20261218T013000Z-pipeline",
  "pipeline_mode": "continuous-spec-dev",
  "project_root": "/abs/path/to/repo",
  "integration_branch": "main",
  "started_at": "2026-12-18T01:30:00Z",
  "updated_at": "2026-12-18T01:52:00Z",
  "capabilities": {
    "harness": "Antigravity Agy CLI",
    "harnessToolProfile": "antigravity-agy-cli",
    "readOnlyShellCapability": "acoplado-a-write-tools",
    "workerSlotCap": 3,
    "cleanContextParam": "fork_turns=none",
    "contextTelemetry": "exposto",
    "sessionRollover": "handoff manual",
    "subagentToolRegistry": "incompatível-claude-tools",
    "dynamicSubagentFallback": "disponível (define_subagent)"
  },
  "model_plan": {
    "enabled": true,
    "harness": "Antigravity Agy CLI",
    "discovery_source": "session",
    "roles": {
      "spec": {
        "model_origin": "explicit",
        "model_requested": "Opus 5.5",
        "model_resolved": "Opus 5.5",
        "reasoning_origin": "explicit",
        "reasoning_requested": "High",
        "reasoning_resolved": "High"
      },
      "implementation": {
        "model_origin": "explicit",
        "model_requested": "Gemini 4 Neon",
        "model_resolved": "Gemini 4 Neon",
        "reasoning_origin": "explicit",
        "reasoning_requested": "Medium",
        "reasoning_resolved": "não suportado pelo host"
      },
      "integration": {
        "model_origin": "default",
        "model_requested": "inherit",
        "model_resolved": "inherit",
        "reasoning_origin": "default",
        "reasoning_requested": "inherit",
        "reasoning_resolved": "inherit"
      },
      "test-authoring": {
        "model_origin": "default",
        "model_requested": "inherit",
        "model_resolved": "inherit",
        "reasoning_origin": "default",
        "reasoning_requested": "inherit",
        "reasoning_resolved": "inherit"
      },
      "test-execution": {
        "model_origin": "default",
        "model_requested": "inherit",
        "model_resolved": "inherit",
        "reasoning_origin": "default",
        "reasoning_requested": "inherit",
        "reasoning_resolved": "inherit"
      },
      "diagnostic": {
        "model_origin": "default",
        "model_requested": "inherit",
        "model_resolved": "inherit",
        "reasoning_origin": "default",
        "reasoning_requested": "inherit",
        "reasoning_resolved": "inherit"
      }
    }
  },
  "feature_states": {
    "F01": {
      "state": "done",
      "depends_on": [],
      "spec_commit": "1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b",
      "worktree": null,
      "blocked_reason": null
    },
    "F02": {
      "state": "dev_running",
      "depends_on": ["F01"],
      "spec_commit": "2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c",
      "worktree": "/tmp/repo-sdd-20261218T013000Z-pipeline/F02",
      "blocked_reason": null
    },
    "F03": {
      "state": "spec_running",
      "depends_on": ["F01"],
      "spec_commit": null,
      "worktree": null,
      "blocked_reason": null
    },
    "F04": {
      "state": "blocked",
      "depends_on": [],
      "spec_commit": null,
      "worktree": null,
      "blocked_reason": "Provider externo pendente: billing-api:F03"
    }
  },
  "units": [
    {
      "unit_id": "F02-SPEC-U1",
      "feature": "F02",
      "stage": "spec",
      "phase": "spec",
      "role": "spec-worker",
      "worker_id": "w-spec-01",
      "worktree": "/abs/path/to/repo",
      "base_commit": "1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b",
      "tested_commit": null,
      "attempt": 1,
      "model_origin": "explicit",
      "model_requested": "Opus 5.5",
      "model_resolved": "Opus 5.5",
      "model_effective": "Opus 5.5",
      "reasoning_origin": "explicit",
      "reasoning_requested": "High",
      "reasoning_resolved": "High",
      "reasoning_effective": "High",
      "context_free_pct": 82,
      "artifact_path": null,
      "status": "completed",
      "started_at": "2026-12-18T01:35:00Z",
      "finished_at": "2026-12-18T01:41:00Z"
    },
    {
      "unit_id": "F02-P1-U1",
      "feature": "F02",
      "stage": "dev",
      "phase": "1",
      "role": "implementation",
      "worker_id": "w-dev-02",
      "worktree": "/tmp/repo-sdd-20261218T013000Z-pipeline/F02",
      "base_commit": "2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c",
      "tested_commit": null,
      "attempt": 1,
      "model_origin": "explicit",
      "model_requested": "Gemini 4 Neon",
      "model_resolved": "Gemini 4 Neon",
      "model_effective": "não informado pelo host",
      "reasoning_origin": "explicit",
      "reasoning_requested": "Medium",
      "reasoning_resolved": "não suportado pelo host",
      "reasoning_effective": "não suportado pelo host",
      "context_free_pct": 74,
      "artifact_path": null,
      "status": "running",
      "started_at": "2026-12-18T01:43:00Z",
      "finished_at": null
    }
  ],
  "orchestration_deviations": [
    {
      "timestamp": "2026-12-18T01:35:05Z",
      "type": "tool-registry-fallback",
      "unit_id": "F02-SPEC-U1",
      "actionability": "user-action",
      "reason": "unknown component: tool \"Read\" not found in registry ao invocar agente pré-declarado; fallback acionado via define_subagent (spec-builder-worker, EnableWriteTools=true)",
      "requeue_opportunity": "python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force"
    },
    {
      "timestamp": "2026-12-18T01:48:10Z",
      "type": "readonly-shell-elevation",
      "unit_id": "F02-P1-U2",
      "actionability": "harness-limitation",
      "reason": "readOnlyShellCapability=acoplado-a-write-tools exigiu EnableWriteTools=true em test-runner-worker (write_files=[]); auditoria pré/pós-unidade do working tree (git status --porcelain=v1 + checksum/stat) aprovada sem mutações",
      "requeue_opportunity": "migrar test-runner-worker para EnableWriteTools=false quando o harness expuser readOnlyShellCapability=desacoplado"
    }
  ]
}
```

### 3.2 Registro Imediato Obrigatório de Desvios de Orquestração

No momento exato em que ocorrer qualquer um dos eventos abaixo, registre imediatamente em
`orchestration_deviations` (e reporte na subseção **Desvios de Orquestração** do Passo 10):

1. **`inline-unit`:** uma unidade ou feature rodou inline no orquestrador em vez de worker.
2. **`worker-reuse`:** uma janela de worker existente foi reutilizada (ex.: retentativa na
   mesma unidade quando o host falhou ao abrir janela limpa).
3. **`missing-clean-fork`:** o parâmetro de contexto limpo (`cleanContextParam`) não estava
   disponível no host e o worker herdou histórico da conversa pai.
4. **`fragmented-validation`:** uma checagem de validação foi fragmentada em múltiplas
   rodadas ou adiada para a barreira seguinte.
5. **`tool-registry-fallback`:** um agente pré-declarado do plugin falhou na resolução ou
   carregamento de ferramentas no host — seja por **Modo A** (rejeição explícita no registro:
   `unknown component: tool "<Nome>" not found in registry`, `subagentToolRegistry = incompatível-claude-tools`)
   ou por **Modo B** (ausência silenciosa de ferramentas requeridas pelo papel,
   `subagentToolRegistry = silent-tool-starvation`, ex.: agente sem campo `tools:` instanciado
   apenas com `read_file`) — e o orquestrador acionou `define_subagent` ou override por harness
   (ou degradou de forma controlada em single-project / retornou `blocked` em `mode=solution`
   na ausência dessa primitiva). Este tipo é estritamente separado de `readonly-shell-elevation`.
   Registre o erro literal ou diagnóstico de ausência silenciosa em `reason`, classifique
   `actionability` como `user-action` (quando resolúvel por atualização/reinstalação do bundle)
   ou `harness-limitation` (quando estrutural do carregamento de agentes do host) e informe em
   `requeue_opportunity` o comando executável completo para atualização do bundle Antigravity:
   `python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force`.
6. **`readonly-shell-elevation`:** estritamente separado de `tool-registry-fallback`.
   Registrado sempre que `readOnlyShellCapability = acoplado-a-write-tools` exigir
   `EnableWriteTools: true` em uma unidade de execução shell sob contrato imutável
   `write_files: []` (`test-runner-worker` ou `diagnostic-shell-worker`), ou quando
   `readOnlyShellCapability = indisponível` impedir execução shell em subagentes. Exige
   sempre `unit_id` e `actionability: "harness-limitation"`.
   - **Auditoria pré/pós-unidade do working tree (obrigatória sob `readOnlyShellCapability = acoplado-a-write-tools`):**
     antes do despacho e imediatamente após o retorno da unidade, o orquestrador captura
     `git status --porcelain=v1` + checksum/stat (SHA-256 ou `mtime` + `size` + SHA-256) dos
     arquivos do working tree (excluindo o diretório externo de artefatos da Camada 1
     `<git-common-dir>/sdd-runs/<run-id>/artifacts/`, único destino autorizado para gravação
     de logs/bundles pelo worker), persistindo o snapshot de auditoria quando aplicável em
     `<git-common-dir>/sdd-runs/<run-id>/artifacts/<unit_id>-audit.json`.
   - **Zero divergências:** registra `readonly-shell-elevation` (`unit_id`,
     `actionability: "harness-limitation"`) confirmando integridade do working tree e aceita
     o retorno da unidade normalmente.
   - **Violação detectada (qualquer arquivo criado, modificado ou removido no working tree):**
     **invalida imediatamente a unidade como `failed`** no `ledger.json` (independentemente de
     o worker reportar `completed` ou testes aprovados), registra os caminhos violadores em
     `reason` do desvio `readonly-shell-elevation` (`unit_id`,
     `actionability: "harness-limitation"`) e **bloqueia a aprovação da fase** (e a transição
     para `done`) até reconciliação segura do working tree (preservando diffs preexistentes —
     nunca executar `git reset --hard` cego) e reexecução com integridade comprovada.

Cada entrada em `orchestration_deviations` **DEVE** informar obrigatoriamente:
- **`timestamp`** (ISO-8601 UTC do momento do desvio),
- **`type`** (`inline-unit` | `worker-reuse` | `missing-clean-fork` | `fragmented-validation` | `tool-registry-fallback` | `readonly-shell-elevation`),
- **`unit_id`** (ID não vazio da unidade afetada, ex.: `F10-P2-U3`, `F10-STEP4.2-DIAG`),
- **`actionability`** (`user-action` para ações corrigíveis pelo usuário/mantenedor — ex.: atualizar bundle em `tool-registry-fallback` — ou `harness-limitation` para limitações estruturais do host — ex.: `readonly-shell-elevation`),
- **`reason`** (motivo técnico real e objetivo; em violação da auditoria pré/pós-unidade, a lista exata de caminhos violadores), e
- **`requeue_opportunity`** (próxima oportunidade concreta de devolver o trabalho a workers
  limpos / consolidar a validação no mesmo SHA; para atualização do bundle Antigravity, usar
  sempre o comando completo executável
  `python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force`).

---

## 4. Modelo em Duas Camadas para Histórico de Execuções

Para acumular evidências reais entre execuções sem poluir o repositório Git nem os PRs do
produto:

### Camada 1 — Retenção Local Completa (Padrão, Fora do Git)

- **Local canônico:** `<git-common-dir>/sdd-runs/<run-id>/` (resolvido via
  `git rev-parse --path-format=absolute --git-common-dir`; em repositório sem `.git`, use
  `<tmpdir>/sdd-runs/<project-hash>/<run-id>/`).
- **Propriedades:** invisível ao `git status`, não exige editar `.gitignore`, acessível
  dentro do sandbox do repositório e automaticamente compartilhado entre todos os Git
  worktrees do mesmo projeto. **Nunca adicione nada dessa pasta ao stage Git.**
- **Arquivos retidos após o término da execução:**
  - `ledger.json` — registro vivo por unidade e desvios de orquestração
  - `checkpoint.md` — último checkpoint de estado/retomada
  - `run-summary.md` — resumo consolidado da execução (mesmo conteúdo base do Passo 10)
  - `metrics.json` — métricas agregadas (contagem de unidades por papel/status, retries,
    desvios por tipo, features fechadas, bundles analisados, folga mínima de contexto)
  - `artifacts/` — logs verbosos, snapshots de auditoria pré/pós-unidade
    (`<unit_id>-audit.json`) e bundles de teste (`.xcresult`, JUnit XML, TRX). Logs e
    bundles pesados podem ser limpos opcionalmente após o parse e fechamento da execução,
    mas os quatro arquivos estruturados leves acima permanecem retidos localmente como
    insumo empírico para retrospectivas e evolução do plugin.

### Camada 2 — Relatório Consolidado Sanitizado (Opt-In para Versionamento)

- **Ativação:** exclusivamente sob pedido explícito do usuário via `save-run-report` (ou
  `save-run-report=<diretório>`). Sem essa opção, nada é gravado em `docs/`.
- **Destino padrão:** `docs/sdd-runs/<run-id>/` no projeto-alvo (ou o diretório externo
  informado pelo usuário, ex.: um repositório de benchmarks do plugin).
- **Conteúdo exportado (estritamente sanitizado):**
  - `run-summary.md` — relatório consolidado de auditoria da execução
  - `metrics.json` — métricas estruturadas enxutas
- **Regras de sanitização obrigatórias antes de exportar:**
  - Remover logs brutos e bundles pesados.
  - Remover segredos, tokens, credenciais ou variáveis de ambiente sensíveis.
  - Substituir caminhos absolutos locais da máquina (ex.: `/Users/...`, `/private/tmp/...`)
    por caminhos relativos ao repositório ou marcadores neutros (`<project-root>`, `<worktree>`).
