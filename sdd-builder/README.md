# sdd-builder-plugin

Plugin de desenvolvimento orientado a spec (SDD), com fluxo de implementação independente do provedor de LLM. A escolha de modelos se adapta ao harness da sessão: **Codex**, **Claude Code**, **Cursor**, **Antigravity**, **Copilot** ou outro ambiente que carregue as skills e forneça as ferramentas necessárias. O plugin oferece empacotamento e suporte a **5 hosts**: **Claude Code**, **Cursor**, **GitHub Copilot CLI**, **OpenCode 2.2.6** e **Antigravity CLI**. Os manifests de distribuição atendem Claude Code, Cursor, GitHub Copilot CLI e Antigravity CLI (com perfis dedicados em `antigravity-agents/` e utilitário determinístico de sincronização/exportação), enquanto a adaptação [OpenCode 2.2.6](opencode/README.md) inclui pacote TypeScript, instalador por projeto e distribuição npm preparada.

Ele conduz o produto do zero até as features implementadas em três etapas encadeadas: PRD com roadmap, specs técnicas por feature e implementação por unidades independentes, com especialistas por tecnologia, herança de modelos por padrão e overrides opcionais para programação e testes por harness. O roadmap `docs/prd_map_progress.json` é a fonte única de verdade sobre o progresso e amarra as três etapas.

Na versão **1.7.0**, o plugin passa a suportar **Antigravity CLI** como 5º host (com `.antigravity-plugin/plugin.json`, perfis dedicados em `antigravity-agents/` livres de ferramentas Claude Code e o utilitário determinístico `scripts/antigravity_packaging.py`), formaliza o protocolo oficial de fallback via `define_subagent` (`subagentToolRegistry` / `dynamicSubagentFallback` / `tool-registry-fallback`), endurece a validação Apple/Xcode (`-derivedDataPath` compartilhado e pré-checagem macOS `LocalAuthentication` no Passo 4.2) e inclui a **7ª skill compartilhada**, `orchestrator-builder` (`skills/orchestrator-builder/SKILL.md` e `skills/orchestrator-builder/references/dag-scheduler.md`), que compõe um **pipeline contínuo `Spec + Dev` em projeto único** via agendador DAG plano e pool único de workers, preservando exatamente os **13 agentes sincronizados** (sem 14º agente) nos **5 hosts** (Claude Code, Cursor, GitHub Copilot CLI, OpenCode 2.2.6 via `sdd-orchestrator-builder` e Antigravity CLI) e respeitando precedência absoluta de `solution-builder`.

Na versão **1.6.0**, o fluxo foi endurecido para execuções longas e por ondas: janelas limpas obrigatórias com reciclagem efêmera de slots por unidade, fronteira de orquestrador enxuto (delegando integrações compartilhadas, builds, testes e diagnósticos com retorno limitado), guardrails de contexto (checkpoint em ≤30% e rollover em ≤20%), modo de execução por ondas em projeto único com worktrees automáticos (`worktrees=auto`) e fechamento incremental, registro vivo de desvios de orquestração com histórico em duas camadas (Camada 1 local em `<git-common-dir>/sdd-runs/<run-id>/` e Camada 2 sanitizada opt-in com `save-run-report`), delegação pré-implementação (revisão de PRD e lacunas de spec) com teto de concorrência em lote no `spec-builder`, pré-checagem de ambiente no Passo 4.2, timeouts explícitos e reconciliação de bundles de teste pelo mesmo SHA final.

Na versão **1.5.0**, o pacote `opencode-sdd-builder` adiciona suporte ao OpenCode 2.2.6,
com instalador por projeto, agentes adaptados e skills compartilhadas.

Na versão **1.4.0**, o agente `sdd-solution-builder` adiciona coordenação de múltiplos
projetos, PRDs incrementais, contratos por revisão e integração por incremento. Cada
projeto mantém seu PRD e roadmap; o manifesto da solução conecta esses artefatos.

## Soluções com múltiplos projetos

Inicie `sdd-solution-builder` no diretório neutro do workspace ou peça ao `sdd-builder`
para coordenar uma solução. O workspace **pode não estar versionado em Git**. Somente
os projetos precisam de checkout Git; o plugin não cria `.git` ou exige `docs/` no
diretório neutro.

```text
Inicie uma solução pagamentos neste workspace.
Os projetos são billing em ./api-billing e checkout em ./web-checkout.
Use billing como líder. O incremento I01 deve permitir criar uma fatura pelo checkout
e exibir seu comprovante. Comece pelos requisitos e contratos entre os projetos.
```

Com dados insuficientes, o agente lista candidatos e entrevista uma pergunta por vez.
Ele valida raízes e Git, confirma catálogo/líder e persiste as notas da solução. Sem
líder confirmado, as primeiras respostas ainda ficam na sessão. Sem indicação de líder,
propõe o menor ID de projeto em ordem lexicográfica; a escolha confirmada é estável.

```text
workspace/                                  # Sem Git obrigatório aqui
├── api-billing/                             # Líder, Git próprio
│   └── docs/
│       ├── PRD.md
│       ├── prd_map_progress.json
│       ├── F02-invoices/{spec,plan,tests}.md
│       ├── runs/<run-id>/prd-notes.md
│       └── solutions/pagamentos/            # Fonte canônica da solução
│           ├── SOLUTION.md
│           ├── solution.json
│           ├── snapshot.json
│           └── runs/                        # Notas globais, estado, despacho e integração
└── web-checkout/                            # Git próprio
    └── docs/
        ├── PRD.md
        ├── prd_map_progress.json
        ├── F04-checkout/{spec,plan,tests}.md
        ├── runs/<run-id>/prd-notes.md
        └── solutions/pagamentos/            # Cópia dos artefatos globais do líder
```

**Somente artefatos da solução vão em `docs/solutions/<solution-id>/`**, com cópia em
todos os participantes, inclusive projetos de plataforma. PRDs, roadmaps, features,
SPECs, planos, testes, checkpoints de PRD e contratos definidos nas SPECs continuam no
`docs/` do projeto responsável. Links globais referenciam esses contratos sem copiá-los.
O subdiretório por solução evita colisões quando um projeto participa de várias soluções.

O líder mantém a fonte canônica; o mesmo orquestrador publica as réplicas com revisão
e hashes idênticos. Snapshot incompleto, destino ignorado pelo Git, divergência ou
participante ausente bloqueia novos despachos até reconciliação. Réplicas são de leitura
e não viram líderes automaticamente. Replicar em disco não cria commits nem executa
push. Locks e dados efêmeros de sessão não são replicados/versionados.

O fluxo por incremento é PRD local incremental → SPEC fornecedora → validação do
contrato → SPEC consumidora → implementação na ordem das dependências → integração.
IDs globais usam `billing:F02`; localmente continuam `F02`. A onda da solução combina
dependências internas e links externos e propaga atrasos aos dependentes locais.
Consumidor só é especificado com contrato validado e só é implementado com fornecedores
`done` e verificados. Incremento só termina com os critérios de ponta a ponta aprovados.
Foundation features locais continuam em sequência até estabilizar a base.

Cada PRD, SPEC, implementação e integração recebe um pacote em contexto novo, sem o
histórico completo. Filhos devolvem propostas; o root valida e escreve os roadmaps.
O limite padrão de **3 workers é global**, incluindo janelas e workers internos. Git
distinto permite paralelismo elegível; mesmo `gitRoot` serializa etapas mutáveis e
commits, inclusive em monorepos e durante a publicação das cópias.

Se o host impedir delegação aninhada, a janela de feature planeja unidades e o root
despacha os especialistas diretamente, com verificação final em nova janela. Se não
houver contexto isolado, o plugin registra `blocked` e entrega um handoff para nova
sessão externa. Execução inline no chat da solução não simula isolamento. Sem interação
em filhos, perguntas necessárias e incompatibilidades de modelos são resolvidas na sessão
principal. Papéis sem preferência usam herança; a ausência de override não bloqueia o fluxo.

```text
Retome pagamentos a partir de ./web-checkout/docs/solutions/pagamentos/solution.json.
Prepare o incremento I02 preservando IDs, SPECs e evidências das features done.
```

Revisões de PRD preservam histórico; novos IDs não reciclam IDs removidos. Mudança em
feature `done` exige evolução ou reabertura explícita. Na retomada, snapshots, contratos,
locks, tarefas e commits são reconciliados; writer ativo não é redisparado. Caminhos
do manifesto resolvem contra a base do workspace confirmada, inclusive ao partir de
uma réplica. Sem solução selecionada nem pedido multiprojeto, o fluxo local permanece.

Contratos completos: [solution-builder](skills/solution-builder/SKILL.md),
[formatos persistidos](skills/solution-builder/references/contracts.md) e
[publicação/retomada](skills/solution-builder/references/publication.md).
Os [cenários de validação](docs/validation-solution.md) cobrem o fluxo e as falhas esperadas.

## Pipeline contínuo Spec + Dev em projeto único (`orchestrator-builder`)

A **7ª skill compartilhada** do plugin, `orchestrator-builder` ([SKILL.md](skills/orchestrator-builder/SKILL.md) e [dag-scheduler.md](skills/orchestrator-builder/references/dag-scheduler.md)), orquestra especificação (`Spec`) e implementação (`Dev`) de forma contínua dentro de **um único repositório Git**, sem adicionar um 14º agente ao plugin. Ela opera sobre os mesmos **13 agentes sincronizados** nos **5 hosts**: Claude Code, Cursor, GitHub Copilot CLI, OpenCode 2.2.6 (via comando/entry-point `sdd-orchestrator-builder`) e Antigravity CLI.

- **Agendador DAG plano e pool único:** um único orquestrador na sessão raiz coordena um pool compartilhado de `min(max-workers, workerSlotCap)` workers em janela limpa (`spec-worker` + unidades `work-unit`), sem aninhamento de sub-orquestradores e com prioridade WIP estrita (`verifying > integrating > dev_running > spec_ready > spec_running`).
- **Pattern Discovery preservado e liberação imediata de `Dev`:** `spec(Fx)` só inicia quando todas as dependências `deps(Fx)` estiverem `done` e integradas na branch principal (`HEAD`), e *Foundation features* pendentes rodam em sequência. Assim que `spec(Fx)` passa nos checklists do Step 5, grava `specPath` e é commitada, `dev(Fx)` é liberado imediatamente sem aguardar outras specs da mesma onda.
- **Worktrees isolados, fechamento incremental e isolamento de falhas:** cada feature em `dev_running` recebe seu worktree isolado (`worktrees=auto|on`), integra via `git merge --no-ff` serializado, passa pela verificação final independente (Passo 8) no `HEAD` final e fecha `status: done` incrementalmente. Falhas em um ramo propagam `blocked` apenas aos dependentes diretos e transitivos, mantendo ramos independentes em execução.
- **Precedência absoluta de `solution-builder` (Passo 0):** antes de ler o PRD ou abrir workers, a skill sonda o workspace. Em diretório neutro, invocação com `mode=solution` ou pedido multiprojeto, ela recusa execução e redireciona para `sdd-solution-builder`. Se o repositório atual contiver `docs/solutions/<id>/solution.json`, redireciona por padrão para `sdd-solution-builder` — exigindo `scope=local-only` explícito para atuar somente nas features locais independentes (sem nunca editar `docs/solutions/`).

### Formas de invocação

- **Invocação direta (Claude Code / Cursor / Copilot CLI / Antigravity CLI):**
  ```text
  /sdd-builder-plugin:orchestrator-builder <alvo> [opções]
  ```
- **OpenCode 2.2.6:** use `sdd-orchestrator-builder <alvo> [opções]`.
- **Roteamento sob demanda via `sdd-builder`:** peça ao orquestrador principal para executar o pipeline contínuo `Spec + Dev` em projeto único (por exemplo, *"Execute o pipeline contínuo Spec + Dev para wave 1-2 neste projeto"*).

Exemplos:

```text
/sdd-builder-plugin:orchestrator-builder F01 F02 F03 max-workers=3
/sdd-builder-plugin:orchestrator-builder wave 1-3 worktrees=auto save-run-report
/sdd-builder-plugin:orchestrator-builder all execution=sequential implementation-model=inherit test-model=inherit
/sdd-builder-plugin:orchestrator-builder F04 scope=local-only
```

### Opções principais de `orchestrator-builder`

| Opção | Padrão | Uso |
| --- | --- | --- |
| `<alvo>` | Obrigatório | IDs (`F01 F02`), ondas (`wave 1`, `wave 1-3`) ou `all`/`todo` (backlog pendente no mesmo projeto único). |
| `execution=parallel\|sequential` | `parallel` | `parallel` preenche o pool único com unidades elegíveis; `sequential` limita a 1 worker ativo por vez preservando janelas limpas e barreiras do DAG. |
| `max-workers=N` | `3` | Limite de workers simultaneamente ativos no pool único (`spec-worker` + `work-unit`). Teto efetivo: `min(max-workers, workerSlotCap)`. |
| `worktrees=auto\|on\|off` | `auto` | `auto` e `on` isolam cada feature em seu Git worktree; `off` serializa `dev_running` na branch de integração. |
| `implementation-model=inherit\|<ID>` | `inherit` | Modelo dos papéis `spec-worker`, `implementation` e `integration` (inclusive retries e correções). |
| `test-model=inherit\|<ID>` | `inherit` | Modelo dos papéis `test-authoring`, `test-execution` e `diagnostic` (inclusive Passo 4.2 e Passo 8). |
| `scope=local-only` | desativado | Autoriza execução local restrita a features independentes quando existe `docs/solutions/<id>/solution.json`, sem tocar em `docs/solutions/`. |
| `save-run-report[=<caminho>]` | desativado | Exporta cópia sanitizada da Camada 2 (`docs/sdd-runs/<run-id>/` ou caminho informado), mantendo a Camada 1 fora do stage Git. |

## Quando usar cada modo

| Modo / Entrada | Escopo e precedência | Como coordena | Quando escolher |
| --- | --- | --- | --- |
| **`solution-builder`** (`sdd-solution-builder`) | **Soluções multiprojeto**, workspace/diretório neutro ou `mode=solution` (**precedência absoluta**). | Projeto líder canônico em `docs/solutions/<id>/`, réplicas verificadas, contratos por revisão (`fornecedor → contrato → consumidor`), locks por `gitRoot` e integração ponta a ponta do incremento. | Sempre que houver dois ou mais repositórios/projetos coordenados, diretório neutro ou manifestos `solution.json` ativos. |
| **`orchestrator-builder`** (`skills/orchestrator-builder/SKILL.md`) | **Projeto único** (nunca usado em `mode=solution` nem em diretório neutro; exige `scope=local-only` se o projeto integrar uma solução). | Pipeline contínuo `Spec + Dev` com agendador DAG plano, pool único `min(max-workers, workerSlotCap)`, Pattern Discovery preservado (dependências `done` no `HEAD`), worktrees isolados e fechamento incremental. | Quando o PRD já existe em um único repositório e você quer especificar e implementar múltiplas features, ondas ou backlog de forma contínua sem pausar entre ondas de spec e dev. |
| **Etapas isoladas** (`prd-builder`, `spec-builder` single/batch, `feature-builder` single/Wave Mode) | **Projeto único**, etapa por etapa sob controle explícito do usuário. | Cada etapa executa de forma independente: `prd-builder` gera/atualiza PRD e roadmap; `spec-builder` gera specs em modo single (com entrevista técnica) ou batch por onda; `feature-builder` implementa uma feature ou onda (Wave Mode). | Quando você precisa criar/evoluir o PRD, conduzir entrevista técnica interativa de spec antes de codar, revisar artefatos manualmente entre etapas ou implementar apenas uma feature/onda já especificada. |

## Fluxo de uso

### Etapa 1: PRD e roadmap (`sdd-prd-builder`)

Gera `PRD.md` com 9 seções e cria o roadmap de features.

- **Projeto novo**: entrevista completa para extrair objetivo do produto, features principais, benefícios e tecnologias.
- **Projeto existente**: varre `AGENTS.md`, `CLAUDE.md`, `README.md`, `docs/`, ADRs, PRDs antigos e o próprio código para extrair o que já existe, e só pergunta o que os arquivos não respondem. Features já implementadas nascem com status `done`. Se o repositório não tiver `AGENTS.md` nem `README.md`, o agente avisa que vale a pena criá-los e registra o aviso no roadmap.

### Etapa 2: specs por feature (`sdd-spec-builder`)

Lê o PRD, seleciona as features em `todo` e gera três documentos por feature em `docs/<ID>-<nome-kebab>/`:

- `spec.md`, a especificação técnica de 7 seções
- `plan.md`, o plano de implementação em fases
- `tests.md`, a especificação de casos de teste com rastreabilidade até os critérios de aceite do PRD

Os documentos saem no **mesmo idioma do PRD**, lido do campo `lang` do roadmap. O modo batch gera uma onda inteira em lotes paralelos limitados a `min(max-workers, slots disponíveis)` (padrão 3) em contextos limpos, com auto-aceite das recomendações, e nunca mistura features de ondas diferentes. Quando PRD e specs já existem, revisões pré-voo e análises de lacunas também podem ser delegadas a workers filhos somente leitura em janela limpa.

### Etapa 3: implementação (`sdd-feature-builder` e especialistas)

Apresenta o plano (incluindo capacidades detectadas do host: `workerSlotCap`, `cleanContextParam`, `contextTelemetry`, `sessionRollover`, `subagentToolRegistry` e `dynamicSubagentFallback`) e inicia com os modelos herdados do host, sem exigir escolha ou confirmação de modelos. Overrides opcionais alteram somente o papel informado. Executa a pré-checagem de ambiente (Passo 4.2), implementa a feature fase a fase — ou múltiplas features/ondas em projeto único via Wave Mode (`worktrees=auto`, barreira de integração e fechamento incremental) — com um commit por fase e atualiza o roadmap ao convergir.

O agente detecta a stack e despacha o especialista correspondente:

| Stack detectada | Especialista |
| --- | --- |
| .NET, C# | `sdd-dotnet-specialist` |
| Python | `sdd-python-specialist` |
| Node, Angular, TypeScript | `sdd-node-angular-specialist` |
| PL/SQL, Oracle | `sdd-plsql-specialist` |
| Java | `sdd-java-specialist` |
| Go | `sdd-go-specialist` |
| Swift, SwiftUI | `sdd-swift-specialist` |

Cada fase é dividida em unidades autocontidas (`base_commit`, `worktree_path`, `read_files`, `write_files`, contratos, `TC`/`AC`, comandos/cwd/timeout e recursos). Especialistas implementam produção e executam unidades exclusivas de `integration` para arquivos compartilhados (`.xcodeproj`, DI/UI wiring, rotas, manifestos); o `sdd-test-specialist` conduz autoria, execução de testes e diagnósticos (`write_files: []`). Toda unidade inicia em **janela limpa sem fork** (`cleanContextParam`), aposenta o worker ao concluir para reciclar o slot e nunca reutiliza um worker entre features ou papéis. Os especialistas carregam a skill curta `work-unit`, sem carregar o fluxo completo do orquestrador.

Unidades da mesma fase rodam em paralelo somente quando não há conflito entre seus arquivos de escrita/leitura nem disputa por banco, build, simulador ou outros recursos. Com todos os slots ocupados, unidades/features aguardam na fila — nunca caem em implementação inline no orquestrador. Builds, testes e diagnósticos gravam logs verbosos e bundles (`.xcresult`, JUnit XML, TRX) em `<git-common-dir>/sdd-runs/<run-id>/artifacts/`, fazem parse obrigatório do bundle e retornam resumo estritamente limitado (≤30 linhas de erro) vinculado ao `tested_commit` SHA.

O orquestrador acompanha a folga de contexto (checkpoint durável em ≤30% livre; rollover para nova sessão limpa em ≤20% livre), mantém o registro vivo de unidades e **Desvios de Orquestração** na Camada 1 local (`<git-common-dir>/sdd-runs/<run-id>/`, invisível ao `git status` e compartilhada entre worktrees) e só exporta um relatório sanitizado (Camada 2, `docs/sdd-runs/<run-id>/`) quando `save-run-report` for ativado. Na verificação final, rodadas segmentadas só podem ser combinadas se todas referenciarem exatamente o mesmo SHA final e todos os bundles estiverem analisados. Stage, commits e roadmap continuam com um único responsável.

### Plano inicial e política de modelos

Antes de alterar código, testes ou roadmap, o `feature-builder` identifica as capacidades
reais do harness e apresenta fases, unidades, dependências, especialistas, concorrência e
validações. Programação e testes usam `inherit` por padrão, sem seletores obrigatórios.
O mesmo modelo pode atender aos dois papéis, e informar somente um override mantém o
outro herdado. Preferências válidas já aceitas no escopo são preservadas entre fases,
features, projetos e retomadas; não há reconfirmação de modelos aplicáveis.

Não há dupla recomendada universalmente nem redução automática de capacidade para testes.
Autoria e diagnóstico de testes podem exigir tanto raciocínio quanto implementação.
Consulte o catálogo apenas para resolver overrides, restrições ou pedido de opções.
A ausência de catálogo não bloqueia a herança nativa suportada. `inherit` segue a semântica
do host e não fixa um ID, inclusive em contextos aninhados.

Exemplo sem preferência de modelos, seguido da execução:

```text
Plano: F03 | Execução: parallel | Máximo de workers: 3, conforme capacidade do host
Fase 1: contratos em sequência.
Fase 2: implementação e autoria de testes independentes; execução após convergência.
Fase 3: integração, suíte completa e critérios de aceite.
Programação: inherit (origem: default).
Testes: inherit (origem: default).
Vou iniciar com a herança do host. Overrides por papel são opcionais.
```

### Opções da execução

Acrescente opções ao pedido feito ao `sdd-feature-builder` ou à skill `feature-builder`.
São instruções interpretadas pelo agente, não flags de terminal, e valem para a execução
atual, inclusive retries e verificação final.

| Opção | Padrão | Uso |
| --- | --- | --- |
| `execution=parallel` | Paralelo elegível | Executa unidades independentes da mesma fase em lotes. |
| `execution=sequential` | Opcional | Mantém um worker por vez, preservando papéis e contextos. |
| `max-workers=N` | `3` | Limita todos os workers ativos aos slots disponíveis no host. Inteiro positivo. |
| `implementation-model=<ID>` ou `implementation-model=inherit` | `inherit` | Modelo de implementação, integração e correções. |
| `test-model=<ID>` ou `test-model=inherit` | `inherit` | Modelo de autoria, execução de testes e diagnóstico, inclusive validação final. |
| `worktrees=auto\|on\|off` | `auto` | Em ondas/múltiplas features (projeto único), cria worktree por feature automaticamente (`off` serializa na branch atual). |
| `save-run-report[=<caminho>]` | desativado | Exporta relatório sanitizado da Camada 2 para `docs/sdd-runs/<run-id>/` ou diretório externo informado. |

Pedido comum, sem pergunta de modelos:

```text
Implemente F03.
```

Override de um único papel, com um ID disponível no harness; programação continua herdada:

```text
Implemente F03 com test-model=<ID-disponível>.
```

Override dos dois papéis, que podem usar o mesmo ID:

```text
Implemente F03 com implementation-model=<ID-disponível> test-model=<ID-disponível>.
```

Herança explícita ou execução sem subagentes no modo single-project:

```text
Implemente F03 com execution=sequential implementation-model=inherit test-model=inherit.
Implemente F03 sem subagentes.
```

Aplique overrides pelo mecanismo nativo do host, por chamada ou perfil existente.
Mencionar o modelo no prompt não troca o LLM. A configuração global e o modelo do
orquestrador são preservados. Sem seleção por worker, informe a herança efetiva e prossiga
quando não houver preferência incompatível, respeitando o isolamento obrigatório no
modo solução.

Escolha explícita/preferência incompatível ou restrição não atendida exige resolução
somente se não houver fallback já autorizado. Sem interação, retorne bloqueio claro
para essa incompatibilidade, sem espera indefinida; padrões válidos executam normalmente.
Silêncio não autoriza substituir um override. A resolução normal de `inherit`, dentro
das restrições aplicáveis, não exige nova confirmação.

O relatório distingue origem (`default`, `preference`, `explicit`), solicitado, resolvido
e efetivo por papel. Se o host não expuser o efetivo, registre isso. Não há promessa de
economia sem medição de custo total, tempo, retrabalho e qualidade. Roteamento automático
entre modelos exige política previamente aceita no escopo, com limites e fallbacks.
O contrato completo está em [Modelos por harness](skills/feature-builder/references/model-selection.md).

### Protocolo oficial de fallback `define_subagent`

Para hosts com registro próprio de ferramentas (como o **Antigravity CLI**), o orquestrador detecta e registra as capacidades `subagentToolRegistry` e `dynamicSubagentFallback` no **Plano Inicial**, no `ledger.json`, no `checkpoint.md` e no **Relatório Final**:

- **Acionamento por erro de registro**: se o despacho de um subagente pré-definido falhar com `unknown component: tool ... not found in registry`, o orquestrador **não degrada para execução inline** quando `define_subagent` estiver disponível. Em vez disso, define dinamicamente o especialista na sessão usando o mesmo contrato `work-unit`, preservando `model: inherit`, janela limpa sem fork, teto de concorrência `min(max-workers, workerSlotCap)` e o escopo de `EnableWriteTools` por papel (`true` para implementação, integração e autoria de testes; `false` para diagnóstico e revisões somente leitura).
- **Rastreabilidade do desvio**: cada acionamento desse mecanismo é registrado como `tool-registry-fallback` na seção **Desvios de Orquestração** (Camada 1 local e Relatório Final).
- **Quando `define_subagent` estiver indisponível**:
  - Em **single-project**, aplica-se degradação controlada explícita (registrada nos desvios), mantendo a separação lógica por unidade e a validação final vinculada ao SHA.
  - Em **`mode=solution`**, a execução inline nunca simula isolamento: o orquestrador marca o despacho como `blocked` e entrega um handoff estruturado para execução em nova sessão isolada.

### Salvaguardas Apple/Xcode

Em projetos Swift/Xcode e macOS, o fluxo aplica duas salvaguardas determinísticas para evitar rebuilds redundantes e falsos negativos ambientais:

- **`-derivedDataPath` explícito e compartilhado**: comandos `xcodebuild` de `build`/`build-for-testing` e `test-without-building` recebem o mesmo `-derivedDataPath` explícito (por exemplo, sob o diretório de artefatos da rodada), garantindo reutilização do `.xctestrun` e dos binários compilados para o mesmo `tested_commit`.
- **Pré-checagem macOS no Passo 4.2**: antes de disparar testes de interface, o ambiente é sondado quanto a bloqueios de sessão/GUI (`LocalAuthentication Code=-4` e `elementWindow < shield`). Quando detectados, `XCUITest` é classificado como `Soft-fail` ambiental, preservando a distinção entre indisponibilidade do host gráfico e falha funcional do código.

## Roadmap de progresso

`docs/prd_map_progress.json` acompanha cada feature nos status `todo`, `in-progress` e `done`.

```json
{
  "project": "Meu Produto",
  "version": "1.0",
  "lang": "pt-BR",
  "prdPath": "docs/PRD.md",
  "updatedAt": "2026-08-01T20:28:00Z",
  "features": [
    { "id": "F01", "name": "Autenticação", "status": "done", "wave": 1, "priority": 1, "specPath": "docs/F01-autenticacao/", "updatedAt": "2026-08-01T20:28:00Z", "note": "" }
  ],
  "decisions": [],
  "notes": ""
}
```

Escrita concorrente é evitada por contrato, não por sorte: cada etapa tem um único escritor autorizado, sub-agentes em paralelo nunca escrevem no arquivo, e toda gravação passa por lock de diretório, releitura do disco e troca atômica. As regras completas estão na skill `progress-tracker`.

## Agentes

O plugin mantém exatamente **13 agentes sincronizados** nos **5 hosts** (Claude Code, Cursor, GitHub Copilot CLI, OpenCode 2.2.6 e Antigravity CLI), **sem adicionar um 14º agente**. O pipeline contínuo `orchestrator-builder` é entregue como a 7ª skill compartilhada operando sobre esses 13 agentes (com invocação direta via `/sdd-builder-plugin:orchestrator-builder`, roteamento sob demanda pelo `sdd-builder` e exposição via `sdd-orchestrator-builder` no OpenCode 2.2.6).

| Agente | Papel |
| --- | --- |
| `sdd-builder` | Orquestrador. Diagnostica o estado do projeto e roteia para a etapa certa ou para o pipeline contínuo `orchestrator-builder` em projeto único (respeitando precedência de `solution-builder`). |
| `sdd-solution-builder` | Entry-point multiprojeto. Entrevista, líder, replicação, contratos, incrementos e integração. |
| `sdd-prd-builder` | Etapa 1. PRD de 9 seções e criação do roadmap. |
| `sdd-spec-builder` | Etapa 2. `spec.md`, `plan.md` e `tests.md`, em modo single ou batch por onda. |
| `sdd-feature-builder` | Etapa 3. Apresenta plano com herança e overrides opcionais por harness, coordena unidades, valida, commita e atualiza o roadmap. |
| `sdd-test-specialist` | Autoria e execução de testes em unidades delimitadas, com modelo selecionável e evidências por TC/AC. |
| `sdd-dotnet-specialist` | Implementação .NET e C#. |
| `sdd-python-specialist` | Implementação Python. |
| `sdd-node-angular-specialist` | Implementação Node, Angular e TypeScript. |
| `sdd-plsql-specialist` | Implementação PL/SQL e Oracle. |
| `sdd-java-specialist` | Implementação Java. |
| `sdd-go-specialist` | Implementação Go. |
| `sdd-swift-specialist` | Implementação Swift e SwiftUI. |

## Skills

As **7 skills compartilhadas** funcionam de forma unificada nos **5 hosts**:

| Skill | Conteúdo |
| --- | --- |
| `solution-builder` | Workspace sem Git, catálogo/líder, artefatos globais replicados, schemas, pacotes isolados, ondas, locks, propostas e retomada. |
| `orchestrator-builder` | Pipeline contínuo `Spec + Dev` em projeto único com agendador DAG plano (`references/dag-scheduler.md`), pool único `min(max-workers, workerSlotCap)`, preservação do Pattern Discovery, worktrees isolados, fechamento incremental e precedência absoluta de `solution-builder`. |
| `prd-builder` | PRD de 9 seções, caminhos greenfield e projeto existente, sistema de IDs de feature, ondas de execução, checklist de validação e criação do roadmap. |
| `spec-builder` | Descoberta de padrões do código em duas camadas, mapeamento PRD para spec, estrutura do `tests.md`, regra de idioma e modo batch por onda. |
| `feature-builder` | Plano inicial, herança de modelos e overrides opcionais por harness, unidades independentes, concorrência, commits, verificação final e roadmap. |
| `work-unit` | Contrato curto dos workers: papel, contexto mínimo, arquivos, dependências, recursos e retorno com evidências. |
| `progress-tracker` | Schema do `prd_map_progress.json`, semântica dos status, escritor único por etapa e protocolo de escrita com lock e troca atômica. |

## Estrutura de diretórios multiplataforma

```text
sdd-builder/
├── .claude-plugin/plugin.json         # Manifest Claude Code
├── .cursor-plugin/plugin.json         # Manifest Cursor
├── .antigravity-plugin/plugin.json    # Manifest Antigravity CLI
├── plugin.json                        # Manifest Copilot CLI (raiz)
├── agents/                            # 13 agentes canônicos para Claude Code e Cursor (*.md)
│   ├── sdd-builder.md
│   ├── sdd-solution-builder.md
│   ├── sdd-prd-builder.md
│   ├── sdd-spec-builder.md
│   ├── sdd-feature-builder.md
│   ├── sdd-test-specialist.md
│   ├── sdd-dotnet-specialist.md
│   ├── sdd-python-specialist.md
│   ├── sdd-node-angular-specialist.md
│   ├── sdd-plsql-specialist.md
│   ├── sdd-java-specialist.md
│   ├── sdd-go-specialist.md
│   └── sdd-swift-specialist.md
├── copilot-agents/                    # 13 agentes para Copilot CLI (*.agent.md)
├── antigravity-agents/                # 13 perfis Antigravity sem campo tools: Claude Code (gerados deterministicamente)
├── opencode/                          # Adaptador TypeScript e instalador para OpenCode 2.2.6
├── scripts/
│   └── antigravity_packaging.py       # Sincronização, exportação de bundle e validação multi-host
├── tests/
│   ├── test_packaging.py              # Testes determinísticos de empacotamento e exportação Antigravity
│   └── test_contracts.py              # Testes de contratos multi-host, fallback e salvaguardas
├── docs/validation-solution.md        # Cenários de validação multiprojeto
└── skills/                            # 7 skills compartilhadas entre os 5 hosts
    ├── solution-builder/
    │   ├── SKILL.md
    │   └── references/
    │       ├── contracts.md
    │       └── publication.md
    ├── orchestrator-builder/
    │   ├── SKILL.md
    │   └── references/
    │       └── dag-scheduler.md
    ├── prd-builder/SKILL.md
    ├── spec-builder/
    │   ├── SKILL.md
    │   └── references/feature-template.md
    ├── feature-builder/
    │   ├── SKILL.md
    │   └── references/
    │       ├── parallel-execution.md
    │       ├── model-selection.md
    │       └── wave-execution.md
    ├── work-unit/SKILL.md
    └── progress-tracker/SKILL.md
```

## Artefatos gerados no projeto alvo

```text
docs/
├── PRD.md
├── prd_map_progress.json
└── F01-nome-da-feature/
    ├── spec.md
    ├── plan.md
    └── tests.md
```

## Instalação

### Claude Code

```bash
/plugin marketplace add ArquitetoMovel/markv-ai-plugins
/plugin install sdd-builder-plugin@markv-ai-plugins
```

### GitHub Copilot CLI

```bash
copilot plugin marketplace add ArquitetoMovel/markv-ai-plugins
copilot plugin install sdd-builder-plugin
```

### Cursor

Disponibilize via repositório de marketplace de time em **Dashboard → Settings → Plugins → Team Marketplaces → Import**, apontando para o repositório `markv-ai-plugins`.

### OpenCode 2.2.6

Consulte [instalação e uso](opencode/README.md). No diretório `sdd-builder/opencode`,
execute `npm ci`, `npm run build` e `node dist/cli.js install --project /caminho/do/projeto`.
Depois reabra o OpenCode e use `/sdd` (ou `sdd-orchestrator-builder` para o pipeline contínuo `Spec + Dev` em projeto único). A publicação npm e a homologação completa com
provedores LLM são etapas separadas.

### Antigravity CLI

Os 13 perfis em `antigravity-agents/` são gerados deterministicamente a partir de `agents/`, preservando o corpo Markdown byte-a-byte e removendo o campo `tools:` do Claude Code (evitando falhas de registro de ferramentas no host).

1. **Manutenção após alterar agentes canônicos em `agents/`**:

```bash
python3 sdd-builder/scripts/antigravity_packaging.py --sync-agents
```

2. **Exportação e instalação do bundle Antigravity**:

```bash
python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force
```

Você pode informar qualquer diretório de destino desejado. Sem a flag `--force`, o script recusa sobrescrever um destino existente retornando o código de erro `AGY002` (proteção contra sobrescrita acidental). O bundle exportado reúne `plugin.json` (de `.antigravity-plugin/plugin.json`), `agents/` (os 13 perfis de `antigravity-agents/`), `skills/` e `README.md`.

## Verificação determinística multi-host

Após alterar manifests, agentes, skills ou contratos, execute as verificações determinísticas abaixo a partir da raiz do repositório:

```bash
# Suíte Python de empacotamento Antigravity e contratos multi-host
python3 -m unittest discover -s sdd-builder/tests -v

# Auditoria determinística de manifests, metadados e paridade de agentes entre os hosts
python3 sdd-builder/scripts/antigravity_packaging.py --check --json

# Checagem de tipos e testes unitários do adaptador OpenCode 2.2.6
cd sdd-builder/opencode && npm run check && npm test
```
