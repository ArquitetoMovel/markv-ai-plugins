# Plano de execução e modelos por harness

Contrato canônico da política de modelos na implementação. Aplique depois de carregar
spec/plano/testes, conferir dependências e identificar as stacks, antes de marcar
`in-progress`, escrever código/testes ou despachar workers de implementação.

## 1. Herança como padrão

`implementation-model=inherit`, `test-model=inherit` e `reasoning=inherit` são os padrões documentados.
A flag `--model-plan` é **estritamente opt-in** (desativada por padrão). Sem a flag,
respeite overrides e preferências e valide as escolhas conforme a Seção 6.4. Se forem
compatíveis, apresente o plano e prossiga sem seletor, perguntas obrigatórias ou bloqueio.
Uma incompatibilidade sem fallback autorizado bloqueia o despacho afetado mesmo sem a flag.
O mesmo modelo pode atender a todos os papéis.

Os perfis usam `model: inherit` quando o formato aceita esse campo; nos demais, a herança
é implícita. A resolução segue a semântica do host, inclusive em contextos aninhados;
`inherit` não fixa um ID nem garante o modelo da sessão principal em toda a árvore.
Nenhum especialista fixa provedor ou família de modelo. Não selecione automaticamente
um modelo mais leve para testes sem política aceita: autoria, diagnóstico e validação podem exigir tanta
capacidade quanto implementação. Separar papéis e contextos continua útil com um só LLM.

Respeite as restrições obrigatórias do ambiente e resolva modelo e `reasoning`
independentemente para cada papel (Seção 6.1). A precedência é papel individual >
grupo específico > global > escolha interativa confirmada > preferência aceita > `inherit`.

Registre a origem por papel como `explicit`, `preference` ou `default`, tanto para modelo
(`model_origin`) quanto para esforço de raciocínio (`reasoning_origin`). Aplicar o padrão
não é registrar aceite explícito do usuário. Preserve preferências e fallbacks válidos
na retomada e nos pacotes de despacho; não repita perguntas já resolvidas. Uma nova
escolha explícita substitui a preferência anterior apenas no campo e escopo indicados. Nenhum override de papel
nem `--model-plan` altera o modelo ou o esforço de raciocínio do orquestrador principal.

## 2. Identificar harness e capacidades

Detecte o ambiente pela identificação da sessão, metadados das ferramentas e configuração
local relevante. O modelo da conversa e a presença de `.claude/`, `.cursor/` ou `.codex/`
no repositório não comprovam qual harness está ativo.

Registre harness, fonte da identificação, delegação, concorrência, profundidade, seleção
nativa por chamada/perfil/sessão e as oito capacidades operacionais obrigatórias abaixo:

| Capacidade | O que detectar e registrar |
| --- | --- |
| `cleanContextParam` | Parâmetro ou primitiva exata que cria worker com histórico zerado sem bifurcar a conversa pai (ex.: `fork_turns=none` em hosts com threads bifurcáveis, `fork` omitido em hosts de swarm/subagentes, `sdd_dispatch` no OpenCode). Se o host herdar histórico por padrão sem forma de desativar, registre `não suportado` e acione registro obrigatório em **Desvios de Orquestração**. |
| `workerSlotCap` | Distinção entre slots totais do host e slots disponíveis para workers (ex.: `4 totais = 1 orquestrador + 3 workers`). `max-workers` efetivo é sempre `min(max-workers, workerSlotCap)`. |
| `contextTelemetry` | Se o host expõe `%` de contexto livre (`exposto`) ou se os gatilhos de checkpoint (≤30%) e rollover (≤20%) usarão heurística de fallback por turnos/unidades (`heurística`). |
| `sessionRollover` | Se o host suporta continuação limpa em uma nova sessão de orquestrador a partir de `<git-common-dir>/sdd-runs/<run-id>/checkpoint.md` (`nativo` ou `handoff manual`). |
| `subagentToolRegistry` | Resultado da detecção de compatibilidade dos agentes pré-declarados do plugin com o registro e carregamento de ferramentas do host. Valores permitidos: `nativo-compatível`, `incompatível-claude-tools`, `silent-tool-starvation`, `não-aplicável`. A ocorrência do erro `unknown component: tool "<Nome>" not found in registry` ao invocar um agente pré-declarado classifica imediatamente o registro como `incompatível-claude-tools` (**Modo A** — rejeição explícita). Quando um agente pré-declarado é instanciado sem erro de registro, porém sem as ferramentas mínimas exigidas pelo papel (por exemplo, perfil sem `tools:` carregado apenas com `read_file`, sem `write_file`/`edit_file`/`run_command`), classifique imediatamente como `silent-tool-starvation` (**Modo B** — ausência silenciosa). |
| `dynamicSubagentFallback` | Disponibilidade de definição dinâmica de subagentes no host para contornar incompatibilidade de registro de ferramentas sem degradar para execução inline. Valores permitidos: `disponível (define_subagent)`, `disponível (<primitiva>)`, `indisponível`. |
| `harnessToolProfile` | Perfil unificado de ferramentas e delegação mapeado para o harness executor ativo entre os 6 harnesses suportados. Valores permitidos: `antigravity-agy-cli`, `codex-native`, `claude-code-native`, `opencode-adapter`, `pi-native`, `grok-build-cursor-native`. |
| `readOnlyShellCapability` | Indica se subagentes do harness conseguem executar comandos shell sem habilitar ferramentas de escrita (`EnableWriteTools: false`). Valores permitidos: `desacoplado`, `acoplado-a-write-tools`, `indisponível`. Quando `acoplado-a-write-tools`, unidades com `write_files: []` que exigem shell (`test-runner-worker`, `diagnostic-shell-worker`) só podem elevar `EnableWriteTools: true` sob auditoria pré/pós-unidade do working tree (`git status --porcelain=v1` + checksum/stat) e registro obrigatório de `readonly-shell-elevation` (`actionability: harness-limitation`). |

### Matriz unificada de detecção e perfil de ferramentas (6 harnesses executores)

A adaptação em runtime cobre os **6 harnesses executores** abaixo operando sobre os **5 empacotamentos físicos existentes** (Claude Code, Agent do Grok Build / Cursor, GitHub Copilot CLI, OpenCode 2.2.6 e Antigravity CLI) e exatamente os **13 agentes sincronizados**, sem criar um 14º agente nem diretórios físicos novos para Codex ou Pi:

| Harness Executor | Empacotamento Físico Utilizado | Perfil de Ferramentas e Subagentes (`harnessToolProfile`) | `readOnlyShellCapability` Padrão | Estratégia de Resolução / Override em Runtime |
| --- | --- | --- | --- | --- |
| **Antigravity Agy CLI** | `.antigravity-plugin/plugin.json` + `antigravity-agents/` (bundle exportado) | `antigravity-agy-cli` (`read_file`, `write_file`, `edit_file`, `run_command`, `define_subagent` / `invoke_subagent`) | `acoplado-a-write-tools` (ou `desacoplado` se versão futura expuser shell read-only sem `EnableWriteTools`) | Detectar Modo A (erro de registro Claude tools) e Modo B (`silent-tool-starvation` em agentes sem `tools:`); acionar `define_subagent` com worker específico do papel; aplicar auditoria pré/pós-unidade e registrar `readonly-shell-elevation` em workers shell `write_files: []`. |
| **Codex** | Fontes canônicas (`agents/` + `skills/`) — sem diretório físico dedicado | `codex-native` (ferramentas nativas de leitura/edição/shell e delegação de subagentes da sessão) | `desacoplado` (ou detectar via sandbox/flags da sessão; fallback para `acoplado-a-write-tools` se escrita e shell forem acoplados) | Resolver papéis diretamente sobre as skills compartilhadas e primitivas nativas de subagente da sessão; se houver restrição de ferramentas no papel, aplicar override por chamada/sessão sem degradar para inline. |
| **Claude Code** | `.claude-plugin/plugin.json` + `agents/` + `skills/` | `claude-code-native` (`Read`, `Glob`, `Grep`, `Write`, `Edit`, `Bash`, `Task`) | `desacoplado` (ferramentas granulares por agente; `Bash` separável de `Write`/`Edit`) | Usar diretamente os 13 agentes canônicos em `agents/sdd-*.md` via `Task`; nenhuma tradução necessária no fluxo padrão. |
| **OpenCode (2.2.6)** | Pacote `sdd-builder/opencode/` (`opencode-sdd-builder`) | `opencode-adapter` (`sdd_dispatch`, `sdd_models` e perfis gerados em `dist/` a partir de `agents/` + `skills/`) | `desacoplado` (permissões por perfil/sessão geradas pelo adaptador TypeScript) | Usar `sdd_dispatch` (contexto limpo, retorno limitado, 3 slots globais e locks Git granulares) conforme skill `sdd-opencode`. |
| **Pi** | Fontes canônicas (`agents/` + `skills/`) — sem diretório físico dedicado | `pi-native` (ferramentas nativas expostas pela sessão Pi e delegação equivalente) | Detectar em runtime (`desacoplado` \| `acoplado-a-write-tools` \| `indisponível` conforme schema da sessão Pi) | Mapear papéis em runtime usando o schema real exposto pela sessão Pi; diante de Modo A/Modo B, aplicar override dinâmico se disponível ou fallback controlado (single-project) / `blocked` (`mode=solution`). |
| **Agent do Grok Build (antigo Cursor)** | `plugin.json` da raiz + `agents/` + `skills/` | `grok-build-cursor-native` (ferramentas e subagentes nativos do ambiente Grok Build / Cursor) | `desacoplado` (ou `acoplado-a-write-tools` conforme política da sessão) | Consumir os 13 agentes canônicos em `agents/sdd-*.md` (`Read`, `Write`, `Edit`, `Glob`, `Grep`, `Bash`, `Task`) via mecanismo nativo de subagentes; se o spawn falhar com `would start with zero tools` / `bash, edit, view`, classificar `tool-registry-fallback` e despachar worker nativo da sessão. |

> **Nota sobre GitHub Copilot CLI:** o empacotamento Copilot (`.plugin/plugin.json` + `copilot-agents/sdd-*.agent.md`) permanece integralmente preservado e sincronizado com os 13 agentes canônicos, sem regressão nos validadores multi-host. O Copilot CLI lê `.plugin/plugin.json` antes do `plugin.json` da raiz.

> **Nota sobre Agent do Grok Build:** o loader lê `plugin.json` da raiz primeiro. Esse manifesto declara `"agents": "agents/"`, para os especialistas subirem com tools Claude mapeáveis. A recusa `Agent refused to start` / `would start with zero tools` com lista `bash, edit, view` indica plugin anterior a 2.0.1 ou cache antigo: registre `tool-registry-fallback`, despache worker nativo (`generalPurpose` / Task) e use `requeue_opportunity` `grok plugin update sdd-builder-plugin`.

Use o schema real da ferramenta e confira se um override exige contexto novo ou parâmetro
específico. Não invente chamadas universais.

Com `--model-plan`, siga a descoberta da Seção 6.2. Sem a flag, consulte o catálogo
apenas para resolver overrides, preferências, restrições ou um pedido de opções.
A falta de catálogo ou de identificação precisa do host, por si só, não bloqueia
a herança nativa já suportada. Se faltar capacidade indispensável ao
despacho, informe essa limitação e aplique os fallbacks de execução do fluxo; no modo
solução, preserve a obrigação de contexto isolado.

Na descoberta, siga a ordem sessão → CLI/configuração local documentada sem credenciais →
matriz informativa da Seção 6.2. Consulte a documentação oficial apenas para esclarecer
nomes e mecanismos. Ela não substitui uma fonte de descoberta nem comprova acesso da conta.

Resolva nome de apresentação → valor aceito pelo mecanismo real do host. Um alias por
chamada e um ID completo no perfil podem ter regras distintas. Não copie IDs entre
harnesses nem substitua uma versão solicitada por alias móvel sem autorização.
Sem catálogo consultável, use outra fonte verificável do host; se a escolha explícita
continuar não verificável, devolva essa incompatibilidade. Não execute trabalho para
sondar disponibilidade nem substitua a escolha pelo padrão.

## 3. Apresentar o plano e continuar

Prepare um plano concreto e curto a partir de `plan.md`, sem o reescrever. Mostre:

- Feature(s), fases, unidades, especialistas e dependências.
- Paralelismo elegível, integrações exclusivas, validações de cada fase e uso de worktrees (quando em modo onda/multi-feature).
- Harness, `harnessToolProfile`, `readOnlyShellCapability`, modo efetivo, `workerSlotCap` (slots totais vs. slots de worker), `cleanContextParam`, `contextTelemetry`, `sessionRollover`, `subagentToolRegistry`, `dynamicSubagentFallback` e limitações relevantes (obrigatórios no Plano Inicial e no Relatório Final).
- Modelo, esforço de raciocínio (`reasoning`) e origem por papel/grupo. `implementation-model`
  e `implementation-reasoning` cobrem o grupo de programação (`implementation` e `integration`,
  além de `spec` somente no pipeline contínuo do `orchestrator-builder`, por campo sem override individual);
  `test-model` e `test-reasoning` cobrem o grupo de testes (`test-authoring`, `test-execution` e
  `diagnostic`), inclusive retries e verificação final. Overrides individuais por papel
  (`spec`, `implementation`, `integration`, `test-authoring`, `test-execution`, `diagnostic`)
  têm precedência sobre grupos. Nenhum deles troca o modelo ou o esforço de raciocínio do orquestrador.
- Estado da flag `--model-plan` (`ativado` com `discovery_source`, ou `desativado`)
  e os campos de auditoria por papel/grupo: `model_origin`, `model_requested`, `model_resolved`,
  `model_effective` (ou `não informado pelo host`) ao lado de `reasoning_origin`,
  `reasoning_requested`, `reasoning_resolved` e `reasoning_effective` (aceitando
  `não suportado pelo host` quando o host não expuser controle nativo de `reasoning`, ou
  `não informado pelo host` quando o host não reportar o nível efetivamente aplicado).

Exemplo sem preferência de modelos (sem `--model-plan`):

```text
Plano de implementação: F03
Harness: <harness detectado> | Perfil: harnessToolProfile=<antigravity-agy-cli|codex-native|claude-code-native|opencode-adapter|pi-native|grok-build-cursor-native> | Shell somente leitura: readOnlyShellCapability=<desacoplado|acoplado-a-write-tools|indisponível>
Planejamento interativo (--model-plan): desativado (padrão inherit)
Execução: parallel | Slots: 4 totais (1 orquestrador + 3 workers) | Máximo de workers: 3
Isolamento: cleanContextParam=<parâmetro detectado> | Telemetria: <exposto/heurística> | Rollover: <nativo/handoff manual>
Registro de ferramentas: subagentToolRegistry=<nativo-compatível|incompatível-claude-tools|silent-tool-starvation|não-aplicável> | Fallback dinâmico: dynamicSubagentFallback=<disponível (define_subagent)|indisponível>
Fase 1: contratos e registros (unidade exclusiva de integration), em sequência.
Fase 2: implementação e autoria de testes independentes (slots reciclados por unidade); execução após convergência.
Fase 3: integração, suíte completa e critérios de aceite.
Programação: modelo=inherit (model_origin=default, model_requested=inherit, model_resolved=inherit, model_effective=não informado pelo host) | reasoning=inherit (reasoning_origin=default, reasoning_requested=inherit, reasoning_resolved=inherit, reasoning_effective=não informado pelo host|não suportado pelo host).
Testes: modelo=inherit (model_origin=default, model_requested=inherit, model_resolved=inherit, model_effective=não informado pelo host) | reasoning=inherit (reasoning_origin=default, reasoning_requested=inherit, reasoning_resolved=inherit, reasoning_effective=não informado pelo host|não suportado pelo host).
Vou iniciar com a herança do host. Overrides por papel/grupo e --model-plan são opcionais.
```

Somente com `--model-plan`, abra o seletor em sessão interativa (Seção 6.3) ou retorne
`MP001` imediatamente em execução não interativa, inclusive batch/CI (Seção 6.5).
Sem a flag, apresente o plano e prossiga sem confirmação quando as escolhas forem válidas,
inclusive em batch/CI. Não exija a configuração de outros papéis.

Fora do seletor, pergunte somente para resolver uma escolha explícita ou preferência incompatível,
instruções contraditórias ou uma restrição aplicável que nenhuma alternativa atenda,
quando não houver fallback previamente autorizado. Pare o despacho afetado até resolver;
preserve as barreiras de dependência antes de iniciar a implementação. Sem interação,
retorne erro/bloqueio claro com papel, motivo e alternativas reais, sem espera indefinida.
Enquanto houver essa incompatibilidade no plano inicial, prepare apenas leituras e
decomposição; não altere arquivos, despache implementação ou marque `in-progress`.

Silêncio, timeout ou opção preselecionada não autorizam substituir uma escolha explícita.
Isso não impede aplicar `inherit` a um campo sem escolha aplicável, conforme o padrão acima.

## 4. Aplicar a política sem alterar o ambiente global

- Aplique o modelo e o esforço de raciocínio (`reasoning`) resolvidos em cada worker pelo mecanismo
  nativo do harness, inclusive retries, integração e correções finais. Prefira override por chamada
  quando suportado.
- Se a seleção depender de perfil, use um perfil existente que preserve contrato,
  ferramentas e escopo do worker. Não reescreva perfis compartilhados, plugin instalado
  ou configuração global. Não troque o orquestrador para simular seleção por worker.
- `inherit` usa o mecanismo de herança do host, sem enviar um ID literal inválido.
  O nome do agente ou o texto do prompt não comprova seleção de LLM nem controle de esforço de raciocínio.
  É **terminantemente proibido** simular troca de modelo ou nível de `reasoning` escrevendo
  instruções textuais no prompt do worker (por exemplo, *"pense em nível XHigh"* ou *"atue como modelo X"*).
- Sem seleção por worker, informe a herança efetiva e prossiga se não houver preferência
  incompatível. Quando o host não suportar controle nativo de `reasoning` por chamada/perfil,
  registre `reasoning_effective: "não suportado pelo host"` e não simule `reasoning` via texto.
  Em single-project, use inline/sequencial quando necessário e permitido;
  em solução, mantenha o isolamento obrigatório. Só ofereça ajuste manual quando uma
  escolha explícita exigir essa intervenção.
- Modelo ou nível de `reasoning` escolhido indisponível, ou substituição imposta pelo host que
  contrarie uma preferência/restrição, exige alternativa aceita, salvo fallback já autorizado para
  aquele papel. Pare novos despachos afetados, aguarde/encerre workers, preserve diffs
  e resolva a incompatibilidade. Nunca substitua um override incompatível por `inherit` em silêncio.
  A resolução normal de `inherit`, dentro das restrições, é parte do padrão e não exige nova confirmação.
- Falha de teste não autoriza aumentar o modelo ou o nível de `reasoning` automaticamente.
  Trocar worker, modelo ou `reasoning` não reinicia o orçamento de retries.

No relatório e nos retornos, diferencie origem, valor **solicitado** (override/preferência
ou `inherit` padrão), **resolvido** e **efetivo** informado pelo host tanto para modelo
(`model_origin`, `model_requested`, `model_resolved`, `model_effective`) quanto para esforço de
raciocínio (`reasoning_origin`, `reasoning_requested`, `reasoning_resolved`, `reasoning_effective`).
Se o efetivo não for exposto, escreva `não informado pelo host`; quando o harness não oferecer
controle nativo de `reasoning`, escreva `não suportado pelo host` em `reasoning_effective`.
Não deduza aplicação nem anuncie economia.

## 5. Otimização opcional

Ofereça opções quando o usuário pedir. Use o catálogo atual e justificativas verificáveis,
sem dupla de modelos recomendada universalmente nem promessa de economia por papel.
Roteamento automático entre modelos exige política previamente aceita no escopo, com
modelos/provedores permitidos, limites de custo e fallbacks definidos. Sem essa política,
mantenha herança e overrides. Otimizações devem ser avaliadas em tarefas representativas,
comparando qualidade, defeitos detectados, custo total, tempo, retries e intervenção
humana; a aprovação de testes gerados pelo próprio fluxo não basta como evidência.

## 6. Planejamento interativo de modelos e esforço de raciocínio (`--model-plan`)

Este contrato define a flag estritamente **opt-in** `--model-plan` e o sistema unificado de
descoberta dinâmica, seleção interativa, validação real e auditoria de modelo e esforço de
raciocínio (`reasoning`) por papel/fase nos **6 harnesses executores** (`Antigravity Agy CLI`,
`Codex`, `Claude Code`, `OpenCode 2.2.6`, `Pi` e `Agent do Grok Build / antigo Cursor`).
É consumido de forma uniforme por `sdd-builder`, `spec-builder`, `feature-builder` e
`orchestrator-builder`.

### 6.1 Sintaxe opt-in (`--model-plan`), overrides explícitos e precedência

- **`--model-plan` (padrão: desativado):** ativa o planejamento interativo de modelos e níveis
  de `reasoning` **antes** de iniciar `spec`, criar/editar arquivos ou marcar `in-progress`.
- **Sem `--model-plan`:** não abra o seletor nem emita `MP001`. Valide overrides e
  preferências mesmo em CI (`MP002`–`MP005`). Na ausência de escolhas, prossiga com
  `implementation-model=inherit`, `test-model=inherit` e `reasoning=inherit`, sem perguntas ou bloqueio.

#### Overrides explícitos por papel individual e por grupo (alternativa não interativa / CI / batch)

| Escopo | Chave de Modelo | Chave de `reasoning` | Papéis Cobertos |
| --- | --- | --- | --- |
| **Individual** | `spec-model=inherit\|<ID>` | `spec-reasoning=inherit\|<nível>` | `spec` (`spec-worker`) |
| **Individual** | `implementation-model=inherit\|<ID>` | `implementation-reasoning=inherit\|<nível>` | `implementation` (as mesmas chaves também configuram o grupo de programação) |
| **Individual** | `integration-model=inherit\|<ID>` | `integration-reasoning=inherit\|<nível>` | `integration` |
| **Individual** | `test-authoring-model=inherit\|<ID>` | `test-authoring-reasoning=inherit\|<nível>` | `test-authoring` |
| **Individual** | `test-execution-model=inherit\|<ID>` | `test-execution-reasoning=inherit\|<nível>` | `test-execution` |
| **Individual** | `diagnostic-model=inherit\|<ID>` | `diagnostic-reasoning=inherit\|<nível>` | `diagnostic` |
| **Grupo — Programação** | `implementation-model=inherit\|<ID>` | `implementation-reasoning=inherit\|<nível>` | `implementation` e `integration`, além de `spec` somente no pipeline contínuo do `orchestrator-builder`, por campo sem override individual |
| **Grupo — Testes** | `test-model=inherit\|<ID>` | `test-reasoning=inherit\|<nível>` | `test-authoring`, `test-execution`, `diagnostic` |
| **Grupo — Todos** | `all-models=inherit\|<ID>` (ou atalho `todos` no prompt interativo) | `reasoning=inherit\|<nível>` | Todos os 6 papéis canônicos sem override mais específico |

**Precedência determinística por papel** — resolva modelo e `reasoning` independentemente.
Para cada campo, use o primeiro valor aplicável, inclusive `inherit` explícito.

1. Override explícito do **papel individual** na invocação atual (ex.: `spec-model`, `spec-reasoning`, `integration-model`, `integration-reasoning`, `test-authoring-model`, `test-authoring-reasoning`, `test-execution-model`, `test-execution-reasoning`, `diagnostic-model`, `diagnostic-reasoning`) → `origin: "explicit"`.
2. Override explícito de **grupo específico** (`implementation-model`, `test-model`, `implementation-reasoning`, `test-reasoning`) → `origin: "explicit"`.
3. Override **global** (`all-models`, `reasoning`) → `origin: "explicit"`.
4. Escolha confirmada no **fluxo interativo `--model-plan`** da execução atual → `origin: "explicit"`.
5. **Preferência já aceita** no escopo da execução/projeto/solução → `origin: "preference"`.
6. Padrão **`inherit`** para cada campo sem escolha aplicável → `origin: "default"`.

**Invariantes de escopo e isolamento:**
- Um override altera **exclusivamente** o campo e os papéis de seu escopo. Por exemplo, `integration-model` não impede `integration` de receber `implementation-reasoning`. Papéis sem escolha aplicável permanecem em `inherit` (`model_origin: "default"`, `reasoning_origin: "default"`).
- Nenhum override por papel/grupo nem a flag `--model-plan` **jamais altera o modelo ou o esforço de raciocínio (`reasoning`) do orquestrador principal**.
- Quando `--model-plan` é combinado com overrides explícitos em sessão interativa, os overrides informados são exibidos pré-preenchidos para revisão ou complementação; em execução não interativa, a presença de `--model-plan` ainda exige o bloqueio imediato `MP001` (Seção 6.5) porque a flag solicita interação com o usuário.

### 6.2 Descoberta dinâmica de catálogo e `reasoning` (ordem estrita 1 → 2 → 3)

Com `--model-plan` ativo, o orquestrador identifica primeiro o harness executor ativo entre os
**6 harnesses executores** usando a detecção e o `harnessToolProfile` da Seção 2, e então
consulta os modelos e níveis de `reasoning` **estritamente nesta ordem**:

1. **Nível 1 — Schema/enum e capacidades expostas pelas ferramentas da sessão ativa (`discovery_source: "session"`):**
   - Inspecionar enums, parâmetros e metadados de modelo e `reasoning` expostos pelas ferramentas de subagente ou sessão disponíveis no runtime ativo (ex.: parâmetro `model`, parâmetro de `reasoning`/`effort`/`variant` no schema real das ferramentas da sessão).
2. **Nível 2 — Comando/CLI ou configuração local documentada do harness instalado (`discovery_source: "cli-local-config"`):**
   - Executar comandos de consulta locais documentados ou ler apenas a configuração/perfis locais relevantes do harness instalado — por exemplo, a ferramenta local `sdd_models` (`ctx.model.list()` e `ctx.model.default()`) no OpenCode 2.2.6 ou arquivos de perfil/configuração locais documentados do harness.
   - **Proibição absoluta de exposição de credenciais:** nunca ler, imprimir ou expor credenciais, tokens, segredos ou chaves de API, e nunca consultar APIs remotas proprietárias fora das ferramentas e da configuração local documentada do harness.
3. **Nível 3 — Matriz de referência por família de modelos do harness (`discovery_source: "informative-reference"`):**
   - Usada exclusivamente como **fallback informativo** quando os Níveis 1 e 2 não retornarem catálogo consultável.
   - Deve ser apresentada com o rótulo explícito **"referência informativa (acesso da conta não verificado)"**, **nunca presumindo acesso da conta do usuário sem verificação**.

#### Matriz de referência informativa por harness (6 harnesses executores)

> **Aviso obrigatório de fallback (Nível 3):** esta tabela é **exclusivamente informativa** e não comprova nem presume acesso da conta do usuário. Utilize-a apenas quando os Níveis 1 e 2 não fornecerem catálogo consultável.

| Harness Executor | `harnessToolProfile` | Famílias de Modelos de Referência (Informativa) | Níveis / Parâmetros de `reasoning` de Referência | Fonte Primária Esperada (Níveis 1–2) |
| --- | --- | --- | --- | --- |
| **Antigravity Agy CLI** | `antigravity-agy-cli` | `Gemini 4 Neon`, `Hydrogen`, `Helium`, `Opus 5.5` | `Low`, `Medium`, `High`, `XHigh` | Schema/enum das ferramentas da sessão (`define_subagent` / `invoke_subagent` / catálogo da CLI local) |
| **Codex** | `codex-native` | `GPT Astra 6.3`, `GPT Sol 6.2` | `reasoning` effort (`low`, `medium`, `high`, `xhigh` conforme catálogo da sessão) | Schema/enum das ferramentas da sessão e configuração local documentada do Codex (sem credenciais) |
| **Claude Code** | `claude-code-native` | `Opus 5.5`, `Sonnet 5.5` | Níveis de effort / thinking expostos pelo harness | Schema da ferramenta `Task`/subagentes e configuração local documentada do Claude Code |
| **OpenCode (2.2.6)** | `opencode-adapter` | `providerID/modelID` obtidos dinamicamente via `sdd_models` | `sdd_dispatch` aceita `model` e não expõe `reasoning` nem `variant`. Nível explícito diferente de `inherit` aciona `MP004`. | Schema de `sdd_dispatch` e ferramenta local `sdd_models` (`ctx.model.list()` e `ctx.model.default()`) |
| **Pi** | `pi-native` | Catálogo dinâmico e famílias de modelos expostas pela sessão Pi | Níveis de `reasoning` expostos dinamicamente pela sessão Pi | Schema das ferramentas da sessão e configuração local documentada do Pi |
| **Agent do Grok Build (antigo Cursor)** | `grok-build-cursor-native` | Catálogo de modelos e famílias expostas pelo ambiente Grok Build / Cursor | Níveis de `reasoning` / thinking expostos pelo ambiente Grok Build / Cursor | Schema de subagentes da sessão e configuração local documentada do Grok Build / Cursor |

### 6.3 Fluxo interativo por papel/fase, grupos e `inherit` (barreira pré-mutação)

Em sessão interativa com `--model-plan`, o fluxo ocorre **obrigatoriamente antes** de iniciar
`spec`, criar ou editar arquivos do repositório ou marcar `in-progress` em `docs/prd_map_progress.json`:

1. **Apresentação do catálogo e da fonte de descoberta:** exibir o harness detectado (`harness` + `harnessToolProfile`), a fonte de descoberta (`session` | `cli-local-config` | `informative-reference`), a lista de modelos e níveis de `reasoning` descobertos (ou a indicação explícita de que o host não expõe controle nativo de `reasoning`) e os **6 papéis canônicos** (`spec`, `implementation`, `integration`, `test-authoring`, `test-execution`, `diagnostic`). Preencher cada campo com o override ou a preferência aplicável e usar `inherit` por padrão.
2. **Coleta concisa de escolhas:** permitir ao usuário:
   - Configurar **modelo + `reasoning` individualmente** para qualquer um dos 6 papéis canônicos (`spec`, `implementation`, `integration`, `test-authoring`, `test-execution`, `diagnostic`);
   - Aplicar **atalhos de grupo**: `programação` (`implementation` + `integration`, e `spec` no pipeline contínuo), `testes` (`test-authoring` + `test-execution` + `diagnostic`) ou `todos` (os 6 papéis);
   - Preservar os valores não alterados, inclusive **`inherit`** nos papéis sem escolhas (`model_origin: "default"`, `reasoning_origin: "default"`).
3. **Validação real e Plano Inicial consolidado:** validar cada escolha contra o mecanismo real do harness (Seção 6.4) e exibir o Plano Inicial (Seção 3) com `model_*` e `reasoning_*` por papel/grupo antes de iniciar qualquer despacho mutável.

### 6.4 Validação contra o mecanismo real do harness (zero simulação textual)

Antes de despachar qualquer `spec-worker` ou `work-unit`, cada par `(modelo, reasoning)` resolvido
é validado contra o mecanismo real do harness ativo:

1. **Proibição absoluta de simulação textual:** é **proibido** simular troca de modelo ou nível de `reasoning` apenas inserindo instruções no texto do prompt do worker. Somente o mecanismo nativo do harness (parâmetro por chamada ou perfil real validado) comprova aplicação efetiva.
2. **Modelo ou `reasoning` incompatível (`MP002` / `MP003`):** bloquear imediatamente o despacho afetado (sem editar arquivos nem marcar `in-progress`), informando papel afetado, valor solicitado (`model_requested` e/ou `reasoning_requested`), motivo objetivo da incompatibilidade e alternativas reais suportadas pelo harness. **Proibição de substituição silenciosa:** nunca substituir um override incompatível por `inherit` em silêncio, por timeout ou por opção preselecionada.
3. **Host sem controle nativo de `reasoning` (`MP004`):** informar explicitamente no planejamento interativo que o harness não expõe controle nativo de `reasoning` por chamada/perfil e registrar o literal exato `não suportado pelo host` em `reasoning_effective`. Se o usuário tiver solicitado um nível explícito de `reasoning` diferente de `inherit`, **bloquear até confirmação explícita** de prosseguir sem controle nativo ou ajuste para `inherit`.
4. **Catálogo exclusivamente informativo — Nível 3 (`MP005`):** quando Níveis 1 e 2 estiverem indisponíveis, apresentar a lista marcada como **"referência informativa (acesso da conta não verificado)"**, nunca presumir acesso da conta e **bloquear qualquer override não verificável** contra o mecanismo real do harness até confirmação explícita ou ajuste pelo usuário (sem executar trabalho descartável para sondar disponibilidade).
   A confirmação não comprova acesso da conta nem dispensa a validação real. Se a escolha continuar não verificável, mantenha o despacho bloqueado.

### 6.5 Bloqueio imediato em execução não interativa / CI / batch (`MP001`) e tabela de códigos

Quando `--model-plan` for informado em execução não interativa, CI, headless ou Batch Mode sem canal de interação com o usuário:

- **Bloqueio imediato e sem mutações:** retornar bloqueio explícito (`MP001`) imediatamente, **sem entrar em espera indefinida**, **sem criar ou editar arquivos** e **sem alterar `docs/prd_map_progress.json`** (`status` ou `specPath`).
- **Conteúdo obrigatório do bloqueio:** harness detectado, fonte de descoberta, opções descobertas (quando disponíveis) e exemplos prontos da sintaxe de overrides explícitos por papel/grupo para reexecução não interativa.

**Payload estruturado de bloqueio não interativo (`MP001`):**

```json
{
  "status": "blocked",
  "code": "MP001",
  "reason": "Flag --model-plan exige sessão interativa; execução atual é não interativa/CI/batch. Nenhuma espera foi iniciada e nenhum arquivo ou roadmap foi modificado.",
  "harness": "Antigravity Agy CLI",
  "harnessToolProfile": "antigravity-agy-cli",
  "discovery_source": "session",
  "discovered_options": {
    "models": ["Gemini 4 Neon", "Hydrogen", "Helium", "Opus 5.5"],
    "reasoning_levels": ["Low", "Medium", "High", "XHigh"],
    "account_access_verified": true
  },
  "explicit_override_examples": [
    "implementation-model=<ID> test-model=<ID>",
    "spec-model=<ID> spec-reasoning=<nível> implementation-model=<ID> implementation-reasoning=<nível> test-model=<ID> test-reasoning=<nível>",
    "integration-model=<ID> integration-reasoning=<nível> test-authoring-model=<ID> test-authoring-reasoning=<nível> test-execution-model=<ID> test-execution-reasoning=<nível> diagnostic-model=<ID> diagnostic-reasoning=<nível>",
    "reasoning=<nível>"
  ]
}
```

#### Códigos determinísticos de bloqueio de `--model-plan` (`MP001`–`MP005`)

| Código | Cenário | Efeitos Colaterais Permitidos | Ação Exigida |
| --- | --- | --- | --- |
| `MP001` | `--model-plan` informado em execução não interativa / CI / batch | Nenhuma escrita; roadmap intacto; sem espera indefinida | Retornar bloqueio imediato listando opções descobertas e sintaxe de overrides explícitos por papel/grupo |
| `MP002` | Modelo solicitado incompatível com o mecanismo real do harness | Nenhuma escrita no despacho afetado | Bloquear despacho afetado, informar papel, valor solicitado, motivo e alternativas reais; nunca substituir silenciosamente por `inherit` |
| `MP003` | Nível de `reasoning` solicitado incompatível com o catálogo/mecanismo real do harness | Nenhuma escrita no despacho afetado | Bloquear despacho afetado, informar papel, nível solicitado, motivo e níveis reais suportados; proibida simulação textual no prompt e substituição silenciosa por `inherit` |
| `MP004` | Harness sem suporte nativo de `reasoning` por chamada/perfil com solicitação de nível ≠ `inherit` | Nenhuma escrita no despacho afetado | Informar limitação no planejamento, registrar `não suportado pelo host` em `reasoning_effective` e exigir confirmação explícita ou ajuste para `inherit` |
| `MP005` | Catálogo exclusivamente informativo (Nível 3, Níveis 1 e 2 indisponíveis) e override não verificável | Nenhuma escrita no despacho afetado | Marcar lista como referência informativa (sem presumir acesso da conta) e manter o bloqueio até validar a escolha confirmada ou ajustada no mecanismo real do harness |

### 6.6 Campos de auditoria de `reasoning` (Plano Inicial, Pacote Autocontido, Camada 1 e Relatório Final)

Ao lado de `model_origin`, `model_requested`, `model_resolved` e `model_effective`, toda execução
propaga no Pacote Autocontido (`work-unit` e `spec-worker`) e persiste no Plano Inicial, no
`ledger.json`, no `checkpoint.md` e no Relatório Final os quatro campos aditivos:

- `reasoning_origin`: `"explicit" | "preference" | "default"` (sem escolha aplicável, `"default"`).
- `reasoning_requested`: `"inherit"` ou nível solicitado pelo usuário/override (padrão: `"inherit"`).
- `reasoning_resolved`: `"inherit"`, nível real resolvido no mecanismo do harness ou `"não suportado pelo host"`.
- `reasoning_effective`: nível efetivamente reportado pelo host, `"não suportado pelo host"` (quando o host não suportar controle nativo de `reasoning`) ou `"não informado pelo host"` (quando o host não reportar o nível efetivo). Nunca inferir de texto do prompt.

## Referências oficiais

- [Seleção em subagentes Claude Code](https://code.claude.com/docs/en/sub-agents#choose-a-model).
- [Subagentes Cursor](https://cursor.com/docs/subagents#model-configuration).
- [Configuração de agentes Copilot](https://docs.github.com/en/copilot/reference/custom-agents-configuration).

## OpenCode 2.2.6

Com o adaptador `opencode-sdd-builder`, `sdd_dispatch` usa `inherit` quando `model` é
omitido. Nesse caso, a sessão filha herda o modelo da sessão pai ou o padrão do host
quando o pai não o expõe. Para overrides, consulte `sdd_models` e use `providerID/modelID` exato.

Mesmo que `sdd_models` liste capacidades do provedor, `sdd_dispatch` não expõe
`reasoning` nem `variant`. Registre `reasoning_effective: "não suportado pelo host"`
e siga com `reasoning=inherit` por padrão, sem pedir confirmação. Se o usuário solicitar
um nível explícito diferente de `inherit`, aplique `MP004` e bloqueie o despacho afetado
até que ele confirme prosseguir sem esse controle ou ajuste o pedido para `inherit`.
Nunca simule o nível no prompt.

A sessão filha nasce sempre limpa (`cleanContextParam` corresponde à sessão isolada de
`sdd_dispatch` sem histórico pai) e retorna apenas a resposta final limitada.
O retorno distingue solicitado/resolvido/efetivo. O coordenador mantém seu modelo.
O adaptador serializa Git por worktree (`gitRoot`) ou por repositório (`--git-common-dir`
para operações compartilhadas) e limita três slots globais de worker, sem delegação
aninhada. A skill `sdd-opencode` define o mapeamento de ferramentas e a recuperação de locks.
