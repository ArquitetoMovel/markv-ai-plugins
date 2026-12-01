# Execução por unidades independentes

Referência canônica de agendamento do `feature-builder`. Leia ao preparar cada fase.
O contrato enviado aos workers está na skill [work-unit](../../work-unit/SKILL.md).

## Precedência no modo solução

Com `mode=solution`, leia [solution-builder](../../solution-builder/SKILL.md). O teto é
global: janelas de PRD/SPEC/feature/integração e workers internos compartilham os slots,
sem multiplicar `max-workers` por feature. Reserve espaço para filhos antes de abrir
coordenadores. `workerSlotsGranted` limita o lote interno. Sem delegação aninhada, a
janela `feature-plan` retorna unidades e termina; o root despacha workers diretamente,
converge e usa outra janela `feature-review`. Sem contexto isolado, persista handoff
`blocked`; não aplique o fallback inline descrito abaixo para single-project.

Etapas mutáveis no mesmo `gitRoot` usam uma concessão exclusiva; workers da mesma fase
compartilham seu token. Publicação das réplicas também reserva o Git e aguarda writers
terminarem. Roadmap e `docs/solutions/` só são escritos pelo root. O quadro persistível
de unidades/propostas fica no estado global, não em documentos de planejamento locais.

## Opções da invocação

São instruções interpretadas pela skill, não flags de um executável nem configurações
globais do host. Valem só para a execução atual, inclusive retries e verificação final.

| Opção | Padrão | Semântica |
| --- | --- | --- |
| `execution=parallel` ou `execution=sequential` | `parallel` | Paralelo somente entre unidades elegíveis da mesma fase; sequencial mantém um worker ativo por vez. |
| `max-workers=N` | `3` | Inteiro positivo. Limita apenas **workers simultaneamente ativos** (slots de concorrência), não o total de workers criados na execução. Teto efetivo: `min(N, workerSlotCap)`. |
| `implementation-model=inherit` ou `implementation-model=<ID>` | `inherit` | Modelo de programação para unidades de implementação e integração, inclusive correções. |
| `test-model=inherit` ou `test-model=<ID>` | `inherit` | Modelo dos workers de autoria, execução de testes e diagnóstico, inclusive validações finais. |
| `worktrees=auto\|on\|off` | `auto` | Em modo onda/multi-feature (projeto único), usa worktrees por feature automaticamente quando disponíveis (`off` desativa e serializa features). |
| `save-run-report` ou `save-run-report=<caminho>` | desativado | Exportação opt-in (Camada 2) do resumo sanitizado da execução para `docs/sdd-runs/` ou caminho informado. |

Aceite equivalentes como `modo paralelo`, `sem paralelismo`, `no máximo 2 agentes`
e preferências por nome de modelo para um ou ambos os papéis. Resolva nomes/IDs no harness atual conforme [Seleção de modelos](model-selection.md).
`max-workers=1` serializa sem eliminar os contextos separados. Restrições explícitas
de não delegar/paralelizar prevalecem; em sequencial, o teto efetivo de workers é 1.

Opções inválidas/contraditórias de execução mantêm o padrão da opção afetada e são
registradas em Overrides ignored. Escolhas de **modelo** inválidas ou ambíguas voltam
à resolução com o usuário, salvo fallback autorizado; não substitua overrides inválidos
por herança. Um papel sem preferência usa `inherit` normalmente.

## Capacidade do host e seleção efetiva do modelo

Antes de iniciar a implementação, siga [Plano de execução e escolha de modelos por
harness](model-selection.md): identifique as capacidades reais, apresente o plano e aplique
`inherit` aos papéis sem preferência. Overrides válidos alteram somente o papel informado.
Consulte catálogo apenas quando necessário. Prossiga sem confirmação; somente uma
incompatibilidade sem fallback autorizado bloqueia implementação e `in-progress`.

Aplique `implementation-model` em `implementation`/`integration` e `test-model` em
`test-authoring`/`test-execution`, com a ferramenta nativa de delegação e seu mecanismo
real de seleção. Perfis herdam o modelo; não há modelo de provedor fixo em agente algum.
Origem (`default`, `preference` ou `explicit`), solicitado, resolvido e efetivo são
registrados separadamente. Um modelo
indisponível exige alternativa aceita, salvo fallback já autorizado pelo usuário.

Se `sdd-builder` já estiver coordenando a sessão e o host impedir delegação aninhada,
ele aplica `feature-builder` na sessão atual e despacha os workers diretamente. Há um
único orquestrador da etapa 3. Se a restrição só for descoberta dentro de um subagente,
reavalie com o usuário a execução inline e a herança de modelo quando diferirem do plano
aceito; não abra outra árvore de agentes nem dispense testes.

## Contrato de Orquestrador Enxuto e Reciclagem de Slots

1. **Orquestrador Enxuto (Thin-Orchestrator Contract):** o orquestrador APENAS planeja,
   despacha, revisa retornos compactos ou diffs direcionados, executa operações Git
   (`merge`/`cherry-pick`/`stage`/`commit`), atualiza o roadmap e toma decisões finais de
   status. Ele **NÃO** edita arquivos compartilhados de integração (`.xcodeproj`, DI wiring,
   views de editor, routers, manifestos, cola entre features) inline — essas alterações vão
   para unidades exclusivas de `integration` despachadas ao especialista da stack.
2. **Proibição de fallback inline com workers disponíveis:** nunca implemente uma feature ou
   unidade inline no chat principal para contornar slots ocupados. Se todos os slots
   estiverem ocupados, enfileire a unidade/feature até que um worker termine e libere um slot.
3. **Regra Estrita de Janela Limpa:** toda `work-unit` DEVE iniciar em contexto vazio/não
   bifurcado usando o `cleanContextParam` detectado (ex.: `fork_turns=none`, `fork` omitido
   ou sessão filha limpa `sdd_dispatch`). Enviar um prompt menor em uma sessão com fork
   viola este contrato.
4. **Ciclo de Vida de Reciclagem de Slots:** `max-workers` limita apenas **slots de
   concorrência simultâneos**, nunca o total de workers criados durante a execução. Ao
   concluir uma unidade, o worker é encerrado/aposentado para que seu slot seja reciclado
   por um **novo** worker limpo na unidade seguinte.
5. **Proibição Rígida de Reutilização Entre Features e Entre Papéis:** um worker de
   `implementation` NÃO PODE ser reutilizado para `test-authoring`, `test-execution`,
   `diagnostic` ou outra feature. A única continuação permitida é uma retentativa curta e
   explícita da *mesma unidade exata* quando o host não consegue criar um substituto limpo —
   e isso DEVE ser registrado imediatamente em **Desvios de Orquestração** com o motivo e a
   próxima oportunidade de reenfileiramento.
6. **Delegação de Builds, Testes e Diagnósticos com Retorno Limitado:** builds, suítes de
   teste, comparações com ferramentas externas e análise de logs/`.xcresult` rodam em
   workers (`test-execution` ou `diagnostic`, `write_files: []`) que gravam logs verbosos em
   disco (`<git-common-dir>/sdd-runs/<run-id>/artifacts/`) e retornam resumo compacto
   (contagens pass/fail/skip, tabela TC→AC, ≤30 linhas de erro e caminho do artefato
   analisado). O orquestrador só abre fatias pontuais de arquivo/log ao decidir uma correção.
7. **Folga de Contexto e Registro Vivo:** no início e no fim de cada fase/lote, registre o
   estado no **Registro Vivo** (`<git-common-dir>/sdd-runs/<run-id>/ledger.json`) e verifique
   a folga de contexto (checkpoint durável em ≤30% livre; rollover para nova sessão limpa em
   ≤20% livre — detalhes em [Execução por ondas e checkpoint](wave-execution.md)).

## Decomposição da fase

O orquestrador mantém o quadro de unidades nas tarefas do host e no estado local não
rastreado da execução (`<git-common-dir>/sdd-runs/<run-id>/ledger.json`), sem criar arquivos
extras commitados em `docs/` nem alterar `plan.md` para acomodar o scheduler.

Cada unidade recebe um **Pacote Autocontido de Unidade (Self-Contained Unit Packet)** com:

- `id`, feature, fase, `role` (`implementation`, `integration`, `test-authoring`,
  `test-execution` ou `diagnostic`), objetivo e especialista da stack pertinente.
- `base_commit` (SHA verificado), `worktree_path` (ou `project_root`), `read_files`,
  `write_files` com caminhos concretos, `depends_on` e trechos de contratos estabilizados.
  Diretório amplo ou conjunto desconhecido não comprova independência.
- `resources`: build/cache, banco/schema, portas, simulador, fixtures e relatórios usados
  pelos comandos, incluindo caminhos gerados que não aparecem no Component Overview.
- Trechos relevantes de spec/plano, IDs `TC`/`AC`, convenções locais, comandos com `cwd`,
  timeout explícito (para testes/UI/builds), diretório de saída para logs/artefatos e
  critério de término. Encaminhe apenas o contexto necessário, sem histórico do chat.
- Estado `pending`, `running`, `completed`, `blocked` ou `failed`, `worker_id`, origem,
  modelo solicitado/resolvido/efetivo, `context_free_pct`, tentativas, `artifact_path`,
  `tested_commit` e retorno compacto.

Separe implementação e testes. `implementation` e `integration` vão ao especialista da
tecnologia; `test-authoring`, `test-execution` e `diagnostic` vão ao `sdd-test-specialist`
(ou especialista da stack para diagnósticos específicos de toolchain), acompanhados das
convenções de teste da stack. Arquivos de produção com testes embutidos não podem ter
dois escritores: autoria aguarda a implementação e recebe autorização explícita para
editar só a seção de teste, ou o orquestrador despacha uma unidade exclusiva de `integration`.

Manifestos, lockfiles, registros DI, `.xcodeproj`, wiring de UI/editor, rotas globais,
schemas, migrações, tipos públicos e fixtures globais pertencem a unidades `integration`
exclusivas (despachadas ao especialista da stack, não editadas inline), executadas antes ou
depois do lote paralelo conforme suas dependências. Estabilize primeiro os contratos
necessários. Não isole artificialmente passos que precisam decidir uma API juntos.

## Elegibilidade e despacho

Duas unidades só podem estar ativas juntas quando **todas** as condições forem verdade:

1. Estão na mesma fase e suas dependências estão concluídas e aceitas pelo orquestrador.
2. Seus conjuntos de escrita não se intersectam, e nenhum deles intersecta as leituras
   da outra unidade. Leitura de contrato estabilizado é permitida; leitura de arquivo
   ainda sendo escrito é dependência, mesmo sem edição concorrente.
3. Não alteram arquivos compartilhados/fundacionais e não disputam recursos mutáveis.
4. Seus comandos não varrem entradas que outro worker modifica. Build/teste do projeto
   inteiro fica na barreira da fase; checks locais só com escopo e recursos isolados.

Escolha um conjunto de unidades elegíveis até o limite efetivo (`min(max-workers, workerSlotCap)`) e dispare as chamadas concorrentes pela primitiva do host, **sempre com `cleanContextParam` explícito** (contexto limpo sem histórico pai). Aguarde os retornos, aposente cada worker concluído para reciclar o slot, registre a unidade no `ledger.json`, inspecione os arquivos/contratos e então libere dependentes ou o próximo lote em novos workers limpos. Não cruze fronteiras de fases.
Se os slots estiverem ocupados, enfileire e aguarde os workers ativos liberarem capacidade; não
reinicie chamadas rejeitadas em loop, não implemente a unidade inline no chat principal nem aumente o limite configurado para contornar o host.
Se a independência for incerta, una os passos em uma unidade ou serialize. Um grafo
cíclico exige replanejar o agrupamento, não aguardar indefinidamente.

Autoria de teste pode acompanhar a implementação somente quando usa contratos já
estabilizados e arquivos disjuntos, sem ler a implementação em edição. A execução desses
testes sempre depende da autoria **e** da implementação concluídas. No workspace
compartilhado, espere todos os escritores da fase antes de iniciar a validação integrada.
Paralelize comandos de teste nessa barreira apenas com isolamento comprovado de recursos.

Exemplo, com interfaces existentes e estáveis:

| Unidade | Papel | Escrita | Dependências |
| --- | --- | --- | --- |
| U1 | implementation | `src/parser.py` | nenhuma |
| U2 | implementation | `src/formatter.py` | nenhuma |
| U3 | test-authoring | `tests/test_parser.py` | nenhuma; recebe contrato estável |
| U4 | test-authoring | `tests/test_formatter.py` | nenhuma; recebe contrato estável |
| U5 | test-execution | nenhuma fonte | U1, U2, U3, U4; workspace estável |

Com três slots, U1/U2/U3 podem iniciar juntas; U4 entra no próximo lote. Se U3 precisar
ler `src/parser.py`, adicione U1 a `depends_on`, eliminando essa simultaneidade.

## Convergência, falhas e retomada

- Confira cada retorno contra `write_files` e a cobertura de TC/ACs. Uma unidade de autoria
  concluída entrega testes escritos, nunca evidência de que passaram.
- Pedido de ampliar escopo ou mudança de contrato: aguarde/pare os workers afetados,
  redefina as dependências e reenvie contexto mínimo. Não permita que o worker "aproveite"
  para corrigir arquivo pertencente a outra unidade.
- Falha de teste em produção volta ao worker de implementação; falha no teste volta à
  autoria. Reexecute os testes afetados e a validação integrada após qualquer correção.
  Retries usam o limite da fase; trocar worker ou modelo não zera esse limite.
- Conflito inesperado: pare e aguarde os workers envolvidos antes de editar; preserve o
  trabalho preexistente e os diffs válidos, reconcilie com um único escritor e valide
  novamente. Nunca faça reset/checkout/revert geral para "limpar" a concorrência.
- Cancelamento, timeout ou falha além do limite: pare novos despachos, encerre/aguarde
  todos os workers ativos e seus comandos antes de verificar, commitar ou reportar.
  Registre unidades pendentes/bloqueadas; não deixe writers órfãos.
- Retomada: reconstitua o quadro pelo plano e pelo estado real dos arquivos/commits.
  Preserve alterações não commitadas. Não trate retorno antigo de worker como aprovação
  do estado atual; revalide antes de concluir a fase.

Só o orquestrador executa stage, commit e escrita no roadmap. A fase inteira precisa
convergir e passar pela validação conjunta antes de receber seu commit.
