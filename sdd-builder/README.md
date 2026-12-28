# sdd-builder-plugin

Plugin de desenvolvimento orientado a spec (SDD), com fluxo de implementação independente do provedor de LLM. A escolha de modelos e o perfil de ferramentas se adaptam em runtime aos **6 harnesses executores** suportados — **Antigravity Agy CLI**, **Codex**, **Claude Code**, **OpenCode 2.2.6**, **Pi** e **Agent do Grok Build (antigo Cursor)** — sobre os **5 empacotamentos físicos existentes** (**Claude Code**, **Cursor / Agent do Grok Build**, **GitHub Copilot CLI**, **OpenCode 2.2.6** e **Antigravity CLI**) e exatamente **13 agentes sincronizados** (sem 14º agente nem diretórios físicos extras para Codex ou Pi). Os manifests de distribuição atendem Claude Code, Cursor, GitHub Copilot CLI e Antigravity CLI (com perfis dedicados em `antigravity-agents/` e utilitário determinístico de sincronização, instalação atômica e auditoria), enquanto a adaptação [OpenCode 2.2.6](opencode/README.md) inclui pacote TypeScript, instalador por projeto e distribuição npm preparada.

Ele conduz o produto do zero até as features implementadas em três etapas encadeadas: PRD com roadmap, specs técnicas por feature e implementação por unidades independentes, com especialistas por tecnologia, herança por padrão e seleção opcional de modelo e esforço de raciocínio por papel com `--model-plan`. O roadmap `docs/prd_map_progress.json` é a fonte única de verdade sobre o progresso e amarra as três etapas.

A versão **2.0.1** corrige o carregamento de subagentes no Agent do Grok Build: o `plugin.json` da raiz aponta para `agents/` com as tools Claude (`Read`, `Write`, `Edit`, `Glob`, `Grep`, `Bash`, `Task`), e o Copilot CLI passa a ler `.plugin/plugin.json` (`agents` → `copilot-agents/`). Sem essa separação, o Grok carregava o perfil Copilot (`bash`, `edit`, `view`) e recusava o spawn com `would start with zero tools`.

A versão **2.0.0** introduz o planejamento opcional de modelos e esforço de raciocínio por papel com `--model-plan`. Sem a flag, a execução mantém a herança por padrão.

O plugin suporta **Antigravity CLI** como 5º empacotamento físico (com `.antigravity-plugin/plugin.json`, perfis dedicados em `antigravity-agents/` livres de ferramentas Claude Code e o utilitário determinístico `scripts/antigravity_packaging.py` com `--install`, `--check-installed` e exportação atômica via staging temporário + pós-validação), formaliza a camada de adaptação e override em runtime para os **6 harnesses executores** (`harnessToolProfile`, `readOnlyShellCapability`, cobertura dos modos A e B de incompatibilidade — `incompatível-claude-tools` e `silent-tool-starvation` —, tabela de workers dinâmicos sem colisão em `define_subagent`, auditoria pré/pós-unidade do working tree sob `acoplado-a-write-tools` e taxonomia separando `tool-registry-fallback` de `readonly-shell-elevation` com `unit_id` e `actionability`), endurece a validação Apple/Xcode (`-derivedDataPath` compartilhado e pré-checagem macOS `LocalAuthentication` no Passo 4.2) e inclui a **7ª skill compartilhada**, `orchestrator-builder` (`skills/orchestrator-builder/SKILL.md` e `skills/orchestrator-builder/references/dag-scheduler.md`), que compõe um **pipeline contínuo `Spec + Dev` em projeto único** via agendador DAG plano e pool único de workers, preservando exatamente os **13 agentes sincronizados** (sem 14º agente nem diretórios físicos extras para Codex ou Pi) nos **5 empacotamentos físicos** (Claude Code, Cursor / Agent do Grok Build, GitHub Copilot CLI, OpenCode 2.2.6 via `sdd-orchestrator-builder` e Antigravity CLI) e respeitando precedência absoluta de `solution-builder`.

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
[formatos persistidos](skills/solution-builder/references/contracts.md),
[publicação/retomada](skills/solution-builder/references/publication.md) e
[banner canônico](skills/solution-builder/references/banner.md).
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
| `--model-plan` | desativado | Abre o planejamento interativo de modelos e esforço de raciocínio antes da primeira spec. |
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

## Banner em pixel art dos orquestradores

O banner [Retro Arcade](skills/solution-builder/references/banner.md) mostra um robô sorridente ao lado das letras `SDD` em blocos Unicode. O desenho ocupa 13 linhas e até 51 colunas. A referência e as skills `solution-builder` e `orchestrator-builder` contêm o mesmo desenho. Os agentes `sdd-solution-builder` e `sdd-builder` instruem a emissão sem copiar o bloco.

**Onde aparece.** Na primeira resposta do chat de cada invocação de `solution-builder` / `sdd-solution-builder` e de `orchestrator-builder` / `sdd-orchestrator-builder`, antes de descoberta, entrevista, plano, Passo 0 ou bloqueio. Quando `sdd-builder` passa a conduzir como um desses dois orquestradores, a primeira resposta dessa condução também inclui o banner.

**Onde não aparece.** `prd-builder`, `spec-builder`, `feature-builder`, `work-unit`, `progress-tracker`, especialistas de stack e de teste, workers (`spec-worker`, `work-unit`, `define_subagent`) e `sdd-builder` em diagnóstico, status de roadmap ou roteamento para PRD, spec ou feature. Respostas seguintes da mesma invocação não repetem o banner; nova invocação ou rollover emite uma vez.

**Formato (Terminal / TUI vs. Interfaces Ricas).** Em terminais e CLIs (Claude Code CLI, GitHub Copilot CLI, OpenCode TUI, Antigravity CLI, Codex CLI), o formato principal continua sendo blocos Unicode em fonte monoespaçada, com charset `█ ▀ ▄` e espaço (`▓` permanece permitido para sombreado futuro); ANSI é opcional e só pode colorir a mesma silhueta, nunca redesenhá-la. Em interfaces ricas baseadas na Web/GUI sem suporte ao alinhamento TUI (**ChatGPT**, **Claude Desktop**, **Grok Build**, **Antigravity 2** e equivalentes), os orquestradores emitem exclusivamente o banner rico (`sdd-orchestrator-rich`) em Markdown puro (sem HTML `<img>` e sem ANSI), combinando o ativo vetorial horizontal [assets/banner.svg](assets/banner.svg) (robô *Retro Arcade* de `assets/logo.svg` + lettering pixel art `SDD`) com um cabeçalho blockquote — usando caminho local do plugin em hosts locais que renderizam imagem local, URL pública do GitHub em ambientes Web/Cloud e fallback apenas para o cabeçalho Markdown limpo se imagens estiverem bloqueadas/offline. Imagem raster, emoji isolado ou arte ASCII não substituem o formato principal, e nenhum PNG/SVG/GIF é exigido em runtime.

Esta apresentação preserva exatamente **13 agentes sincronizados**, **7 skills compartilhadas** e os **5 empacotamentos físicos** (Claude Code, Cursor / Agent do Grok Build, GitHub Copilot CLI, OpenCode 2.2.6 e Antigravity CLI). A referência `banner.md` entra pela cópia recursiva de `skills/` e não cria 8ª skill, 14º agente nem recurso OpenCode extra.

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

Apresenta o plano (incluindo as 8 capacidades detectadas do host: `harnessToolProfile`, `readOnlyShellCapability`, `workerSlotCap`, `cleanContextParam`, `contextTelemetry`, `sessionRollover`, `subagentToolRegistry` e `dynamicSubagentFallback`) e, por padrão, inicia com os modelos herdados do host, sem exigir escolha ou confirmação de modelos. Overrides opcionais alteram somente os campos e papéis indicados. Executa a pré-checagem de ambiente (Passo 4.2), implementa a feature fase a fase — ou múltiplas features/ondas em projeto único via Wave Mode (`worktrees=auto`, barreira de integração e fechamento incremental) — com um commit por fase e atualiza o roadmap ao convergir.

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
validações. **Sem `--model-plan`**, o fluxo padrão continua sem perguntas obrigatórias
de modelo ou esforço e sem bloqueio. Na ausência de escolhas, valem
`implementation-model=inherit`, `test-model=inherit` e `reasoning=inherit`.
Preferências válidas já aceitas no escopo são preservadas entre fases, features,
projetos e retomadas, sem reconfirmação.

O mesmo modelo pode atender a todos os papéis. Não há redução automática de capacidade
para testes. Autoria e diagnóstico podem exigir tanto raciocínio quanto implementação.
Sem a flag, o catálogo só é consultado para resolver overrides, restrições ou pedidos de opções.
A ausência de catálogo não bloqueia a herança nativa suportada. `inherit` segue a semântica
do host e não fixa um ID, inclusive em contextos aninhados.

Sem preferências de modelo ou esforço, o Plano Inicial inclui este resumo.

```text
Plano: F03 | Execução: parallel | Máximo de workers: 3, conforme capacidade do host
Fase 1: contratos em sequência.
Fase 2: implementação e autoria de testes independentes; execução após convergência.
Fase 3: integração, suíte completa e critérios de aceite.
Planejamento interativo (--model-plan): desativado
Programação e testes: modelo=inherit, reasoning=inherit (origem: default).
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

Para alterar apenas o grupo de testes, use um ID disponível no harness.

```text
Implemente F03 com test-model=<ID-disponível>.
```

Em projeto único, você também pode pedir herança explícita ou execução sem subagentes.

```text
Implemente F03 com execution=sequential implementation-model=inherit test-model=inherit.
Implemente F03 sem subagentes.
```

### Planejamento interativo de modelos e esforço de raciocínio (`--model-plan`)

Para escolher modelo e esforço de raciocínio (`reasoning`) por papel, inclua
`--model-plan` no pedido ao `sdd-builder`, `spec-builder`, `feature-builder` ou
`orchestrator-builder`. A flag é opt-in. Em sessão interativa, o orquestrador mostra
o harness, a fonte do catálogo, os modelos e níveis disponíveis e as escolhas já
preenchidas. Selecione um papel ou grupo e mantenha os demais valores, inclusive
`inherit`. A validação e o Plano Inicial vêm antes de iniciar `spec`, criar ou editar
arquivos ou marcar `in-progress` no roadmap.

```text
/sdd-builder-plugin:orchestrator-builder wave 1 --model-plan
Implemente F03 com --model-plan test-reasoning=inherit.
```

#### Overrides explícitos por grupo e papel

Em **CI ou batch sem interação**, omita `--model-plan`. Para personalizar a execução,
substitua `<ID>` e `<nível>` pelos valores aceitos pelo harness. Todas as chaves
também aceitam `inherit`.

```text
/sdd-builder-plugin:orchestrator-builder F03 implementation-model=<ID> implementation-reasoning=<nível> spec-model=<ID> spec-reasoning=inherit
Implemente F03 com test-model=<ID> test-reasoning=<nível> test-execution-model=<ID> test-execution-reasoning=inherit
```

No primeiro exemplo, `spec` usa seu próprio modelo e herda o esforço do host.
No segundo, só `test-execution` recebe a exceção dentro do grupo de testes.

| Escopo | Modelo | Esforço | Papéis |
| --- | --- | --- | --- |
| Todos | `all-models` | `reasoning` | Os seis papéis |
| Programação | `implementation-model` | `implementation-reasoning` | `implementation` e `integration`, mais `spec` somente no pipeline contínuo |
| Testes | `test-model` | `test-reasoning` | `test-authoring`, `test-execution` e `diagnostic` |
| Papel individual | `<papel>-model` | `<papel>-reasoning` | Apenas o papel indicado, como `integration-model` ou `diagnostic-reasoning`. As chaves de `implementation` também configuram programação. |

A precedência vale separadamente para modelo e esforço, inclusive com `inherit`
explícito. A ordem é **papel individual > grupo específico > global > escolha
interativa confirmada > preferência aceita > `inherit`**. Assim, `integration-model`
mantém o esforço definido por `implementation-reasoning`. A configuração global
do host, o modelo e o esforço do orquestrador principal permanecem intactos.

#### Descoberta do catálogo nos seis harnesses

Com `--model-plan`, o orquestrador identifica o `harnessToolProfile` e consulta as
fontes na ordem abaixo. O campo `discovery_source` identifica a fonte utilizada.

1. Schema/enum das ferramentas da sessão ativa (`session`).
2. CLI ou configuração local documentada (`cli-local-config`), sem ler ou expor credenciais.
3. Matriz informativa (`informative-reference`), somente quando as duas primeiras fontes não fornecem catálogo.

**Matriz de referência informativa (acesso da conta não verificado)**

| Harness | Modelos ou catálogo de referência | Esforço a verificar |
| --- | --- | --- |
| Antigravity Agy CLI | Gemini 4 Neon, Hydrogen, Helium, Opus 5.5 | `Low`, `Medium`, `High`, `XHigh` |
| Codex | GPT Astra 6.3, GPT Sol 6.2 | `reasoning` effort da sessão (`low`, `medium`, `high`, `xhigh`) |
| Claude Code | Opus 5.5, Sonnet 5.5 | `effort` ou `thinking` da sessão |
| OpenCode 2.2.6 | `providerID/modelID` de `sdd_models` | `sdd_dispatch` aceita `model` e não expõe `reasoning`. Nível explícito diferente de `inherit` aciona `MP004`. |
| Pi | Catálogo da sessão Pi | Níveis de `reasoning` da sessão |
| Agent do Grok Build / antigo Cursor | Catálogo do ambiente | `reasoning` ou `thinking` do ambiente |

#### Validação e bloqueios

Com ou sem a flag, cada combinação deve funcionar no mecanismo nativo do harness,
por chamada ou perfil validado. É proibido simular modelo ou `reasoning` no texto
do prompt ou substituir um override silenciosamente por `inherit`. Sem fallback
autorizado, uma incompatibilidade bloqueia o despacho afetado antes de qualquer
escrita e informa papel, valor solicitado, motivo e alternativas reais. Quando o host
só permite herança, o fluxo segue com `inherit` se as restrições e preferências
permitirem, preservando o isolamento obrigatório no modo solução.

| Código | Situação e ação |
| --- | --- |
| `MP001` | `--model-plan` em execução não interativa, CI ou batch sem canal de resposta causa bloqueio imediato, mesmo com overrides. Sem espera nem alterações em arquivos ou no roadmap. Repita sem a flag usando as opções e exemplos retornados. |
| `MP002` | Modelo incompatível. Escolha um ID aceito pelo harness. |
| `MP003` | Nível de `reasoning` incompatível. Escolha um nível aceito para o modelo. |
| `MP004` | Esforço explícito sem controle nativo. Confirme que deseja prosseguir sem esse controle ou ajuste para `inherit`. |
| `MP005` | Só há a matriz informativa e o override não pôde ser verificado. Confirme ou ajuste a escolha. O bloqueio permanece até o harness conseguir validá-la. |

#### Auditoria por papel

O Plano Inicial, o Pacote Autocontido e o retorno de `spec-worker` e `work-unit`,
a Camada 1 (`ledger.json` e `checkpoint.md`) e o Relatório Final registram os
campos `model_*` e `reasoning_*` por papel.

| Registro | Modelo | Esforço |
| --- | --- | --- |
| Origem (`default`, `preference` ou `explicit`) | `model_origin` | `reasoning_origin` |
| Valor solicitado | `model_requested` | `reasoning_requested` |
| Valor resolvido para despacho | `model_resolved` | `reasoning_resolved` |
| Valor efetivo informado pelo host | `model_effective` | `reasoning_effective` |

O esforço efetivo fica como
`não suportado pelo host` quando falta controle nativo ou `não informado pelo host`
quando falta o dado. O `ledger.json` registra cada tentativa em `units[]`.
O bloco `model_plan` guarda a ativação, a fonte e os papéis.
Sua ausência em registros antigos equivale ao planejamento desativado.

Não há promessa de economia sem medição de custo total, tempo, retrabalho e qualidade.
Roteamento automático entre modelos exige política previamente aceita no escopo, com limites e fallbacks.
O contrato completo está em [Modelos por harness](skills/feature-builder/references/model-selection.md).

### Adaptação por harness executor e protocolo oficial de fallback `define_subagent`

A camada de adaptação em runtime cobre explicitamente **6 harnesses executores** operando sobre os **5 empacotamentos físicos existentes** e exatamente **13 agentes sincronizados** — sem criar um 14º agente nem diretórios físicos extras para **Codex** ou **Pi** (o 5º empacotamento físico, **GitHub Copilot CLI** via `.plugin/plugin.json` + `copilot-agents/sdd-*.agent.md`, permanece integralmente preservado e validado):

| Harness Executor | Empacotamento Físico Utilizado | `harnessToolProfile` | `readOnlyShellCapability` Padrão |
| --- | --- | --- | --- |
| **Antigravity Agy CLI** | `.antigravity-plugin/plugin.json` + `antigravity-agents/` (bundle exportado) | `antigravity-agy-cli` | `acoplado-a-write-tools` (ou `desacoplado` se suportado pelo host) |
| **Codex** | Fontes canônicas (`agents/` + `skills/`) — sem diretório físico dedicado | `codex-native` | `desacoplado` (fallback para `acoplado-a-write-tools` se acoplado) |
| **Claude Code** | `.claude-plugin/plugin.json` + `agents/` + `skills/` | `claude-code-native` | `desacoplado` |
| **OpenCode 2.2.6** | Pacote `sdd-builder/opencode/` (`opencode-sdd-builder`) | `opencode-adapter` | `desacoplado` |
| **Pi** | Fontes canônicas (`agents/` + `skills/`) — sem diretório físico dedicado | `pi-native` | Detectado em runtime (`desacoplado` \| `acoplado-a-write-tools` \| `indisponível`) |
| **Agent do Grok Build (antigo Cursor)** | `plugin.json` da raiz + `agents/` + `skills/` | `grok-build-cursor-native` | `desacoplado` (ou `acoplado-a-write-tools` conforme política da sessão) |

O orquestrador detecta e registra `harnessToolProfile`, `readOnlyShellCapability` (`desacoplado` | `acoplado-a-write-tools` | `indisponível`), `subagentToolRegistry` (`nativo-compatível` | `incompatível-claude-tools` | `silent-tool-starvation` | `não-aplicável`) e `dynamicSubagentFallback` no **Plano Inicial**, no `ledger.json`, no `checkpoint.md` e no **Relatório Final**:

- **Cobertura de ambos os modos de incompatibilidade em runtime**:
  - **Modo A (`incompatível-claude-tools`)**: o despacho de um subagente pré-definido falha explicitamente com `unknown component: tool "<Nome>" not found in registry` (ou variante `unknown component: tool ... not found in registry`).
  - **Modo B (`silent-tool-starvation`)**: o agente pré-definido é instanciado sem erro de registro, porém sem as ferramentas mínimas exigidas pelo papel (por exemplo, perfil sem campo `tools:` instanciado no Antigravity CLI apenas com `read_file`, sem `write_file`/`edit_file`/`run_command`).
  - Em ambos os modos, quando `define_subagent` (ou override nativo equivalente) estiver disponível, o orquestrador **não degrada para execução inline**: aborta a tentativa incompleta e instancia o worker dinâmico específico do papel abaixo, preservando `model: inherit`, janela limpa sem fork e teto `min(max-workers, workerSlotCap)`.

#### Workers dinâmicos sem colisão (`define_subagent`)

| Categoria | Papel / Etapa | Worker Dinâmico | `write_files` | `EnableWriteTools` |
| --- | --- | --- | --- | --- |
| **Escritor** | Etapa 2 Batch / Pipeline (`spec-worker`) | `spec-builder-worker` | `docs/<ID>-<kebab>/{spec,plan,tests}.md` | `true` |
| **Escritor** | Implementação / Integração por Stack (`implementation` / `integration`) | `<stack>-specialist-worker` | Lista concreta de arquivos da unidade | `true` |
| **Escritor** | Autoria de Testes (`test-authoring`) | `test-author-worker` | Lista concreta de arquivos de teste | `true` |
| **Leitura Pura** | Revisão Pré-Voo (PRD / Spec Gap Analysis) | `prd-reviewer-worker` | `[]` | `false` |
| **Leitura Pura** | Diagnóstico somente leitura (`diagnostic` sem shell) | `diagnostic-readonly-worker` | `[]` | `false` |
| **Execução Shell Imutável** | Execução de Testes (`test-execution`) | `test-runner-worker` | `[]` | `false` se `desacoplado`; `true` se `acoplado-a-write-tools` (+ auditoria pré/pós) |
| **Execução Shell Imutável** | Diagnóstico com comandos CLI (`diagnostic` shell / Passo 4.2) | `diagnostic-shell-worker` | `[]` | `false` se `desacoplado`; `true` se `acoplado-a-write-tools` (+ auditoria pré/pós) |

- **Auditoria pré/pós-unidade do working tree (`readOnlyShellCapability = acoplado-a-write-tools`)**: obrigatória em 100% das unidades `write_files: []` executadas com `EnableWriteTools: true` (`test-runner-worker` e `diagnostic-shell-worker`). Antes e depois da unidade, o orquestrador captura `git status --porcelain=v1` + checksum/stat do working tree (logs/bundles ficam fora do working tree, em `<git-common-dir>/sdd-runs/<run-id>/artifacts/`). Qualquer arquivo criado, modificado ou removido no working tree **invalida imediatamente a unidade como `failed`**, registra os caminhos violadores no `ledger.json` e **bloqueia a aprovação da fase** (sem `git reset --hard` cego).
- **Taxonomia de Desvios de Orquestração (`unit_id` e `actionability`)**: todo desvio na Camada 1 (`ledger.json`, `checkpoint.md`) e no Relatório Final exige `unit_id` e `actionability` (`user-action` | `harness-limitation`), separando formalmente:
  - `tool-registry-fallback`: acionado diante de Modo A, Modo B ou da recusa Grok `would start with zero tools` (lista `bash, edit, view` quando o host ainda carrega o perfil Copilot). No Grok, despache worker nativo da sessão (`generalPurpose` / Task) com o pacote da unidade. Quando corrigível pela atualização do bundle Antigravity, usa `actionability: user-action` e o comando completo em `requeue_opportunity`:
    `python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force`
    No Grok Build, o reenfileiramento correspondente é `grok plugin update sdd-builder-plugin`.
  - `readonly-shell-elevation`: acionado quando `readOnlyShellCapability = acoplado-a-write-tools` exige `EnableWriteTools: true` em `test-runner-worker` ou `diagnostic-shell-worker` sob `write_files: []`, registrado com `actionability: harness-limitation`.
- **Quando `define_subagent` ou `readOnlyShellCapability` estiver indisponível**:
  - Em **single-project**, aplica-se degradação controlada explícita (registrada nos Desvios de Orquestração com `unit_id` e `actionability`), mantendo a separação lógica por unidade e a validação final vinculada ao SHA.
  - Em **`mode=solution`**, a execução inline nunca simula isolamento: o orquestrador interrompe imediatamente, marca o despacho como `blocked` e entrega um handoff estruturado para execução em nova sessão isolada.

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

O plugin mantém exatamente **13 agentes sincronizados** nos **5 empacotamentos físicos** (Claude Code, Cursor / Agent do Grok Build, GitHub Copilot CLI, OpenCode 2.2.6 e Antigravity CLI) — atendendo em runtime os **6 harnesses executores** (`Antigravity Agy CLI`, `Codex`, `Claude Code`, `OpenCode 2.2.6`, `Pi`, `Agent do Grok Build / antigo Cursor`), **sem adicionar um 14º agente nem diretórios físicos extras para Codex ou Pi**. O pipeline contínuo `orchestrator-builder` é entregue como a 7ª skill compartilhada operando sobre esses 13 agentes (com invocação direta via `/sdd-builder-plugin:orchestrator-builder`, roteamento sob demanda pelo `sdd-builder` e exposição via `sdd-orchestrator-builder` no OpenCode 2.2.6).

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
| `solution-builder` | Workspace sem Git, catálogo/líder, artefatos globais replicados, schemas, pacotes isolados, ondas, locks, propostas, retomada e banner canônico na primeira resposta (`references/banner.md`). |
| `orchestrator-builder` | Pipeline contínuo `Spec + Dev` em projeto único com agendador DAG plano (`references/dag-scheduler.md`), pool único `min(max-workers, workerSlotCap)`, preservação do Pattern Discovery, worktrees isolados, fechamento incremental, precedência absoluta de `solution-builder` e o mesmo banner canônico na primeira resposta. |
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
├── .plugin/plugin.json                # Manifest Copilot CLI (lido antes da raiz)
├── plugin.json                        # Manifest Agent do Grok Build (raiz → agents/)
├── assets/
│   ├── logo.svg                       # Ícone vetorial Retro Arcade do plugin (256×256)
│   └── banner.svg                     # Banner vetorial horizontal para interfaces ricas Web/GUI (380×80)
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
│   └── antigravity_packaging.py       # Sincronização, instalação/exportação atômica, auditoria instalada e validação multi-host
├── tests/
│   ├── test_packaging.py              # Testes determinísticos de empacotamento, --install, --check-installed e atomicidade
│   ├── test_contracts.py              # Testes de contratos multi-host, fallback e salvaguardas Apple/Xcode
│   ├── test_orchestrator_contracts.py # Testes contratuais do pipeline contínuo orchestrator-builder
│   ├── test_harness_adaptation.py     # Testes contratuais dos 6 harnesses, Modo A/B, workers sem colisão e auditoria shell
│   └── test_model_plan.py             # Planejamento interativo, overrides, bloqueios e auditoria por papel
├── docs/validation-solution.md        # Cenários de validação multiprojeto
└── skills/                            # 7 skills compartilhadas entre os 5 hosts
    ├── solution-builder/
    │   ├── SKILL.md
    │   └── references/
    │       ├── banner.md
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

1. **Instalação completa em passo único (`--install`)** — atalho composto que executa em sequência `sync` + `check` + exportação atômica para `~/.gemini/config/plugins/sdd-builder-plugin` (ou `[dest_dir]` informado; aceita `--json` e aborta com exit `1` sem alterar a instalação anterior caso `--check` falhe):

```bash
python3 sdd-builder/scripts/antigravity_packaging.py --install
```

2. **Manutenção após alterar agentes canônicos em `agents/`**:

```bash
python3 sdd-builder/scripts/antigravity_packaging.py --sync-agents
```

3. **Exportação atômica direta do bundle Antigravity**:

```bash
python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force
```

Com `--force`, a exportação é **atômica**: o utilitário monta o bundle em um diretório de staging temporário irmão no mesmo filesystem (`dest_dir.parent`), executa pós-validação completa (estrutura, 13 agentes, 7 skills, hashes SHA-256 e 0 ferramentas Claude Code proibidas) antes da troca e **preserva integralmente a instalação anterior em caso de qualquer erro** (removendo o staging sem deixar resíduos). Você pode informar qualquer diretório de destino desejado; sem a flag `--force`, o script recusa sobrescrever um destino existente retornando o código de erro `AGY002`. O bundle exportado reúne `plugin.json` (de `.antigravity-plugin/plugin.json`), `agents/` (os 13 perfis de `antigravity-agents/`), `skills/` e `README.md`.

4. **Auditoria do bundle instalado (`--check-installed`)** — verifica a integridade do destino instalado (padrão `~/.gemini/config/plugins/sdd-builder-plugin`, aceitando `[dest_dir]` opcional e `--json`), detectando drift de versão, hash ou arquivos ausentes/extras (`AGY003`), ferramentas Claude Code proibidas (`AGY001`) e destino inexistente (`AGY002`):

```bash
python3 sdd-builder/scripts/antigravity_packaging.py --check-installed --json
```

## Verificação determinística multi-host

Após alterar manifests, agentes, skills ou contratos, execute as verificações determinísticas abaixo a partir da raiz do repositório:

```bash
# A suíte Python inclui os contratos de --model-plan em sdd-builder/tests/test_model_plan.py
python3 -m unittest discover -s sdd-builder/tests -v

# Auditoria determinística de manifests, metadados e paridade de agentes entre os 5 empacotamentos físicos
python3 sdd-builder/scripts/antigravity_packaging.py --check --json

# Auditoria do bundle Antigravity instalado (detecta drift AGY003 e ferramentas proibidas AGY001)
python3 sdd-builder/scripts/antigravity_packaging.py --check-installed --json

# Checagem de tipos e testes unitários do adaptador OpenCode 2.2.6
cd sdd-builder/opencode && npm run check && npm test
```
