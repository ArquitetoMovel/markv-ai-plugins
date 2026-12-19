---
name: work-unit
description: >
  Executa uma unidade delimitada de implementação, integração, autoria, execução de
  testes ou diagnóstico delegada pelo feature-builder. Define pacote autocontido,
  janela limpa, escopo de arquivos, retorno limitado e evidências vinculadas ao commit.
  Usada pelos especialistas do fluxo SDD.
---

# Unidade de trabalho SDD

## Unidade em modo solução

Se a entrada contiver `mode=solution`, valide a raiz absoluta resolvida de
`projects[].root`, `taskId`/tentativa, concessão Git e slots antes de executar. O
orquestrador pode ser o `sdd-feature-builder` ou o root da solução despachando a unidade
diretamente quando o host não permite delegação aninhada; o contrato de retorno é igual.

- `read_files` pode incluir contratos de outros projetos somente quando autorizados
  pelos links do pacote, presentes e na revisão esperada. Leia sem alterar.
- Todos os `write_files`, diretórios gerados e cwds de comandos ficam no projeto alvo
  ou em recursos temporários explicitamente reservados. Normalize caminhos reais,
  inclusive symlinks, antes de conferir contenção. Escape de raiz retorna `blocked`.
- `docs/solutions/` é reservado ao escritor global, inclusive no projeto líder.
  Não edite PRDs, SPECs, roadmaps ou artefatos de solução como efeito colateral.
- Use somente o token e os recursos concedidos; não readquira lock do Git pai nem
  aumente workers. Um contrato mudou? Pare e reporte ao orquestrador, sem adaptá-lo
  unilateralmente. Não faça stage/commit, mesmo sob concessão Git.

Execute somente a unidade recebida do `sdd-feature-builder` ou do root da solução no
despacho direto autorizado acima. Esta skill é o contrato
dos workers; não execute o fluxo do orquestrador nem carregue a skill `feature-builder`.

## Entrada obrigatória (Pacote Autocontido de Unidade)

Toda unidade deve receber um **Pacote Autocontido de Unidade (Self-Contained Unit Packet)** contendo:

- ID da unidade (`unit_id`), feature, fase, papel e objetivo verificável.
- `base_commit` (SHA exato verificado no início da unidade) e `worktree_path` (ou `project_root`) e pasta da feature em caminhos absolutos.
- `read_files`: arquivos necessários para consulta; `write_files`: lista exata de
  arquivos que pode criar ou alterar. Lista vazia (`[]`) significa execução estritamente somente leitura.
- `depends_on`: unidades concluídas das quais esta depende e os trechos dos contratos estabilizados.
- Trechos relevantes da spec, passos do plano, casos de teste e critérios de aceite
  com seus IDs (`TC`/`AC`). Sem `tests.md`, expectativas derivadas da estratégia de testes da spec.
- Convenções aplicáveis do projeto e da stack, comandos autorizados, diretório de
  execução (`cwd`), **timeout explícito** para comandos de build/teste/UI, caminho de
  saída para logs/artefatos (ex.: `<git-common-dir>/sdd-runs/<run-id>/artifacts/`) e
  recursos exclusivos concedidos (build, banco, porta, simulador, fixtures).
- Critério de término, harness (incluindo `harnessToolProfile` e `readOnlyShellCapability`
  quando informado: `desacoplado`, `acoplado-a-write-tools` ou `indisponível`), campos de modelo
  — origem do modelo (`model_origin`: `default`, `preference` ou `explicit`), solicitado
  (`model_requested`: override/preferência ou `inherit` padrão) e ID resolvido para despacho
  (`model_resolved`: `inherit` ou ID real no harness) —, campos de esforço de raciocínio
  (`reasoning`) — `reasoning_origin` (`default` | `preference` | `explicit`), `reasoning_requested`
  (`inherit` ou nível explícito, ex.: `Low`, `Medium`, `High`, `XHigh`) e `reasoning_resolved`
  (`inherit`, nível resolvido no harness ou `não suportado pelo host`) —, fallbacks já
  autorizados e orçamento de tentativas restante.
  Programação/integração recebem `implementation-model`/`implementation-reasoning` (ou override
  individual do papel, quando informado); autoria/execução de testes e diagnóstico recebem
  `test-model`/`test-reasoning` (ou override individual do papel, quando informado).
- **Campos adicionais para projetos Apple/Xcode (`*.xcodeproj` / `*.xcworkspace`):**
  - `derived_data_path` (**obrigatório** em projetos Xcode): caminho explícito e compartilhado passado em `-derivedDataPath` tanto para `xcodebuild build` / `xcodebuild build-for-testing` quanto para `xcodebuild test-without-building` (padrão canônico quando o projeto não impõe outro: `<git-common-dir>/sdd-runs/<run-id>/artifacts/DerivedData`, ou `<git-common-dir>/sdd-runs/<run-id>/artifacts/DerivedData-<feature-id>` em Wave Mode).
  - `ui_test_env_status` (**opcional**: `ready` | `soft-fail:local-auth-shield`): resultado da pré-checagem de sessão gráfica macOS no Passo 4.2, evitando disparo cego de `XCUITest` sob tela bloqueada ou prompt de autenticação ativo.

Se faltar escopo, `base_commit`, contrato ou dependência necessária, devolva `blocked` com a informação
que falta. Não invente uma interface nem amplie o escopo por conta própria.

## Papéis

| Papel | Worker dinâmico (`define_subagent`) | Responsabilidade | Limite |
| --- | --- | --- | --- |
| `implementation` | `<stack>-specialist-worker` (`EnableWriteTools: true`) | Implementar o código de produção da unidade conforme o contrato. | Não criar ou modificar testes atribuídos a outro worker; não editar arquivos fora de `write_files`. |
| `integration` | `<stack>-specialist-worker` (`EnableWriteTools: true`) | Ajustar contratos, registros, manifestos, `.xcodeproj`, wiring de UI/DI/rotas, migrações ou fixtures compartilhadas. | Só executar na janela exclusiva concedida pelo orquestrador; escrita estritamente restrita a `write_files`. |
| `test-authoring` | `test-author-worker` (`EnableWriteTools: true`) | Criar testes rastreáveis aos casos/ACs, inclusive fronteiras e erros previstos. | Exclusivo para autoria (`status: pending`) — nunca colide com `test-runner-worker`; editar somente os arquivos de teste autorizados e não corrigir produção. |
| `test-execution` | `test-runner-worker` (`EnableWriteTools: false` se `desacoplado`; `true` sob auditoria se `acoplado-a-write-tools`) | Executar builds/suítes de teste no estado integrado, gravar logs/bundles em disco e fazer parse do resumo. | `write_files: []` — exclusivo para execução; não editar fontes, testes ou snapshots; retornar payload estritamente limitado vinculado ao `tested_commit`. |
| `diagnostic` (leitura pura) | `diagnostic-readonly-worker` (`EnableWriteTools: false`, sem comandos shell) | Subpapel estritamente de leitura pura para inspeção de arquivos, logs, diffs e bundles `.xcresult`/relatórios já gravados em disco. | `write_files: []` — sem escrita e sem execução de comandos shell; retornar diagnóstico compacto (`arquivo:linha`). |
| `diagnostic` (shell / CLI, ex.: Passo 4.2) | `diagnostic-shell-worker` (`EnableWriteTools: false` se `desacoplado`; `true` sob auditoria se `acoplado-a-write-tools`) | Subpapel de diagnóstico com execução de comandos CLI para pré-checagem de ambiente/toolchain (ex.: Passo 4.2), builds exploratórios, comparações externas e parse CLI de logs/`.xcresult`. | `write_files: []` — não editar arquivos do repositório; gravar saídas verbosas apenas na Camada 1 (`<git-common-dir>/sdd-runs/<run-id>/artifacts/`) e retornar diagnóstico compacto. |

Autoria não comprova aprovação: um teste escrito fica `pending` até a execução real
contra a implementação concluída. Não execute testes enquanto algum worker altera os
arquivos lidos pelo comando. Comandos de build/teste podem gerar caches, relatórios e
objetos no banco; respeite os recursos reservados mesmo sem editar código.

## Verificação de ferramentas e contrato de imutabilidade

### Detecção e reporte imediato de `silent-tool-starvation` (Modo B)

Em runtime, um agente pré-declarado pode falhar por dois modos distintos de incompatibilidade de ferramentas:

- **Modo A — Rejeição explícita no registro (`incompatível-claude-tools`):** o host rejeita a instanciação do agente pré-declarado (por exemplo, `unknown component: tool "<Nome>" not found in registry`). Nesse caso, o orquestrador aborta a tentativa incompleta e aciona imediatamente `define_subagent` ou override por harness com o worker específico do papel, **proibindo degradar para execução inline** quando a primitiva dinâmica (`dynamicSubagentFallback`) estiver disponível.
- **Modo B — Ausência silenciosa de ferramentas requeridas pelo papel (`silent-tool-starvation`):** o agente pré-declarado (ex.: perfil sem campo `tools:` em `antigravity-agents/sdd-*.md`) é instanciado sem erro de registro, porém **sem as ferramentas mínimas exigidas pelo papel** (por exemplo, apenas `read_file` disponível, sem ferramentas de escrita/edição em `implementation`/`integration`/`test-authoring` ou sem execução shell em `test-execution`/`diagnostic` CLI).

**Protocolo obrigatório do worker ao detectar Modo B (`silent-tool-starvation`):**

1. Antes de executar qualquer etapa da unidade, confirme que a instância recebeu as ferramentas mínimas exigidas pelo seu papel (escrita/edição para `implementation`, `integration` e `test-authoring`; execução shell para `test-execution` e `diagnostic` CLI / `diagnostic-shell-worker`; leitura de arquivos para `diagnostic` leitura pura / `diagnostic-readonly-worker`).
2. Se qualquer ferramenta mínima do papel estiver ausente, **pare e aborte imediatamente a tentativa incompleta** — **não improvise**, não tente contornar a limitação (por exemplo, emitindo código em texto no lugar de editar arquivos) nem altere o escopo da unidade.
3. Retorne imediatamente `Status: blocked` no formato obrigatório, listando no campo `Falhas e bloqueios (≤30 linhas)`:
   - o diagnóstico explícito `silent-tool-starvation` (Modo B);
   - as **ferramentas disponíveis** na instância atual (ex.: apenas `read_file`);
   - as **ferramentas ausentes** exigidas pelo papel (ex.: `write_file`, `edit_file` ou `run_command`).
4. Esse retorno imediato permite que o orquestrador acione `define_subagent` ou override por harness com o worker dinâmico completo correspondente ao papel (`<stack>-specialist-worker`, `test-author-worker`, `test-runner-worker`, `diagnostic-readonly-worker` ou `diagnostic-shell-worker`), **sem degradar para execução inline** enquanto a primitiva dinâmica estiver disponível.

### Contrato de imutabilidade `write_files: []` e auditoria pré/pós-unidade

Toda unidade despachada com `write_files: []` (`test-runner-worker`, `diagnostic-readonly-worker` e `diagnostic-shell-worker`) é **estritamente imutável** em relação ao working tree do repositório/worktree:

- **Leitura pura (`diagnostic-readonly-worker`):** executa com `EnableWriteTools: false` e **sem comandos shell**, limitado à leitura de arquivos, logs e bundles já presentes em disco.
- **Execução shell imutável (`test-runner-worker` e `diagnostic-shell-worker`):**
  - Quando `readOnlyShellCapability = desacoplado`, executa com `EnableWriteTools: false`.
  - Quando `readOnlyShellCapability = acoplado-a-write-tools`, o host exige `EnableWriteTools: true` exclusivamente para liberar o comando shell (`run_command`). Essa elevação **NÃO** autoriza criar, modificar ou remover nenhum arquivo no working tree; o worker só pode gravar logs, relatórios e bundles no diretório externo de artefatos da Camada 1 (`<git-common-dir>/sdd-runs/<run-id>/artifacts/`).
  - Quando `readOnlyShellCapability = indisponível`, a execução shell em subagente não está disponível (em single-project o orquestrador aplica degradação controlada com registro em Desvios de Orquestração; em `mode=solution` retorna `blocked` com handoff estruturado, nunca inline).

**Auditoria pré/pós-unidade do working tree (obrigatória em 100% das unidades `write_files: []` sob `readOnlyShellCapability = acoplado-a-write-tools`):**

1. **Snapshot pré-unidade (imediatamente antes do despacho):** o orquestrador captura no `worktree_path`/`project_root` a saída de `git status --porcelain=v1` (incluindo arquivos untracked) e checksum SHA-256 / `stat` (`mtime` + `size` + SHA-256) dos arquivos do working tree, **excluindo a Camada 1** (`<git-common-dir>/sdd-runs/<run-id>/artifacts/`), que fica fora do working tree e é o único destino autorizado para gravação de artefatos pelo runner.
2. **Execução sob `write_files: []`:** o worker (`test-runner-worker` ou `diagnostic-shell-worker`) executa estritamente os comandos autorizados sem alterar nenhum arquivo do working tree.
3. **Snapshot pós-unidade e comparação (imediatamente após o retorno):** o orquestrador recaptura `git status --porcelain=v1` e os mesmos checksums/stats e compara contra o snapshot pré-unidade.
4. **Regra determinística de aprovação ou invalidação:**
   - **Zero divergências no working tree:** o orquestrador registra o desvio `readonly-shell-elevation` (`unit_id`, `actionability: harness-limitation`) no `ledger.json` e aceita o retorno do worker normalmente.
   - **Qualquer arquivo criado, modificado ou removido no working tree:**
     - **invalida imediatamente a unidade como `failed`** (mesmo que o worker tenha reportado `Status: completed` ou testes aprovados);
     - registra a lista exata dos caminhos violadores e o desvio `readonly-shell-elevation` (`unit_id`, `actionability: harness-limitation`) no `ledger.json`;
     - **bloqueia a aprovação da fase** (e a transição para `done`) até reconciliação segura do working tree — **sem `git reset --hard` cego**, preservando diffs preexistentes — e reexecução íntegra da unidade.

## Regra Estrita de Janela Limpa e Ciclo de Vida

1. **Janela limpa obrigatória:** toda `work-unit` DEVE iniciar em um contexto vazio/não bifurcado (ex.: `fork_turns=none`, `fork` omitido ou sessão filha limpa do host). Enviar um prompt menor dentro de uma sessão herdada/bifurcada viola este contrato.
2. **Reciclagem de slot por unidade:** cada worker executa uma única unidade e é aposentado ao concluir para liberar seu slot a um **novo** worker limpo.
3. **Proibição de reutilização entre features ou papéis:** um worker de `implementation` NÃO PODE ser reutilizado para `test-authoring`, `test-execution`, `diagnostic` nem para outra feature. A única continuação admissível é uma retentativa curta da *mesma unidade exata* quando o host não consegue criar substituto limpo — exigindo registro obrigatório do orquestrador em **Desvios de Orquestração**.

## Contexto e execução

1. Leia os trechos recebidos e os arquivos necessários à unidade. Consulte instruções
   locais aplicáveis, incluindo `AGENTS.md` e `CLAUDE.md`; não presuma que o host as herdou.
2. Preserve alterações preexistentes e o trabalho dos demais workers. Precisou de outro
   arquivo, fixture global, dependência ou contrato diferente? Pare e devolva `blocked`
   com o ajuste proposto para o orquestrador reagendar.
3. Cumpra seu papel. As convenções e comandos da stack são referências, não autorização
   para instalar dependências, rodar a suíte inteira ou formatar arquivos fora do escopo.
   Só execute os comandos concedidos quando os recursos e entradas estiverem estáveis.
4. **Payload de retorno estritamente limitado:** grave logs verbosos e bundles estruturados
   em disco (no diretório de artefatos concedido) e retorne apenas o resumo estruturado:
   contagens (`collected/passed/failed/skipped`), tabela `TC -> AC`, **no máximo 30 linhas**
   de trecho de erro relevante e o caminho exato do artefato/bundle analisado. Não despeje
   logs completos nem copie a spec inteira para o retorno.

Não carregue PRD completo, histórico do chat, outras fases, roadmap ou instruções de
orquestração. Não abra novos subagentes. Um contexto novo por unidade evita acumular o
histórico das outras unidades; retries recebem apenas o contrato e o erro necessários.

## Testes, timeouts, bundles e falhas

- Use o framework e os comandos existentes no projeto. Preserve os resultados esperados
  de `tests.md`; não enfraqueça asserções, desative casos ou atualize snapshots para
  esconder uma falha. Stubs de serviços só em código de teste, quando autorizados.
- **Timeouts explícitos obrigatórios:** todo comando de teste, UI test ou build sujeito a
  travamento DEVE rodar sob timeout explícito (ex.: wrapper de timeout do shell/host ou
  flag nativa do runner) para falhar rápido com diagnóstico em vez de bloquear um slot.
- **Parse obrigatório de bundles estruturados:** toda unidade `test-execution` ou
  `diagnostic` que produzir um bundle estruturado (`.xcresult`, JUnit XML, TRX, relatório
  de cobertura) DEVE fazer o parse e incluir o resumo (contagens e falhas por teste) antes
  de concluir. Um bundle gerado em disco mas não analisado **NÃO é evidência válida**.
- **Vínculo ao commit testado:** registre o SHA exato de `HEAD` (`tested_commit`) no momento
  da execução dos testes (e se o working tree estava limpo ou com diffs da fase).
- Falha do produto volta ao especialista de implementação, por meio do orquestrador.
  Falha no teste volta à autoria, em nova unidade com escopo explícito.
- Informe saída diferente de zero, timeout, teste não coletado, caso pulado e recurso
  ausente separadamente. Zero testes executados não comprova os casos atribuídos.
- Não declare falha preexistente sem evidência anterior à alteração; o orquestrador
  decide a classificação final e controla o limite de retries entre workers.
- **Validação real de modelo e `reasoning` (zero simulação textual):** o worker **nunca**
  escolhe, troca nem simula seu próprio modelo ou esforço de raciocínio (`reasoning`) apenas
  via texto no prompt — somente o mecanismo nativo do harness comprova aplicação. Repita o
  modelo e o nível de `reasoning` efetivamente informados pelo host quando disponíveis; caso
  o host não informe o valor aplicado, escreva exatamente `não informado pelo host` em
  `model_effective` e/ou `reasoning_effective`, sem inferir pela identidade do agente ou pelo
  texto do prompt. Quando o host não suportar controle nativo de `reasoning` por chamada/perfil,
  registre o literal exato `não suportado pelo host` em `reasoning_effective` (e em
  `reasoning_resolved` quando aplicável), exigindo confirmação explícita ou ajuste para `inherit`
  pelo orquestrador caso um nível explícito de `reasoning` tenha sido solicitado (`MP004`). Se o
  host aplicar ou informar substituição ou incompatibilidade de modelo ou `reasoning`
  (`MP002`/`MP003`/`MP004`) que contrarie uma preferência/restrição ou override explícito sem
  fallback ou confirmação autorizada — ou override não verificável oriundo de catálogo apenas
  informativo sem acesso da conta verificado (`MP005`) —, devolva `blocked` antes de
  editar/executar informando papel, valor solicitado, motivo e alternativas reais para o
  orquestrador resolver, sem substituição silenciosa por `inherit`. A resolução normal de
  `inherit`, dentro das restrições aplicáveis, não exige confirmação. Registre origem,
  solicitado, resolvido e efetivo tanto de modelo quanto de `reasoning` (`reasoning_origin`,
  `reasoning_requested`, `reasoning_resolved`, `reasoning_effective`); herança não autoriza
  substituir um override incompatível.

### Contrato de validação Apple/Xcode

Em projetos `*.xcodeproj` / `*.xcworkspace`, toda unidade de build, `test-execution` ou `diagnostic` deve cumprir integralmente as regras abaixo:

- **Invariante de `-derivedDataPath`:** passe o mesmo `derived_data_path` explícito e idêntico na flag `-derivedDataPath` tanto em `xcodebuild build` / `xcodebuild build-for-testing` quanto em `xcodebuild test-without-building`. É **proibido** reaproveitar silenciosamente um diretório `DerivedData` distinto (como `~/Library/Developer/Xcode/DerivedData` padrão) ou executar `xcodebuild test-without-building` sem confirmar que o build mais recente para o mesmo `base_commit`/`tested_commit` escreveu exatamente naquele `<derived_data_path>`.
- **Tratamento de divergência:** ao detectar `-derivedDataPath` ausente, divergente ou sem artefato `.xctestrun` compatível com o estado atual do commit/working tree, aborte `test-without-building` imediatamente e execute `xcodebuild build-for-testing` + `xcodebuild test-without-building` (ou `xcodebuild test` completo) usando o `-derivedDataPath` canônico antes de emitir evidências.
- **Classificação ambiental macOS (`LocalAuthentication` / `shield`):** reconheça como bloqueio ambiental de sessão gráfica macOS os sinais `com.apple.LocalAuthentication Code=-4` (`"System authentication is running."`) e `elementWindow < shield` em `XCUITest` (bem como `ui_test_env_status = soft-fail:local-auth-shield` vindo do Passo 4.2). Classifique **apenas `XCUITest`** como `Soft-fail` ambiental explícito, mantendo a execução integral das suítes unitárias e de integração (`Swift Testing` / `XCTest` não-UI). Emita no retorno o comando `xcodebuild` completo e reproduzível — incluindo `-derivedDataPath` e `-resultBundlePath` — para execução posterior em sessão gráfica desbloqueada. **Nunca** marque casos E2E não executados como `passed` nem critérios de aceite dependentes de E2E como `✓`.

## Retorno obrigatório

```text
Unidade: <ID> | Feature: <ID> | Fase: <nome> | Papel: <papel>
Status: completed | blocked | failed
Worktree/Raiz: <caminho> | Commit base: <SHA> | Commit testado: <SHA ou n/a>
Harness: <nome>
Origem do modelo: default | preference | explicit
Modelo solicitado: <nome/inherit/ID> | Resolvido: <herança ou ID do harness>
Modelo efetivo: <ID ou não informado pelo host>
Origem do reasoning: default | preference | explicit (reasoning_origin)
Reasoning solicitado: <nível/inherit> (reasoning_requested) | Reasoning resolvido: <inherit, nível resolvido ou não suportado pelo host> (reasoning_resolved)
Reasoning efetivo: <nível informado pelo host, não suportado pelo host ou não informado pelo host> (reasoning_effective)
Arquivos criados/modificados: <lista exata ou nenhum>
Contratos entregues: <assinaturas/exports relevantes>
Comandos: <diretório, comando, timeout, código de saída, resumo ou não executado e motivo>
Contagem de testes: <collected/passed/failed/skipped ou n/a>
Artefatos/logs analisados: <caminhos exatos em disco + status do parse (parsed/n/a) ou nenhum>
Casos/ACs: <TC -> AC -> arquivo::teste -> passed/failed/skipped/pending>
Falhas e bloqueios (≤30 linhas): <reprodução curta, trecho de erro limitado e dependência necessária>
Desvios: <o que mudou e por quê>
Pendências para integração: <lista ou nenhuma>
```

`completed` significa apenas que o papel da unidade terminou. Não significa que a fase
passou, que o critério de aceite foi satisfeito ou que a feature pode virar `done`.

Nunca faça stage, commit, reset, troca de branch ou escrita no roadmap, PRD, `spec.md`,
`plan.md` e `tests.md`. A integração, a aprovação da fase e o progresso pertencem ao
`sdd-feature-builder`.
