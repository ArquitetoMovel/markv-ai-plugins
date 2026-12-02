# Contrato do adaptador OpenCode 2.2.6

As skills canônicas continuam soberanas para PRD, SPEC, implementação, Git e roadmap.
Este contrato resolve somente ferramentas e execução no OpenCode.

- Programação e testes usam `inherit` por padrão, sem pergunta de modelo. Overrides
  opcionais alteram somente o papel informado. Consulte `sdd_models` para resolver
  overrides, restrições ou pedido de opções; use `providerID/modelID` exato.
- Delegue exclusivamente com `sdd_dispatch`, nunca com `subagent`, shell ou API externa.
  Envie `agent`, `directory` absoluto do projeto/worktree, `gitRoot` absoluto se a unidade
  for mutável (com `gitLockScope` opcional: `worktree` por padrão, ou `repo` para operações
  compartilhadas no nível do repositório como `worktree add/remove`, `branch` ou `merge`), e
  `packet` com o Pacote Autocontido de Unidade do contrato canônico (`base_commit`,
  `worktree_path`, `read_files`, `write_files`, contratos, `TC`/`AC`, comandos/cwd/timeout).
  `model` é opcional e usa `inherit` quando omitido: modelo do pai ou padrão do host
  quando o pai não o expõe. Preserve origem, preferências e fallbacks no pacote.
  `gitRoot` ausente significa unidade somente leitura (`edit` e `shell` negados). Cada
  chamada `sdd_dispatch` cria uma **sessão filha limpa** (sem histórico da conversa pai) e
  libera seu slot ao concluir para reciclagem por um novo worker limpo; nunca reutilize
  sessões entre features ou papéis.
- A ferramenta aguarda a sessão filha e retorna sessão, `outcome`, modelos
  (`requestedModel`/`resolvedModel`/`effectiveModel`) e **apenas a resposta final limitada**
  do worker (`finalResponse`, além de `messageCount` e `truncated`), sem despejar todo o
  histórico `ctx.session.context()` na janela do orquestrador. A conclusão técnica da
  chamada não significa aprovação de TC/AC nem feature done. Confira o resultado e as
  evidências (logs verbosos e bundles estruturados ficam em disco sob
  `<git-common-dir>/sdd-runs/<run-id>/artifacts/`). Falha, interrupção ou pergunta pendente
  volta ao root.
- Monitore a folga de contexto no orquestrador (telemetria do host ou heurística por
  unidades): persista checkpoint em `<git-common-dir>/sdd-runs/<run-id>/checkpoint.md` em
  ≤30% livre e acione rollover limpo em ≤20% livre, conforme `wave-execution.md`.
- Sessões filhas não delegam. No modo solução, o root usa janelas `feature-plan`,
  despacha diretamente as unidades e abre janela `feature-review`, conforme o contrato
  existente de host sem delegação aninhada. Fora de solução, o root assume etapa 3 inline
  quando necessário para despachar workers. Não tente aninhar chamadas.
- Cada janela ocupa um dos três slots globais de worker (`workerSlotCap=3`). Com slots
  ocupados ou Git concedido, enfileire e aguarde as unidades já iniciadas antes de
  redisparar — nunca implemente features inline para contornar slots ocupados nem contorne
  um bloqueio. Unidades mutáveis no **mesmo worktree** (`gitRoot`) são serializadas;
  worktrees **distintos** do mesmo repositório podem rodar em paralelo com `gitLockScope:
  'worktree'` (padrão), enquanto operações compartilhadas no nível do repositório usam
  `gitLockScope: 'repo'` (`--git-common-dir`). O coordenador também aguarda writers antes de
  editar, fazer merge, commitar ou publicar réplicas. Os locks de roadmap/solução continuam
  obrigatórios.
- Workers não fazem commit nem escrevem roadmaps. Use as propostas do contrato canônico.
  `blocked` é estado de execução; roadmap local aceita somente todo/in-progress/done.
- Cancelar o pai interrompe a sessão filha. Se houver falha de comunicação, preserve
  a sessão e reconcilie seu estado e seus commits antes de redisparar trabalho.
  Nunca remova locks de outra sessão ou assuma que um timeout encerrou um writer.
- Perguntas necessárias são resolvidas no chat principal. Sem preferência de modelo,
  prossiga com herança. Override incompatível sem fallback autorizado ou falta de
  permissão retorna bloqueio; sem interação, informe o motivo sem espera indefinida.
  Não aprove permissões automaticamente. Acesso a outros projetos segue as regras nativas.
- Caminhos relativos das skills partem do diretório de SKILL.md instalado no pacote;
  caminhos de PRD/SPEC/roadmap partem do projeto alvo. Não crie artefatos no pacote.
