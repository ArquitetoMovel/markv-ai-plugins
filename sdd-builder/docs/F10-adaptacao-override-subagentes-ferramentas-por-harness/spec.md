# Especificação Técnica: Adaptação e Override de Subagentes e Ferramentas por Harness Executor

## 1. Visão Técnica Geral

### O quê

Esta especificação define a evolução coordenada do `sdd-builder-plugin` para fornecer uma **camada unificada de adaptação e override determinístico de subagentes, perfis de ferramentas e isolamento de shell** em tempo de execução para os **6 harnesses executores** suportados (**Antigravity Agy CLI**, **Codex**, **Claude Code**, **OpenCode 2.2.6**, **Pi** e **Agent do Grok Build / antigo Cursor**), **sem regressão nos 5 empacotamentos físicos existentes** e preservando exatamente os **13 agentes sincronizados** (sem 14º agente nem diretórios físicos novos para Codex ou Pi).

A entrega consolida quatro pilares integrados:

1. **Matriz unificada dos 6 harnesses e novas capacidades operacionais:** formalização em `skills/feature-builder/references/model-selection.md` e documentos correlatos das capacidades `harnessToolProfile` e `readOnlyShellCapability` (`desacoplado` | `acoplado-a-write-tools` | `indisponível`), acompanhada da cobertura determinística dos dois modos reais de incompatibilidade em runtime — **Modo A** (rejeição explícita no registro de ferramentas) e **Modo B** (ausência silenciosa de ferramentas requeridas pelo papel, `silent-tool-starvation`).
2. **Separação formal de workers dinâmicos (`define_subagent`) e eliminação de colisões de nomes:** dissociação explícita entre workers escritores (`spec-builder-worker`, `<stack>-specialist-worker`, `test-author-worker`), workers de leitura pura (`prd-reviewer-worker`, `diagnostic-readonly-worker` com `EnableWriteTools: false`) e workers de execução shell sob contrato imutável `write_files: []` (`test-runner-worker`, `diagnostic-shell-worker`), extinguindo a colisão de nomes em `test-specialist-worker` e em `diagnostic-worker`.
3. **Taxonomia refinada de Desvios de Orquestração e auditoria pré/pós-unidade do working tree:** introdução do tipo de desvio `readonly-shell-elevation` (estritamente separado de `tool-registry-fallback`), obrigatoriedade dos campos `unit_id` e `actionability` (`user-action` | `harness-limitation`) em todo desvio, comando `requeue_opportunity` completo e executável em todas as skills/referências, e protocolo determinístico de auditoria pré/pós-unidade do working tree (`git status --porcelain=v1` + checksum/stat) obrigatório sempre que `readOnlyShellCapability=acoplado-a-write-tools` em unidades `write_files: []`.
4. **Endurecimento atômico do empacotamento e instalação Antigravity (`scripts/antigravity_packaging.py`):** adição de `--check-installed [dest_dir]`, atalho composto `--install [dest_dir]` (`sync` + `check` + `export` atômico) e substituição atômica em `--export-bundle --force` por meio de staging temporário irmão no mesmo filesystem + pós-validação completa antes da troca, com preservação garantida da instalação anterior em qualquer cenário de falha.

### Por quê

A execução empírica do fluxo SDD no Antigravity CLI revelou dois problemas estruturais que vão além da rejeição explícita de nomes de ferramentas Claude Code (`unknown component: tool "Read" not found in registry`):

- **Ausência silenciosa de ferramentas (`silent-tool-starvation`):** perfis pré-declarados em `antigravity-agents/sdd-*.md` que omitem `tools:` no frontmatter são carregados pelo Antigravity CLI apenas com ferramentas de leitura (`read_file`, etc.), **sem `write_file`, `edit_file` ou `run_command`**, fazendo com que especialistas de escrita ou testes sejam instanciados sem capacidade de cumprir seu papel.
- **Acoplamento estrutural de shell e colisão de nomes no fallback `define_subagent`:** no Antigravity CLI, o uso de `run_command` por um subagente dinâmico exige `EnableWriteTools: true`. O mapeamento anterior (F08/F09) colidia `test-specialist-worker` entre `test-authoring` (`EnableWriteTools: true`) e `test-execution` (`EnableWriteTools: false`), agrupava `diagnostic` em um único `diagnostic-worker` sem distinguir leitura pura de execução shell, não diferenciava um desvio acionável pelo usuário (atualizar bundle) de uma limitação estrutural do host (`readonly-shell-elevation`) e não auditava mutações acidentais no working tree quando o host exige elevação de escrita para rodar shell.
- **Risco operacional no empacotamento CLI:** a implementação atual de `--export-bundle --force` em `scripts/antigravity_packaging.py` remove o diretório de destino (`shutil.rmtree`) antes de copiar e pós-validar o novo bundle; qualquer erro intermediário destrói a instalação funcional anterior. Além disso, faltam comandos de verificação do destino instalado (`--check-installed`) e instalação completa em passo único (`--install`).

### Escopo

**Incluído (escopo integral de F10 — sem divisão Core/Full no PRD):**

- **Contratos consumidos:**
  - **F01:** estrutura canônica de manifests, 13 agentes (`agents/sdd-*.md`), espelhos Copilot (`copilot-agents/sdd-*.agent.md`) e 7 skills compartilhadas (`skills/`).
  - **F03:** protocolo de despacho em lote (`spec-builder` Batch Mode B.5, Revisão Pré-Voo e `spec-worker`).
  - **F04:** contrato `work-unit`, matriz de capacidades (`model-selection.md`), agendamento paralelo (`parallel-execution.md`), persistência da Camada 1 (`wave-execution.md`, `ledger.json`, `checkpoint.md`) e fluxo de `feature-builder`.
  - **F05:** ponto de entrada único e delegação em `sdd-builder` (nas 3 árvores).
  - **F06:** regra de obrigatoriedade de isolamento em `mode=solution` (`solution-builder` e `sdd-solution-builder` nas 3 árvores).
  - **F08:** empacotamento Antigravity (`scripts/antigravity_packaging.py`, `tests/test_packaging.py`, `tests/test_contracts.py`), capacidades `subagentToolRegistry`/`dynamicSubagentFallback` e protocolo `define_subagent`.
  - **F09:** skill `orchestrator-builder` (`SKILL.md`, `references/dag-scheduler.md`, `tests/test_orchestrator_contracts.py`), pool único e extensão aditiva da Camada 1.
- **Contratos fornecidos (consumidos por F11):**
  - Matriz unificada de detecção dos **6 harnesses executores** (`Antigravity Agy CLI`, `Codex`, `Claude Code`, `OpenCode`, `Pi`, `Agent do Grok Build / antigo Cursor`), perfil `harnessToolProfile`, capacidade `readOnlyShellCapability` e protocolo determinístico de resolução/override de subagentes por papel.
- Evolução dos documentos de skills e referências (`model-selection.md`, `parallel-execution.md`, `wave-execution.md`, `work-unit/SKILL.md`, `spec-builder/SKILL.md`, `feature-builder/SKILL.md`, `orchestrator-builder/SKILL.md`, `orchestrator-builder/references/dag-scheduler.md`).
- Sincronização em lockstep dos 4 agentes coordenadores (`sdd-builder`, `sdd-solution-builder`, `sdd-spec-builder`, `sdd-feature-builder`) nas 3 árvores (`agents/`, `copilot-agents/`, `antigravity-agents/`) preservando os 13 agentes totais.
- Evolução de `scripts/antigravity_packaging.py` (`--check-installed`, `--install`, `--export-bundle --force` atômico via staging + pós-validação).
- Atualização de `sdd-builder/README.md` (6 harnesses em runtime vs. 5 empacotamentos físicos, novos comandos CLI e protocolo atualizado).
- Nova suíte contratual `sdd-builder/tests/test_harness_adaptation.py`, expansão de `sdd-builder/tests/test_packaging.py` e evolução retrocompatível de `sdd-builder/tests/test_contracts.py` e `sdd-builder/tests/test_orchestrator_contracts.py`, preservando 100% de verde em `sdd-builder/opencode` (`npm run check && npm test`).

**Excluído (Fora do escopo):**

- Criação de um 14º agente dedicado ou de diretórios físicos de empacotamento novos específicos para **Codex** ou **Pi** (a adaptação desses harnesses ocorre em runtime sobre os 13 agentes canônicos e as 7 skills compartilhadas).
- Implementação da flag opt-in `--model-plan`, descoberta de catálogo de modelos por harness ou campos de auditoria `reasoning_*` (escopo da **F11**).
- Remoção ou alteração incompatível do schema de `agents/sdd-*.md` (Claude Code / Grok Build-Cursor), `copilot-agents/sdd-*.agent.md` (Copilot CLI), `.antigravity-plugin/plugin.json`, `opencode/` ou schema `1.0` de `docs/prd_map_progress.json`.
- Reimplementação de runtimes internos dos harnesses executores ou criação de serviços/daemons externos.

---

## 2. Impacto Arquitetural

A arquitetura mantém inalterados os **5 empacotamentos físicos** (**Claude Code**, **Agent do Grok Build / Cursor**, **GitHub Copilot CLI**, **OpenCode 2.2.6** e **Antigravity CLI**) e os **13 agentes canônicos**, acrescentando uma camada declarativa unificada de **resolução e adaptação em runtime para os 6 harnesses executores** e endurecendo o empacotador CLI do Antigravity com garantia de atomicidade transacional no filesystem.

### Componentes afetados

- **Skills e referências compartilhadas (`sdd-builder/skills/`):**
  - `sdd-builder/skills/feature-builder/references/model-selection.md` (Modificado)
  - `sdd-builder/skills/feature-builder/references/parallel-execution.md` (Modificado)
  - `sdd-builder/skills/feature-builder/references/wave-execution.md` (Modificado)
  - `sdd-builder/skills/work-unit/SKILL.md` (Modificado)
  - `sdd-builder/skills/spec-builder/SKILL.md` (Modificado)
  - `sdd-builder/skills/feature-builder/SKILL.md` (Modificado)
  - `sdd-builder/skills/orchestrator-builder/SKILL.md` (Modificado)
  - `sdd-builder/skills/orchestrator-builder/references/dag-scheduler.md` (Modificado)
- **Agentes coordenadores sincronizados nas 3 árvores (`agents/`, `copilot-agents/`, `antigravity-agents/`):**
  - `sdd-builder`, `sdd-solution-builder`, `sdd-spec-builder`, `sdd-feature-builder` (4 slugs × 3 árvores = 12 arquivos atualizados em lockstep; os outros 9 agentes permanecem intactos mantendo 13 agentes totais).
- **Empacotamento CLI Antigravity:**
  - `sdd-builder/scripts/antigravity_packaging.py` (Modificado)
- **Documentação:**
  - `sdd-builder/README.md` (Modificado)
- **Suítes automatizadas de testes:**
  - `sdd-builder/tests/test_harness_adaptation.py` (Novo)
  - `sdd-builder/tests/test_packaging.py` (Modificado)
  - `sdd-builder/tests/test_contracts.py` (Modificado — evolução limpa das asserções de nomes de workers sem perda de cobertura F08)
  - `sdd-builder/tests/test_orchestrator_contracts.py` (Modificado — evolução limpa das asserções de nomes de workers sem perda de cobertura F09)

### Fluxo de detecção de harness, resolução de incompatibilidades e auditoria shell

```mermaid
graph TD
    Start["Orquestrador (sdd-builder / spec-builder / feature-builder / orchestrator-builder)"] --> Detect["Detectar Harness entre 6 Executores (harnessToolProfile + readOnlyShellCapability + subagentToolRegistry)"]
    Detect --> Invoke["Despacho de Subagente Especialista por Papel"]
    Invoke -->|"Ferramentas completas (nativo-compatível)"| CleanRun["Execução em Janela Limpa (min max-workers, workerSlotCap)"]
    Invoke -->|"Modo A: erro unknown component tool not found in registry"| DynCheck{"Primitiva dinâmica disponível (define_subagent)?"}
    Invoke -->|"Modo B: ausência silenciosa de ferramentas requeridas (silent-tool-starvation)"| DynCheck
    DynCheck -->|"Sim"| RoleSplit{"Classificação do Papel"}
    RoleSplit -->|"Escritor (spec / impl / integration / test-authoring)"| WriteW["spec-builder-worker / stack-specialist-worker / test-author-worker (EnableWriteTools=true)"]
    RoleSplit -->|"Leitura pura (prd-review / diagnostic-readonly)"| ReadW["prd-reviewer-worker / diagnostic-readonly-worker (EnableWriteTools=false)"]
    RoleSplit -->|"Shell imutável write_files=[] (test-execution / diagnostic-shell)"| ShellCap{"readOnlyShellCapability?"}
    ShellCap -->|"desacoplado"| ShellNoWrite["test-runner-worker / diagnostic-shell-worker (EnableWriteTools=false)"]
    ShellCap -->|"acoplado-a-write-tools"| ShellAudit["Snapshot Pré-Unidade -> Worker EnableWriteTools=true + write_files=[] -> Snapshot Pós-Unidade"]
    ShellAudit -->|"Working tree intacto"| RegElev["Registrar readonly-shell-elevation (harness-limitation) + Concluir Unidade"]
    ShellAudit -->|"Mutação detectada"| FailUnit["Invalidar Unidade como failed + Bloquear Fase + Registrar Arquivos Violadores"]
    ShellCap -->|"indisponível"| ModeCheck{"Modo de Execução?"}
    WriteW --> LogReg["Registrar tool-registry-fallback (user-action + comando requeue completo)"]
    ReadW --> LogReg
    ShellNoWrite --> LogReg
    LogReg --> CleanRun
    DynCheck -->|"Não"| ModeCheck
    ModeCheck -->|"single-project"| ControlledInline["Degradação Controlada + Desvios de Orquestração"]
    ModeCheck -->|"mode=solution"| BlockedHandoff["Retornar blocked com Handoff Estruturado (nunca inline)"]
```

### Fluxo atômico de instalação e exportação CLI Antigravity

```mermaid
graph TD
    Cmd["antigravity_packaging.py --install DEST_DIR"] --> Sync["1. sync_agents (13 perfis em antigravity-agents/)"]
    Sync --> Check["2. run_check (4 plugin + 4 marketplace + opencode + 13 agentes)"]
    Check -->|"Erros > 0"| AbortNoTouch["Abortar (exit 1) preservando DEST_DIR intocado"]
    Check -->|"Status ok"| Stage["3. Criar staging temporário irmão no mesmo filesystem"]
    Stage --> Copy["4. Copiar plugin.json + 13 agents + 7 skills + README.md no staging"]
    Copy --> PostVal["5. Pós-validação completa no staging (0 tools proibidas + hashes SHA-256)"]
    PostVal -->|"Falha"| Cleanup["Remover staging + Preservar DEST_DIR anterior + exit != 0"]
    PostVal -->|"OK"| AtomicSwap["6. Troca atômica (backup temporário se existir -> os.replace -> remover backup)"]
    AtomicSwap --> Done["Instalação verificável por --check-installed DEST_DIR"]
```

---

## 3. Decisões Técnicas e Premissas

### Tecnologia primária detectada

Pelo Pattern Discovery em duas camadas sobre o `HEAD` atual (`cc590ca43aa1d778144475ce637e1ea0180acd3d`, `v1.7.0`, pós-F08 e pós-F09), a tecnologia primária da base do `sdd-builder-plugin` é:

1. **Artefatos declarativos Markdown/YAML + JSON multi-host** (`skills/*/SKILL.md`, `skills/*/references/*.md`, `agents/sdd-*.md`, `copilot-agents/sdd-*.agent.md`, `antigravity-agents/sdd-*.md`, 4 manifests de plugin e 4 manifests de marketplace).
2. **Python 3.9+ (`stdlib` pura + `unittest`, zero dependências externas)** em `sdd-builder/scripts/antigravity_packaging.py` e `sdd-builder/tests/` (preservando a decisão `D02` do roadmap: `from __future__ import annotations`, sem `tomllib` nem `match/case`, compatível com o Python nativo do macOS/Xcode).
3. **Node.js 22+ / TypeScript ESM (`node:test`)** exclusivamente em `sdd-builder/opencode/` (validado por `npm run check && npm test` como teste de regressão multi-host, sem alterações estruturais requeridas por F10).

### Padrões observados no Pattern Discovery (Camadas 1 e 2)

- **Parser YAML determinístico em stdlib pura:** `antigravity_packaging.py` e `test_packaging.py` implementam parsers dedicados sem PyYAML, preservando o corpo Markdown byte-a-byte após o segundo delimitador `---`.
- **Códigos de erro determinísticos e saída JSON opcional (`--json`):** `PKG001`–`PKG006`, `AGY001`–`AGY002` com exit codes `0` (sucesso), `1` (erro de validação/empacotamento) e `2` (erro de invocação CLI/caminho).
- **Constantes de proteção de layout:** `EXPECTED_AGENT_COUNT = 13`, `COORDINATOR_SLUGS` (5 coordenadores), `SHARED_SKILLS` (7 skills compartilhadas).
- **Testes contratuais por extração de seções Markdown e blocos cercados:** `test_contracts.py` e `test_orchestrator_contracts.py` usam `_extract_markdown_section`, `_extract_fenced_blocks`, `json.loads` sobre templates de `ledger.json` e `_plain_normalized` com regexes explícitas.
- **Ponto de atenção descoberto no código real (Camada 2):** em `scripts/antigravity_packaging.py` (linhas 751–758), `export_bundle(..., force=True)` chama `shutil.rmtree(dest_dir)` **antes** de criar e pós-validar o novo bundle; e em `tests/test_contracts.py` (linhas 1059–1071) e `tests/test_orchestrator_contracts.py` (linhas 951–980), existem asserções literais para `test-specialist-worker` e `diagnostic-worker` que devem evoluir de forma limpa com F10 sem enfraquecer nenhuma garantia de F08/F09.

### Decisões técnicas

| Decisão | Abordagem Escolhida | Alternativa Considerada | Trade-off |
| --- | --- | --- | --- |
| Cobertura de 6 harnesses sobre 5 empacotamentos físicos | Mapear os 6 harnesses (`Antigravity Agy CLI`, `Codex`, `Claude Code`, `OpenCode`, `Pi`, `Agent do Grok Build / antigo Cursor`) na matriz de runtime (`harnessToolProfile` + `readOnlyShellCapability`), mantendo exatamente os 5 empacotamentos físicos existentes e 13 agentes sincronizados. | Criar novos diretórios `codex-agents/` e `pi-agents/` ou adicionar um 14º agente adaptador. | Elimina duplicação e drift entre árvores físicas, atende à restrição explícita do PRD (Seção 7) e mantém o pacote enxuto; harnesses sem manifesto dedicado (Codex, Pi) são resolvidos deterministicamente em runtime pelas skills compartilhadas. |
| Separação de nomes de workers dinâmicos (`define_subagent`) | Substituir o par colidido `test-specialist-worker` / `diagnostic-worker` por 4 identificadores inequívocos: `test-author-worker` (`test-authoring`), `test-runner-worker` (`test-execution`), `diagnostic-readonly-worker` (leitura pura) e `diagnostic-shell-worker` (diagnóstico com shell), preservando `spec-builder-worker`, `prd-reviewer-worker` e `<stack>-specialist-worker`. | Manter `test-specialist-worker` com flag booleana mutável entre chamadas ou usar sufixos aleatórios por unidade. | Extingue 100% das colisões de nome/cache no registro dinâmico do host (onde dois `define_subagent` com o mesmo nome sobrescrevem `EnableWriteTools`) e deixa o papel legível no `ledger.json`; exige atualização limpa das asserções literais de nome em `tests/test_contracts.py` e `tests/test_orchestrator_contracts.py`. |
| Política para `readOnlyShellCapability=acoplado-a-write-tools` | Permitir `EnableWriteTools: true` em `test-runner-worker` e `diagnostic-shell-worker` **somente** sob três guardas simultâneas: (1) contrato explícito `write_files: []`, (2) auditoria pré/pós-unidade do working tree (`git status --porcelain=v1` + checksum/stat) com invalidação imediata como `failed` em qualquer mutação, e (3) registro obrigatório do desvio `readonly-shell-elevation` (`actionability: harness-limitation`). | Proibir `test-execution` em subagentes no Antigravity CLI (forçando execução inline no orquestrador) ou elevar `EnableWriteTools: true` silenciosamente sem auditoria. | Preserva janelas limpas, paralelismo e contexto enxuto do orquestrador mesmo em hosts que acoplam `run_command` a `EnableWriteTools: true`, ao mesmo tempo em que impede mutações silenciosas e distingue limitações do harness de ações corretivas do usuário. |
| Evolução retrocompatível dos valores de `subagentToolRegistry` | Adicionar o valor `silent-tool-starvation` ao conjunto canônico existente (`nativo-compatível`, `incompatível-claude-tools`, `silent-tool-starvation`, `não-aplicável`), tratando Modo A (`incompatível-claude-tools`) e Modo B (`silent-tool-starvation`) na mesma matriz de resolução. | Substituir `incompatível-claude-tools` por um valor genérico único `incompatível`. | Mantém 100% de retrocompatibilidade com ledgers e testes existentes de F08/F09, diferenciando claramente rejeição explícita no registro (Modo A) de ausência silenciosa de ferramentas no worker instanciado (Modo B). |
| Estratégia de atomicidade em `export_bundle(..., force=True)` | Criar staging temporário irmão no mesmo diretório pai (`dest_dir.parent`), copiar todos os artefatos, executar função dedicada `_validate_staged_bundle` sobre o staging e realizar a troca via rename no mesmo filesystem (`os.replace` / swap com diretório backup irmão temporário + rollback automático se a promoção falhar). | Copiar diretamente sobre `dest_dir` após `shutil.rmtree(dest_dir)` (implementação atual) ou usar `tempfile.gettempdir()` (que pode estar em outro filesystem e quebrar `os.replace` com `EXDEV`). | Criar o staging no mesmo `dest_dir.parent` garante mesmo dispositivo/filesystem (atomicidade POSIX de rename sem `EXDEV`) e preserva integralmente a instalação anterior em caso de falha de cópia ou pós-validação; o custo é espaço temporário equivalente a uma cópia do plugin (~200 KB) durante milissegundos. |
| Novo código de erro CLI para divergência de instalação (`--check-installed`) | Introduzir o código determinístico `AGY003` para drift de instalação (versão/hash divergente, arquivo ausente ou extra inesperado no bundle instalado em `dest_dir`), reutilizando `PKG001` (JSON inválido), `AGY001` (ferramenta Claude proibida) e `AGY002` (destino inexistente ou invocação inválida). | Reutilizar apenas `PKG005` para todos os erros de `--check-installed`. | Mantém semântica precisa entre validação do repositório fonte (`--check`: `PKG001`–`PKG006`, `AGY001`) e auditoria de um destino instalado (`--check-installed`: `AGY003` para drift de instalação além de `AGY001`/`AGY002`/`PKG001`). |
| Organização da suíte de testes de F10 | Criar `sdd-builder/tests/test_harness_adaptation.py` para os contratos da F10, estender `sdd-builder/tests/test_packaging.py` para `--check-installed`, `--install` e atomicidade de `--export-bundle --force`, e atualizar pontualmente `test_contracts.py` e `test_orchestrator_contracts.py` nos nomes de workers evoluídos. | Concentrar todos os novos testes dentro de `tests/test_contracts.py`. | Replica o padrão limpo de F09 (`test_orchestrator_contracts.py`), evita inchar `test_contracts.py` (já com 1300 linhas) e facilita manutenção e execução seletiva por feature. |

### Premissas e rastreabilidade (Auto-Accept Policy)

Todas as premissas abaixo foram aplicadas seguindo a **Auto-Accept Policy** (sem entrevista interativa), com rastreabilidade direta ao PRD (`docs/PRD.md`, F10), ao Pattern Discovery e às evidências empíricas da sessão:

1. **Escopo integral de F10** *(Política: Feature sem divisão Core/Full)* — F10 não possui blocos `Core Scope` / `Full Scope additions`; todas as capacidades, tratamentos de erro e os 7 critérios de aceitação da Seção 9 + integração cross-feature estão incluídos.
2. **Nome canônico para `test-authoring` no fallback dinâmico** *(Política: Especificação parcial no PRD — PRD cita "`test-author-worker` (ou `test-specialist-worker`)")* — Adotado **`test-author-worker`** como nome canônico exclusivo para `test-authoring` (em pareamento simétrico com `test-runner-worker` para `test-execution`), eliminando definitivamente qualquer ambiguidade residual com o legado `test-specialist-worker`.
3. **Diretório padrão de instalação Antigravity** *(Política: Padrão observado em `README.md` linha 462 e no PRD F10)* — Fixado `DEFAULT_ANTIGRAVITY_DEST = Path.home() / ".gemini" / "config" / "plugins" / "sdd-builder-plugin"` para `--check-installed` e `--install` quando `dest_dir` for omitido na linha de comando.
4. **Exclusão controlada do diretório de artefatos na auditoria pré/pós-unidade** *(Política: Melhor prática técnica alinhada à Camada 1 de `wave-execution.md`)* — Como `test-runner-worker` e `diagnostic-shell-worker` gravam logs e bundles em `<git-common-dir>/sdd-runs/<run-id>/artifacts/` (fora do working tree rastreado pelo Git), a auditoria pré/pós-unidade monitora exclusivamente o working tree do repositório/worktree (`git status --porcelain=v1` + checksum/stat dos arquivos do working tree), garantindo zero falsos positivos por gravação de artefatos autorizados na Camada 1 e detecção imediata de qualquer arquivo criado, editado ou removido dentro do working tree.
5. **Preservação dos manifests e da versão atual do plugin** *(Política: Padrão mais frequente / decisões de F08 e F09)* — Nenhum campo específico de Codex, Pi ou Antigravity é adicionado a `.claude-plugin/plugin.json`, `.cursor-plugin/plugin.json` ou `plugin.json`; a sincronização de versão segue validada por igualdade cruzada sem versão hardcoded nos testes.
6. **Idioma de saída `pt-BR`** *(Política: Regra de idioma via `docs/prd_map_progress.json` `lang: "pt-BR"`)* — Toda a prosa técnica, contratos, mensagens de erro e casos de teste são redigidos em `pt-BR`, mantendo identificadores de código, nomes de flags/campos, literais de enum e comandos CLI na forma original.

---

## 4. Visão Geral de Componentes

### Skills e Referências Compartilhadas

| Caminho do Arquivo | Novo/Modificado | Propósito | Responsabilidades Principais |
| --- | --- | --- | --- |
| `sdd-builder/skills/feature-builder/references/model-selection.md` | Modificado | Matriz canônica de detecção dos 6 harnesses e capacidades operacionais | Documentar a tabela de detecção e perfil de ferramentas (`harnessToolProfile`) para os **6 harnesses executores** (`Antigravity Agy CLI`, `Codex`, `Claude Code`, `OpenCode`, `Pi`, `Agent do Grok Build / antigo Cursor`); adicionar `harnessToolProfile` e `readOnlyShellCapability` (`desacoplado` \| `acoplado-a-write-tools` \| `indisponível`) à Seção 2 (8 capacidades operacionais); estender `subagentToolRegistry` com `silent-tool-starvation`; atualizar o exemplo do Plano Inicial (Seção 3). |
| `sdd-builder/skills/feature-builder/references/parallel-execution.md` | Modificado | Protocolo de resolução/override de subagentes, workers sem colisão e auditoria shell | Expandir o protocolo de fallback para cobrir Modo A (rejeição explícita) e Modo B (`silent-tool-starvation`); substituir a tabela de workers dinâmicos separando escritores (`spec-builder-worker`, `<stack>-specialist-worker`, `test-author-worker`), leitura pura (`prd-reviewer-worker`, `diagnostic-readonly-worker`) e execução shell imutável (`test-runner-worker`, `diagnostic-shell-worker`); especificar a regra de `EnableWriteTools` conforme `readOnlyShellCapability`, o protocolo de auditoria pré/pós-unidade do working tree, `readonly-shell-elevation` vs. `tool-registry-fallback`, `actionability` (`user-action` \| `harness-limitation`) e o comando `requeue_opportunity` completo executável. |
| `sdd-builder/skills/feature-builder/references/wave-execution.md` | Modificado | Schema da Camada 1 (`ledger.json` e `checkpoint.md`) e taxonomia de desvios | Estender `capabilities` em `ledger.json` e `checkpoint.md` com `harnessToolProfile` e `readOnlyShellCapability` (e `silent-tool-starvation` em `subagentToolRegistry`); adicionar `readonly-shell-elevation` em `orchestration_deviations[].type`; tornar `unit_id` e `actionability` (`user-action` \| `harness-limitation`) obrigatórios em cada desvio; atualizar exemplos JSON/Markdown com o comando `requeue_opportunity` completo e registrar evidência de falha de auditoria pré/pós-unidade. |
| `sdd-builder/skills/work-unit/SKILL.md` | Modificado | Contrato curto dos workers de execução e diagnóstico | Documentar o protocolo de detecção e reporte imediato de `silent-tool-starvation` (worker recusando/retornando `blocked` se não tiver as ferramentas mínimas do papel), distinguir `diagnostic` leitura pura vs. `diagnostic` shell e formalizar o contrato de imutabilidade `write_files: []` com auditoria pré/pós-unidade do working tree sob `readOnlyShellCapability=acoplado-a-write-tools` (invalidação imediata como `failed` em qualquer mutação). |
| `sdd-builder/skills/spec-builder/SKILL.md` | Modificado | Batch Mode (B.5) e Revisão Pré-Voo com adaptação por harness | Atualizar B.5, modo delegado pré-voo, Rules e Edge Cases para cobrir Modo A e Modo B (`silent-tool-starvation`), manter `spec-builder-worker` (`EnableWriteTools: true`) e `prd-reviewer-worker` (`EnableWriteTools: false`), exigir `unit_id` e `actionability` em `Desvios de Orquestração` e usar o comando completo executável em `requeue_opportunity`. |
| `sdd-builder/skills/feature-builder/SKILL.md` | Modificado | Fluxo da Etapa 3 (Passos 4.2, 5.1, 7.2, 7.4, 10, Rules e Edge Cases) | Incorporar `harnessToolProfile` e `readOnlyShellCapability` no Plano Inicial (Passo 5.1) e no Relatório Final (Passo 10); alinhar Passos 4.2, 5.1, 7.2, 7.4 e Edge Cases ao Modo A + Modo B, aos nomes de workers sem colisão (`test-author-worker`, `test-runner-worker`, `diagnostic-readonly-worker`, `diagnostic-shell-worker`), à auditoria pré/pós-unidade do working tree, ao desvio `readonly-shell-elevation`, a `unit_id`/`actionability` e ao comando `requeue_opportunity` completo. |
| `sdd-builder/skills/orchestrator-builder/SKILL.md` | Modificado | Pipeline contínuo `Spec + Dev` com adaptação por harness | Atualizar Seções 1.3, 1.4, 1.5, Passo 4 e Regras para exibir `harnessToolProfile` e `readOnlyShellCapability`, cobrir Modo A + Modo B, substituir os nomes colididos pelos novos workers (`test-author-worker`, `test-runner-worker`, `diagnostic-readonly-worker`, `diagnostic-shell-worker`), exigir auditoria pré/pós-unidade sob `acoplado-a-write-tools`, separar `readonly-shell-elevation` de `tool-registry-fallback` com `unit_id`/`actionability` e usar o comando `requeue_opportunity` completo. |
| `sdd-builder/skills/orchestrator-builder/references/dag-scheduler.md` | Modificado | Referência do agendador DAG e templates de `ledger.json`/`checkpoint.md` | Atualizar Seções 1.2, 6.1 e 6.2 com `harnessToolProfile`, `readOnlyShellCapability`, `readonly-shell-elevation`, `actionability`, `unit_id`, comando `requeue_opportunity` completo e falha de auditoria pré/pós-unidade no isolamento por ramo. |

### Agentes Coordenadores Sincronizados nas 3 Árvores (Preservando 13 Agentes Totais)

| Caminho do Arquivo (Canônico + Espelhos) | Novo/Modificado | Propósito | Responsabilidades Principais |
| --- | --- | --- | --- |
| `sdd-builder/agents/sdd-builder.md` + `copilot-agents/sdd-builder.agent.md` + `antigravity-agents/sdd-builder.md` | Modificado | Entry-point e orquestrador geral | Atualizar seção de fallback de ferramentas para cobrir Modo A + Modo B (`silent-tool-starvation`), os novos nomes de workers sem colisão, `readOnlyShellCapability` com auditoria pré/pós-unidade e `readonly-shell-elevation` (`actionability`), mantendo paridade byte-a-byte nas 3 árvores. |
| `sdd-builder/agents/sdd-solution-builder.md` + `copilot-agents/sdd-solution-builder.agent.md` + `antigravity-agents/sdd-solution-builder.md` | Modificado | Coordenador multiprojeto | Atualizar item 6 para cobrir Modo A + Modo B, os novos nomes de workers sem colisão, `readOnlyShellCapability` e reforçar retorno obrigatório `blocked` com handoff estruturado (nunca inline) em `mode=solution` diante de qualquer indisponibilidade de isolamento ou shell sem primitiva dinâmica. |
| `sdd-builder/agents/sdd-spec-builder.md` + `copilot-agents/sdd-spec-builder.agent.md` + `antigravity-agents/sdd-spec-builder.md` | Modificado | Agente da Etapa 2 (`spec-builder`) | Atualizar seção **Delegação no modo batch** para cobrir Modo A + Modo B (`silent-tool-starvation`), `spec-builder-worker` / `prd-reviewer-worker`, `actionability` (`user-action`) e comando `requeue_opportunity` completo. |
| `sdd-builder/agents/sdd-feature-builder.md` + `copilot-agents/sdd-feature-builder.agent.md` + `antigravity-agents/sdd-feature-builder.md` | Modificado | Agente da Etapa 3 (`feature-builder`) | Expor `harnessToolProfile` e `readOnlyShellCapability` no plano inicial e relatório final; atualizar seção de fallback com Modo A + Modo B, workers sem colisão (`test-author-worker`, `test-runner-worker`, `diagnostic-readonly-worker`, `diagnostic-shell-worker`), auditoria pré/pós-unidade e `readonly-shell-elevation` com `unit_id`/`actionability`. |

### Empacotamento CLI Antigravity, Documentação e Testes

| Caminho do Arquivo | Novo/Modificado | Propósito | Responsabilidades Principais |
| --- | --- | --- | --- |
| `sdd-builder/scripts/antigravity_packaging.py` | Modificado | Empacotador, instalador e verificador determinístico CLI | Implementar `--check-installed [dest_dir]` (padrão `~/.gemini/config/plugins/sdd-builder-plugin`), `--install [dest_dir]` (`sync` + `check` + `export` atômico), função `_validate_staged_bundle` e substituição atômica via staging temporário irmão em `--export-bundle --force` com rollback/preservação garantida do destino anterior em erro. |
| `sdd-builder/README.md` | Modificado | Documentação do plugin | Documentar os 6 harnesses executores em runtime sobre os 5 empacotamentos físicos (sem diretórios extras para Codex/Pi), os novos comandos `--check-installed` e `--install`, a exportação atômica, a separação de workers sem colisão, `readOnlyShellCapability`, auditoria pré/pós-unidade e a taxonomia atualizada de desvios. |
| `sdd-builder/tests/test_harness_adaptation.py` | Novo | Suíte contratual determinística da F10 | Validar 6 harnesses, `harnessToolProfile`, `readOnlyShellCapability`, Modo A + Modo B, separação de workers sem colisão, `readonly-shell-elevation` + `unit_id` + `actionability`, auditoria pré/pós-unidade, comando `requeue_opportunity` completo, ausência de 14º agente/diretórios Codex-Pi e integração cross-feature. |
| `sdd-builder/tests/test_packaging.py` | Modificado | Testes CLI e empacotamento multi-host | Adicionar testes de `--check-installed` (sucesso, drift `AGY003`, ferramenta proibida `AGY001`, destino ausente `AGY002`), `--install` (sucesso e aborto quando `--check` falha), atomicidade de `--export-bundle --force` (preservação do bundle anterior em falha simulada de pós-validação/cópia) e fluxo E2E completo. |
| `sdd-builder/tests/test_contracts.py` | Modificado | Regressão limpa dos contratos F08 | Atualizar a lista de workers dinâmicos validados em `parallel-execution.md` (substituindo `test-specialist-worker`/`diagnostic-worker` por `test-author-worker`/`test-runner-worker`/`diagnostic-readonly-worker`/`diagnostic-shell-worker`), preservando 100% da cobertura original da F08. |
| `sdd-builder/tests/test_orchestrator_contracts.py` | Modificado | Regressão limpa dos contratos F09 | Evoluir `test_define_subagent_fallback_and_no_inline_degradation` para os novos nomes de workers sem colisão e regras de `readOnlyShellCapability`, preservando 100% da cobertura original da F09. |

---

## 5. Contratos de Interface e Protocolos

Como o `sdd-builder-plugin` não expõe API HTTP, os contratos de interface consistem na matriz de adaptação dos 6 harnesses, nos protocolos operacionais de resolução/override e auditoria do working tree, e na interface CLI evoluída de `scripts/antigravity_packaging.py`.

### 5.1 Matriz Unificada de Perfis para os 6 Harnesses Executores (`harnessToolProfile` e `readOnlyShellCapability`)

| Harness Executor | Empacotamento Físico Utilizado | Perfil de Ferramentas e Subagentes (`harnessToolProfile`) | `readOnlyShellCapability` Padrão | Estratégia de Resolução / Override em Runtime |
| --- | --- | --- | --- | --- |
| **Antigravity Agy CLI** | `.antigravity-plugin/plugin.json` + `antigravity-agents/` (bundle exportado) | `antigravity-agy-cli` (`read_file`, `write_file`, `edit_file`, `run_command`, `define_subagent` / `invoke_subagent`) | `acoplado-a-write-tools` (ou `desacoplado` se versão futura expuser shell read-only sem `EnableWriteTools`) | Detectar Modo A (erro de registro Claude tools) e Modo B (`silent-tool-starvation` em agentes sem `tools:`); acionar `define_subagent` com worker específico do papel; aplicar auditoria pré/pós-unidade e registrar `readonly-shell-elevation` em workers shell `write_files: []`. |
| **Codex** | Fontes canônicas (`agents/` + `skills/`) — sem diretório físico dedicado | `codex-native` (ferramentas nativas de leitura/edição/shell e delegação de subagentes da sessão) | `desacoplado` (ou detectar via sandbox/flags da sessão; fallback para `acoplado-a-write-tools` se escrita e shell forem acoplados) | Resolver papéis diretamente sobre as skills compartilhadas e primitivas nativas de subagente da sessão; se houver restrição de ferramentas no papel, aplicar override por chamada/sessão sem degradar para inline. |
| **Claude Code** | `.claude-plugin/plugin.json` + `agents/` + `skills/` | `claude-code-native` (`Read`, `Glob`, `Grep`, `Write`, `Edit`, `Bash`, `Task`) | `desacoplado` (ferramentas granulares por agente; `Bash` separável de `Write`/`Edit`) | Usar diretamente os 13 agentes canônicos em `agents/sdd-*.md` via `Task`; nenhuma tradução necessária no fluxo padrão. |
| **OpenCode (2.2.6)** | Pacote `sdd-builder/opencode/` (`opencode-sdd-builder`) | `opencode-adapter` (`sdd_dispatch`, `sdd_models` e perfis gerados em `dist/` a partir de `agents/` + `skills/`) | `desacoplado` (permissões por perfil/sessão geradas pelo adaptador TypeScript) | Usar `sdd_dispatch` (contexto limpo, retorno limitado, 3 slots globais e locks Git granulares) conforme skill `sdd-opencode`. |
| **Pi** | Fontes canônicas (`agents/` + `skills/`) — sem diretório físico dedicado | `pi-native` (ferramentas nativas expostas pela sessão Pi e delegação equivalente) | Detectar em runtime (`desacoplado` \| `acoplado-a-write-tools` \| `indisponível` conforme schema da sessão Pi) | Mapear papéis em runtime usando o schema real exposto pela sessão Pi; diante de Modo A/Modo B, aplicar override dinâmico se disponível ou fallback controlado (single-project) / `blocked` (`mode=solution`). |
| **Agent do Grok Build (antigo Cursor)** | `.cursor-plugin/plugin.json` + `agents/` + `skills/` | `grok-build-cursor-native` (ferramentas e subagentes nativos do ambiente Grok Build / Cursor) | `desacoplado` (ou `acoplado-a-write-tools` conforme política da sessão) | Consumir os 13 agentes canônicos e skills compartilhadas via mecanismo nativo de subagentes do ambiente Grok Build / Cursor; aplicar override determinístico em caso de incompatibilidade de registro ou ausência silenciosa de ferramenta. |

> **Nota sobre GitHub Copilot CLI:** o 5º empacotamento físico (`plugin.json` + `copilot-agents/sdd-*.agent.md`) permanece integralmente preservado e validado por `--check` e `tests/test_packaging.py` sem regressão.

### 5.2 Protocolo de Resolução de Incompatibilidades (Modo A e Modo B) e Mapeamento Sem Colisão de Workers

#### Detecção dos dois modos de falha em runtime

- **Modo A — Rejeição explícita no registro (`subagentToolRegistry = incompatível-claude-tools`):** erro retornado pelo host ao instanciar agente pré-declarado, contendo o padrão literal `unknown component: tool "<Nome>" not found in registry` (ou variante equivalente de ferramenta desconhecida). Classificado como desvio `tool-registry-fallback` com `actionability: "user-action"` e comando executável em `requeue_opportunity`.
- **Modo B — Ausência silenciosa de ferramentas requeridas pelo papel (`subagentToolRegistry = silent-tool-starvation`):** o agente pré-declarado é instanciado sem erro de registro, porém **sem as ferramentas mínimas exigidas pelo papel** (por exemplo, agente em `antigravity-agents/sdd-*.md` sem campo `tools:` instanciado no Antigravity CLI apenas com `read_file`, sem `write_file`/`edit_file`/`run_command`).
  - **Sinais de detecção:** (1) pré-voo de capacidades/introspecção do harness identificando que agentes pré-declarados não recebem ferramentas de escrita/shell, ou (2) primeiro retorno do worker reportando `blocked` por ausência de ferramenta necessária ao papel (ex.: impossibilidade de escrever arquivo em `spec-worker`/`implementation`/`test-authoring` ou de executar comando em `test-execution`/`diagnostic`).
  - **Ação determinística:** abortar a tentativa incompleta, recriar imediatamente o worker via `define_subagent` (ou override nativo do harness) com o perfil exato da tabela abaixo, **sem degradar para execução inline** quando `dynamicSubagentFallback` estiver disponível, registrando `tool-registry-fallback` com `unit_id`, `actionability` adequado (`harness-limitation` quando estrutural do carregamento de agentes do host, ou `user-action` quando resolúvel por atualização de bundle) e `reason` descrevendo a ausência silenciosa detectada.

#### Tabela Canônica de Workers Dinâmicos Sem Colisão (`define_subagent`)

| Categoria | Papel / Etapa | Nome do Worker Dinâmico | `write_files` | `EnableWriteTools` | Guarda / Desvio Obrigatório |
| --- | --- | --- | --- | --- | --- |
| **Escritor** | Etapa 2 Batch / Pipeline (`spec-worker`) | `spec-builder-worker` | `docs/<ID>-<kebab>/{spec,plan,tests}.md` | `true` | Proibido editar `docs/prd_map_progress.json` ou commitar. |
| **Escritor** | Implementação / Integração por Stack (`implementation` / `integration`) | `<stack>-specialist-worker` | Lista concreta de arquivos da unidade | `true` | Escrita restrita a `write_files`; `integration` em janela exclusiva. |
| **Escritor** | Autoria de Testes (`test-authoring`) | `test-author-worker` | Lista concreta de arquivos de teste | `true` | Exclusivo para autoria (`status: pending`); nunca colide com `test-runner-worker`. |
| **Leitura Pura** | Revisão Pré-Voo (PRD / Spec Gap Analysis) | `prd-reviewer-worker` | `[]` | `false` | Somente leitura, sem shell necessário, retorno compacto `arquivo:linha`. |
| **Leitura Pura** | Diagnóstico somente leitura (`diagnostic` sem comandos shell) | `diagnostic-readonly-worker` | `[]` | `false` | Inspeção pura de arquivos/bundles/logs em disco sem escrita nem shell. |
| **Execução Shell Imutável** | Execução de Testes (`test-execution`) | `test-runner-worker` | `[]` | `false` se `readOnlyShellCapability = desacoplado`; `true` se `acoplado-a-write-tools` | Exclusivo para execução; sob `acoplado-a-write-tools`, **exige** auditoria pré/pós-unidade do working tree + registro `readonly-shell-elevation` (`actionability: harness-limitation`). |
| **Execução Shell Imutável** | Diagnóstico com comandos shell (`diagnostic` CLI / Passo 4.2) | `diagnostic-shell-worker` | `[]` | `false` se `readOnlyShellCapability = desacoplado`; `true` se `acoplado-a-write-tools` | Exclusivo para sondagens/comandos CLI (ex.: Passo 4.2); sob `acoplado-a-write-tools`, **exige** auditoria pré/pós-unidade do working tree + registro `readonly-shell-elevation` (`actionability: harness-limitation`). |

**Indisponibilidade de primitiva dinâmica (`dynamicSubagentFallback = indisponível`) ou de shell em subagentes (`readOnlyShellCapability = indisponível`):**
- **Em single-project:** registrar o desvio apropriado (`tool-registry-fallback` + `inline-unit`, ou `readonly-shell-elevation` + `inline-unit` quando `readOnlyShellCapability = indisponível`) com `unit_id` e `actionability`, aplicando degradação sequencial/inline controlada com ciência das restrições e preservando validação final (Passo 8), critérios de aceite e roadmap (Passo 9).
- **Em `mode=solution`:** interromper imediatamente **sem executar inline** no chat da solução e retornar `blocked` com handoff estruturado para nova sessão isolada externa.

### 5.3 Protocolo de Auditoria Pré/Pós-Unidade do Working Tree (`readOnlyShellCapability = acoplado-a-write-tools`)

Obrigatório em **100% das unidades** com `write_files: []` despachadas com `EnableWriteTools: true` (`test-runner-worker` e `diagnostic-shell-worker`):

1. **Snapshot Pré-Unidade (imediatamente antes do despacho):** o orquestrador executa no `worktree_path`/`project_root`:
   - Captura da saída bruta de `git status --porcelain=v1` (incluindo untracked).
   - Captura de checksum SHA-256 (ou par `mtime` + `size` + SHA-256) para todos os arquivos modificados/untracked preexistentes no working tree (e, quando necessário, para arquivos críticos do escopo), armazenando o snapshot em memória ou em `<git-common-dir>/sdd-runs/<run-id>/artifacts/<unit_id>-audit.json`.
   - O diretório externo de artefatos da Camada 1 (`<git-common-dir>/sdd-runs/<run-id>/artifacts/`) fica fora do working tree e é o único destino autorizado para gravação de logs/bundles pelo runner.
2. **Execução da Unidade:** o worker executa estritamente sob o contrato `write_files: []`, gravando logs/bundles apenas no diretório de artefatos da Camada 1.
3. **Snapshot Pós-Unidade e Verificação (imediatamente após o retorno):** o orquestrador recaptura `git status --porcelain=v1` e os mesmos checksums/stats e calcula a diferença contra o snapshot pré-unidade.
4. **Decisão Determinística:**
   - **Zero divergências:** registra `readonly-shell-elevation` (`actionability: "harness-limitation"`, `unit_id`) nos Desvios de Orquestração e aceita o retorno do worker normalmente.
   - **Qualquer arquivo criado, modificado ou removido no working tree:**
     - **Invalida imediatamente a unidade como `failed`** (independentemente de o worker ter reportado `completed` ou testes aprovados);
     - Registra a lista exata de caminhos violadores e o desvio `readonly-shell-elevation` (`unit_id`, `actionability: "harness-limitation"`) no `ledger.json`;
     - **Bloqueia a aprovação da fase** (e a transição para `done`) até que o working tree seja reconciliado de forma segura (preservando diffs preexistentes — nunca `git reset --hard` cego) e a unidade seja reexecutada com integridade comprovada.

### 5.4 Interface CLI Evoluída: `sdd-builder/scripts/antigravity_packaging.py`

**Ponto de entrada:** `python3 sdd-builder/scripts/antigravity_packaging.py <modo> [opções]`

| Modo / Flag | Mutuamente Exclusivo? | Padrão / Validação | Descrição |
| --- | --- | --- | --- |
| `--sync-agents` | Sim (grupo `mode`) | `agents/` deve conter 13 `sdd-*.md` válidos | Regenera idempotentemente `antigravity-agents/sdd-*.md` preservando o corpo byte-a-byte e sem campo `tools:`. |
| `--export-bundle <dest_dir>` | Sim (grupo `mode`) | Requer `<dest_dir>` gravável; `--force` habilita substituição **atômica** | Monta o bundle em staging temporário irmão no mesmo filesystem (`dest_dir.parent`), executa pós-validação completa (`_validate_staged_bundle`) e realiza troca atômica somente após 100% de aprovação; em erro, remove staging e preserva `dest_dir` anterior intacto. |
| `--check` | Sim (grupo `mode`) | Opcional `--json` | Valida 4 manifests do plugin, 4 manifests do marketplace, `opencode/package.json`, paridade dos 13 agentes nas 3 árvores e 0 ferramentas Claude Code proibidas em `antigravity-agents/`. |
| `--check-installed [dest_dir]` | Sim (grupo `mode`) | `nargs="?"`, padrão `~/.gemini/config/plugins/sdd-builder-plugin` | Audita o bundle instalado em `dest_dir`: valida estrutura (`plugin.json`, `agents/`, `skills/`, `README.md`), 0 ferramentas Claude proibidas (`AGY001`), 13 agentes, 7 skills e paridade de versão e hashes SHA-256 contra a fonte em `--plugin-root`. |
| `--install [dest_dir]` | Sim (grupo `mode`) | `nargs="?"`, padrão `~/.gemini/config/plugins/sdd-builder-plugin` | Atalho composto determinístico: executa em ordem (1) `sync_agents`, (2) `run_check` (aborta com exit `1` sem tocar em `dest_dir` se houver erro) e (3) `export_bundle(..., force=True)` atômico. |
| `--force` | Não | Booleano (aplicável a `--export-bundle`) | Autoriza substituição atômica de `dest_dir` existente. |
| `--json` | Não | Booleano | Emite saída estruturada JSON para todos os 5 modos. |
| `--plugin-root <dir>` | Não | Padrão: diretório pai de `scripts/` (`sdd-builder/`) | Permite execução isolada sobre fixtures temporárias. |
| `--marketplace-root <dir>` | Não | Padrão: diretório pai de `--plugin-root` | Usado por `--check` e `--install`. |

**Exemplo de saída JSON (`--check-installed --json` — sucesso, exit code `0`):**

```json
{
  "status": "ok",
  "action": "check-installed",
  "plugin": "sdd-builder-plugin",
  "version": "1.7.0",
  "dest_dir": "/Users/dev/.gemini/config/plugins/sdd-builder-plugin",
  "checked": {
    "manifest_match": true,
    "agent_count": 13,
    "skill_count": 7,
    "readme_match": true,
    "forbidden_antigravity_tools_found": 0,
    "mismatched_files": 0
  },
  "errors": []
}
```

**Exemplo de saída JSON (`--check-installed --json` — drift detectado, exit code `1`):**

```json
{
  "status": "error",
  "action": "check-installed",
  "plugin": "sdd-builder-plugin",
  "version": "1.7.0",
  "dest_dir": "/Users/dev/.gemini/config/plugins/sdd-builder-plugin",
  "checked": {
    "manifest_match": false,
    "agent_count": 13,
    "skill_count": 7,
    "readme_match": true,
    "forbidden_antigravity_tools_found": 0,
    "mismatched_files": 1
  },
  "errors": [
    {
      "code": "AGY003",
      "file": "plugin.json",
      "message": "Hash ou versão de plugin.json instalado diverge de .antigravity-plugin/plugin.json da fonte."
    }
  ]
}
```

**Exemplo de saída JSON (`--install --json` — sucesso, exit code `0`):**

```json
{
  "status": "ok",
  "action": "install",
  "plugin": "sdd-builder-plugin",
  "version": "1.7.0",
  "dest_dir": "/Users/dev/.gemini/config/plugins/sdd-builder-plugin",
  "steps": {
    "sync_agents": "ok",
    "check": "ok",
    "export_bundle": "ok"
  },
  "agent_count": 13,
  "forbidden_antigravity_tools_found": 0
}
```

**Códigos de erro determinísticos (incluindo evolução F10):**

| Código | Exit Code | Descrição |
| --- | --- | --- |
| `PKG001`–`PKG006` | `1` | Mantidos integralmente de F08 (manifestos JSON, drift de metadados, regras de host, contagem/conjunto de 13 agentes, paridade byte-a-byte, frontmatter). |
| `AGY001` | `1` | Presença de campo `tools:` ou ferramenta Claude Code proibida (`Read`, `Glob`, `Grep`, `Write`, `Edit`, `Bash`, `Task`) em `antigravity-agents/`, staging ou bundle instalado. |
| `AGY002` | `2` | Falha de invocação CLI: destino já existente sem `--force`, caminho de origem ou destino instalado inexistente (`--check-installed`), ou caminho inválido. |
| `AGY003` | `1` | Divergência/corrupção de instalação detectada em `--check-installed` ou na pós-validação do staging de `--export-bundle` (hash SHA-256 divergente, versão defasada, skill/agente/README ausente ou arquivo extra não sincronizado). |

**Comando canônico obrigatório para `requeue_opportunity` em todos os documentos e exemplos:**

```text
python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force
```

---

## 6. Modelo de Dados e Schemas

Não há banco de dados relacional nem migrações SQL. Os modelos afetados são os schemas JSON/Markdown da Camada 1 (`ledger.json` e `checkpoint.md`) e dos templates de Plano Inicial e Relatório Final. O schema `1.0` de `docs/prd_map_progress.json` permanece **100% inalterado**.

### 6.1 Extensão de `capabilities` em `ledger.json` (Camada 1)

| Campo | Tipo | Obrigatório | Valores Permitidos | Descrição |
| --- | --- | --- | --- | --- |
| `harness` | `string` | Sim | Um dos 6 harnesses executores ou identificador detectado | Nome do harness executor ativo. |
| `harnessToolProfile` | `string` | Sim | `"antigravity-agy-cli"` \| `"codex-native"` \| `"claude-code-native"` \| `"opencode-adapter"` \| `"pi-native"` \| `"grok-build-cursor-native"` | Perfil de ferramentas e delegação mapeado para o harness ativo. |
| `readOnlyShellCapability` | `string` | Sim | `"desacoplado"` \| `"acoplado-a-write-tools"` \| `"indisponível"` | Indica se subagentes executam comandos shell sem habilitar ferramentas de escrita. |
| `subagentToolRegistry` | `string` | Sim | `"nativo-compatível"` \| `"incompatível-claude-tools"` \| `"silent-tool-starvation"` \| `"não-aplicável"` | Compatibilidade dos agentes pré-declarados com o registro/carregamento de ferramentas do host (cobrindo Modo A e Modo B). |
| `dynamicSubagentFallback` | `string` | Sim | `"disponível (define_subagent)"` \| `"disponível (<primitiva>)"` \| `"indisponível"` | Disponibilidade de criação dinâmica de subagentes. |
| `workerSlotCap`, `cleanContextParam`, `contextTelemetry`, `sessionRollover` | — | Sim | Inalterados de F04/F08 | Capacidades pré-existentes preservadas. |

### 6.2 Schema Refinado de `orchestration_deviations[]` em `ledger.json`

| Campo | Tipo | Obrigatório | Valores Permitidos / Restrições | Descrição |
| --- | --- | --- | --- | --- |
| `timestamp` | `string` | Sim | ISO-8601 UTC | Momento exato do registro do desvio. |
| `type` | `string` | Sim | `"inline-unit"` \| `"worker-reuse"` \| `"missing-clean-fork"` \| `"fragmented-validation"` \| `"tool-registry-fallback"` \| **`"readonly-shell-elevation"`** | Classificação formal do desvio; separa elevação estrutural de shell (`readonly-shell-elevation`) de fallback de registro/ferramentas (`tool-registry-fallback`). |
| `unit_id` | `string` | Sim | ID não vazio da unidade afetada (ex.: `F10-P2-U3`, `F10-STEP4.2-DIAG`) | Rastreabilidade direta do desvio até a unidade específica. |
| `actionability` | `string` | Sim | `"user-action"` \| `"harness-limitation"` | Distingue desvios corrigíveis pelo usuário/mantenedor (ex.: instalar/atualizar bundle) de limitações estruturais do harness executor (ex.: shell acoplado a `EnableWriteTools: true`). |
| `reason` | `string` | Sim | String objetiva não vazia (erro literal ou diagnóstico técnico) | Causa técnica exata do desvio; em violação de auditoria pré/pós-unidade, lista os caminhos violadores. |
| `requeue_opportunity` | `string` | Sim | Comando completo executável ou próxima ação concreta | Para bundle Antigravity: `python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force`. |

**Exemplo JSON completo e válido de trecho `capabilities` + `orchestration_deviations` em `ledger.json`:**

```json
{
  "capabilities": {
    "harness": "Antigravity Agy CLI",
    "harnessToolProfile": "antigravity-agy-cli",
    "readOnlyShellCapability": "acoplado-a-write-tools",
    "workerSlotCap": 3,
    "cleanContextParam": "define_subagent (sessão isolada sem fork)",
    "contextTelemetry": "heurística",
    "sessionRollover": "handoff manual",
    "subagentToolRegistry": "silent-tool-starvation",
    "dynamicSubagentFallback": "disponível (define_subagent)"
  },
  "orchestration_deviations": [
    {
      "timestamp": "2026-12-19T01:05:00Z",
      "type": "tool-registry-fallback",
      "unit_id": "F10-P1-U1",
      "actionability": "user-action",
      "reason": "unknown component: tool \"Read\" not found in registry ao invocar agente pré-declarado; fallback acionado via define_subagent (python-specialist-worker, EnableWriteTools=true)",
      "requeue_opportunity": "python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force"
    },
    {
      "timestamp": "2026-12-19T01:12:00Z",
      "type": "readonly-shell-elevation",
      "unit_id": "F10-P1-U3",
      "actionability": "harness-limitation",
      "reason": "readOnlyShellCapability=acoplado-a-write-tools exigiu EnableWriteTools=true em test-runner-worker (write_files=[]); auditoria pré/pós-unidade do working tree aprovada sem mutações",
      "requeue_opportunity": "migrar test-runner-worker para EnableWriteTools=false quando o harness expuser readOnlyShellCapability=desacoplado"
    }
  ]
}
```

### 6.3 Atualização dos Templates de `checkpoint.md`, Plano Inicial e Relatório Final

- **`checkpoint.md` (`wave-execution.md` e `dag-scheduler.md`):**
  - Linha `- **Harness / Capacidades:**` passa a incluir `harnessToolProfile` e `readOnlyShellCapability`.
  - Seção `## Desvios de Orquestração Registrados` adota o formato `- <timestamp> | <unit_id> | <tipo> | <actionability: user-action|harness-limitation> | <motivo> | <requeue_opportunity>`.
- **Plano Inicial (`model-selection.md` Seção 3, `feature-builder/SKILL.md` Passo 5.1, `orchestrator-builder/SKILL.md` Seção 1.4):** inclui obrigatoriamente `harnessToolProfile` e `readOnlyShellCapability` ao lado das 6 capacidades anteriores.
- **Relatório Final (`feature-builder/SKILL.md` Passo 10 e `orchestrator-builder/SKILL.md` Passo 4):** exibe `harnessToolProfile`, `readOnlyShellCapability` e lista todos os desvios incluindo `readonly-shell-elevation`, `unit_id`, `actionability` e `requeue_opportunity`.

---

## 7. Estratégia de Testes

### Estrutura de arquivos de teste

| Arquivo de Teste | Tipo | Alvo | Meta de Cobertura |
| --- | --- | --- | --- |
| `sdd-builder/tests/test_harness_adaptation.py` | Unit + Integration | Contratos F10 em `skills/` (`model-selection.md`, `parallel-execution.md`, `wave-execution.md`, `work-unit`, `spec-builder`, `feature-builder`, `orchestrator-builder`, `dag-scheduler.md`), 4 coordenadores nas 3 árvores e `README.md` | 100% dos critérios AC1–AC5, AC7 e integração `F01/F03/F04/F05/F06/F08/F09 → F10`. |
| `sdd-builder/tests/test_packaging.py` | Unit + Integration + E2E CLI | `scripts/antigravity_packaging.py` (`--check-installed`, `--install`, `--export-bundle --force` atômico via staging) + integridade dos 13 agentes, 7 skills e manifests | 100% do critério AC6, todos os caminhos de sucesso/falha atômica e E2E CLI completo. |
| `sdd-builder/tests/test_contracts.py` | Integration (regressão evoluída) | Contratos F08 (`subagentToolRegistry`, `dynamicSubagentFallback`, Apple/Xcode) alinhados aos novos nomes de workers sem colisão | 100% verde sem perda de cobertura da F08. |
| `sdd-builder/tests/test_orchestrator_contracts.py` | Integration (regressão evoluída) | Contratos F09 (`orchestrator-builder`, DAG, Camada 1) alinhados aos novos nomes de workers e capacidades da F10 | 100% verde sem perda de cobertura da F09. |
| `sdd-builder/opencode/tests/{install,runtime}.test.mjs` | Integration (regressão existente) | Adaptador OpenCode 2.2.6 (`cd sdd-builder/opencode && npm run check && npm test`) | 100% verde com 13 agentes e 8 recursos, zero regressão. |

### Funções de teste especificadas

**`sdd-builder/tests/test_harness_adaptation.py`:**

| Função de Teste | Descrição | Asserções Principais |
| --- | --- | --- |
| `test_six_harnesses_and_new_capabilities_in_model_selection` (`TC01`) | Valida cobertura explícita dos 6 harnesses executores e das novas capacidades | Presença literal dos 6 harnesses (`Antigravity Agy CLI`, `Codex`, `Claude Code`, `OpenCode`, `Pi`, `Agent do Grok Build` / `Cursor`), `harnessToolProfile`, `readOnlyShellCapability` com os 3 valores (`desacoplado`, `acoplado-a-write-tools`, `indisponível`) na Seção 2 e no Plano Inicial (Seção 3) de `model-selection.md`, em `feature-builder/SKILL.md` e em `orchestrator-builder/SKILL.md`. |
| `test_no_extra_agent_or_codex_pi_physical_dirs` (`TC02`) | Valida preservação dos 13 agentes e ausência de diretórios físicos extras | Contagem exata de `13` agentes em `agents/`, `copilot-agents/` e `antigravity-agents/`; inexistência de 14º agente e inexistência de diretórios físicos `codex-agents/`, `.codex-plugin/`, `pi-agents/` ou `.pi-plugin/` em `sdd-builder/`. |
| `test_runtime_incompatibility_modes_a_and_b_resolution` (`TC03`) | Valida cobertura de Modo A e Modo B sem degradação inline | Presença de ambos os modos (rejeição explícita `unknown component: tool ... not found in registry` e ausência silenciosa `silent-tool-starvation` / worker instanciado apenas com `read_file`), acionamento imediato de `define_subagent`/override e proibição explícita de degradar para inline quando a primitiva dinâmica estiver disponível em `parallel-execution.md`, `feature-builder/SKILL.md`, `spec-builder/SKILL.md`, `orchestrator-builder/SKILL.md`, `work-unit/SKILL.md` e agentes coordenadores. |
| `test_unavailable_dynamic_fallback_single_vs_solution_mode` (`TC04`) | Valida cenário negativo de indisponibilidade de primitiva dinâmica / shell em single-project vs `mode=solution` | Quando `dynamicSubagentFallback=indisponível` ou `readOnlyShellCapability=indisponível`, single-project aplica degradação controlada com registro em Desvios de Orquestração e `mode=solution` retorna obrigatoriamente `blocked` com handoff estruturado (proibindo execução inline no chat da solução). |
| `test_dynamic_worker_separation_zero_name_collision` (`TC05`) | Valida separação formal de workers dinâmicos e 0 colisões de nomes | Leitura pura (`prd-reviewer-worker`, `diagnostic-readonly-worker` com `EnableWriteTools: false`), execução shell imutável (`test-runner-worker` exclusivo para `test-execution`, `diagnostic-shell-worker` exclusivo para `diagnostic` shell com `write_files: []`) e escrita (`spec-builder-worker`, `<stack>-specialist-worker`, `test-author-worker` exclusivo para `test-authoring`); ausência de colisão de `test-specialist-worker` ou `diagnostic-worker` nas tabelas de mapeamento ativas. |
| `test_deviation_taxonomy_separates_readonly_shell_elevation` (`TC06`) | Valida taxonomia refinada de desvios, campos obrigatórios e parse JSON | Presença de `readonly-shell-elevation` separado de `tool-registry-fallback`, obrigatoriedade de `unit_id` e `actionability` (`user-action` e `harness-limitation`) em `wave-execution.md`, `parallel-execution.md`, `feature-builder/SKILL.md`, `orchestrator-builder/SKILL.md`, `dag-scheduler.md` e `spec-builder/SKILL.md`; parse estrito via `json.loads` de todos os blocos JSON de `ledger.json` validando `harnessToolProfile`, `readOnlyShellCapability`, `unit_id` e `actionability`. |
| `test_pre_post_working_tree_audit_protocol_for_coupled_shell` (`TC07`) | Valida protocolo de auditoria pré/pós-unidade e invalidação em mutação | Exigência de `git status --porcelain=v1` + checksum/stat antes e depois de unidades `write_files: []` quando `readOnlyShellCapability=acoplado-a-write-tools`; qualquer arquivo criado, modificado ou removido invalida imediatamente a unidade como `failed`, registra os arquivos violadores e `readonly-shell-elevation` (`harness-limitation`) no `ledger.json` e bloqueia a aprovação da fase. |
| `test_executable_requeue_opportunity_command_everywhere` (`TC08`) | Valida comando executável completo em todos os exemplos `requeue_opportunity` | Todos os documentos de skills, referências e agentes que citam `antigravity_packaging.py --export-bundle` usam a forma completa executável `python3 sdd-builder/scripts/antigravity_packaging.py --export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force` (0 ocorrências da forma truncada antiga sem `python3` / destino / `--force`). |
| `test_cross_feature_coherence_skills_and_coordinators` (`TC12`) | Valida integração ponta a ponta `F01/F03/F04/F05/F06/F08/F09 → F10` | Paridade byte-a-byte nas 3 árvores dos 4 coordenadores atualizados, coerência terminológica cruzada de todas as novas capacidades/desvios/workers em skills, referências e agentes, e documentação completa em `README.md` (6 harnesses, 5 empacotamentos, `--check-installed`, `--install`, atomicidade, `readonly-shell-elevation`). |

**`sdd-builder/tests/test_packaging.py` (novos testes para AC6 e AC7):**

| Função de Teste | Descrição | Asserções Principais |
| --- | --- | --- |
| `test_check_installed_validates_integrity_and_detects_drift` (`TC09`) | Testa `--check-installed [dest_dir]` em cenários positivos e negativos | Exit `0` (`status: "ok"`) em bundle recém-exportado; exit `1` com `AGY003` quando há drift de hash/versão em `plugin.json`, agente ou skill; exit `1` com `AGY001` quando agente instalado contém `tools: [Read]`; exit `2` com `AGY002` quando `dest_dir` não existe. |
| `test_export_bundle_force_is_atomic_and_preserves_existing_on_failure` (`TC10`) | Testa atomicidade e rollback de `--export-bundle --force` | Cria instalação prévia com marcador verificável; força falha durante a pós-validação do staging (ex.: injeção de ferramenta proibida ou monkeypatch de `_validate_staged_bundle` falhando com `AGY003`/`AGY001`); confirma exit code não zero, ausência de diretórios temporários `.staging-*` residuais no diretório pai e preservação byte-a-byte integral do bundle anterior em `dest_dir`. |
| `test_install_command_runs_sync_check_and_atomic_export` (`TC11`) | Testa `--install [dest_dir]` em sucesso e em falha do `check` | Em fixture válida, `--install <dest> --json` executa `sync` + `check` + `export` atômico (exit `0`, `steps` todos `"ok"`) e `--check-installed <dest>` retorna exit `0`; em fixture com erro de empacotamento (ex.: drift em `copilot-agents/`), `--install` falha no `check` (exit `1`) sem modificar instalação pré-existente em `<dest>`. |
| `test_cli_install_check_installed_and_full_multihost_audit_e2e` (`TC16`) | Teste E2E CLI completo do fluxo de empacotamento e auditoria | Executa sequencialmente `--install <dest> --json`, `--check-installed <dest> --json` e `--check --json` contra o repositório real, confirmando exit `0`, `agent_count == 13`, `skill_count == 7`, `forbidden_antigravity_tools_found == 0` e paridade completa. |

**Suítes de regressão multi-host (`TC13`–`TC15`):**

- `tests/test_contracts.py` (`TC13`): 100% dos testes de F08 aprovados com a tabela evoluída de workers sem colisão.
- `tests/test_orchestrator_contracts.py` (`TC14`): 100% dos testes de F09 aprovados com o mapeamento evoluído de workers e novas capacidades/desvios.
- `cd sdd-builder/opencode && npm run check && npm test` (`TC15`): compilação TypeScript e todos os testes do adaptador OpenCode 2.2.6 100% verdes com 13 agentes e 8 recursos.
