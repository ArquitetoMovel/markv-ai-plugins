# SDD Builder Plugin

## 1. Resumo executivo

O **SDD Builder Plugin** (`sdd-builder-plugin`) é um plugin multiplataforma de desenvolvimento orientado a especificações (Spec-Driven Development — SDD) distribuído no marketplace `markv-ai-plugins`. Ele destina-se a engenheiros e times de software que utilizam agentes de IA nos 6 harnesses executores de foco — **Antigravity Agy CLI**, **Codex**, **Claude Code**, **OpenCode** (2.2.6), **Pi** e **Agent do Grok Build (antigo Cursor)** — além do empacotamento suportado para **GitHub Copilot CLI**, conduzindo produtos e evoluções de código de forma estruturada, rastreável e verificável.

O valor central do plugin está em encadear três etapas determinísticas — **PRD com roadmap** (`prd-builder`), **especificações técnicas por feature** (`spec-builder`) e **implementação autônoma por unidades independentes e ondas** (`feature-builder`) — coordenadas por um roadmap canônico único (`docs/prd_map_progress.json`), complementadas pelo **orquestrador de pipeline contínuo** em projeto único (`orchestrator-builder`) e pelo modo de **soluções multiprojeto** (`solution-builder`) com contratos por revisão e réplicas controladas.

Na versão atual (`1.7.0`), o plugin já entrega o fluxo completo com janelas limpas, reciclagem de slots, orquestrador enxuto, checkpoints/rollover de contexto, histórico em duas camadas, adaptador para OpenCode 2.2.6, empacotamento compatível com Antigravity CLI, protocolo oficial de fallback via `define_subagent`, salvaguardas Apple/Xcode (`-derivedDataPath` unificado e pré-checagem `LocalAuthentication`) e o orquestrador contínuo `Spec + Dev` para projeto único. As evoluções já priorizadas neste PRD introduziram: (1) uma **camada unificada de adaptação e override determinístico de subagentes e ferramentas por harness executor** cobrindo os 6 harnesses em runtime — separando formalmente workers de leitura pura de workers de execução shell imutável (`write_files: []`) com auditoria pré/pós-unidade e endurecendo o empacotamento atômico do Antigravity — e (2) um **planejamento interativo opt-in de modelos e esforço de raciocínio (`--model-plan`)** aderente ao catálogo real de cada harness, preservando integralmente a herança padrão (`inherit`) quando a flag não é informada. A próxima evolução desejável é um **banner em pixel art** (ícone robótico + texto `SDD` em blocos Unicode) na primeira resposta do chat, exclusivo dos orquestradores `solution-builder` e `orchestrator-builder`.

## 2. Problema e oportunidade

### Problemas

**Implementação ad-hoc e perda de rastreabilidade entre requisitos, código e testes**

- Solicitar código diretamente a agentes de IA sem PRD, plano em fases e contratos de teste gera retrabalho e critérios de aceite implícitos ou não verificados.
- Sem um artefato canônico de progresso, retomadas entre sessões e múltiplos agentes produzem edições concorrentes e status inconsistentes.
- Projetos existentes perdem tempo quando agentes reperguntam convenções e capacidades já presentes no repositório.

**Exaustão de contexto, barreiras sequenciais e desvios silenciosos em execuções longas ou por ondas**

- Concentrar revisão de PRD, implementação, integração de arquivos compartilhados e logs brutos de testes no orquestrador principal satura rapidamente a janela de contexto (observado pico > 80% sem checkpoint).
- Reutilizar workers entre features/papéis ou herdar o histórico da conversa pai multiplica o consumo de tokens e compromete a independência da verificação de testes, enquanto fan-out irrestrito viola limites reais de slots dos hosts.
- Separar rigidamente `spec-builder` e `feature-builder` em execuções multi-feature de um único repositório subutiliza slots disponíveis, enquanto coordenar paralelismo sem respeitar dependências de Pattern Discovery ou a precedência de `solution-builder` quebra contratos.

**Incompatibilidade de ferramentas, perfis de subagentes e isolamento de shell entre harnesses**

- Os 13 agentes canônicos em `agents/sdd-*.md` usam identificadores do Claude Code (`Read`, `Glob`, `Grep`, `Write`, `Edit`, `Bash`, `Task`), gerando dois modos distintos de falha em runtime conforme o harness executor: (a) rejeição explícita no registro (`unknown component: tool "<Nome>" not found in registry`) e (b) ausência silenciosa de ferramentas requeridas pelo papel (como agentes pré-declarados sem `tools:` no Antigravity CLI instanciados apenas com `read_file`, sem `write_file`/`edit_file`/`run_command`).
- Sem distinção formal entre workers de **leitura pura** (`EnableWriteTools: false`) e workers de **execução shell sob contrato imutável `write_files: []`**, o fallback `define_subagent` sofre colisão de nomes (ex.: `test-specialist-worker` disputado entre autoria e execução) e elevação não auditada quando o host acopla `run_command` a `EnableWriteTools: true`.
- Cada um dos 6 harnesses executores (`Antigravity Agy CLI`, `Codex`, `Claude Code`, `OpenCode`, `Pi`, `Agent do Grok Build / antigo Cursor`) expõe convenções próprias de ferramentas e subagentes; multiplicar diretórios físicos ou criar novos agentes aumentaria o drift, enquanto exportações não atômicas do bundle Antigravity arriscam instalações parcialmente sobrescritas.

**Falsos sinais e bloqueios tardios na validação Apple/macOS com Xcode**

- Quando uma unidade executa `xcodebuild build` / `build-for-testing` sem `-derivedDataPath` explícito e a unidade `test-execution` seguinte usa `test-without-building` em outro `-derivedDataPath`, os testes validam binários obsoletos.
- Em sessões macOS com tela bloqueada ou prompt ativo do sistema (`LocalAuthentication Code=-4 "System authentication is running."`), o runner `XCUITest` falha tardiamente na inicialização sem classificação prévia de soft-fail ambiental no Passo 4.2.

**Falta de seleção interativa de modelos e esforço de raciocínio aderente ao catálogo real do harness**

- Embora a herança padrão (`inherit`) elimine atrito no fluxo cotidiano, usuários avançados frequentemente desejam combinar modelos e níveis de esforço de raciocínio (`reasoning`, ex.: `Low`/`Medium`/`High`/`XHigh`) distintos entre especificação, implementação, integração, autoria/execução de testes e diagnóstico conforme a complexidade da tarefa.
- Sem uma flag opt-in (`--model-plan`) que descubra dinamicamente o catálogo real do harness ativo e valide a aderência contra o mecanismo nativo, escolhas manuais ficam sujeitas a nomes inválidos, simulação ineficaz apenas em texto de prompt ou falta de rastreabilidade do esforço de raciocínio efetivamente aplicado.

**Ausência de identidade visual imediata nos orquestradores**

- Ao invocar `solution-builder` ou `orchestrator-builder`, a primeira resposta do chat não identifica visualmente o fluxo SDD, o que dificulta distinguir esses coordenadores das demais skills.
- Um banner genérico em todas as skills poluiria etapas de PRD, spec e implementação; a identidade visual precisa ficar restrita aos dois orquestradores.

### Oportunidade

O `sdd-builder-plugin` já padroniza o ciclo SDD em Markdown/JSON portável com 13 agentes sincronizados, skills compartilhadas, salvaguardas Apple/Xcode e pipeline contínuo `Spec + Dev`. Ao introduzir uma estratégia unificada de detecção de harness e adaptação/override de subagentes e ferramentas em runtime para os **6 harnesses executores** — separando leitura pura de execução shell auditada, elevando o empacotamento Antigravity para operações atômicas e verificáveis sem criar 14º agente nem diretórios físicos extras — e ao oferecer um **planejamento interativo opt-in de modelos e esforço de raciocínio (`--model-plan`)** validado contra o mecanismo real de cada host, o plugin garante portabilidade operacional de ponta a ponta com governança auditável e zero regressão nos 5 empacotamentos físicos existentes. Um banner canônico em pixel art na primeira resposta de `solution-builder` e `orchestrator-builder` torna imediatamente reconhecível qual orquestrador está conduzindo a sessão.

## 3. Público-alvo

### Usuários principais

**Desenvolvedor(a) utilizando agentes de IA no fluxo diário (single-project ou multiprojeto)**

- Precisa planejar, especificar e implementar features com qualidade auditável, commits por fase e critérios de aceite verificados.
- Alterna entre diferentes harnesses (**Antigravity Agy CLI**, **Codex**, **Claude Code**, **OpenCode**, **Pi**, **Agent do Grok Build / antigo Cursor** e **GitHub Copilot CLI**) mantendo o mesmo fluxo SDD, o mesmo roadmap e ferramentas adequadas a cada papel.
- Valoriza paralelismo real com baixo consumo de contexto, herança de modelos sem configuração obrigatória — mas com opção explícita (`--model-plan`) de ajustar modelo e esforço de raciocínio por fase/papel — e diagnósticos claros de bloqueios ambientais.

**Mantenedor(a) do marketplace `markv-ai-plugins` e do `sdd-builder-plugin`**

- Precisa manter manifests, agentes (`agents/`, `copilot-agents/`, adaptadores) e skills sincronizados sem drift silencioso entre plataformas.
- Exige verificações determinísticas de empacotamento (schema de manifests, alinhamento de corpos, validação de nomes de ferramentas por host e instalação atômica verificável) antes de publicar novas versões.
- Coleta evidências estruturadas de desvios de orquestração (separando acionáveis pelo usuário de limitações do harness) para evoluir continuamente o plugin.

### Perfil comportamental

Ambos os perfis operam em repositórios Git locais, executam comandos de verificação diretamente na CLI/IDE e exigem que nenhuma automação crie artefatos lixo no Git, enfraqueça testes ou degrade silenciosamente contratos de isolamento.

## 4. Objetivos

### Objetivos do produto e métricas de sucesso

- **Padronizar** a jornada SDD de ponta a ponta com rastreabilidade completa: 100% das features especificadas e implementadas vinculadas a IDs (`F01`–`F99`), casos de teste (`TC01`+) e critérios de aceite em `docs/prd_map_progress.json`, com 0 corrupções de schema em escritas concorrentes sob lock POSIX.
- **Preservar** folga de contexto, isolamento e vazão contínua em execuções por ondas e pipeline `Spec + Dev`: 100% das `work-unit`s despachadas em contexto limpo não bifurcado, teto respeitado de `min(max-workers, workerSlotCap)` (padrão `3`), checkpoint acionado em ≤ 30% e rollover em ≤ 20% de contexto livre, 100% das features elegíveis promovidas de `spec_ready` para `dev_running` sem aguardar specs não relacionadas, 0 violações de dependência de Pattern Discovery e 0 execuções concorrentes com `solution-builder`.
- **Garantir** adaptação determinística de subagentes, ferramentas e isolamento shell nos 6 harnesses executores sem regressão nos 5 empacotamentos físicos: 100% dos 6 harnesses (`Antigravity Agy CLI`, `Codex`, `Claude Code`, `OpenCode`, `Pi`, `Agent do Grok Build / antigo Cursor`) mapeados em perfil unificado de detecção/override em runtime; 100% dos 13 agentes sincronizados sem 14º agente nem diretórios físicos extras para Codex/Pi; 0 colisões de nomes em workers `define_subagent`; 100% das unidades `write_files: []` com shell acoplado a escrita auditadas pré/pós-execução via working tree; e 100% de paridade nos validadores de Claude Code, Cursor/Grok Build, Copilot CLI, Antigravity (`--check`, `--check-installed`, `--install`, `--export-bundle --force` atômico) e OpenCode (`npm run check && npm test` 100% verde).
- **Eliminar** falsos resultados e falhas ambientais tardias em validações Swift/Xcode: 0 execuções de `test-without-building` sobre DerivedData divergente nas convenções da stack e 100% dos bloqueios `LocalAuthentication Code=-4` classificados no pré-voo (Passo 4.2) como `Soft-fail` antes de disparar `XCUITest`.
- **Viabilizar** planejamento interativo e auditável de modelos e esforço de raciocínio por harness (`--model-plan`): 100% de preservação do comportamento padrão (`inherit`, sem perguntas) quando `--model-plan` estiver ausente; 100% das seleções via `--model-plan` descobertas na ordem canônica (sessão → CLI/config local → matriz de referência informativa) e validadas contra o mecanismo real do harness (0 simulações apenas por texto de prompt); 100% de bloqueio explícito sem espera indefinida em execuções não interativas/CI com `--model-plan`; e 100% de registro dos campos `reasoning_origin`, `reasoning_requested`, `reasoning_resolved` e `reasoning_effective` no Plano Inicial, `ledger.json`, `checkpoint.md` e Relatório Final.
- **Identificar** visualmente os orquestradores na abertura da sessão: 100% das primeiras respostas de `solution-builder` e `orchestrator-builder` exibem o banner canônico em pixel art (`SDD` + ícone robótico em blocos Unicode); 0 ocorrências do banner em `prd-builder`, `spec-builder`, `feature-builder`, `sdd-builder` e especialistas.

## 5. Histórias de usuário

### F01. Fundação do plugin multiplataforma e roadmap canônico

- Como mantenedor, quero empacotar manifests, agentes e skills de forma consistente para Claude Code, Cursor e Copilot CLI para que o plugin seja instalável pelo mesmo repositório sem drift.
- Como sistema, quero um protocolo single-writer com lock atômico para `docs/prd_map_progress.json` para que múltiplos agentes nunca corrompam o estado do roadmap.

### F02. Geração de PRD e roadmap de features

- Como usuário, quero gerar um PRD de 9 seções por entrevista estruturada em projetos novos ou por varredura de código em projetos existentes para alinhar escopo, dependências e critérios de aceite.
- Como usuário, quero revisar PRDs existentes incrementalmente preservando IDs e histórico das features `done` para evoluir o produto sem perder evidências.

### F03. Especificação técnica por feature e modo batch

- Como usuário, quero gerar `spec.md`, `plan.md` e `tests.md` no mesmo idioma do PRD com base nos padrões reais do código para ter contratos prontos para implementação.
- Como usuário, quero especificar uma onda inteira em paralelo em lotes limitados com Auto-Accept Policy para acelerar a preparação sem estourar os slots do host.

### F04. Implementação autônoma por unidades, especialistas e ondas

- Como usuário, quero que cada feature seja implementada fase a fase por especialistas da stack e validada por especialista de testes com herança de modelos (`inherit`) e 1 commit por fase.
- Como usuário, quero executar múltiplas features independentes de uma onda com worktrees, checkpoints de contexto (30%/20%), pré-checagem de ambiente e fechamento incremental no roadmap.

### F05. Orquestração e diagnóstico da jornada SDD

- Como usuário, quero invocar um único ponto de entrada (`sdd-builder`) para descobrir em que etapa o projeto está e rotear automaticamente para PRD, spec, implementação ou solução multiprojeto.

### F06. Coordenação de soluções multiprojeto

- Como usuário, quero coordenar múltiplos repositórios a partir de um diretório neutro (mesmo sem Git) com projeto líder, contratos por revisão e réplicas somente leitura em `docs/solutions/<solution-id>/`.
- Como usuário, quero retomar incrementos reconciliando snapshots, locks e commits sem redisparar escritores ativos nem contaminar PRDs locais.

### F07. Adaptador de distribuição para OpenCode

- Como usuário de OpenCode 2.2.6, quero instalar `opencode-sdd-builder` no meu projeto com comandos `/sdd*`, sessões limpas (`sdd_dispatch`), consulta de modelos (`sdd_models`), retorno limitado e locks por worktree/repositório.

### F08. Compatibilidade multi-harness Antigravity e endurecimento de validação Apple/Xcode

- Como usuário no Antigravity CLI, quero invocar o fluxo SDD (`spec-builder`, `feature-builder` e especialistas) sem falhar com `unknown component: tool "Read" not found in registry`, preservando paralelismo por onda, janelas limpas e herança de modelos.
- Como orquestrador em qualquer harness com registro de ferramentas incompatível, quero um protocolo oficial de fallback via `define_subagent` (com registro explícito em **Desvios de Orquestração**) para nunca degradar para execução inline sem necessidade.
- Como usuário em projetos Apple/macOS, quero que builds e `test-without-building` compartilhem obrigatoriamente o mesmo `-derivedDataPath` e que bloqueios de autenticação do sistema (`LocalAuthentication Code=-4`) sejam detectados no Passo 4.2 como `Soft-fail` antes de rodar `XCUITest`.

### F09. Orquestrador de pipeline contínuo Spec + Dev em projeto único

- Como usuário em um repositório único com múltiplas features pendentes no roadmap, quero disparar um pipeline contínuo que especifique e implemente features em paralelo sob um pool único de workers para acelerar a entrega sem ficar esperando cada onda inteira entre a Etapa 2 e a Etapa 3.
- Como usuário em um projeto participante de uma solução multiprojeto, quero que o orquestrador contínuo respeite precedência absoluta do `solution-builder` (redirecionando ou bloqueando features com providers externos pendentes) para nunca violar contratos nem abrir dois coordenadores concorrentes.
- Como mantenedor do marketplace, quero que o pipeline contínuo seja empacotado como skill compartilhada reutilizando os contratos existentes (`spec-builder`, `feature-builder`, `work-unit`, `progress-tracker` e `define_subagent`) sem adicionar um 14º agente nem quebrar Claude Code, Cursor, Copilot CLI, OpenCode ou Antigravity CLI.

### F10. Adaptação e override de subagentes e ferramentas por harness executor

- Como usuário executando o `sdd-builder` em qualquer um dos 6 harnesses (`Antigravity Agy CLI`, `Codex`, `Claude Code`, `OpenCode`, `Pi`, `Agent do Grok Build / antigo Cursor`), quero que cada subagente especialista receba automaticamente o perfil de ferramentas compatível com o harness ativo — tanto quando há erro explícito de registro quanto quando ferramentas requeridas somem silenciosamente — para manter delegação paralela em janela limpa sem degradação para inline.
- Como sistema orquestrador, quero separar formalmente workers de leitura pura (`EnableWriteTools: false`) de workers de execução shell sob contrato imutável `write_files: []` (`test-runner-worker`, `diagnostic-shell-worker`), com auditoria pré/pós-unidade do working tree quando o host acoplar `run_command` a ferramentas de escrita, para impedir colisões de nomes e detectar qualquer mutação indevida.
- Como mantenedor do plugin, quero validar e instalar o bundle do Antigravity de forma atômica via CLI (`--check-installed`, `--install`, `--export-bundle --force` com staging e pós-validação) mantendo exatamente os 13 agentes sincronizados e os 5 empacotamentos físicos verdes sem criar diretórios extras para Codex ou Pi.

### F11. Planejamento interativo de modelos e esforço de raciocínio por harness (`--model-plan`)

- Como usuário executando `sdd-builder`, `orchestrator-builder`, `feature-builder` ou `spec-builder` sem passar `--model-plan`, quero que o fluxo continue exatamente como hoje (`inherit` por padrão, sem perguntas obrigatórias) para manter agilidade no dia a dia.
- Como usuário passando `--model-plan` no prompt inicial, quero ver os modelos e níveis de esforço de raciocínio (`reasoning`) efetivamente disponíveis no harness ativo e configurar modelo + `reasoning` por papel/fase (`spec`, `implementation`, `integration`, `test-authoring`, `test-execution`, `diagnostic` — mantendo `inherit` nos papéis não alterados ou aplicando em grupo) para adequar custo e capacidade à complexidade de cada etapa.
- Como usuário em pipeline não interativo/CI que informe `--model-plan`, quero receber um bloqueio claro listando como passar overrides explícitos sem ficar preso em espera indefinida, e quero auditar no Plano Inicial, `ledger.json`, `checkpoint.md` e Relatório Final os campos `reasoning_origin`, `reasoning_requested`, `reasoning_resolved` e `reasoning_effective` ao lado dos modelos.

### F12. Banner em pixel art dos orquestradores SDD

- Como usuário, quero que a primeira resposta do chat ao invocar `orchestrator-builder` exiba o banner em pixel art com o ícone robótico e o texto `SDD` para reconhecer imediatamente o pipeline contínuo.
- Como usuário, quero que a primeira resposta do chat ao invocar `solution-builder` exiba o mesmo banner para reconhecer imediatamente a coordenação multiprojeto.
- Como usuário das demais etapas SDD, quero que `prd-builder`, `spec-builder`, `feature-builder`, `sdd-builder` e os especialistas não exibam o banner, para manter essas respostas objetivas.

## 6. Funcionalidades

### F01. Fundação do plugin multiplataforma e roadmap canônico

**Fornece**

- Schema `1.0` e protocolo single-writer com lock POSIX (`docs/prd_map_progress.lock`) do roadmap `docs/prd_map_progress.json` (usado por F02, F03, F04, F05, F06, F09).
- Estrutura canônica de manifests (`.claude-plugin/plugin.json`, `.cursor-plugin/plugin.json`, `plugin.json`), 13 agentes (`agents/sdd-*.md`), espelhos Copilot (`copilot-agents/sdd-*.agent.md`) e skills compartilhadas (`skills/`) (usado por F07, F08, F09, F10, F11).

**Capacidades**

- Manter os 3 manifests do plugin e os 4 manifests do marketplace (`marketplace.json`, `.claude-plugin/marketplace.json`, `.cursor-plugin/marketplace.json`, `.github/plugin/marketplace.json`) sincronizados em versão, nome, descrição e keywords.
- Manter 13 agentes pareados entre `agents/sdd-*.md` (Claude/Cursor) e `copilot-agents/sdd-*.agent.md` (Copilot CLI) com corpos em `pt-BR` idênticos e frontmatters conformes ao schema de cada host.
- Definir o schema `1.0` de `docs/prd_map_progress.json` (`project`, `version`, `lang`, `prdPath`, `updatedAt`, `features[]`, `decisions[]`, `notes`) com exatamente 3 estados válidos (`todo`, `in-progress`, `done`), lock POSIX via `mkdir` (até 5 tentativas a cada 2 s; detecção de lock obsoleto após 10 min) e escrita atômica via arquivo temporário + `mv`.

**Experiência**

Ao instalar o plugin em Claude Code, Cursor ou Copilot CLI, os agentes e skills são descobertos automaticamente sem passo manual de build. Toda leitura e escrita do roadmap segue o protocolo atômico sem corromper o JSON mesmo sob execução paralela.

**Tratamento de erros**

- Lock ocupado por menos de 10 minutos: aguardar 2 s até 5 tentativas; persistindo ocupado, reportar o `owner` sem remover lock ativo.
- Lock obsoleto (> 10 minutos) ou sem arquivo `owner`: reportar ao usuário e exigir confirmação antes da remoção.
- Falha de parse JSON pós-escrita: restaurar conteúdo anterior e reportar erro sem avançar o fluxo SDD.

### F02. Geração de PRD e roadmap de features

**Consome**

- F01: schema `1.0` e protocolo single-writer com lock POSIX do roadmap `docs/prd_map_progress.json`.

**Fornece**

- PRD validado de 9 seções (`docs/PRD.md`) com grafo de dependências topológico, ondas de execução e roadmap inicializado (`lang`, `features[]`, `status`) (usado por F03, F05, F06).

**Capacidades**

- Classificar automaticamente o projeto em **greenfield** (entrevista completa) ou **projeto existente** (varredura de `AGENTS.md`, `CLAUDE.md`, `README.md`, `docs/`, ADRs e código antes de entrevistar, marcando capacidades existentes como `done` com evidência em `note`).
- Emitir aviso obrigatório quando `AGENTS.md` e `README.md` estiverem ausentes/vazios e registrá-lo em `notes` do roadmap, sem criar esses arquivos como efeito colateral.
- Produzir `docs/PRD.md` com exatamente 9 seções no idioma detectado (`lang`), IDs `F01`–`F99` sem lacunas, validação interna em até 3 iterações e modo delegado somente leitura para revisão pré-voo de PRDs existentes (limite `min(max-workers, available_host_slots)`, padrão `3`).
- Suportar revisões incrementais preservando IDs, status, `specPath` e histórico, sem reutilizar números removidos.

**Experiência**

O usuário responde uma pergunta por vez apenas sobre lacunas reais não respondidas pelo repositório, recebe o PRD completo validado e o roadmap sincronizado pronto para a etapa de especificação.

### F03. Especificação técnica por feature e modo batch

**Consome**

- F01: schema `1.0` e protocolo single-writer do roadmap `docs/prd_map_progress.json`.
- F02: PRD validado de 9 seções com grafo de dependências/ondas e roadmap inicializado (`lang`, `features[]`, `status`).

**Fornece**

- Pacotes técnicos por feature (`docs/<ID>-<kebab>/{spec,plan,tests}.md`) e `specPath` atualizado no roadmap sem alterar `status` (usado por F04, F05, F06).
- Protocolo de despacho em lote (`spec-builder` Batch Mode com regra da mesma onda, Auto-Accept Policy, `spec-worker` e teto `min(max-workers, available_host_slots)`) (usado por F08, F09, F10, F11).

**Capacidades**

- Executar Pattern Discovery em 2 camadas (baseline + exploração ampla de 8–15 padrões) e registrar a tecnologia primária detectada na `spec.md`.
- Gerar exatamente 3 arquivos no idioma do PRD (`spec.md` em até 7 seções, `plan.md` sem fase de testes nem estimativas de tempo, `tests.md` com `TC01`+ rastreados a 100% dos critérios de aceite da Seção 9 e cenários negativos/borda).
- Operar em modo single (entrevista técnica) ou Batch Mode paralelo limitado a `min(max-workers, available_host_slots)` (padrão `3`), rejeitando mistura de ondas, aplicando Auto-Accept Policy, proibindo subagentes de escrever no roadmap e atualizando `specPath` uma única vez pelo orquestrador.
- Suportar modo delegado pré-voo de análise de lacunas em contexto limpo.

**Experiência**

Para uma feature isolada ou uma onda inteira, o usuário obtém especificações, planos em fases e contratos de teste alinhados à base de código real, prontos para consumo direto pelo `feature-builder`.

### F04. Implementação autônoma por unidades, especialistas e ondas

**Consome**

- F01: schema `1.0` e protocolo single-writer do roadmap `docs/prd_map_progress.json`.
- F03: pacotes técnicos por feature (`spec.md`, `plan.md`, `tests.md`) e `specPath` no roadmap.

**Fornece**

- Contrato `work-unit`, política de capacidades e modelos por harness (`model-selection.md`), modo por ondas com worktrees/checkpoints/rollover/histórico em duas camadas (`wave-execution.md`, `ledger.json`, `checkpoint.md`), especialistas por stack (`dotnet`, `go`, `java`, `node-angular`, `plsql`, `python`, `swift`) + `sdd-test-specialist` e pré-checagem de ambiente Passo 4.2 (usado por F05, F06, F07, F08, F09, F10, F11).

**Capacidades**

- Detectar stack por unidade e selecionar o especialista correspondente (`implementation`/`integration`) e `sdd-test-specialist` (`test-authoring`/`test-execution`/`diagnostic`), aplicando herança de modelos (`implementation-model=inherit`, `test-model=inherit`) com overrides opcionais por papel.
- Impor janela limpa obrigatória por unidade (`cleanContextParam`), reciclagem efêmera de slots até `min(max-workers, workerSlotCap)` (padrão `3`), proibição de reutilização entre features/papéis, contrato de orquestrador enxuto (unidades exclusivas de `integration` e retorno limitado de testes ≤ 30 linhas de erro + bundle analisado + `tested_commit`).
- Executar pré-checagem de ambiente/toolchain/assinatura no Passo 4.2, timeouts explícitos em comandos de teste/UI e reconciliação de bundles pelo mesmo SHA final no Passo 8.
- Manter estado local da execução (Camada 1) em `<git-common-dir>/sdd-runs/<run-id>/` (`ledger.json`, `checkpoint.md`, `run-summary.md`, `metrics.json`, `artifacts/`), checkpoint em ≤ 30% e rollover em ≤ 20% de contexto livre, exportação sanitizada opt-in (Camada 2 via `save-run-report`), 1 commit por fase e fechamento incremental do roadmap (`in-progress` → `done`).

**Experiência**

O usuário visualiza o plano inicial com capacidades do harness e modelos resolvidos, acompanha execução paralela em fases/ondas com commits limpos e recebe ao final o relatório com checklist `✓ / ✗ / —` de critérios de aceite, desvios (código vs. orquestração) e soft-fails.

**Tratamento de erros**

- Dependência do PRD ausente no código: abortar antes de qualquer escrita informando o ID faltante.
- Override de modelo incompatível sem fallback autorizado: bloquear antes de marcar `in-progress` ou editar arquivos, devolvendo motivo e alternativas reais.
- Falha em fase após 3 retries (`hard-fail`): interromper sem marcar `done`, preservando `in-progress` e motivo em `note` no roadmap.

### F05. Orquestração e diagnóstico da jornada SDD

**Consome**

- F01: schema `1.0` do roadmap `docs/prd_map_progress.json`.
- F02: PRD validado de 9 seções e roadmap inicializado.
- F03: pacotes técnicos por feature e `specPath`.
- F04: contrato de execução `work-unit`, política de modelos por harness e modo por ondas.

**Fornece**

- Fluxo unificado de diagnóstico e roteamento da jornada SDD (`sdd-builder` e espelhos por host) (usado por F07, F09, F10, F11).

**Capacidades**

- Diagnosticar o estágio do repositório sem varrer o código inteiro desnecessariamente (lendo `docs/prd_map_progress.json`, `docs/PRD.md` e eventuais manifestos de solução).
- Reportar progresso consolidado (`Roadmap: N features — X done, Y in-progress, Z todo` + próxima onda) e rotear para `prd-builder`, `spec-builder`, `feature-builder` ou `solution-builder`.

**Experiência**

Com um único pedido em linguagem natural ("qual o próximo passo", "status do roadmap", "conduzir o projeto"), o usuário recebe diagnóstico objetivo e encaminhamento imediato para a etapa correta.

### F06. Coordenação de soluções multiprojeto

**Consome**

- F01: schema `1.0` do roadmap `docs/prd_map_progress.json`.
- F02: PRDs locais incrementais com preservação de IDs.
- F03: especificações locais e contratos por revisão.
- F04: contrato `work-unit`, isolamento de contexto e política de modelos por harness.

**Fornece**

- Contratos de coordenação multiprojeto (`solution-builder`, `contracts.md`, `publication.md`, `docs/solutions/<solution-id>/`, obrigatoriedade de isolamento em `mode=solution`) (usado por F07, F09, F10, F12).

**Capacidades**

- Iniciar e conduzir soluções em workspace neutro (com ou sem `.git`), elegendo projeto líder, mantendo somente artefatos globais (`SOLUTION.md`, `solution.json`, `snapshot.json`, `runs/`) replicados em `docs/solutions/<solution-id>/` com hashes idênticos.
- Coordenar links externos `projectId:Fxx`, validar contratos na `contractRevision` esperada antes de liberar consumidores, aplicar mutações de roadmap exclusivamente pelo orquestrador global (`mergePrd`, `setSpecPath`, `startFeature`, `finishFeature`) e serializar escritas por `gitRoot` canônico.
- Suportar retomada determinística a partir de líder ou réplica e cenários de validação documentados em `docs/validation-solution.md`.

**Experiência**

Times que evoluem APIs, frontends e bibliotecas em repositórios separados conseguem planejar, especificar e integrar incrementos ponta a ponta com isolamento de contexto e rastreabilidade entre projetos.

**Tratamento de erros**

- Divergência de hash de réplica, snapshot incompleto ou destino ignorado pelo Git: bloquear novos despachos até reconciliação explícita.
- Ausência de contexto isolado no host em modo solução: registrar `blocked` e gerar handoff explícito sem simular isolamento inline.

### F07. Adaptador de distribuição para OpenCode

**Consome**

- F01: agentes canônicos (`agents/sdd-*.md`) e skills compartilhadas (`skills/`).
- F04: contrato `work-unit`, política de modelos e locks por worktree/repositório.
- F05: roteamento da jornada SDD (`sdd-builder`).
- F06: contratos multiprojeto (`solution-builder`).

**Capacidades**

- Empacotar o plugin como pacote TypeScript ESM (`opencode-sdd-builder`, Node.js 22+, OpenCode 2.2.6) a partir das fontes canônicas sem duplicação manual de regras de negócio.
- Fornecer instalador por projeto (`cli.js install --project ...` com `--dry-run`, preservação de JSONC e hashes em `.opencode/sdd-builder-install.json`), 5 comandos (`/sdd`, `/sdd-prd`, `/sdd-spec`, `/sdd-feature`, `/sdd-solution`) e ferramentas `sdd_dispatch` (contexto limpo + retorno limitado `finalResponse`/`messageCount`/`truncated`) e `sdd_models`.
- Controlar 3 slots globais por máquina/usuário e locks Git granulares (`gitLockScope: 'worktree'` vs. `'repo'`) com recuperação documentada via `owner.json` e suíte de testes automatizados (`opencode/tests/`).

**Experiência**

Usuários de OpenCode 2.2.6 instalam o plugin localmente em poucos comandos e utilizam exatamente os mesmos fluxos SDD com isolamento garantido pelo runtime TypeScript.

### F08. Compatibilidade multi-harness Antigravity e endurecimento de validação Apple/Xcode

**Consome**

- F01: estrutura de manifests, 13 agentes canônicos (`agents/sdd-*.md`), espelhos por host (`copilot-agents/sdd-*.agent.md`) e skills compartilhadas (`skills/`).
- F03: protocolo de despacho paralelo em lote (`spec-builder` Batch Mode).
- F04: contrato `work-unit`, matriz de capacidades do harness (`model-selection.md`), especialistas `sdd-swift-specialist`/`sdd-test-specialist` e pré-checagem do Passo 4.2 (`feature-builder`).

**Fornece**

- Empacotamento determinístico multi-host Antigravity (`antigravity-agents/`, `.antigravity-plugin/plugin.json`, `scripts/antigravity_packaging.py`, `tests/test_packaging.py`), capacidades `subagentToolRegistry`/`dynamicSubagentFallback` e protocolo de fallback `define_subagent` (`tool-registry-fallback`) (usado por F09, F10, F11).

**Capacidades**

- **Camada compatível com Antigravity sem regressão nos 4 hosts existentes:**
  - Introduzir suporte de empacotamento/manifesto compatível com **Antigravity** (alinhado ao sistema de plugins Antigravity: `plugin.json` / `.antigravity-plugin/plugin.json` + perfis de agentes compatíveis com o registro de ferramentas do Antigravity — sem `tools:` hardcoded de nomes Claude Code `Read`/`Glob`/`Grep`/`Write`/`Edit`/`Bash`/`Task` que disparam `unknown component: tool ... not found in registry` — ou script/gerador determinístico a partir dos 13 agentes canônicos).
  - Preservar 100% da integridade e dos validadores dos hosts já suportados: Claude Code (`.claude-plugin/plugin.json` sem `agents`/`skills` explícitos e `agents/sdd-*.md`), Cursor (`.cursor-plugin/plugin.json`), GitHub Copilot CLI (`plugin.json` apontando para `copilot-agents/` com `.agent.md` e tools JSON minúsculas) e OpenCode (`opencode/` com `npm run check && npm test` 100% verde).
  - Incluir verificação determinística automatizada de empacotamento (script/teste de integridade) garantindo: (a) paridade de corpos entre todos os espelhos de agentes dos hosts suportados, (b) ausência de nomes de ferramentas incompatíveis nos perfis Antigravity e (c) sincronização de versão e metadados entre manifests do plugin e do marketplace.
- **Detecção de compatibilidade de registro e protocolo oficial de fallback `define_subagent`:**
  - Estender a tabela de capacidades do harness em `skills/feature-builder/references/model-selection.md` (Seção 2) com a capacidade `subagentToolRegistry` / `dynamicSubagentFallback` (detectando se os agentes pré-declarados do plugin são aceitos diretamente pelo registro de ferramentas do host ou exigem definição dinâmica).
  - Padronizar em `skills/spec-builder/SKILL.md` (Batch Mode B.5), `skills/feature-builder/SKILL.md` (Passos 5.1 e 7), `skills/feature-builder/references/parallel-execution.md` e `agents/sdd-builder.md` (+ espelhos) o protocolo determinístico de fallback: ao receber erro de construção de executor por ferramenta desconhecida no registro (ex.: `unknown component: tool "<Nome>" not found in registry`), o orquestrador **não** cai para execução inline — define imediatamente workers equivalentes via `define_subagent` (ex.: `spec-builder-worker`, `<stack>-specialist-worker`, `test-specialist-worker`, configurando `EnableWriteTools` conforme o papel), preservando `model: inherit` (ou override válido), contexto limpo não bifurcado, teto `min(max-workers, workerSlotCap)` e o contrato completo `work-unit`, e registra o evento em **Desvios de Orquestração** (`ledger.json` e relatório final).
- **Endurecimento de validação Apple/macOS (`sdd-swift-specialist`, `sdd-test-specialist`, `feature-builder` Passo 4.2):**
  - Exigir em `agents/sdd-swift-specialist.md`, `agents/sdd-test-specialist.md` (e respectivos espelhos Copilot/Antigravity) e `skills/work-unit/SKILL.md` que toda sequência envolvendo `xcodebuild build` / `build-for-testing` e `test-without-building` compartilhe explicitamente o mesmo caminho absoluto/relativo de `-derivedDataPath` no pacote de unidade, proibindo executar `test-without-building` sem confirmação de que o build mais recente escreveu naquele mesmo `-derivedDataPath`.
  - Expandir o Passo 4.2 (Pré-Checagem do Ambiente de Validação) em `skills/feature-builder/SKILL.md` e `agents/sdd-swift-specialist.md` / `agents/sdd-test-specialist.md` para identificar antecipadamente bloqueios de sessão gráfica macOS — especificamente erro `com.apple.LocalAuthentication Code=-4 ("System authentication is running.")` e janelas bloqueadas abaixo do shield (`elementWindow < shield`) — classificando `XCUITest` como `Soft-fail` ambiental conhecido no plano inicial e no `ledger.json`, sem travar nem impedir a validação integral das suítes unitárias e de integração (`Swift Testing` / `XCTest`).

**Experiência**

Ao executar qualquer fluxo SDD no Antigravity CLI — seja com os agentes empacotados compatíveis com Antigravity ou diante de uma instalação legada com ferramentas Claude Code — o orquestrador despacha `spec-builder` em lote paralelo e `feature-builder` por ondas sem falhar nem cair para modo inline. Em projetos macOS/Xcode, builds e `test-without-building` nunca validam artefatos obsoletos de DerivedData divergente, e bloqueios de autenticação do sistema macOS são diagnosticados de forma limpa no pré-voo.

**Tratamento de erros**

- Erro de registro de ferramenta ao invocar agente pré-declarado (`unknown component: tool ... not found in registry`): acionar imediatamente o fallback `define_subagent` com o mesmo contrato `work-unit` e registrar o desvio em **Desvios de Orquestração**; nunca silenciar o erro nem pular paralelismo quando o host suportar `define_subagent`.
- Host que falha na resolução de ferramentas **e** não oferece primitiva equivalente a `define_subagent`: em modo single-project, registrar o bloqueio em **Desvios de Orquestração** e aplicar degradação sequencial/inline controlada com confirmação das restrições; em modo solução, retornar `blocked` com handoff estruturado preservando a obrigatoriedade de contexto isolado.
- Divergência de `-derivedDataPath` detectada antes de `test-without-building`: abortar `test-without-building` e disparar `build-for-testing` ou `test` completo no `-derivedDataPath` canônico do pacote antes de emitir evidências de aprovação.
- Bloqueio `LocalAuthentication Code=-4` em `XCUITest`: registrar `Soft-fail` ambiental explícito com comando reproduzível para execução em sessão gráfica desbloqueada, sem marcar casos E2E não executados como `passed`.

### F09. Orquestrador de pipeline contínuo Spec + Dev em projeto único

**Consome**

- F01: schema `1.0` e protocolo single-writer com lock POSIX do roadmap `docs/prd_map_progress.json` e layout compartilhado de `skills/` entre os cinco hosts.
- F03: fluxo Steps 1–6, checklists de validação e Auto-Accept Policy de `spec-builder` (sem duplicar regras de especificação).
- F04: contrato `work-unit`, matriz de capacidades/modelos (`model-selection.md`), worktrees/checkpoints/Camada 1 (`wave-execution.md`), agendamento em `parallel-execution.md` e verificação final (Passo 8).
- F05: entrada única e regra de descoberta de solução antes do diagnóstico local em `sdd-builder`.
- F06: descoberta de `docs/solutions/*/solution.json`, leitura de `links` externos e regra de coordenador global único em `solution-builder`.
- F08: empacotamento determinístico multi-host (13 agentes), capacidades `subagentToolRegistry`/`dynamicSubagentFallback` e protocolo oficial de fallback via `define_subagent` (`tool-registry-fallback`).

**Fornece**

- Skill compartilhada `orchestrator-builder` (agendador DAG plano, pool único `min(max-workers, workerSlotCap)`, Plano Inicial/Relatório Final e persistência aditiva em `ledger.json`/`checkpoint.md`) (usado por F10, F11, F12).

**Capacidades**

- **Skill compartilhada dedicada (`skills/orchestrator-builder/SKILL.md`) sem 14º agente:**
  - Operar como skill compartilhada invocável diretamente (`/sdd-builder-plugin:orchestrator-builder`) e roteada sob demanda pelo `sdd-builder` (e espelhos `copilot-agents/` e `antigravity-agents/`) exclusivamente quando o usuário solicita pipeline contínuo `Spec + Dev` em projeto único.
  - Preservar integralmente os 13 agentes sincronizados nos cinco hosts (Claude Code, Cursor, Copilot CLI, OpenCode 2.2.6 e Antigravity CLI), atualizando apenas os validadores de empacotamento (`tests/test_packaging.py` e `opencode/tests/install.test.mjs`) para reconhecer a 7ª skill compartilhada (`orchestrator-builder` / `sdd-orchestrator-builder`, 8 recursos no OpenCode com `sdd-opencode`), sem alterar os fluxos independentes de `sdd-prd-builder`, `sdd-spec-builder`, `sdd-feature-builder` e `sdd-solution-builder`.
- **Precedência absoluta de `solution-builder` e zero conflito com modo solução:**
  - Executar no Passo 0 (pré-voo) a descoberta de `docs/solutions/*/solution.json` no projeto atual e nos filhos imediatos (em diretório neutro), exatamente antes de qualquer leitura de pipeline local.
  - Em diretório neutro, pedido multiprojeto ou `mode=solution`: recusar execução do `orchestrator-builder` e redirecionar imediatamente para `sdd-solution-builder` (nunca operar como sub-orquestrador dentro de `mode=solution` nem manter dois coordenadores globais concorrentes).
  - Em projeto único que participa de uma solução (`docs/solutions/<id>/solution.json` presente): redirecionar por padrão para `sdd-solution-builder`; quando o usuário exigir explicitamente operação restrita ao projeto local, ler `solution.json` em modo somente leitura, listar os `links` potencialmente afetados e marcar como `blocked` toda feature consumidora cujo provider externo não esteja satisfeito, liberando apenas features independentes de links pendentes.
- **Agendador DAG plano (flat scheduler) com pool único de slots e prioridade de fechamento:**
  - Atuar como único coordenador da sessão raiz, despachando diretamente `spec-worker`, `<stack>-specialist` (`implementation`/`integration`), `test-authoring`, `test-execution` e `diagnostic` no mesmo pool global `min(max-workers, workerSlotCap)` (padrão `3`), em janelas limpas não bifurcadas (`cleanContextParam`), com reciclagem de slots por unidade e suporte integral ao fallback `define_subagent` (`tool-registry-fallback`, preservando `model: inherit` e `EnableWriteTools` por papel).
  - Respeitar estritamente duas barreiras por aresta de dependência da Seção 8 do PRD:
    - **Barreira de Spec (preservação do Pattern Discovery):** `spec(Fx)` só fica elegível quando todas as dependências `u ∈ deps(Fx)` estiverem em `done` e integradas na branch principal (ou `deps(Fx) = ∅`); em projeto greenfield ou com Foundation parcial, Foundation features executam sequencialmente (`spec → dev → done`) até estabilizar a base.
    - **Barreira de Dev (paralelismo contínuo `Spec → Dev`):** `dev(Fx)` fica elegível imediatamente assim que `spec(Fx)` passar nos checklists do Step 5, gravar `specPath` no roadmap e tiver seus 3 arquivos commitados/estabilizados na branch de integração — sem esperar as demais specs da mesma onda concluírem.
  - Priorizar o fechamento de trabalho em andamento sobre a abertura de novas specs (`verifying` > `integrating` > `dev_running` > `spec_ready` > `spec_running`), limitando WIP semiacabado.
- **Máquina de estados unificada, isolamento Git/worktrees e escritor único do roadmap:**
  - Persistir o estado por feature na Camada 1 (`<git-common-dir>/sdd-runs/<run-id>/ledger.json` e `checkpoint.md`), de forma retrocompatível com `wave-execution.md` (campos aditivos `pipeline_mode`, `feature_states` e `stage: "spec" | "dev"`): `queued → spec_running → spec_ready → dev_running → integrating → verifying → done | blocked`.
  - Serializar todas as operações mutáveis na branch de integração (`commit` de spec em `docs/<ID>-<kebab>/`, `git worktree add/remove`, `git merge`), executar `dev(Fx)` em worktree isolado (`worktrees=auto`, ou sequencial com `worktrees=off`) criado a partir do `base_commit` já contendo a spec, acionar checkpoint em ≤ 30% e rollover em ≤ 20% de contexto livre, e fechar cada feature incrementalmente (Passos 8 e 9) ao convergir.
  - Registrar `orchestrator-builder` em `skills/progress-tracker/SKILL.md` como escritor autorizado exclusivamente no modo single-project (nunca em `mode=solution` nem em concorrência com `spec-builder`/`feature-builder`), preservando o schema `1.0` e o protocolo POSIX lock (`specPath` ao concluir spec; `in-progress` ao iniciar dev; `done` somente após Passo 8 aprovado).

**Experiência**

O usuário solicita a execução contínua de múltiplas features, ondas ou de todo o roadmap pendente (ex.: `/sdd-builder-plugin:orchestrator-builder ondas 2 e 3` ou via `sdd-builder`), visualiza um plano inicial consolidado com o grafo de elegibilidade (`spec` vs. `dev`), capacidades do harness (incluindo `subagentToolRegistry` / `dynamicSubagentFallback`), modelos resolvidos (`inherit` por padrão) e política de worktrees/priorização. À medida que cada spec conclui, seu desenvolvimento inicia automaticamente em worktree sem travar o restante da onda; ao concluir cada feature, o roadmap é fechado incrementalmente e ao final é emitido um relatório consolidado por feature com critérios de aceite, commits, desvios e métricas da Camada 1.

**Tratamento de erros**

- Diretório neutro, pedido multiprojeto, `mode=solution` ou projeto participante sem escopo local explícito: interromper antes de qualquer mutação e redirecionar para `sdd-solution-builder`.
- Projeto participante com escopo local explícito e link externo pendente: marcar apenas a feature consumidora como `blocked` citando `projectId:Fxx`, prosseguindo com features independentes (ou encerrando sem mutações se nenhuma estiver elegível).
- Falha em `spec(Fx)` (checklists/validação) ou hard-fail em `dev(Fx)` (após limite de retries, padrão 3): isolar a falha na feature afetada (mantendo `specPath` inalterado ou `status: in-progress` com motivo em `note`), propagar `blocked` apenas aos dependentes diretos/transitivos de `Fx` no DAG e continuar ramos independentes.
- Lock ocupado em `docs/prd_map_progress.lock`: seguir integralmente o protocolo de retry (5 × 2 s) e diagnóstico de lock obsoleto (> 10 min) de `progress-tracker`, sem remover lock fresco.
- Erro de registro de ferramentas (`unknown component: tool ... not found in registry`): acionar imediatamente o fallback oficial `define_subagent` (`tool-registry-fallback`) preservando janelas limpas, `model: inherit` e `min(max-workers, workerSlotCap)`; quando `define_subagent` estiver indisponível, aplicar degradação sequencial controlada exclusivamente em single-project com registro em **Desvios de Orquestração**.

### F10. Adaptação e override de subagentes e ferramentas por harness executor

**Consome**

- F01: estrutura canônica de manifests, 13 agentes (`agents/sdd-*.md`), espelhos Copilot (`copilot-agents/sdd-*.agent.md`) e skills compartilhadas (`skills/`).
- F03: protocolo de despacho em lote (`spec-builder` Batch Mode e `spec-worker`).
- F04: contrato `work-unit`, política de capacidades (`model-selection.md`), modo por ondas (`wave-execution.md`, `ledger.json`, `checkpoint.md`) e especialistas por papel/stack.
- F05: roteamento unificado da jornada SDD (`sdd-builder` e espelhos por host).
- F06: regra de obrigatoriedade de isolamento em `mode=solution` (`solution-builder`).
- F08: empacotamento Antigravity (`scripts/antigravity_packaging.py`, `tests/test_packaging.py`), capacidades `subagentToolRegistry`/`dynamicSubagentFallback` e protocolo de fallback `define_subagent`.
- F09: skill compartilhada `orchestrator-builder`, pool único de workers e persistência de desvios na Camada 1.

**Fornece**

- Matriz unificada de detecção dos 6 harnesses executores (`Antigravity Agy CLI`, `Codex`, `Claude Code`, `OpenCode`, `Pi`, `Agent do Grok Build / antigo Cursor`), perfil de ferramentas por harness (`harnessToolProfile`), capacidade `readOnlyShellCapability` e protocolo de resolução/override de subagentes por papel (usado por F11).

**Capacidades**

- **Detecção determinística e perfil de ferramentas/subagentes para os 6 harnesses executores:**
  - Padronizar na matriz de capacidades (`skills/feature-builder/references/model-selection.md` e referências de execução paralela/work-unit) a detecção determinística e o mapeamento de ferramentas/subagentes (`harnessToolProfile`) para exatamente os **6 harnesses executores**:
    1. **Antigravity Agy CLI** (`read_file`, `write_file`, `edit_file`, `run_command`, `define_subagent` / `invoke_subagent`);
    2. **Codex** (ferramentas nativas de leitura/edição/shell e delegação de subagentes da sessão);
    3. **Claude Code** (`Read`, `Glob`, `Grep`, `Write`, `Edit`, `Bash`, `Task`);
    4. **OpenCode** (2.2.6, via `sdd_dispatch` / `sdd_models` e perfis gerados por `opencode/`);
    5. **Pi** (ferramentas nativas expostas pela sessão Pi e delegação equivalente);
    6. **Agent do Grok Build (antigo Cursor)** (ferramentas e subagentes nativos do ambiente Grok Build / Cursor).
  - Garantir que cada subagente especialista receba o perfil de ferramentas compatível com o harness ativo em runtime **sem regressão nos 5 empacotamentos físicos existentes** (Claude Code, Cursor/Grok Build, Copilot CLI, OpenCode 2.2.6, Antigravity CLI), mantendo exatamente **13 agentes sincronizados** — sem criar 14º agente nem diretórios físicos novos para Codex ou Pi.
- **Cobertura dos dois modos de incompatibilidade de ferramentas de subagentes em runtime:**
  - **Modo A (rejeição explícita no registro):** erro de construção de executor (ex.: `unknown component: tool "<Nome>" not found in registry`), classificado como `tool-registry-fallback`.
  - **Modo B (ausência silenciosa de ferramentas requeridas pelo papel):** agente pré-declarado instanciado sem as ferramentas mínimas do papel (ex.: agente sem `tools:` no Antigravity CLI carregado apenas com `read_file`, sem `write_file`/`edit_file`/`run_command`), detectado no pré-voo de capacidades ou no primeiro diagnóstico/recusa do worker e resolvido determinísticamente via override de harness ou `define_subagent` com o conjunto de ferramentas adequado ao papel — sem degradar para execução inline quando o host oferecer primitiva dinâmica.
- **Separação formal de workers no fallback `define_subagent` e eliminação de colisão de nomes:**
  - Separar formalmente **workers de leitura pura** (`EnableWriteTools: false`): `prd-reviewer-worker` e `diagnostic-readonly-worker` (sem acesso a mutação de arquivos nem necessidade de shell).
  - Separar formalmente **workers de execução shell sob contrato imutável `write_files: []`**: `test-runner-worker` (exclusivo para `test-execution`) e `diagnostic-shell-worker` (exclusivo para `diagnostic` com execução de comandos).
  - Eliminar a colisão de nomes em `test-specialist-worker`: reservar `test-author-worker` (ou `test-specialist-worker`) **exclusivamente** para `test-authoring` (com escrita restrita aos arquivos de teste) e `test-runner-worker` **exclusivamente** para `test-execution` (`write_files: []`).
- **Capacidade `readOnlyShellCapability`, taxonomia refinada de desvios e auditoria pré/pós-unidade:**
  - Introduzir na matriz de capacidades `readOnlyShellCapability` com exatamente 3 valores: `desacoplado` (shell executa sem habilitar ferramentas de escrita), `acoplado-a-write-tools` (como no Antigravity CLI, onde `run_command` exige `EnableWriteTools: true`) e `indisponível` (subagentes não possuem shell).
  - Separar na taxonomia de **Desvios de Orquestração** (`ledger.json`, `checkpoint.md` e Relatório Final) o novo tipo `readonly-shell-elevation` de `tool-registry-fallback`, exigindo em todo registro os campos `unit_id` e classificação de acionabilidade `actionability`: `user-action` (ex.: instalar/atualizar bundle) vs. `harness-limitation` (ex.: acoplamento estrutural de `run_command` a `EnableWriteTools: true` no host).
  - Formalizar o protocolo de **auditoria pré/pós-unidade do working tree** obrigatório sempre que `readOnlyShellCapability=acoplado-a-write-tools` em unidades com contrato `write_files: []` (`test-runner-worker`, `diagnostic-shell-worker`): capturar `git status --porcelain=v1` + checksum/stat dos arquivos relevantes imediatamente antes e imediatamente depois do despacho da unidade; qualquer mutação (arquivo criado, alterado ou removido no working tree) invalida imediatamente a unidade como `failed`, registra evidência no `ledger.json` e bloqueia aprovação da fase.
- **Endurecimento do empacotamento e instalação Antigravity (`sdd-builder/scripts/antigravity_packaging.py`):**
  - Adicionar `--check-installed [dest_dir]` (padrão `~/.gemini/config/plugins/sdd-builder-plugin`) verificando integridade, paridade de versão/hashes e ausência de `tools:` proibidas no destino instalado.
  - Adicionar atalho `--install [dest_dir]` executando de forma determinística `sync` + `check` + `export` atômico.
  - Tornar `--export-bundle --force` **atômico**: gravar primeiro em diretório de staging temporário no mesmo filesystem, executar pós-validação completa sobre o staging e somente então realizar a troca atômica para o destino final (preservando a instalação anterior intacta em caso de erro).
  - Atualizar todos os exemplos e mensagens de `requeue_opportunity` nas skills e referências para o comando completo executável: `python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force`.

**Experiência**

Ao iniciar qualquer fluxo SDD em qualquer um dos 6 harnesses executores, o Plano Inicial exibe o harness detectado, `harnessToolProfile` e `readOnlyShellCapability`. Se o registro rejeitar ferramentas Claude Code ou omitir silenciosamente ferramentas exigidas pelo papel, o orquestrador resolve o worker correto por papel sem colisão de nomes e sem cair para inline. Em hosts com `readOnlyShellCapability=acoplado-a-write-tools`, unidades `write_files: []` são auditadas automaticamente antes e depois, enquanto o mantenedor pode validar ou instalar o bundle Antigravity em um único comando atômico (`--check-installed` / `--install`).

**Tratamento de erros**

- Rejeição de ferramenta no registro (`unknown component: tool "<Nome>" not found in registry`): acionar override/fallback `define_subagent` com o papel exato (`spec-builder-worker`, `<stack>-specialist-worker`, `test-author-worker`/`test-specialist-worker`, `test-runner-worker`, `prd-reviewer-worker`, `diagnostic-readonly-worker`, `diagnostic-shell-worker`) e registrar desvio `tool-registry-fallback` com `unit_id` e `actionability: user-action` (incluindo comando `requeue_opportunity` completo).
- Ausência silenciosa de ferramentas requeridas no worker (ex.: `sdd-test-specialist` ou especialista de escrita instanciado somente com `read_file`): abortar a tentativa incompleta, recriar via `define_subagent`/override com perfil completo do papel e registrar o desvio sem degradar para inline.
- Mutação detectada na auditoria pré/pós-unidade do working tree em unidade `write_files: []` (`readOnlyShellCapability=acoplado-a-write-tools`): invalidar imediatamente a unidade como `failed`, registrar os arquivos violadores e o desvio `readonly-shell-elevation` (`actionability: harness-limitation`), e bloquear avanço até limpeza/correção.
- Falha durante `--export-bundle --force` ou pós-validação do staging: remover o diretório temporário de staging, preservar integralmente o bundle anterior em `dest_dir` e retornar código de saída não zero com diagnóstico detalhado.
- Incompatibilidade de ferramentas em `mode=solution` sem primitiva de isolamento dinâmico: retornar `blocked` com handoff explícito (nunca degradar para execução inline).

### F11. Planejamento interativo de modelos e esforço de raciocínio por harness (`--model-plan`)

**Consome**

- F01: estrutura de 13 agentes e skills compartilhadas (`skills/`).
- F03: fluxo de especificação (`spec-builder` e `spec-worker`) para propagação de modelo e esforço de raciocínio.
- F04: contrato `work-unit`, política de modelos (`model-selection.md`) e persistência em Camada 1 (`ledger.json`, `checkpoint.md`, Plano Inicial e Relatório Final).
- F05: entrada única e roteamento da jornada SDD (`sdd-builder` e espelhos por host).
- F08: capacidades de despacho/fallback multi-harness e empacotamento validado.
- F09: pipeline contínuo `orchestrator-builder` (Plano Inicial, despacho unificado e Relatório Final).
- F10: matriz unificada de detecção dos 6 harnesses executores (`Antigravity Agy CLI`, `Codex`, `Claude Code`, `OpenCode`, `Pi`, `Agent do Grok Build / antigo Cursor`), `harnessToolProfile` e protocolo de override de subagentes por papel.

**Capacidades**

- **Flag opt-in `--model-plan` com 100% de retrocompatibilidade:**
  - Suportar a flag opt-in `--model-plan` no prompt inicial de `orchestrator-builder`, `feature-builder`, `spec-builder` e no roteamento de entrada `sdd-builder`.
  - **Sem `--model-plan`:** preservar 100% do comportamento atual (`implementation-model=inherit`, `test-model=inherit`, sem abrir seletores nem perguntas obrigatórias).
- **Descoberta dinâmica de catálogo de modelos e níveis de `reasoning` por harness:**
  - Com `--model-plan`, detectar o harness executor ativo entre os 6 harnesses (`Antigravity Agy CLI`, `Codex`, `Claude Code`, `OpenCode`, `Pi`, `Agent do Grok Build / antigo Cursor`) reutilizando a detecção unificada de F10.
  - Consultar o catálogo de modelos e níveis de esforço de raciocínio (`reasoning`) exatamente nesta ordem de precedência:
    1. Schema/enum e capacidades expostas pelas ferramentas da sessão ativa;
    2. CLI ou configuração local documentada do harness instalado (ex.: `sdd_models` no OpenCode, perfis/config locais sem expor credenciais);
    3. Matriz de referência por família de modelos do harness como **fallback informativo** (marcando explicitamente origem informativa e sem presumir acesso da conta sem verificação):
       - **Antigravity Agy CLI:** `Gemini 4 Neon`, `Hydrogen`, `Helium`, `Opus 5.5` + níveis `Low`, `Medium`, `High`, `XHigh`;
       - **Codex:** `GPT Astra 6.3`, `GPT Sol 6.2` + níveis de reasoning effort;
       - **Claude Code:** `Opus 5.5`, `Sonnet 5.5` + níveis de effort;
       - **OpenCode:** `providerID/modelID` obtidos dinamicamente via `sdd_models` + parâmetros de raciocínio suportados;
       - **Pi:** catálogo/config local exposto pela sessão Pi;
       - **Agent do Grok Build (antigo Cursor):** catálogo/config local exposto pelo ambiente Grok Build / Cursor.
- **Configuração interativa por papel/fase com suporte a `inherit` e aplicação em grupo:**
  - Exibir ao usuário os modelos e níveis de `reasoning` descobertos para o harness ativo, informando a fonte de descoberta (sessão, CLI/config local ou referência informativa).
  - Permitir configurar **modelo + `reasoning`** individualmente para os 6 papéis/fases (`spec`, `implementation`, `integration`, `test-authoring`, `test-execution`, `diagnostic`), em grupos (ex.: "todos os papéis de programação", "todos os papéis de teste", "todos") ou manter `inherit` em qualquer papel não alterado — antes de iniciar `spec`, marcar `in-progress` ou despachar workers.
- **Validação estrita contra o mecanismo real do harness (zero simulação):**
  - Verificar antes do despacho se o harness suporta seleção de modelo e controle de `reasoning` por chamada/perfil/subagente.
  - **Proibição absoluta:** nunca simular seleção de modelo ou esforço de raciocínio apenas inserindo instruções no texto do prompt do worker. Quando o host não suportar o parâmetro de `reasoning` (ou o modelo solicitado não existir no mecanismo real), reportar explicitamente a incompatibilidade e exigir ajuste ou confirmação de fallback antes de prosseguir.
- **Propagação no Pacote Autocontido e rastreabilidade completa:**
  - Estender o Pacote Autocontido (`work-unit` e `spec-worker`) com os metadados de modelo e esforço de raciocínio resolvidos para o papel da unidade.
  - Registrar no Plano Inicial, em `ledger.json`, em `checkpoint.md` e no Relatório Final — ao lado dos campos de modelo existentes — os 4 campos de auditoria por papel/unidade: `reasoning_origin` (`explicit` | `preference` | `default`), `reasoning_requested`, `reasoning_resolved` e `reasoning_effective` (aceitando explicitamente os literais `não suportado pelo host` ou `não informado pelo host` quando o runtime não expuser confirmação).

**Experiência**

Sem `--model-plan`, o usuário inicia o fluxo imediatamente com `inherit`, sem perguntas extras. Ao incluir `--model-plan` (ex.: `/sdd-builder-plugin:orchestrator-builder --model-plan` ou `implementar F04 --model-plan`), o orquestrador identifica o harness ativo, lista os modelos e níveis de `reasoning` disponíveis naquela sessão, coleta as escolhas por papel/grupo (mantendo `inherit` no restante), valida contra o mecanismo real do harness, apresenta o Plano Inicial consolidado com modelos + `reasoning_*` e propaga essas definições a cada `spec-worker` e `work-unit`, registrando toda a trilha na Camada 1 e no Relatório Final.

**Tratamento de erros**

- `--model-plan` informado em execução não interativa / CI / batch (sem canal de pergunta ao usuário): retornar bloqueio imediato e claro listando a sintaxe de overrides explícitos por papel (ex.: `implementation-model`, `test-model`, overrides de `spec`/`reasoning` aceitos), sem entrar em espera indefinida nem editar arquivos ou marcar `in-progress`.
- Modelo ou nível de `reasoning` escolhido incompatível com o mecanismo real do harness: interromper antes do despacho afetado, informar papel, valor solicitado, motivo e alternativas reais suportadas pelo harness, sem substituir silenciosamente por `inherit` nem simular via texto no prompt.
- Harness que suporta seleção de modelo mas não expõe parâmetro nativo de `reasoning`: informar claramente a limitação no planejamento interativo, registrar `reasoning_effective: "não suportado pelo host"` e exigir confirmação do usuário caso um nível explícito de `reasoning` tenha sido solicitado.
- Ausência de catálogo consultável na sessão e na CLI/config local: apresentar a matriz de referência do harness marcada explicitamente como informativa (sem presumir acesso da conta) e bloquear override não verificável até confirmação ou ajuste pelo usuário.

### F12. Banner em pixel art dos orquestradores SDD

**Consome**

- F06: skill e agente de coordenação multiprojeto (`solution-builder` / `sdd-solution-builder`).
- F09: skill compartilhada do pipeline contínuo `Spec + Dev` (`orchestrator-builder`).

**Capacidades**

- Exibir, na **primeira resposta do chat** de cada invocação, um banner canônico em pixel art com o texto `SDD` em letras largas à direita do robô **Retro Arcade**, com antena centralizada, orelhas laterais, olhos sólidos e sorriso.
- Usar blocos Unicode (`█ ▀ ▄ ▓`) em fonte monoespaçada; o desenho canônico confirmado é:

```text
          ▄▄
         ████
          ▀▀
          ██
    ▄▄▄▄▄▄██▄▄▄▄▄▄
  ▄████████████████▄
  ██              ██      ▄█████▄  ██████▄  ██████▄
████  ████  ████  ████    ██   ▀▀  ██   ██  ██   ██
████  ████  ████  ████    ▀█████▄  ██   ██  ██   ██
████              ████    ▄▄   ██  ██   ██  ██   ██
  ██   ▀▄▄▄▄▄▄▀   ██      ▀█████▀  ██████▀  ██████▀
  ▀████████████████▀
    ▀▀▀▀▀▀▀▀▀▀▀▀▀▀
```

- Restringir a emissão do banner a `solution-builder` e `orchestrator-builder` (incluindo quando `sdd-builder` roteia a sessão para um desses dois orquestradores).
- Manter o mesmo banner nos 5 empacotamentos físicos e nos 6 harnesses executores, sem criar 14º agente e sem exigir arquivo de imagem em runtime.
- Permitir cor ANSI opcional na spec quando o host a renderizar, sem alterar a silhueta canônica em blocos Unicode.

**Experiência**

O usuário invoca `orchestrator-builder` ou `solution-builder` e, na primeira mensagem do assistente, vê o banner em pixel art (`SDD` + robô) antes do diagnóstico, do plano ou da entrevista. Invocações posteriores na mesma sessão não repetem o banner. As demais skills SDD seguem sem banner.

## 7. Fora do escopo

**Infraestrutura externa e serviços proprietários**

- Criar um backend, servidor de licenciamento, telemetria remota ou serviço de nuvem para orquestrar agentes.
- Reimplementar o runtime interno do Antigravity CLI, Codex, Claude Code, OpenCode, Pi, Agent do Grok Build (antigo Cursor) ou Copilot CLI.
- Consultar APIs remotas proprietárias com credenciais do usuário para adivinhar permissões de conta fora das ferramentas de sessão e da configuração local documentada do harness.

**Quebra de compatibilidade com hosts existentes**

- Remover ou reescrever o schema de `agents/*.md` exigido por Claude Code/Cursor (Grok Build) ou de `copilot-agents/*.agent.md` exigido por Copilot CLI.
- Alterar o schema `1.0` canônico de `docs/prd_map_progress.json` de forma incompatível com versões anteriores.
- Simular seleção de modelo ou esforço de raciocínio (`reasoning`) apenas por instruções em texto de prompt quando o harness não oferecer suporte real.

**Novas linguagens, agentes redundantes ou publicação automática**

- Adicionar novos especialistas de linguagem além dos 7 existentes (`dotnet`, `go`, `java`, `node-angular`, `plsql`, `python`, `swift`).
- Adicionar um 14º agente dedicado (`sdd-orchestrator-builder`) ou comando `/sdd-orchestrate` no OpenCode na v1 do pipeline contínuo — o recurso permanece entregue como skill compartilhada sobre os 13 agentes existentes.
- Criar diretórios físicos de empacotamento novos específicos para Codex ou Pi — a adaptação desses harnesses ocorre via resolução/override determinístico em runtime sobre os 13 agentes canônicos e skills compartilhadas, mantendo exatamente os 5 empacotamentos físicos existentes.
- Executar o pipeline contínuo `orchestrator-builder` em `mode=solution` (orquestração multiprojeto permanece exclusiva de `solution-builder`).
- Publicação automática no npm ou em marketplaces externos sem revisão manual.
- Exibir o banner em pixel art em `prd-builder`, `spec-builder`, `feature-builder`, `sdd-builder` (quando não estiver conduzindo como `solution-builder` ou `orchestrator-builder`) ou nos especialistas de stack/teste.
- Substituir o banner canônico em blocos Unicode por imagem raster, emoji isolado ou arte ASCII como formato principal.

## 8. Grafo de dependências

### Parte 1 — Tabela de dependências

| ID | Funcionalidade | Prioridade | Dependências |
|---|---|---|---|
| F01 | Fundação do plugin multiplataforma e roadmap canônico | 1 | Nenhuma |
| F02 | Geração de PRD e roadmap de features | 1 | F01 |
| F03 | Especificação técnica por feature e modo batch | 1 | F01, F02 |
| F04 | Implementação autônoma por unidades, especialistas e ondas | 1 | F01, F03 |
| F05 | Orquestração e diagnóstico da jornada SDD | 1 | F01, F02, F03, F04 |
| F06 | Coordenação de soluções multiprojeto | 1 | F01, F02, F03, F04 |
| F07 | Adaptador de distribuição para OpenCode | 2 | F01, F04, F05, F06 |
| F08 | Compatibilidade multi-harness Antigravity e endurecimento de validação Apple/Xcode | 1 | F01, F03, F04 |
| F09 | Orquestrador de pipeline contínuo Spec + Dev em projeto único | 2 | F01, F03, F04, F05, F06, F08 |
| F10 | Adaptação e override de subagentes e ferramentas por harness executor | 1 | F01, F03, F04, F05, F06, F08, F09 |
| F11 | Planejamento interativo de modelos e esforço de raciocínio por harness (`--model-plan`) | 2 | F01, F03, F04, F05, F08, F09, F10 |
| F12 | Banner em pixel art dos orquestradores SDD | 3 | F06, F09 |

### Parte 2 — Funcionalidades de fundação

Estas funcionalidades estabelecem a infraestrutura compartilhada do plugin. Em um projeto novo elas devem ser implementadas sequencialmente antes ou junto a qualquer funcionalidade que dependa delas:

- **F01 Fundação do plugin multiplataforma e roadmap canônico** — define a estrutura de diretórios do plugin, manifests sincronizados por host, layout de agentes/espelhos, skills compartilhadas e o protocolo atômico de `docs/prd_map_progress.json`.

### Parte 3 — Ondas de execução

Funcionalidades dentro da mesma onda podem ser construídas em paralelo. Uma onda começa somente após a conclusão de todas as ondas anteriores.

**Nota:** Quando a seção "Funcionalidades de fundação" está presente, funcionalidades de fundação não podem rodar em paralelo em um projeto novo mesmo que apareçam juntas na mesma onda — elas compartilham arquivos estruturais até a base estar pronta.

- **Onda 1:** F01
- **Onda 2:** F02
- **Onda 3:** F03
- **Onda 4:** F04
- **Onda 5:** F05, F06, F08
- **Onda 6:** F07, F09
- **Onda 7:** F10, F12
- **Onda 8:** F11

### Parte 4 — Níveis de prioridade

- **1** = Essencial — o produto não cumpre seu propósito central sem ela
- **2** = Importante — agregação significativa de valor
- **3** = Desejável — melhoria incremental

### Parte 5 — Diagrama

```mermaid
graph TD
  F01["F01 Fundacao"]
  F02["F02 PRD Builder"]
  F03["F03 Spec Builder"]
  F04["F04 Feature Builder"]
  F05["F05 SDD Builder"]
  F06["F06 Solution Builder"]
  F07["F07 OpenCode Adapter"]
  F08["F08 Antigravity e Xcode"]
  F09["F09 Orchestrator Pipeline"]
  F10["F10 Harness Adapter"]
  F11["F11 Model Plan"]
  F12["F12 Pixel Art Banner"]
  F01 --> F02
  F01 --> F03
  F02 --> F03
  F01 --> F04
  F03 --> F04
  F01 --> F05
  F02 --> F05
  F03 --> F05
  F04 --> F05
  F01 --> F06
  F02 --> F06
  F03 --> F06
  F04 --> F06
  F01 --> F07
  F04 --> F07
  F05 --> F07
  F06 --> F07
  F01 --> F08
  F03 --> F08
  F04 --> F08
  F01 --> F09
  F03 --> F09
  F04 --> F09
  F05 --> F09
  F06 --> F09
  F08 --> F09
  F01 --> F10
  F03 --> F10
  F04 --> F10
  F05 --> F10
  F06 --> F10
  F08 --> F10
  F09 --> F10
  F01 --> F11
  F03 --> F11
  F04 --> F11
  F05 --> F11
  F08 --> F11
  F09 --> F11
  F10 --> F11
  F06 --> F12
  F09 --> F12
```

## 9. Critérios de aceitação

### F01. Fundação do plugin multiplataforma e roadmap canônico

- Os 3 manifests do plugin e os 4 manifests do marketplace fazem parse como JSON válido com `name`, `version`, `description` e `keywords` sincronizados.
- Todos os 13 agentes existem em `agents/sdd-*.md` e `copilot-agents/sdd-*.agent.md` com corpos idênticos e frontmatters válidos por host.
- O protocolo `progress-tracker` valida o schema `1.0`, adquire/libera `docs/prd_map_progress.lock` e grava atomicamente sem deixar locks residuais.

### F02. Geração de PRD e roadmap de features

- Gera `docs/PRD.md` com exatamente 9 seções, grafo topológico sem ciclos, ondas derivadas mecanicamente e `docs/prd_map_progress.json` sincronizado no idioma `lang`.
- Em projetos existentes, semeia capacidades detectadas como `done` com evidência em `note` e emite aviso sem criar `AGENTS.md`/`README.md` quando ausentes.

### F03. Especificação técnica por feature e modo batch

- Gera os 3 artefatos (`spec.md`, `plan.md`, `tests.md`) em `docs/<ID>-<kebab>/` no idioma do PRD com 100% dos critérios de aceite da Seção 9 rastreados em `tests.md`.
- Modo Batch rejeita mistura de ondas, respeita o teto `min(max-workers, available_host_slots)` e atualiza `specPath` uma única vez pelo orquestrador sem alterar `status`.

### F04. Implementação autônoma por unidades, especialistas e ondas

- Detecta stack por unidade, aplica `model: inherit` por padrão (e overrides válidos sem tocar no outro papel), executa em contexto limpo com reciclagem de slots e gera 1 commit por fase.
- Mantém Camada 1 fora do Git em `<git-common-dir>/sdd-runs/<run-id>/`, aciona checkpoint (≤ 30%) e rollover (≤ 20%), executa Passo 4.2 e reconcilia bundles pelo mesmo SHA antes de marcar `done`.

### F05. Orquestração e diagnóstico da jornada SDD

- Reporta progresso real a partir de `docs/prd_map_progress.json` e roteia corretamente para `prd-builder`, `spec-builder`, `feature-builder` ou `solution-builder`.

### F06. Coordenação de soluções multiprojeto

- Opera a partir de workspace neutro sem `.git`, replica apenas `docs/solutions/<solution-id>/` com hashes idênticos, bloqueia consumidores sem contrato validado e atende aos cenários de `docs/validation-solution.md`.

### F07. Adaptador de distribuição para OpenCode

- Compila (`npm run check`), passa em 100% dos testes (`npm test` em `opencode/tests/`), instala preservando JSONC e executa `sdd_dispatch` com contexto limpo, retorno limitado e locks granulares `worktree`/`repo`.

### F08. Compatibilidade multi-harness Antigravity e endurecimento de validação Apple/Xcode

- Existe empacotamento/perfis compatíveis com Antigravity para os 13 agentes do plugin sem nenhuma declaração de ferramenta Claude Code inválida no registro Antigravity (`Read`, `Glob`, `Grep`, `Write`, `Edit`, `Bash`, `Task`), verificados por teste/script determinístico.
- Os validadores existentes de Claude Code (`.claude-plugin/plugin.json` e `agents/sdd-*.md`), Cursor (`.cursor-plugin/plugin.json`), Copilot CLI (`plugin.json` e `copilot-agents/sdd-*.agent.md`) e OpenCode (`cd sdd-builder/opencode && npm run check && npm test`) continuam 100% aprovados sem regressão.
- `skills/feature-builder/references/model-selection.md` documenta a capacidade `subagentToolRegistry` / `dynamicSubagentFallback` na detecção do harness e no formato do Plano Inicial e do Relatório Final.
- `skills/spec-builder/SKILL.md`, `skills/feature-builder/SKILL.md`, `skills/feature-builder/references/parallel-execution.md` e `agents/sdd-builder.md` (+ espelhos) especificam o protocolo determinístico de fallback via `define_subagent` diante de `unknown component: tool ... not found in registry`, preservando `model: inherit`, janela limpa, limite `min(max-workers, workerSlotCap)` e registro obrigatório em **Desvios de Orquestração** — sem degradar para inline quando `define_subagent` estiver disponível.
- Quando o host não suporta `define_subagent` nem resolve os agentes pré-declarados, o contrato distingue corretamente single-project (degradação controlada com registro em Desvios) de modo solução (`blocked` com handoff, preservando isolamento obrigatório).
- `agents/sdd-swift-specialist.md`, `agents/sdd-test-specialist.md` (+ espelhos) e `skills/work-unit/SKILL.md` exigem `-derivedDataPath` idêntico e explícito entre `build`/`build-for-testing` e `test-without-building`, proibindo reaproveitamento silencioso de DerivedData distinto.
- O Passo 4.2 em `skills/feature-builder/SKILL.md` e os agentes Swift/Test incluem pré-checagem e tratamento explícito de bloqueios `LocalAuthentication Code=-4` e janelas sob shield em macOS, classificando `XCUITest` como `Soft-fail` ambiental sem mascarar casos não executados como `passed`.

### F09. Orquestrador de pipeline contínuo Spec + Dev em projeto único

- Existe a skill compartilhada `skills/orchestrator-builder/SKILL.md` (com frontmatter YAML válido e documentação de apoio) que mantém os 13 agentes sincronizados sem adicionar 14º agente e funciona nos 5 hosts (Claude Code, Cursor, Copilot CLI, OpenCode 2.2.6 e Antigravity CLI).
- O Passo 0 de `skills/orchestrator-builder/SKILL.md` impõe precedência absoluta de `solution-builder`: sonda `docs/solutions/*/solution.json`, recusa diretório neutro/`mode=solution` redirecionando para `sdd-solution-builder`, e em projeto participante com escopo local explícito alerta sobre `links` e bloqueia features consumidoras com provider externo pendente.
- O agendador DAG plano (flat scheduler) de `skills/orchestrator-builder/SKILL.md` compartilha um único pool `min(max-workers, workerSlotCap)` entre `spec-worker` e `work-unit` (com janela limpa `cleanContextParam`, reciclagem de slot e fallback `define_subagent` / `tool-registry-fallback`), priorizando fechamento de features em andamento (`verifying` > `integrating` > `dev_running` > `spec_ready` > `spec_running`).
- As barreiras do DAG preservam integralmente o Pattern Discovery: `spec(Fx)` só inicia quando todas as dependências `u ∈ deps(Fx)` estão em `done` e integradas na branch principal (com Foundation features sequenciais em greenfield/Partial Foundation), enquanto `dev(Fx)` inicia em worktree isolado imediatamente após `spec(Fx)` validar os checklists, gravar `specPath` e estabilizar o `base_commit` na branch de integração.
- A máquina de estados por feature (`queued → spec_running → spec_ready → dev_running → integrating → verifying → done | blocked`) persiste de forma retrocompatível na Camada 1 (`<git-common-dir>/sdd-runs/<run-id>/ledger.json` e `checkpoint.md`), com checkpoint em ≤ 30%, rollover em ≤ 20%, fechamento incremental e isolamento de falhas por ramo do DAG.
- `skills/progress-tracker/SKILL.md` registra `orchestrator-builder` como escritor autorizado exclusivamente no modo single-project (mantendo schema `1.0`, lock POSIX, proibição de escrita por workers e proibição de escrita em `mode=solution`), e `agents/sdd-builder.md` (+ espelhos Copilot/Antigravity) inclui roteamento sob demanda para `orchestrator-builder` somente após a checagem prioritária de solução.
- Todos os validadores multi-host (`python3 -m unittest discover -s sdd-builder/tests -v`, `python3 sdd-builder/scripts/antigravity_packaging.py --check --json` e `cd sdd-builder/opencode && npm run check && npm test`) permanecem 100% verdes reconhecendo a 7ª skill compartilhada (`orchestrator-builder` / 8 recursos no OpenCode) e preservando os 13 agentes sem regressão.

### F10. Adaptação e override de subagentes e ferramentas por harness executor

- A matriz de capacidades e detecção (`skills/feature-builder/references/model-selection.md` e referências correlatas) cobre explicitamente os **6 harnesses executores** (`Antigravity Agy CLI`, `Codex`, `Claude Code`, `OpenCode`, `Pi`, `Agent do Grok Build / antigo Cursor`), definindo `harnessToolProfile` e `readOnlyShellCapability` (`desacoplado` | `acoplado-a-write-tools` | `indisponível`), sem criar 14º agente nem diretórios físicos novos para Codex ou Pi.
- O protocolo de resolução/override de subagentes trata determinísticamente **ambos** os cenários de incompatibilidade em runtime — (a) rejeição explícita (`unknown component: tool "<Nome>" not found in registry`) e (b) ausência silenciosa de ferramentas requeridas pelo papel (ex.: worker sem `tools:` instanciado apenas com `read_file`) — acionando `define_subagent` ou override por harness sem degradar para execução inline quando o host suportar primitiva dinâmica.
- O protocolo de fallback `define_subagent` separa formalmente workers de leitura pura (`EnableWriteTools: false`: `prd-reviewer-worker`, `diagnostic-readonly-worker`) de workers de execução shell sob contrato `write_files: []` (`test-runner-worker`, `diagnostic-shell-worker`), reservando `test-author-worker` (ou `test-specialist-worker`) exclusivamente para `test-authoring` e `test-runner-worker` exclusivamente para `test-execution` (0 colisões de nomes).
- A taxonomia de **Desvios de Orquestração** (`ledger.json`, `checkpoint.md` e Relatório Final) separa formalmente `readonly-shell-elevation` de `tool-registry-fallback`, exigindo `unit_id` e `actionability` (`user-action` vs. `harness-limitation`) em todo registro.
- Quando `readOnlyShellCapability=acoplado-a-write-tools` em uma unidade com `write_files: []`, o protocolo exige auditoria pré/pós-unidade do working tree (`git status --porcelain=v1` + checksum/stat); qualquer arquivo criado, modificado ou removido durante a unidade invalida imediatamente a unidade como `failed` e bloqueia a aprovação da fase.
- `sdd-builder/scripts/antigravity_packaging.py` implementa `--check-installed [dest_dir]`, `--install [dest_dir]` (`sync` + `check` + `export` atômico) e `--export-bundle --force` atômico via staging temporário + pós-validação antes da troca (preservando o destino anterior em caso de falha), com testes automatizados cobrindo sucesso e falha.
- Todos os exemplos de `requeue_opportunity` usam o comando executável completo (`python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force`), e todos os 5 empacotamentos físicos existentes (Claude Code, Cursor/Grok Build, Copilot CLI, OpenCode 2.2.6, Antigravity CLI) permanecem 100% verdes nos validadores automatizados (`unittest`, `--check --json` e `opencode` `npm run check && npm test`) com exatamente 13 agentes sincronizados.

### F11. Planejamento interativo de modelos e esforço de raciocínio por harness (`--model-plan`)

- Sem a flag `--model-plan`, `orchestrator-builder`, `feature-builder`, `spec-builder` e `sdd-builder` preservam 100% do comportamento padrão atual (`implementation-model=inherit`, `test-model=inherit`, sem perguntas obrigatórias nem bloqueio).
- Com `--model-plan` em sessão interativa, o orquestrador detecta o harness ativo entre os 6 harnesses (`Antigravity Agy CLI`, `Codex`, `Claude Code`, `OpenCode`, `Pi`, `Agent do Grok Build / antigo Cursor`), consulta o catálogo de modelos e níveis de `reasoning` estritamente na ordem (1) schema/enum das ferramentas da sessão → (2) CLI/config local documentada → (3) matriz de referência por família de modelos marcada como informativa (sem presumir acesso da conta sem verificação).
- O fluxo interativo lista modelos e níveis de `reasoning` disponíveis no harness e permite configurar modelo + `reasoning` por papel/fase (`spec`, `implementation`, `integration`, `test-authoring`, `test-execution`, `diagnostic`), em grupo ou mantendo `inherit` nos papéis não alterados, antes de iniciar `spec`, alterar arquivos ou marcar `in-progress`.
- Toda escolha é validada contra o mecanismo real do harness: quando um modelo ou nível de `reasoning` é incompatível, o fluxo bloqueia o despacho afetado informando motivo e alternativas reais, nunca simulando seleção nem esforço de raciocínio apenas no texto do prompt.
- Com `--model-plan` em execução não interativa / CI / batch, o fluxo retorna bloqueio explícito e imediato listando como passar overrides explícitos por papel, sem espera indefinida e sem mutar arquivos nem roadmap.
- O Pacote Autocontido (`work-unit` e `spec-worker`) propaga modelo + `reasoning` resolvidos por papel, e o Plano Inicial, `ledger.json`, `checkpoint.md` e Relatório Final registram os campos `reasoning_origin`, `reasoning_requested`, `reasoning_resolved` e `reasoning_effective` (incluindo `não suportado pelo host` ou `não informado pelo host` quando aplicável) ao lado dos campos de modelo.

### F12. Banner em pixel art dos orquestradores SDD

- A primeira resposta do chat de `orchestrator-builder` contém o banner canônico em blocos Unicode com o ícone robótico e o texto `SDD`, idêntico ao desenho da Seção 6.
- A primeira resposta do chat de `solution-builder` contém o mesmo banner canônico.
- `prd-builder`, `spec-builder`, `feature-builder`, `sdd-builder` (sem roteamento ativo para os dois orquestradores) e os especialistas não incluem o banner.
- O banner permanece legível em fonte monoespaçada nos 5 empacotamentos físicos, sem 14º agente e sem arquivo de imagem obrigatório em runtime.
- Respostas subsequentes da mesma invocação não repetem o banner.

### Integração entre funcionalidades

- **F01 → F02:** `prd-builder` gera e grava `docs/prd_map_progress.json` respeitando integralmente o schema `1.0` e o protocolo de lock atômico de `progress-tracker`.
- **F01/F02 → F03:** `spec-builder` lê `lang`, `status` e o grafo de ondas do PRD/roadmap para gerar os 3 artefatos no idioma correto e atualizar exclusivamente `specPath`.
- **F01/F03 → F04:** `feature-builder` consome `spec.md`, `plan.md` e `tests.md` via `specPath`, verifica dependências e transita `status` (`in-progress` → `done`) sob o protocolo single-writer de F01.
- **F01/F02/F03/F04 → F05:** `sdd-builder` diagnostica o estado real no roadmap e delega corretamente a cada etapa mantendo consistência de artefatos.
- **F01/F02/F03/F04 → F06:** `solution-builder` compõe PRDs incrementais, specs por contrato revisado e execução `work-unit` sobre múltiplos projetos aplicando mutações propostas no roadmap local sob lock.
- **F01/F04/F05/F06 → F07:** `opencode-sdd-builder` empacota os 13 agentes canônicos e skills compartilhadas aplicando o contrato de retorno limitado, locks granulares e herança de modelos no OpenCode 2.2.6.
- **F01/F03/F04 → F08:** a camada Antigravity, o fallback `define_subagent` e as regras Apple/Xcode integram-se aos 13 agentes/espelhos (F01), ao Batch Mode do `spec-builder` (F03) e à matriz de capacidades, `work-unit`, Passo 4.2 e especialistas Swift/Test do `feature-builder` (F04) sem quebrar Claude Code, Cursor, Copilot CLI ou OpenCode.
- **F01/F03/F04/F05/F06/F08 → F09:** a skill `orchestrator-builder` integra-se ao roteamento de `sdd-builder` (F05), respeita precedência absoluta de `solution-builder` (F06), compõe sem duplicação os contratos de `spec-builder` (F03), `feature-builder`/`work-unit`/`wave-execution` (F04) e fallback `define_subagent` (F08), usa o protocolo single-writer de `progress-tracker` (F01) e mantém os 13 agentes e as 7 skills 100% verdes nos 5 hosts (incluindo OpenCode e Antigravity).
- **F01/F03/F04/F05/F06/F08/F09 → F10:** a adaptação/override de subagentes e ferramentas para os 6 harnesses integra-se aos 13 agentes e skills compartilhadas (F01), ao `spec-worker` do `spec-builder` (F03), à matriz de capacidades, `work-unit` e Camada 1 do `feature-builder` (F04), ao roteamento `sdd-builder` (F05), à regra de isolamento de `solution-builder` (F06), ao empacotamento atômico e fallback `define_subagent` de `antigravity_packaging.py` (F08) e ao pool unificado de `orchestrator-builder` (F09), mantendo 100% dos validadores dos 5 empacotamentos físicos verdes.
- **F01/F03/F04/F05/F08/F09/F10 → F11:** a flag `--model-plan` consome a detecção dos 6 harnesses e o perfil de override de F10, integra-se ao roteamento `sdd-builder` (F05), a `spec-builder`/`spec-worker` (F03), a `feature-builder`/`model-selection.md`/`work-unit` (F04), ao empacotamento validado de F01/F08 e ao pipeline contínuo `orchestrator-builder` (F09), propagando modelo + `reasoning` por papel e persistindo `reasoning_origin`/`reasoning_requested`/`reasoning_resolved`/`reasoning_effective` no Plano Inicial, `ledger.json`, `checkpoint.md` e Relatório Final sem afetar execuções sem a flag.
- **F06/F09 → F12:** o banner canônico em pixel art é emitido somente na primeira resposta do chat de `solution-builder` (F06) e `orchestrator-builder` (F09), inclusive quando `sdd-builder` roteia para um desses orquestradores, sem alterar o pipeline contínuo nem a coordenação multiprojeto.
