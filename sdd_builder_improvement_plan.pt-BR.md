# Plano de Melhorias para o `sdd-builder`

> [!NOTE]
> Esta é uma **proposta somente de planejamento** baseada no log retrospectivo de execução ([LOG_EXECUCAO_SDD_BUILDER.md](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md)), no roadmap resultante ([prd_map_progress.json](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/prd_map_progress.json)) e em uma auditoria completa do `sdd-builder` em Claude Code, Cursor, GitHub Copilot CLI e OpenCode. Nenhum arquivo do plugin foi modificado ainda.

---

## 1. Resumo Executivo dos Achados da Execução

Durante a execução de 21–22 de novembro de 2026 do `sdd-builder` no projeto `flowchart-expert` (9 features nas Ondas 2–4 usando 7 Git worktrees em um host de 4 slots: 1 orquestrador + 3 workers), a execução consumiu **114.470.899 tokens no total** e expôs gargalos estruturais severos na forma como o `sdd-builder` especifica a orquestração:

| Métrica / Observação | Valor Registrado | Por que Isso Importa |
|---|---|---|
| Pico de contexto do orquestrador principal | **83,02%** (394.352 / 475.000 tokens; **16% livres** na UI) | Deixou quase nenhuma folga para a verificação final, criando alto risco de dependências perdidas ou rodadas de teste misturadas. |
| Gasto acumulado do orquestrador principal | **64,79M tokens** (56,6% do total da execução; 136,4× a janela) | O orquestrador absorveu trabalho de PRD/spec, a F12 inline, integração de UI/Xcode e execuções/diagnósticos de XCTest. |
| Acúmulo de contexto nos workers | Picos de **42,51%**, **55,93%**, **64,09%** (49,7M combinados) | Os workers foram criados com histórico herdado da conversa pai e **reutilizados** entre features e papéis (chegando inclusive a atingir limite de uso do agente na F07). |
| Sobrecarga inicial antes da implementação | **638.879 tokens** antes da criação da branch | A revisão do PRD e o preenchimento de lacunas de spec rodaram inline no chat principal em vez de contextos filhos isolados. |
| Atrito na validação | Travamento no macOS sem assinatura; 5 bundles `.xcresult` fragmentados; 1 não analisado na revisão; ausência de JDK descoberta tardiamente | Sem pré-checagem de toolchain/assinatura, sem regra de timeout e sem contrato obrigatório de resumo dos bundles de resultado. |
| Atraso no fechamento do roadmap | Todas as 9 features permaneceram `in-progress` em `5615ebe`, sendo atualizadas simultaneamente às `03:06:01Z` | Execuções em ondas com múltiplas features careciam de fechamento incremental por feature e checkpoint durável. |

### Modelo Atual vs. Modelo-Alvo de Orquestração

```mermaid
flowchart LR
    subgraph Current["Comportamento Atual (Observado)"]
        O1["Orquestrador Principal (pico 83%, 64,8M tokens)"]
        O1 -->|"Inline: PRD/Spec, F12, Xcode, XCTest"| O1
        O1 -->|"Histórico herdado + Reutilizado entre features e papéis"| W1["Worker Persistente 1 (F04 impl+teste -> F08/F09)"]
        O1 -->|"Histórico herdado + Reutilizado entre features e papéis"| W2["Worker Persistente 2 (F07 impl+teste -> F10)"]
        O1 -->|"Histórico herdado + Reutilizado entre features e papéis"| W3["Worker Persistente 3 (F11 impl+teste+diag -> F05/F06)"]
    end

    subgraph Target["Modelo-Alvo (Planejado)"]
        O2["Orquestrador Enxuto (teto <70%, Checkpoint @30%, Rollover @20%)"]
        O2 -->|"Contexto limpo sem fork, slot reciclado ao concluir"| S1["Slot 1: Especialista Efêmero (1 unidade, 1 papel)"]
        O2 -->|"Contexto limpo sem fork, slot reciclado ao concluir"| S2["Slot 2: Runner Efêmero de Teste/Diag (write_files: [])"]
        O2 -->|"Contexto limpo sem fork, slot reciclado ao concluir"| S3["Slot 3: Worker Efêmero de Integração / Lacunas de Spec"]
        O2 -->|"Checkpoint por lote + Registro de desvios"| D1["Estado da Execução e Checkpoint (.sdd/runs/<id>/)"]
    end
```

---

## 2. Melhorias Priorizadas e Justificativas

### Melhoria 1 — Impor Contextos Limpos e Reciclagem Efêmera de Slots por Unidade de Trabalho
**Prioridade:** P0 (Crítica)

- **Evidência no log:** [LOG_EXECUCAO_SDD_BUILDER.md](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L9-L11) e [L21-L36](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L21-L36) — Todos os 3 workers herdaram o histórico da conversa principal e foram reutilizados entre features (`f07_generation` → F10; `f11_appearance` → F05/F06; `f04_runtime` → F08/F09) e entre papéis (implementação → autoria de testes → diagnósticos de UI), atingindo picos de 42–64% de contexto e disparando limite de uso do agente durante correções da F07.
- **Causa raiz no `sdd-builder`:**
  - [feature-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/SKILL.md#L205) e [work-unit/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/work-unit/SKILL.md#L79-L81) afirmam *"Use contexto novo por unidade"*, mas **não** definem como impor histórico limpo no nível do host (ex.: `fork_turns=none`, despacho sem fork) como faz [solution-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/solution-builder/SKILL.md#L153-L154).
  - [parallel-execution.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/references/parallel-execution.md#L29) e [L104-L108](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/references/parallel-execution.md#L104-L108) definem `max-workers=3` sem distinguir **slots de concorrência** de **identidades persistentes de workers**, permitindo que orquestradores mantenham 3 agentes de longa duração vivos entre features e papéis em vez de aposentar workers concluídos e iniciar novos.
- **Mudanças planejadas:**
  1. Adicionar uma **Regra Estrita de Janela Limpa** em `feature-builder`, `parallel-execution.md` e `work-unit`: toda `work-unit` DEVE iniciar em um contexto vazio/não bifurcado (ex.: `fork_turns=none` ou equivalente do host; enviar um prompt menor em uma sessão com fork viola o contrato).
  2. Definir o **Ciclo de Vida de Reciclagem de Slots**: `max-workers` limita workers *ativos simultaneamente*, não o total de workers criados em uma execução. Ao concluir uma unidade, o worker é encerrado/aposentado para que seu slot seja liberado para um **novo** worker na próxima unidade.
  3. **Proibição Rígida de Reutilização Entre Features e Entre Papéis**: um worker de `implementation` NÃO PODE ser reutilizado para `test-authoring`, `test-execution`, `diagnostic` ou outra feature. A única continuação permitida de um worker existente é uma retentativa curta e explícita da *mesma unidade exata* quando o host não consegue criar um substituto limpo — e mesmo isso deve ser registrado no Registro de Desvios (Melhoria 5).
  4. Padronizar o **Pacote Autocontido de Unidade (Self-Contained Unit Packet)** para sempre incluir: `base_commit` (SHA), `worktree_path` (ou `project_root`), `read_files`, `write_files`, trechos de contratos estabilizados, IDs `TC`/`AC`, comandos/cwd e recursos reservados.
- **Por que é necessário:** Elimina ~50% do inchaço de tokens nos workers (49,7M tokens nesta execução), evita atingir limites de uso por agente no meio de correções e restaura a verificação independente (impedindo que um agente de implementação escreva testes enviesados pelas próprias premissas em cache).

---

### Melhoria 2 — Fronteira de Orquestrador Enxuto: Delegar Integração, Builds, Testes e Diagnósticos
**Prioridade:** P0 (Crítica)

- **Evidência no log:** [LOG_EXECUCAO_SDD_BUILDER.md](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L7) e [L15-L21](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L15-L21) — O orquestrador principal implementou a F12 inline, conectou a UI do editor e o `.xcodeproj` para todas as 7 frentes, executou XCTest/XCUITest diretamente e ingeriu diagnósticos brutos de terminal/testes, levando seu contexto ao **pico de 83,02% (16% livres)** e **64,79M tokens**.
- **Causa raiz no `sdd-builder`:**
  - [feature-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/SKILL.md#L207) diz *"O orquestrador integra, valida, commita e acompanha o progresso"*, redação que induz o orquestrador a editar arquivos compartilhados de integração (`.xcodeproj`, views, DI wiring) diretamente inline em vez de despachar unidades exclusivas de `integration`.
  - [work-unit/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/work-unit/SKILL.md#L52-L60) define `test-execution` com `write_files: []`, mas não possui uma **regra de payload de retorno limitado** (caminho externo de log/bundle + limite de resumo estruturado) e não cobre explicitamente **unidades somente leitura de diagnóstico/checagem de build**.
  - [opencode/src/runtime.ts](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/opencode/src/runtime.ts#L80) retorna todo o array `messages` do filho (`ctx.session.context({ sessionID: child.id })`) de volta para a janela de contexto do orquestrador!
- **Mudanças planejadas:**
  1. Reescrever `feature-builder/SKILL.md`, `sdd-feature-builder.md` e `parallel-execution.md` para definir um **Contrato de Orquestrador Enxuto (Thin-Orchestrator Contract)**: o orquestrador APENAS planeja, despacha, revisa retornos compactos/diffs direcionados, executa `git` merge/stage/commit, atualiza o roadmap e toma decisões finais de status.
  2. Exigir **unidades exclusivas de `integration`** (despachadas ao especialista da stack) para conexões compartilhadas (registro no `.xcodeproj`, integração de editor/router/DI, cola entre features) em vez de editá-las inline no chat principal.
  3. Proibir **fallback de feature inline** (como implementar a F12 diretamente) sempre que houver workers disponíveis; se todos os slots estiverem ocupados, enfileirar a feature até que um slot seja liberado.
  4. Expandir `test-execution` (e opcionalmente um subpapel `diagnostic` com `write_files: []`) em `work-unit/SKILL.md` e `sdd-test-specialist.md` para que **todos os builds, suítes de teste, comparações com ferramentas externas e diagnósticos de `.xcresult`/logs** rodem em workers que gravam logs verbosos em disco e retornam um **resumo estritamente limitado** (ex.: contagens de pass/fail/skip, tabela TC→AC, ≤30 linhas de trecho de erro e caminho exato do artefato de log/`.xcresult`). O orquestrador só abre fatias específicas de arquivo/log ao decidir uma correção.
  5. Atualizar [opencode/src/runtime.ts](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/opencode/src/runtime.ts#L80) para retornar apenas a resposta final do worker (resumo limitado) em vez de despejar todo o histórico `ctx.session.context()` do filho na sessão pai.
- **Por que é necessário:** Mantém o contexto do orquestrador enxuto durante execuções com múltiplas ondas, atacando diretamente o gargalo de 64,79M tokens e garantindo que a verificação final ocorra com folga de raciocínio em vez de 16% de contexto livre.

---

### Melhoria 3 — Guardrails de Orçamento de Contexto, Checkpoint Durável (30%) e Rollover de Sessão (20%)
**Prioridade:** P0 (Crítica)

- **Evidência no log:** [LOG_EXECUCAO_SDD_BUILDER.md](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L13-L16) e [L54](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L54) — A janela principal caiu para **16% livres** sem checkpoint intermediário ou protocolo de handoff, arriscando perda de contexto logo antes da verificação final.
- **Causa raiz no `sdd-builder`:**
  - [feature-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/SKILL.md#L103) proíbe explicitamente criar arquivos locais de estado/planejamento (*"Não crie artefatos extras de planejamento no projeto alvo: o quadro de unidades e o relatório ficam nas tarefas do host/chat"*). Em execuções de projeto único com múltiplas fases ou múltiplas features, isso aprisiona 100% do estado da orquestração dentro de um contexto de chat volátil.
- **Mudanças planejadas:**
  1. Introduzir um **Protocolo de Folga de Contexto (Context Headroom Protocol)** em `feature-builder` (e `sdd-builder`):
     - No início e no fim de cada fase/lote, verificar e registrar a folga restante de contexto quando exposta pelo host (ou rastrear turnos/unidades acumulados como heurística de fallback quando o host não expuser `%` livre).
     - **Em ≤30% de contexto livre (Gatilho de Checkpoint):** Persistir um arquivo de checkpoint estruturado e compacto (ex.: `.sdd/runs/<run-id>/checkpoint.md` ou `<git-common-dir>/sdd-runs/<run-id>/checkpoint.md` — **estritamente não rastreado/excluído de commits git**) capturando: branch atual e SHA do commit, worktrees ativos/concluídos, decisões arquiteturais, tabela de status das unidades, bundles de teste verificados + SHAs de commit, desvios e trabalho pendente.
     - **Em ≤20% de contexto livre (Gatilho de Rollover):** Parar de despachar novas fases/features, aguardar a convergência das unidades ativas, atualizar o checkpoint e instruir/acionar uma continuação limpa em uma **nova sessão de orquestrador** inicializada apenas a partir desse checkpoint (mais `prd_map_progress.json`).
  2. Flexibilizar a proibição genérica em `feature-builder/SKILL.md` L103 para distinguir **artefatos commitados do projeto** (nunca poluir `docs/` ou o histórico git por padrão com rascunhos operacionais ou logs brutos) de **estado local não rastreado da execução** (persistido em `<git-common-dir>/sdd-runs/<run-id>/` ou `.sdd/runs/<run-id>/` no `.gitignore`, nunca adicionado ao stage por padrão).
- **Por que é necessário:** Previne a degradação de contexto em execuções longas e transforma a revisão/verificação final de uma corrida frágil no limite da janela em um handoff determinístico e retomável.

---

### Melhoria 4 — Protocolo de Execução Multi-Feature / por Ondas em Projeto Único (com Worktrees e Fechamento Incremental)
**Prioridade:** P1 (Alta)

- **Evidência no log:** [LOG_EXECUCAO_SDD_BUILDER.md](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L7), [L28-L39](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L28-L39) e [L47](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L47); [prd_map_progress.json](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/prd_map_progress.json#L39-L127) — A execução rodou **9 features em 3 ondas** usando 7 Git worktrees em `/private/tmp/flowchart-expert-sdd.NBPtV4/`, mas todas as 9 features permaneceram `in-progress` até uma única atualização em massa do roadmap às `03:06:01Z`.
- **Causa raiz no `sdd-builder`:**
  - [prd-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/prd-builder/SKILL.md#L295) promete *"Features within the same wave can be built in parallel"* e [spec-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/spec-builder/SKILL.md#L354) suporta Modo Batch por onda, **mas o `feature-builder` NÃO tem modo de onda/multi-feature!** Ele só define execução de feature única na branch atual com *"Never: Create or switch branches"* ([feature-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/SKILL.md#L437)).
  - Como não existe protocolo de ondas para projeto único, os agentes improvisam worktrees de forma ad-hoc, pulam o fechamento dos Passos 8/9 por feature e acumulam enorme estado aberto entre ondas.
  - Enquanto isso, [opencode/src/runtime.ts](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/opencode/src/runtime.ts#L62-L64) faz lock em `--git-common-dir`, o que serializa até mesmo **worktrees separados** do mesmo repositório.
- **Mudanças planejadas:**
  1. Adicionar um **Modo de Execução por Ondas / Multi-Feature** (`references/wave-execution.md`, referenciado a partir de `feature-builder/SKILL.md` e `sdd-builder.md`) para execuções em projeto único quando o usuário solicitar múltiplas features ou uma onda:
     - **Isolamento por worktree por feature** (opcional quando usuário/host autorizarem worktrees; fallback para features sequenciais caso contrário): padronizar criação a partir de um commit base verificado, convenção de nomes e limpeza obrigatória após o merge.
     - **Controle de dependências (Dependency gating)**: uma feature da Onda N+1 (como a F12) entra na fila de workers assim que suas dependências específicas de contrato estabilizam, em vez de esperar ou cair em execução inline.
     - **Barreira de integração**: fazer merge/cherry-pick de cada worktree de feature concluída na branch de integração usando uma unidade exclusiva de `integration` para arquivos compartilhados (`.xcodeproj`, app shell, registries).
     - **Fechamento Incremental de Features**: executar a verificação do Passo 8 e a atualização do Passo 9 (`prd_map_progress.json`) **por feature ou por onda** imediatamente após a convergência — nunca deixar 9 features abertas até o final da sessão.
  2. Em [opencode/src/runtime.ts](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/opencode/src/runtime.ts#L58-L65), refinar o lock Git para que workers concorrentes em worktrees *distintos* façam lock no próprio `gitRoot` (árvore de trabalho), enquanto apenas operações compartilhadas no nível do repositório (`worktree add/remove`, `branch`, `merge` na raiz de integração) sejam serializadas em `--git-common-dir`.
- **Por que é necessário:** Fecha a lacuna arquitetural entre ondas do PRD, modo batch do `spec-builder` e o `feature-builder`. Torna execuções paralelas de múltiplas features seguras, reproduzíveis e resilientes a interrupções no meio do caminho.

---

### Melhoria 5 — Registro de Execução em Tempo Real e Rastreamento de Desvios de Protocolo
**Prioridade:** P1 (Alta)

- **Evidência no log:** [LOG_EXECUCAO_SDD_BUILDER.md](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L3) e [L55](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L55) — O log de execução precisou ser reconstruído retrospectivamente a partir do histórico git e dos logs locais de `token_count`; desvios de protocolo (F12 inline, workers reutilizados, histórico herdado) nunca foram registrados no momento em que ocorreram.
- **Causa raiz no `sdd-builder`:**
  - A seção `Deviations` do `feature-builder` ([feature-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/SKILL.md#L247) e [L383](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/SKILL.md#L383)) rastreia apenas **adaptações de spec para código** (ex.: coluna renomeada), e NÃO **desvios de orquestração/protocolo** (ex.: execução inline, reutilização de worker, ausência do parâmetro de clean-fork, contenção de slots).
  - Não existe um registro vivo por unidade capturando `(unit_id, feature, role, worker_id, worktree, base_commit, attempt, model_requested/resolved/effective, context_free_pct, artifact_path, status)`.
- **Mudanças planejadas:**
  1. Adicionar um esquema de **Registro Vivo de Execução e Desvios (Live Execution & Deviation Ledger)** (persistido no diretório não rastreado da execução junto ao checkpoint da Melhoria 3, e resumido no relatório final do Passo 10).
  2. Dividir `Deviations` no Passo 10 em duas subseções claras:
     - **Adaptações de Spec/Código** (comportamento atual)
     - **Desvios de Orquestração** — registro imediato obrigatório sempre que: (a) uma unidade rodar inline no orquestrador, (b) uma janela de worker existente for reutilizada, (c) o isolamento de contexto limpo (`fork_turns=none`) não estiver disponível, ou (d) uma checagem de validação for fragmentada/adiada. Cada entrada DEVE informar o **motivo** e a **próxima oportunidade de reenfileiramento** para devolver o trabalho a workers limpos.
  3. Adotar um **Modelo em Duas Camadas para Histórico de Execuções (Retenção Local + Exportação Opt-In)**:
     - **Camada 1 — Execução completa local (padrão, não versionada no Git):** manter os artefatos estruturados leves (`ledger.json`, `checkpoint.md`, `run-summary.md`, `metrics.json`) retidos localmente em `<git-common-dir>/sdd-runs/<run-id>/` após o término da execução (sem apagar o histórico estruturado; limpeza opcional apenas para logs/bundles pesados como `.xcresult`), mantendo o diretório invisível ao `git status`, acessível dentro do sandbox e compartilhado entre worktrees. Isso acumula insumos reais entre execuções para retrospectivas e evolução do `sdd-builder` sem poluir o repositório do produto nem gerar conflitos de merge.
     - **Camada 2 — Relatório consolidado sanitizado (opt-in para versionamento):** sob ativação explícita do usuário (ex.: flag `save-run-report`), exportar um resumo compacto (`run-summary.md` + `metrics.json` enxuto — sem logs brutos, segredos ou caminhos locais da máquina, no formato de auditoria de execução) para `docs/sdd-runs/` ou para um diretório externo de benchmarks do plugin, permitindo versionar a trilha de auditoria quando desejado (ex.: projetos-piloto ou ambientes regulados).
- **Por que é necessário:** Elimina o desvio silencioso em relação ao contrato `work-unit` (forçando justificativa imediata para cada desvio de protocolo) e preserva um histórico estruturado de execuções como insumo empírico para futuras melhorias do plugin — sem sujar o histórico Git, os PRs nem as buscas de contexto do repositório do produto por padrão.

---

### Melhoria 6 — Distribuir o Trabalho Pré-Implementação (Revisão de PRD e Análise de Lacunas de Spec) + Corrigir Limite de Concorrência em Lote
**Prioridade:** P1 (Alta)

- **Evidência no log:** [LOG_EXECUCAO_SDD_BUILDER.md](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L7), [L19](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L19) e [L51](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L51) — A sessão principal queimou **638.879 tokens** na revisão inicial do PRD e no preenchimento de lacunas de spec antes mesmo de a implementação começar.
- **Causa raiz no `sdd-builder`:**
  - [sdd-builder.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/agents/sdd-builder.md#L90-L124) roteia a criação completa de PRD/spec, mas não oferece um padrão delegado de **revisão somente leitura / análise de lacunas** quando o projeto já possui PRD e specs parciais que precisam ser auditadas contra a base de código antes de disparar ondas.
  - **Bug concreto encontrado em [spec-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/spec-builder/SKILL.md#L433):** O Modo Batch instrui: *"dispatch all remaining sub-agents in a single message with multiple Agent tool calls, **no concurrency cap**."* Em um host limitado a 3 slots de worker (como o host de 4 slots deste log), fan-out ilimitado causa chamadas rejeitadas ou inanição de slots!
- **Mudanças planejadas:**
  1. Adicionar um **Modo Delegado de Revisão Pré-Voo / Lacunas de Spec** em `sdd-builder.md`, `prd-builder/SKILL.md` e `spec-builder/SKILL.md`: ao revisar um PRD existente ou auditar lacunas de spec de uma onda, despachar workers filhos de contexto limpo por onda/feature para retornar **saídas estruturadas e compactas** (decisões propostas, divergências entre código e spec com evidência de arquivo/linha e itens para aprovação do usuário) em vez de ler toda a documentação e o código-fonte no orquestrador principal.
  2. Corrigir [spec-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/spec-builder/SKILL.md#L433) (e `sdd-spec-builder.md` / `copilot-agents/sdd-spec-builder.agent.md`) para substituir *"no concurrency cap"* por **`min(max-workers, available_host_slots)`** (padrão `3`), despachando em lotes limitados e reciclando slots com contextos limpos (`fork_turns=none`) conforme os subagentes concluem.
- **Por que é necessário:** Remove mais de 600 mil tokens de sobrecarga inicial do orquestrador antes do começo da implementação e elimina um bug direto de especificação em que o Modo Batch do `spec-builder` viola limites de concorrência do host.

---

### Melhoria 7 — Pré-Checagem do Ambiente de Validação, Timeouts de Comandos e Reconciliação de Evidências de Rodadas Fragmentadas
**Prioridade:** P2 (Média-Alta)

- **Evidência no log:** [LOG_EXECUCAO_SDD_BUILDER.md](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L42-L45) —
  - A primeira execução de XCTest no macOS sem assinatura de código **travou indefinidamente** antes de o test runner conectar.
  - A verificação externa de Java ficou pendente porque **não havia JDK local** instalado (descoberto tardiamente).
  - As validações de macOS e iPadOS se fragmentaram em **5 bundles `.xcresult` separados** (`retry-mac`, `runtime-mac`, `landscape-ipad`, `polish-ipad`, `final-ipad-runtime`), com `final-ipad-runtime.xcresult` ainda sem resumo analisado no momento da revisão.
- **Causa raiz no `sdd-builder`:**
  - [feature-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/SKILL.md#L164-L171) Passo 4 verifica dependências de features do PRD, mas faz **zero pré-checagem de ambiente/toolchain**.
  - [sdd-swift-specialist.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/agents/sdd-swift-specialist.md#L66-L87) lista comandos `xcodebuild` brutos sem orientação sobre requisitos de assinatura local no macOS, timeouts do test runner, organização de `-resultBundlePath` ou extração de resumo com `xcrun xcresulttool`.
  - [feature-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/SKILL.md#L286-L318) Passo 8 não tem regra para **reconciliar rodadas de teste fragmentadas** (garantindo que todas as rodadas combinadas tenham executado exatamente no mesmo SHA de commit final e possuam resumos analisados antes de contar como `success`).
- **Mudanças planejadas:**
  1. Adicionar o **Passo 4.2 — Pré-Checagem do Ambiente de Validação** (delegado como uma unidade rápida somente leitura de sondagem quando necessário): verificar *logo no início* as toolchains externas exigidas (`javac`, `python3`, `xcodebuild`, simuladores, identidades de assinatura) e classificar imediatamente runtimes externos indisponíveis como `Soft-fails` conhecidos antes de iniciar a implementação.
  2. Atualizar `sdd-test-specialist.md` e `work-unit/SKILL.md`:
     - Exigir **timeouts explícitos de comando** em runners de teste/UI para que runners travados falhem rápido com diagnóstico em vez de bloquear um slot de worker.
     - Exigir que toda unidade `test-execution` que gere um bundle estruturado (`.xcresult`, JUnit XML, TRX, relatório de cobertura) **faça o parse e retorne o resumo antes de concluir**; um bundle não analisado NÃO é evidência válida.
     - Vincular todo resultado de teste ao **SHA exato do commit HEAD** testado.
  3. Atualizar o **Passo 8.3** em `feature-builder/SKILL.md`: permitir combinar rodadas segmentadas (ex.: suíte principal + rodada de retentativa de UI) APENAS quando **todas as rodadas combinadas referenciarem exatamente o mesmo SHA de commit final** (zero edições intermediárias de código), cobrirem 100% dos TC/ACs exigidos sem bundles não analisados e não tiverem falhas em aberto.
  4. Atualizar [sdd-swift-specialist.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/agents/sdd-swift-specialist.md#L66-L87) (e seu espelho Copilot) com pré-checagem de assinatura macOS (`security find-identity` / configuração local de assinatura para evitar travamentos de test runners sem assinatura), convenção de `-resultBundlePath` e extração de resumo via `xcrun xcresulttool`.
- **Por que é necessário:** Elimina ciclos desperdiçados com runners travados e surpresas tardias de toolchain, além de fechar a brecha em que bundles `.xcresult` não analisados ou de commits distintos obscurecem se uma feature realmente passou no Passo 8.

---

### Melhoria 8 — Detecção de Capacidades do Host para Isolamento de Contexto e Telemetria
**Prioridade:** P2 (Média)

- **Evidência no log:** [LOG_EXECUCAO_SDD_BUILDER.md](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L11), [L19](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L19) e [L52](file:///Users/alexandre/Developer/flowalg/flowchart-expert/docs/LOG_EXECUCAO_SDD_BUILDER.md#L52) — O host suportava `fork_turns` (com padrão herdando histórico), expunha 4 slots totais (1 + 3) e não expunha `effectiveModel` por unidade.
- **Causa raiz no `sdd-builder`:**
  - [model-selection.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/references/model-selection.md#L32-L41) já possui uma etapa de detecção de capacidades (harness, delegação, concorrência, profundidade, seleção nativa de modelo), **mas omite duas capacidades críticas:**
    1. **Parâmetro de isolamento de contexto limpo** (ex.: `fork_turns=none`, `fork` omitido, API de sessão limpa) — se o host herda histórico pai por padrão e qual parâmetro exato desativa isso.
    2. **Capacidade de folga de contexto e rollover** — se o host expõe `%` de contexto restante e suporta continuação baseada em checkpoint em uma nova sessão.
- **Mudanças planejadas:**
  1. Estender a Seção 2 de [model-selection.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/references/model-selection.md#L32-L41) (ou renomear/vincular a uma tabela dedicada de capacidades do harness) para detectar e registrar:
     - `cleanContextParam` (como iniciar um worker com histórico zerado, ex.: `fork_turns=none` em hosts com threads bifurcáveis, `fork` omitido em hosts de swarm/subagentes, sessão limpa `sdd_dispatch` no OpenCode)
     - `workerSlotCap` (distinguindo slots totais do host vs. slots disponíveis para workers, ex.: `4 totais = 1 orquestrador + 3 workers`)
     - Disponibilidade de `contextTelemetry` e `sessionRollover`
  2. Incluir essas capacidades detectadas no Plano Inicial (Passo 5.1) e no Relatório Final (Passo 10).
- **Por que é necessário:** Faz o isolamento de contexto limpo funcionar de forma confiável em hosts heterogêneos (Codex, Claude Code, Cursor, Copilot CLI, Antigravity, OpenCode) sem embutir flags específicas de um host dentro de regras genéricas.

---

## 3. Arquivos-Alvo e Matriz de Sincronização Multiplataforma

Conforme [AGENTS.md](file:///Users/alexandre/Developer/markv-ai-plugins/AGENTS.md), todas as edições de agentes devem permanecer sincronizadas entre `agents/*.md` e `copilot-agents/*.agent.md`, o conhecimento compartilhado pertence a `skills/`, o `dist/` do OpenCode é reconstruído a partir das fontes canônicas e atualizações de versão/metadados (caso lançado como `1.6.0`) devem ser atualizadas em conjunto em todos os manifests.

| Área | Arquivos a Modificar / Adicionar | Melhorias Cobertas |
|---|---|---|
| **Skills Principais** | [sdd-builder/skills/feature-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/SKILL.md) | #1, #2, #3, #4, #5, #7 |
| | [sdd-builder/skills/feature-builder/references/parallel-execution.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/references/parallel-execution.md) | #1, #2, #3, #5 |
| | [sdd-builder/skills/feature-builder/references/model-selection.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/feature-builder/references/model-selection.md) | #8 |
| | *Novo:* `sdd-builder/skills/feature-builder/references/wave-execution.md` | #3, #4, #5 |
| | [sdd-builder/skills/work-unit/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/work-unit/SKILL.md) | #1, #2, #5, #7 |
| | [sdd-builder/skills/spec-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/spec-builder/SKILL.md) | #6 |
| | [sdd-builder/skills/prd-builder/SKILL.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/skills/prd-builder/SKILL.md) | #6 |
| **Agentes Claude/Cursor** | [sdd-builder/agents/sdd-builder.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/agents/sdd-builder.md) | #2, #3, #4, #6 |
| | [sdd-builder/agents/sdd-feature-builder.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/agents/sdd-feature-builder.md) | #1, #2, #3, #4, #5, #7 |
| | [sdd-builder/agents/sdd-spec-builder.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/agents/sdd-spec-builder.md) | #6 |
| | [sdd-builder/agents/sdd-test-specialist.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/agents/sdd-test-specialist.md) | #1, #2, #7 |
| | [sdd-builder/agents/sdd-swift-specialist.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/agents/sdd-swift-specialist.md) | #7 |
| **Espelhos Copilot CLI** | `sdd-builder/copilot-agents/sdd-builder.agent.md` | Espelho de `agents/sdd-builder.md` |
| | `sdd-builder/copilot-agents/sdd-feature-builder.agent.md` | Espelho de `agents/sdd-feature-builder.md` |
| | `sdd-builder/copilot-agents/sdd-spec-builder.agent.md` | Espelho de `agents/sdd-spec-builder.md` |
| | `sdd-builder/copilot-agents/sdd-test-specialist.agent.md` | Espelho de `agents/sdd-test-specialist.md` |
| | `sdd-builder/copilot-agents/sdd-swift-specialist.agent.md` | Espelho de `agents/sdd-swift-specialist.md` |
| **Adaptador OpenCode** | [sdd-builder/opencode/src/runtime.ts](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/opencode/src/runtime.ts) e `tests/runtime.test.mjs` | #2 (retorno limitado em vez de `messages` completo), #4 (refinamento de lock por worktree) |
| | [sdd-builder/opencode/adapter.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/opencode/adapter.md) | #1, #2, #3 |
| **Docs e Manifests** | [sdd-builder/README.md](file:///Users/alexandre/Developer/markv-ai-plugins/sdd-builder/README.md) + manifests do plugin e marketplace (apenas se subir versão para `1.6.0`) | Documentar execução em ondas, reciclagem com janela limpa e checkpoints de contexto |

---

## 4. Fases Sugeridas de Implementação e Verificação

1. **Fase 1 — Higiene de Contexto e Orquestrador Enxuto (Melhorias #1, #2, #8):**
   - Atualizar `work-unit`, `parallel-execution.md`, `model-selection.md`, `feature-builder/SKILL.md`, `sdd-feature-builder`, `sdd-test-specialist` e seus espelhos Copilot.
2. **Fase 2 — Checkpoint, Modo de Ondas, Registro de Desvios e Histórico em Duas Camadas (Melhorias #3, #4, #5):**
   - Criar `references/wave-execution.md`, integrar em `feature-builder` e `sdd-builder`, definir o protocolo de checkpoint (30%) + rollover (20%) de contexto, o registro de desvios em tempo real, a retenção local estruturada fora do Git e a exportação opt-in do relatório sanitizado.
3. **Fase 3 — Delegação Pré-Implementação e Endurecimento da Validação (Melhorias #6, #7):**
   - Corrigir o limite de concorrência do Modo Batch do `spec-builder`, adicionar o modo delegado de análise de lacunas de PRD/spec, adicionar a pré-checagem de ambiente no Passo 4.2, a reconciliação de SHA de commit em rodadas fragmentadas e as regras de assinatura Swift/Xcode + `xcresulttool`.
4. **Fase 4 — Adaptador OpenCode e Verificação Multiplataforma:**
   - Atualizar `opencode/src/runtime.ts` + testes unitários, rodar `npm ci && npm run check && npm test` (e `npm run test:integration` se o OpenCode 2.2.6 estiver disponível), verificar zero divergência entre `agents/` e `copilot-agents/` e atualizar `README.md` (além da atualização de versão nos 7 manifests, se desejado).

---

## 5. Decisões em Aberto Antes da Implementação

1. **Local da Camada 1 (Retenção Local) e Destino da Camada 2 (Exportação Opt-In):** Confirmar `<git-common-dir>/sdd-runs/<run-id>/` como padrão da Camada 1 (invisível ao `git status`, sem exigir edições no `.gitignore` e compartilhado entre worktrees) em vez de `.sdd/runs/<run-id>/`, e definir se o destino padrão da exportação opt-in (`save-run-report`) deve ser `docs/sdd-runs/` no projeto-alvo.
2. **Padrão do Modo de Worktrees por Onda:** Ao executar múltiplas features em um único projeto, o uso de worktree por feature deve ser opt-in (`worktrees=on`) ou o padrão sempre que Git worktrees estiverem disponíveis e o usuário solicitar uma onda?
3. **Atualização de Versão:** Essas mudanças devem ser lançadas como `sdd-builder` **v1.6.0** (atualizando os 3 manifests do plugin, os 4 manifests do marketplace e `opencode/package.json`) ou permanecer na `1.5.0` durante a iteração?
