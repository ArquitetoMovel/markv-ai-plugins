# Plano de execução e modelos por harness

Contrato canônico da política de modelos na implementação. Aplique depois de carregar
spec/plano/testes, conferir dependências e identificar as stacks, antes de marcar
`in-progress`, escrever código/testes ou despachar workers de implementação.

## 1. Herança como padrão

`implementation-model=inherit` e `test-model=inherit` são os padrões documentados.
Sem preferência, apresente o plano e execute o trabalho solicitado sem perguntar por
modelos. Um override válido altera somente o papel informado; o outro continua herdado.
O mesmo modelo pode atender aos dois papéis. Modelos diferentes nunca são obrigatórios.

Os perfis usam `model: inherit` quando o formato aceita esse campo; nos demais, a herança
é implícita. A resolução segue a semântica do host, inclusive em contextos aninhados;
`inherit` não fixa um ID nem garante o modelo da sessão principal em toda a árvore.
Nenhum especialista fixa provedor ou família de modelo. Não selecione automaticamente
um modelo mais leve para testes sem política aceita: autoria, diagnóstico e validação podem exigir tanta
capacidade quanto implementação. Separar papéis e contextos continua útil com um só LLM.

Respeite as restrições obrigatórias do ambiente e, dentro delas, esta precedência:

1. Overrides explícitos na invocação atual.
2. Preferências já aceitas para o escopo da execução/projeto/solução.
3. `inherit` para cada papel ainda sem preferência.

Registre a origem por papel como `explicit`, `preference` ou `default`. Aplicar o padrão
não é registrar aceite explícito do usuário. Preserve preferências e fallbacks válidos
na retomada e nos pacotes de despacho; não repita perguntas já resolvidas. Uma nova
escolha explícita substitui a preferência anterior daquele papel.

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
| **Agent do Grok Build (antigo Cursor)** | `.cursor-plugin/plugin.json` + `agents/` + `skills/` | `grok-build-cursor-native` (ferramentas e subagentes nativos do ambiente Grok Build / Cursor) | `desacoplado` (ou `acoplado-a-write-tools` conforme política da sessão) | Consumir os 13 agentes canônicos e skills compartilhadas via mecanismo nativo de subagentes do ambiente Grok Build / Cursor; aplicar override determinístico em caso de incompatibilidade de registro ou ausência silenciosa de ferramenta. |

> **Nota sobre GitHub Copilot CLI:** o 5º empacotamento físico (`plugin.json` + `copilot-agents/sdd-*.agent.md`) permanece integralmente preservado e sincronizado com os 13 agentes canônicos, sem regressão nos validadores multi-host.

Use o schema real da ferramenta e confira se um override exige contexto novo ou parâmetro
específico. Não invente chamadas universais.

Consulte o catálogo apenas quando necessário para resolver overrides, restrições ou um
pedido de opções. Sem overrides, a falta de catálogo ou de identificação precisa do
host não bloqueia a herança nativa já suportada. Se faltar capacidade indispensável ao
despacho, informe essa limitação e aplique os fallbacks de execução do fluxo; no modo
solução, preserve a obrigação de contexto isolado.

Para resolver uma escolha, consulte nesta ordem:

1. Catálogo/enum e capacidades expostos pelas ferramentas da sessão.
2. Comandos de consulta documentados para o harness instalado e perfis existentes.
   Leia somente a configuração necessária, sem expor credenciais.
3. Documentação oficial para esclarecer nomes e mecanismos, sem presumir acesso da conta.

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
- Modelo e origem por papel. `implementation-model` cobre `implementation` e `integration`;
  `test-model` cobre `test-authoring`, `test-execution` e `diagnostic`, inclusive retries e verificação
  final. Nenhum deles troca o modelo do orquestrador.

Exemplo sem preferência de modelos:

```text
Plano de implementação: F03
Harness: <harness detectado> | Perfil: harnessToolProfile=<antigravity-agy-cli|codex-native|claude-code-native|opencode-adapter|pi-native|grok-build-cursor-native> | Shell somente leitura: readOnlyShellCapability=<desacoplado|acoplado-a-write-tools|indisponível>
Execução: parallel | Slots: 4 totais (1 orquestrador + 3 workers) | Máximo de workers: 3
Isolamento: cleanContextParam=<parâmetro detectado> | Telemetria: <exposto/heurística> | Rollover: <nativo/handoff manual>
Registro de ferramentas: subagentToolRegistry=<nativo-compatível|incompatível-claude-tools|silent-tool-starvation|não-aplicável> | Fallback dinâmico: dynamicSubagentFallback=<disponível (define_subagent)|indisponível>
Fase 1: contratos e registros (unidade exclusiva de integration), em sequência.
Fase 2: implementação e autoria de testes independentes (slots reciclados por unidade); execução após convergência.
Fase 3: integração, suíte completa e critérios de aceite.
Programação: inherit (origem: default).
Testes: inherit (origem: default).
Vou iniciar com a herança do host. Overrides por papel são opcionais.
```

Apresente o plano e prossiga quando padrões e overrides forem aplicáveis. Não abra
seletores obrigatórios nem aguarde confirmação; não peça o segundo papel só por estar ausente.
Em batch/CI ou outra execução sem interação, execute com os padrões válidos normalmente.

Pergunte somente para resolver uma escolha explícita ou preferência incompatível,
instruções contraditórias ou uma restrição aplicável que nenhuma alternativa atenda,
quando não houver fallback previamente autorizado. Pare o despacho afetado até resolver;
preserve as barreiras de dependência antes de iniciar a implementação. Sem interação,
retorne erro/bloqueio claro com papel, motivo e alternativas reais, sem espera indefinida.
Enquanto houver essa incompatibilidade no plano inicial, prepare apenas leituras e
decomposição; não altere arquivos, despache implementação ou marque `in-progress`.

Silêncio, timeout ou opção preselecionada não autorizam substituir uma escolha explícita.
Isso não impede aplicar `inherit` a um papel sem preferência, conforme o padrão acima.

## 4. Aplicar a política sem alterar o ambiente global

- Aplique o modelo resolvido em cada worker pelo mecanismo nativo, inclusive retries,
  integração e correções finais. Prefira override por chamada quando suportado.
- Se a seleção depender de perfil, use um perfil existente que preserve contrato,
  ferramentas e escopo do worker. Não reescreva perfis compartilhados, plugin instalado
  ou configuração global. Não troque o orquestrador para simular seleção por worker.
- `inherit` usa o mecanismo de herança do host, sem enviar um ID literal inválido.
  O nome do agente ou o texto do prompt não comprova seleção de LLM.
- Sem seleção por worker, informe a herança efetiva e prossiga se não houver preferência
  incompatível. Em single-project, use inline/sequencial quando necessário e permitido;
  em solução, mantenha o isolamento obrigatório. Só ofereça ajuste manual quando uma
  escolha explícita exigir essa intervenção.
- Modelo escolhido indisponível ou substituição imposta pelo host que contrarie uma
  preferência/restrição exige alternativa aceita, salvo fallback já autorizado para
  aquele papel. Pare novos despachos afetados, aguarde/encerre workers, preserve diffs
  e resolva a incompatibilidade. A resolução normal de `inherit`, dentro das restrições,
  é parte do padrão e não exige nova confirmação.
- Falha de teste não autoriza aumentar o modelo automaticamente. Trocar worker ou modelo
  não reinicia o orçamento de retries.

No relatório e nos retornos, diferencie origem, modelo **solicitado** (override/preferência
ou `inherit` padrão), **resolvido** e **efetivo** informado pelo host. Se o efetivo não for
exposto, escreva `não informado pelo host`; não deduza aplicação nem anuncie economia.

## 5. Otimização opcional

Ofereça opções quando o usuário pedir. Use o catálogo atual e justificativas verificáveis,
sem dupla de modelos recomendada universalmente nem promessa de economia por papel.
Roteamento automático entre modelos exige política previamente aceita no escopo, com
modelos/provedores permitidos, limites de custo e fallbacks definidos. Sem essa política,
mantenha herança e overrides. Otimizações devem ser avaliadas em tarefas representativas,
comparando qualidade, defeitos detectados, custo total, tempo, retries e intervenção
humana; a aprovação de testes gerados pelo próprio fluxo não basta como evidência.

## Referências oficiais

- [Seleção em subagentes Claude Code](https://code.claude.com/docs/en/sub-agents#choose-a-model).
- [Subagentes Cursor](https://cursor.com/docs/subagents#model-configuration).
- [Configuração de agentes Copilot](https://docs.github.com/en/copilot/reference/custom-agents-configuration).

## OpenCode 2.2.6

Com o adaptador `opencode-sdd-builder`, `sdd_dispatch` usa `inherit` por padrão quando
`model` é omitido. Para overrides, consulte `sdd_models` e use `providerID/modelID` exato.
A sessão filha nasce sempre limpa (`cleanContextParam`: sessão isolada `sdd_dispatch` sem
histórico pai), herda o modelo da sessão pai ou o padrão do host quando o pai não o expõe,
e retorna apenas a resposta final limitada (em vez de despejar todo o histórico da sessão).
O retorno distingue solicitado/resolvido/efetivo. O coordenador mantém seu modelo.
O adaptador serializa Git por worktree (`gitRoot`) ou por repositório (`--git-common-dir`
para operações compartilhadas) e limita três slots globais de worker, sem delegação
aninhada. A skill `sdd-opencode` define o mapeamento de ferramentas e a recuperação de locks.
