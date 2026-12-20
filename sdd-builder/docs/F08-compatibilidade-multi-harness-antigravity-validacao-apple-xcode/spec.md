# Especificação Técnica: Compatibilidade Multi-Harness Antigravity e Endurecimento de Validação Apple/Xcode

## 1. Visão Técnica Geral

### O quê

Esta especificação define três entregas coordenadas sobre a base do `sdd-builder-plugin`:

1. **Camada de empacotamento e perfis compatíveis com Antigravity CLI** sem regressão nos quatro hosts existentes (**Claude Code**, **Cursor**, **GitHub Copilot CLI** e **OpenCode 2.2.6**): manifesto dedicado `.antigravity-plugin/plugin.json`, diretório de 13 perfis `antigravity-agents/sdd-*.md` livre de identificadores de ferramentas Claude Code, utilitário determinístico `scripts/antigravity_packaging.py` (sincronização de espelhos, exportação de bundle pronto para instalação no Antigravity e verificação de integridade) e suíte automatizada de testes em `tests/`.
2. **Extensão da matriz de capacidades do harness e protocolo oficial de fallback via `define_subagent`**: inclusão das capacidades `subagentToolRegistry` e `dynamicSubagentFallback` na detecção de harness, Plano Inicial, `ledger.json`, `checkpoint.md` e Relatório Final, associada ao novo tipo de desvio `tool-registry-fallback` e ao fluxo determinístico de fallback em `spec-builder`, `feature-builder`, `parallel-execution.md`, `wave-execution.md` e agentes coordenadores (sem degradar para inline quando `define_subagent` existir, e distinguindo single-project de `mode=solution` quando ausente).
3. **Endurecimento da validação Apple/macOS com Xcode**: obrigatoriedade de `-derivedDataPath` explícito e idêntico entre `xcodebuild build`/`build-for-testing` e `test-without-building`, e ampliação da pré-checagem do Passo 4.2 e dos especialistas `sdd-swift-specialist` / `sdd-test-specialist` para detecção antecipada e classificação `Soft-fail` ambiental de bloqueios `com.apple.LocalAuthentication Code=-4` e janelas sob shield (`elementWindow < shield`) em `XCUITest`.

### Por quê

Na execução empírica do fluxo SDD completo no Antigravity CLI, todos os 13 arquivos em `agents/sdd-*.md` falharam na construção do executor de subagente com `unknown component: tool "Read" not found in registry` (e igualmente para `Glob`, `Grep`, `Write`, `Edit`, `Bash` e `Task`), porque o frontmatter YAML compartilhado com Claude Code/Cursor declara nomes de ferramentas exclusivos do Claude Code. Além disso, execuções macOS/Xcode demonstraram dois riscos reais de confiabilidade: validação de binários obsoletos quando `test-without-building` utiliza um DerivedData diferente do build anterior, e falhas tardias ou bloqueios de `XCUITest` sob sessão gráfica travada ou prompt `LocalAuthentication Code=-4`.

### Escopo

**Incluído (escopo integral de F08 — sem divisão Core/Full no PRD):**

- Contratos consumidos de **F01**: estrutura de manifests do plugin e dos 4 marketplaces, 13 agentes canônicos em `agents/sdd-*.md`, espelhos `copilot-agents/sdd-*.agent.md`, skills compartilhadas em `skills/` e protocolo single-writer de `docs/prd_map_progress.json`.
- Contratos consumidos de **F03**: fluxo Batch Mode de `skills/spec-builder/SKILL.md` (B.5), `agents/sdd-spec-builder.md`, regra da mesma onda, Auto-Accept Policy e teto `min(max-workers, available_host_slots)`.
- Contratos consumidos de **F04**: matriz de capacidades em `skills/feature-builder/references/model-selection.md`, regras de agendamento em `parallel-execution.md`, `ledger.json`/`checkpoint.md` em `wave-execution.md`, contrato `skills/work-unit/SKILL.md`, pré-checagem Passo 4.2 em `skills/feature-builder/SKILL.md` e especialistas `sdd-swift-specialist` / `sdd-test-specialist`.
- Manifesto `.antigravity-plugin/plugin.json` e 13 perfis em `antigravity-agents/sdd-*.md` com corpos em `pt-BR` idênticos byte-a-byte aos agentes canônicos.
- Utilitário CLI determinístico `scripts/antigravity_packaging.py` com modos `--sync-agents`, `--export-bundle <dir>` e `--check`.
- Suíte automatizada determinística `tests/test_packaging.py` e `tests/test_contracts.py` (Python 3 `unittest`, sem dependências externas).
- Atualização dos contratos em skills, referências, agentes coordenadores/especialistas (sincronizados nas três árvores `agents/`, `copilot-agents/` e `antigravity-agents/`) e documentação de instalação/uso em `README.md` e `AGENTS.md` (seção de distribuição, quando aplicável).

**Excluído (Fora do escopo):**

- Remoção ou alteração incompatível do schema de `agents/sdd-*.md` exigido por Claude Code/Cursor ou de `copilot-agents/sdd-*.agent.md` exigido por GitHub Copilot CLI.
- Alteração incompatível do schema `1.0` de `docs/prd_map_progress.json` ou adição de campos proprietários de Antigravity/OpenCode nos manifests `.claude-plugin/plugin.json`, `.cursor-plugin/plugin.json` e `plugin.json`.
- Adição de novos especialistas de linguagem além dos 7 existentes ou criação de backend/telemetria remota.
- Reimplementação de runtimes internos de Antigravity CLI, Claude Code, Cursor, Copilot CLI ou OpenCode.
- Publicação automática no npm ou em marketplaces externos.

---

## 2. Impacto Arquitetural

A arquitetura preserva `agents/sdd-*.md` e `skills/` como fontes canônicas de prosa e contratos, introduzindo o quinto alvo de distribuição (**Antigravity**) em paralelo ao padrão já estabelecido por `copilot-agents/` (Copilot CLI) e `opencode/` (OpenCode 2.2.6). Em tempo de execução, os contratos de orquestração passam a operar em duas camadas de defesa: (1) empacotamento nativo sem ferramentas Claude Code via `.antigravity-plugin/plugin.json` + `antigravity-agents/`, e (2) fallback determinístico via `define_subagent` quando o plugin for carregado diretamente de um diretório bruto com ferramentas incompatíveis.

### Componentes afetados

- **Manifestos e distribuição:** `sdd-builder/.antigravity-plugin/plugin.json` (novo), leitura/validação em lockstep com `sdd-builder/.claude-plugin/plugin.json`, `sdd-builder/.cursor-plugin/plugin.json`, `sdd-builder/plugin.json`, `sdd-builder/opencode/package.json` e os 4 manifests do marketplace na raiz de `markv-ai-plugins`.
- **Árvore de agentes Antigravity:** `sdd-builder/antigravity-agents/sdd-*.md` (13 novos arquivos gerados de forma determinística a partir de `sdd-builder/agents/sdd-*.md`).
- **Automação de empacotamento e testes:** `sdd-builder/scripts/antigravity_packaging.py` (novo), `sdd-builder/tests/test_packaging.py` (novo) e `sdd-builder/tests/test_contracts.py` (novo).
- **Skills e referências compartilhadas:** `sdd-builder/skills/feature-builder/references/model-selection.md`, `sdd-builder/skills/feature-builder/references/parallel-execution.md`, `sdd-builder/skills/feature-builder/references/wave-execution.md`, `sdd-builder/skills/feature-builder/SKILL.md`, `sdd-builder/skills/spec-builder/SKILL.md` e `sdd-builder/skills/work-unit/SKILL.md`.
- **Agentes atualizados em lockstep (3 árvores — `agents/`, `copilot-agents/`, `antigravity-agents/`):** `sdd-builder`, `sdd-solution-builder`, `sdd-spec-builder`, `sdd-feature-builder`, `sdd-swift-specialist` e `sdd-test-specialist` (os outros 7 agentes mantêm corpo intacto e recebem espelho em `antigravity-agents/`).
- **Documentação:** `sdd-builder/README.md` (seção de estrutura multiplataforma e instalação/empacotamento no Antigravity CLI).

### Fluxo de distribuição e orquestração

```mermaid
graph TD
    A["Fontes Canônicas (agents/sdd-*.md + skills/)"] --> B["Claude Code e Cursor (.claude-plugin / .cursor-plugin)"]
    A --> C["Copilot CLI (plugin.json + copilot-agents/)"]
    A --> D["OpenCode 2.2.6 (opencode/scripts/build.mjs)"]
    A --> E["Gerador Antigravity (scripts/antigravity_packaging.py)"]
    E --> F["Perfis Antigravity (antigravity-agents/sdd-*.md)"]
    E --> G["Bundle Exportado (plugin.json + agents/ + skills/)"]
    H["Manifesto (.antigravity-plugin/plugin.json)"] --> G
    I["Validador Determinístico (tests/test_packaging.py + test_contracts.py)"] --> B
    I --> C
    I --> D
    I --> F
    I --> H
```

```mermaid
graph TD
    Start["Orquestrador (sdd-builder / spec-builder / feature-builder)"] --> Detect["Detecção de Capacidades (subagentToolRegistry + dynamicSubagentFallback)"]
    Detect --> Invoke["Despacho de Agente Pré-Declarado"]
    Invoke -->|"Sucesso (nativo-compatível)"| CleanRun["Execução em Janela Limpa (min max-workers, workerSlotCap)"]
    Invoke -->|"Erro: unknown component tool not found in registry"| CheckFallback{"define_subagent disponível?"}
    CheckFallback -->|"Sim"| DefineWorker["define_subagent (EnableWriteTools por papel + model inherit + contrato work-unit)"]
    DefineWorker --> LogDev["Registrar Desvio (tool-registry-fallback em ledger.json)"]
    LogDev --> CleanRun
    CheckFallback -->|"Não"| ModeCheck{"Modo de Execução?"}
    ModeCheck -->|"single-project"| ControlledInline["Degradação Controlada Inline + Registro em Desvios"]
    ModeCheck -->|"mode=solution"| BlockedHandoff["Retornar blocked com Handoff Estruturado (nunca inline)"]
```

---

## 3. Decisões Técnicas e Premissas

### Tecnologia primária detectada

A base de código do `sdd-builder-plugin` foi classificada no Pattern Discovery (Layer 1 + Layer 2) como **artefatos declarativos Markdown/YAML + JSON multi-host**, acompanhada de **Python 3 (`stdlib` + `unittest`)** como padrão estabelecido no marketplace para scripts determinísticos e testes de empacotamento (conforme `swe-dependency-map/tests/test_packaging.py` e `AGENTS.md`), e **Node.js 22+ / TypeScript ESM (`node:test`)** exclusivamente no pacote `sdd-builder/opencode/`. Para a implementação de F08, scripts e testes determinísticos em `sdd-builder/scripts/` e `sdd-builder/tests/` utilizam **Python 3 (apenas biblioteca padrão, zero dependências externas)**, preservando compatibilidade direta com `python3 -m unittest discover -s sdd-builder/tests -v` e evitando acoplamento de build ao pacote `opencode/`.

### Decisões técnicas

| Decisão | Abordagem Escolhida | Alternativa Considerada | Trade-off |
| --- | --- | --- | --- |
| Estratégia de frontmatter em `antigravity-agents/sdd-*.md` | Omitir completamente o campo `tools:` nos 13 perfis Antigravity, preservando `name`, `description`, `model: inherit` e `skills` (com `subagent: true` para especialistas e `mainAgent: true` + `subagent: true` para coordenadores). | Hardcode de nomes de ferramentas Antigravity (`read_file`/`write_file` ou `view_file`/`write_to_file`). | Evita quebra entre variantes Antigravity CLI (`read_file`, `write_file`, `edit_file`, `run_command`) e Antigravity IDE (`view_file`, `write_to_file`, `replace_file_content`); delega o perfil de ferramentas ao runtime da sessão e mantém controle de escrita via `EnableWriteTools` no fallback `define_subagent`. |
| Posicionamento do manifesto e dos perfis Antigravity | Criar `.antigravity-plugin/plugin.json` e `antigravity-agents/sdd-*.md` no repositório, acompanhados de `scripts/antigravity_packaging.py --export-bundle` para gerar um diretório de instalação pronto para Antigravity (`plugin.json` na raiz + `agents/` populado com os perfis limpos + `skills/`). | Remover `tools:` de `agents/sdd-*.md` diretamente na raiz. | Preserva 100% da integridade de Claude Code e Cursor (sem tocar no schema de `agents/sdd-*.md`) e de Copilot CLI (`plugin.json` na raiz aponta para `copilot-agents/`). Exige um passo explícito de exportação de bundle para instalação nativa otimizada no Antigravity, compensado pelo fallback automático `define_subagent` em instalações diretas do repositório bruto. |
| Linguagem do empacotador e validador determinístico | Python 3 (stdlib pura: `json`, `pathlib`, `re`, `shutil`, `argparse`, `unittest`) em `sdd-builder/scripts/antigravity_packaging.py` e `sdd-builder/tests/`. | Node.js dentro de `sdd-builder/opencode/` ou Shell script (`bash` + `jq`). | Alinha-se ao padrão do marketplace (`swe-dependency-map/tests/test_packaging.py`), funciona sem `npm install`, evita parse frágil de YAML/JSON em bash e roda nativamente em macOS/Linux. O parse de frontmatter YAML usa parser determinístico restrito ao subset efetivamente empregado pelos agentes (escalares, multiline `>`, listas YAML `- item` e arrays JSON inline). |
| Controle de versão nos manifests | Manter `.antigravity-plugin/plugin.json` sincronizado na mesma versão vigente dos demais manifests (`1.6.0` no momento da especificação), com validação por igualdade cruzada e sem versão hardcoded nos testes. | Fixar bump obrigatório para `1.7.0` nesta feature. | Permite que F08 seja validada e mergeada de forma independente do corte de release do marketplace; qualquer futuro bump de versão exige sincronização em lockstep verificada automaticamente pelo teste. |
| Tipo de desvio de orquestração para fallback `define_subagent` | Adicionar o identificador explícito `tool-registry-fallback` ao conjunto canônico de `orchestration_deviations` em `ledger.json`, `checkpoint.md`, `wave-execution.md` e Passo 10 de `feature-builder`. | Reutilizar `inline-unit` ou registrar apenas em texto livre sob `Fallbacks`. | Diferencia com clareza um contorno saudável que manteve janelas limpas e paralelismo real (`tool-registry-fallback`) de uma degradação inline real (`inline-unit`), produzindo métricas fiéis em `metrics.json`. |
| Mapeamento de `EnableWriteTools` no fallback `define_subagent` | `EnableWriteTools: true` para papéis escritores (`spec-builder-worker`, `implementation`, `integration`, `test-authoring`); `EnableWriteTools: false` para papéis estritamente somente leitura (`diagnostic`, pré-voo de PRD/spec e `test-execution` com gravação de logs/bundles via redirecionamento de comando shell, preservando `write_files: []`). | Habilitar `EnableWriteTools: true` em todos os workers dinâmicos. | Reforça a fronteira de segurança e imutabilidade em unidades read-only (`write_files: []`), impedindo edições acidentais de produção ou testes durante diagnósticos e execuções de suíte. |
| Pré-checagem macOS de sessão gráfica no Passo 4.2 | Combinar sondagem não destrutiva de bloqueio de tela/sessão (`CGSessionCopyCurrentDictionary` / estado de `CGSSessionScreenIsLocked` ou detecção de `SecurityAgent` ativo) com reconhecimento determinístico das assinaturas de erro `com.apple.LocalAuthentication Code=-4` e `elementWindow < shield` em runtime. | Confiar apenas em sondagem prévia ou apenas em captura pós-falha. | Cobre tanto bloqueios já presentes antes do disparo (evitando espera/timeout em `XCUITest`) quanto bloqueios que surgem durante uma execução longa (ex.: descanso de tela ativado entre fases), classificando ambos de forma uniforme como `Soft-fail` ambiental. |

### Premissas e rastreabilidade (Auto-Accept Policy)

Todas as premissas abaixo foram estabelecidas aplicando a **Auto-Accept Policy** (sem entrevista interativa) com base no PRD (`docs/PRD.md`), na evidência empírica de execução (`sdd-builder-orchestration-note.md`), na documentação oficial de plugins do Antigravity (`agy-customizations/docs/plugins.md` e `plugin/SKILL.md`) e nos padrões observados no repositório `markv-ai-plugins`:

1. **Escopo completo de F08** *(Política: Feature sem divisão Core/Full)* — F08 não possui blocos `Core Scope` / `Full Scope additions` no PRD; todos os três pilares e os sete critérios de aceitação da Seção 9 entram na especificação.
2. **Alinhamento ao formato oficial de manifesto Antigravity** *(Política: Especificação parcial no PRD — formato exato de `.antigravity-plugin/plugin.json`)* — Conforme `agy-customizations/docs/plugins.md` e `plugin/SKILL.md`, o loader Antigravity reconhece nativamente `.antigravity-plugin/plugin.json` e descarta silenciosamente campos desconhecidos de topo. Portanto, `.antigravity-plugin/plugin.json` contém apenas campos suportados pelo schema Antigravity + metadados comuns sincronizados (`name`, `displayName`, `description`, `version`, `author`, `repository`, `license`, `keywords`), sem `agents`/`skills` do Copilot CLI.
3. **Nomenclatura canônica de workers dinâmicos no fallback `define_subagent`** *(Política: Especificação parcial no PRD — convenção de nomes)* — Adotada a convenção empírica comprovada em produção: `spec-builder-worker`, `<stack>-specialist-worker` (ex.: `swift-specialist-worker`, `python-specialist-worker`), `test-specialist-worker`, `diagnostic-worker` e `prd-reviewer-worker`.
4. **Caminho canônico padrão de `-derivedDataPath`** *(Política: Especificação parcial no PRD — convenção de diretório)* — Quando o projeto Xcode não impõe outro caminho no contrato da unidade, o pacote adota `<git-common-dir>/sdd-runs/<run-id>/artifacts/DerivedData` (ou subdiretório dedicado por worktree/feature em Wave Mode: `.../artifacts/DerivedData-<feature-id>`), mantendo o cache fora do working tree Git e garantidamente compartilhado entre `build-for-testing` e `test-without-building`.
5. **Idioma de saída `pt-BR`** *(Política: Regra de idioma via `docs/prd_map_progress.json` `lang: "pt-BR"`)* — Toda prosa das especificações, planos, casos de teste, agentes e skills permanece em `pt-BR`, preservando identificadores técnicos, flags CLI e mensagens literais de erro na forma original.
6. **Preservação de `opencode/` sem alterações estruturais desnecessárias** *(Política: Padrão mais frequente / menor superfície de risco)* — `opencode/scripts/build.mjs` lê diretamente `../agents/*.md` e `../skills/`; mantendo `agents/sdd-*.md` com frontmatter Claude/Cursor intacto e atualizando apenas os corpos compartilhados, o pacote OpenCode herda automaticamente as melhorias contratuais e permanece 100% compatível com `npm run check && npm test`.

---

## 4. Visão Geral de Componentes

### Empacotamento Antigravity e Automação Determinística

| Caminho do Arquivo | Novo/Modificado | Propósito | Responsabilidades Principais |
| --- | --- | --- | --- |
| `sdd-builder/.antigravity-plugin/plugin.json` | Novo | Manifesto nativo do plugin para o harness Antigravity | Declarar metadados sincronizados (`name`, `displayName`, `description`, `version`, `author`, `repository`, `license`, `keywords`) sem campos exclusivos de Copilot/Claude. |
| `sdd-builder/antigravity-agents/sdd-builder.md` | Novo | Perfil Antigravity do orquestrador principal | Espelhar byte-a-byte o corpo atualizado de `agents/sdd-builder.md` com frontmatter sem `tools:` Claude Code e com `mainAgent: true`, `subagent: true`. |
| `sdd-builder/antigravity-agents/sdd-solution-builder.md` | Novo | Perfil Antigravity do coordenador multiprojeto | Espelhar byte-a-byte o corpo de `agents/sdd-solution-builder.md` sem `tools:` Claude Code e com `mainAgent: true`, `subagent: true`. |
| `sdd-builder/antigravity-agents/sdd-prd-builder.md` | Novo | Perfil Antigravity da Etapa 1 (PRD) | Espelhar byte-a-byte o corpo de `agents/sdd-prd-builder.md` sem `tools:` Claude Code e com `mainAgent: true`, `subagent: true`. |
| `sdd-builder/antigravity-agents/sdd-spec-builder.md` | Novo | Perfil Antigravity da Etapa 2 (Specs) | Espelhar byte-a-byte o corpo atualizado de `agents/sdd-spec-builder.md` sem `tools:` Claude Code e com `mainAgent: true`, `subagent: true`. |
| `sdd-builder/antigravity-agents/sdd-feature-builder.md` | Novo | Perfil Antigravity da Etapa 3 (Implementação) | Espelhar byte-a-byte o corpo atualizado de `agents/sdd-feature-builder.md` sem `tools:` Claude Code e com `mainAgent: true`, `subagent: true`. |
| `sdd-builder/antigravity-agents/sdd-test-specialist.md` | Novo | Perfil Antigravity do especialista de testes | Espelhar byte-a-byte o corpo atualizado de `agents/sdd-test-specialist.md` sem `tools:` Claude Code e com `subagent: true`. |
| `sdd-builder/antigravity-agents/sdd-swift-specialist.md` | Novo | Perfil Antigravity do especialista Swift/SwiftUI | Espelhar byte-a-byte o corpo atualizado de `agents/sdd-swift-specialist.md` sem `tools:` Claude Code e com `subagent: true`. |
| `sdd-builder/antigravity-agents/sdd-dotnet-specialist.md` | Novo | Perfil Antigravity do especialista .NET/C# | Espelhar byte-a-byte o corpo de `agents/sdd-dotnet-specialist.md` sem `tools:` Claude Code e com `subagent: true`. |
| `sdd-builder/antigravity-agents/sdd-python-specialist.md` | Novo | Perfil Antigravity do especialista Python | Espelhar byte-a-byte o corpo de `agents/sdd-python-specialist.md` sem `tools:` Claude Code e com `subagent: true`. |
| `sdd-builder/antigravity-agents/sdd-node-angular-specialist.md` | Novo | Perfil Antigravity do especialista Node/Angular/TS | Espelhar byte-a-byte o corpo de `agents/sdd-node-angular-specialist.md` sem `tools:` Claude Code e com `subagent: true`. |
| `sdd-builder/antigravity-agents/sdd-plsql-specialist.md` | Novo | Perfil Antigravity do especialista PL/SQL/Oracle | Espelhar byte-a-byte o corpo de `agents/sdd-plsql-specialist.md` sem `tools:` Claude Code e com `subagent: true`. |
| `sdd-builder/antigravity-agents/sdd-java-specialist.md` | Novo | Perfil Antigravity do especialista Java | Espelhar byte-a-byte o corpo de `agents/sdd-java-specialist.md` sem `tools:` Claude Code e com `subagent: true`. |
| `sdd-builder/antigravity-agents/sdd-go-specialist.md` | Novo | Perfil Antigravity do especialista Go | Espelhar byte-a-byte o corpo de `agents/sdd-go-specialist.md` sem `tools:` Claude Code e com `subagent: true`. |
| `sdd-builder/scripts/antigravity_packaging.py` | Novo | Gerador, exportador de bundle e validador CLI determinístico | Gerar/sincronizar `antigravity-agents/` a partir de `agents/` (`--sync-agents`), montar bundle pronto para instalação Antigravity (`--export-bundle <dest>`) e validar integridade de manifests, agentes e paridade entre hosts (`--check`). |

### Skills e Referências Compartilhadas

| Caminho do Arquivo | Novo/Modificado | Propósito | Responsabilidades Principais |
| --- | --- | --- | --- |
| `sdd-builder/skills/feature-builder/references/model-selection.md` | Modificado | Matriz de capacidades do harness e formato do Plano Inicial | Adicionar `subagentToolRegistry` e `dynamicSubagentFallback` na Seção 2 (tabela de capacidades) e atualizar o exemplo/itens da Seção 3 (Plano Inicial) e notas de relatório. |
| `sdd-builder/skills/feature-builder/references/parallel-execution.md` | Modificado | Protocolo de despacho, fallback e slots | Formalizar o gatilho e protocolo de fallback `define_subagent` (preservando `model: inherit`, janela limpa, `EnableWriteTools` por papel, teto `min(max-workers, workerSlotCap)` e registro em Desvios) e o comportamento quando `define_subagent` está indisponível (single-project vs `mode=solution`). |
| `sdd-builder/skills/feature-builder/references/wave-execution.md` | Modificado | Schema de `ledger.json`, `checkpoint.md` e desvios | Estender `capabilities` no `ledger.json` e `checkpoint.md` com `subagentToolRegistry` e `dynamicSubagentFallback`; adicionar `tool-registry-fallback` à enumeração oficial de `orchestration_deviations`. |
| `sdd-builder/skills/feature-builder/SKILL.md` | Modificado | Fluxo principal da Etapa 3 | Estender Passo 4.2 com pré-checagem macOS (`LocalAuthentication Code=-4`, `elementWindow < shield`, `-derivedDataPath`), integrar fallback `define_subagent` nos Passos 5.1 e 7, e incluir as duas novas capacidades + `tool-registry-fallback` no template do Passo 10 (Relatório Final). |
| `sdd-builder/skills/spec-builder/SKILL.md` | Modificado | Fluxo de especificação e Batch Mode | Adicionar ao Batch Mode B.5 (e regras/edge cases correlatos) o protocolo determinístico de fallback via `define_subagent` (`spec-builder-worker`, `EnableWriteTools: true`) diante de erro de registro de ferramentas, proibindo degradação inline quando `define_subagent` estiver disponível e diferenciando single-project de `mode=solution` quando indisponível. |
| `sdd-builder/skills/work-unit/SKILL.md` | Modificado | Contrato curto dos workers de execução | Incluir campo/regra obrigatória de `-derivedDataPath` explícito e idêntico no Pacote Autocontido para projetos Xcode (proibindo `test-without-building` sem confirmação do mesmo caminho) e regra de classificação `Soft-fail` ambiental para `LocalAuthentication Code=-4` / `elementWindow < shield` sem mascarar casos E2E como `passed`. |

### Agentes Coordenadores e Especialistas (Lockstep nas 3 Árvores)

| Caminho do Arquivo (Canônico + Espelhos) | Novo/Modificado | Propósito | Responsabilidades Principais |
| --- | --- | --- | --- |
| `sdd-builder/agents/sdd-builder.md` + `copilot-agents/sdd-builder.agent.md` + `antigravity-agents/sdd-builder.md` | Modificado / Novo | Orquestrador geral da jornada SDD | Incorporar na seção **Delegação** a detecção de erro `unknown component: tool ... not found in registry` com acionamento imediato de `define_subagent` sem degradar para inline, e a distinção single-project vs modo solução quando indisponível. |
| `sdd-builder/agents/sdd-solution-builder.md` + `copilot-agents/sdd-solution-builder.agent.md` + `antigravity-agents/sdd-solution-builder.md` | Modificado / Novo | Coordenador multiprojeto | Reforçar que diante de erro de registro de ferramentas o host pode usar `define_subagent` em contexto limpo; sem `define_subagent` nem agentes nativos, retornar obrigatoriamente `blocked` com handoff (nunca inline). |
| `sdd-builder/agents/sdd-spec-builder.md` + `copilot-agents/sdd-spec-builder.agent.md` + `antigravity-agents/sdd-spec-builder.md` | Modificado / Novo | Agente da Etapa 2 | Incorporar na seção **Delegação no modo batch** o fallback `define_subagent` (`spec-builder-worker`) preservando `model: inherit`, janela limpa, teto `min(max-workers, slots disponíveis)` e registro em Desvios de Orquestração. |
| `sdd-builder/agents/sdd-feature-builder.md` + `copilot-agents/sdd-feature-builder.agent.md` + `antigravity-agents/sdd-feature-builder.md` | Modificado / Novo | Agente da Etapa 3 | Expor `subagentToolRegistry` e `dynamicSubagentFallback` no plano inicial e relatório final, detalhar o fallback `define_subagent` no despacho de unidades e referenciar a pré-checagem macOS (`LocalAuthentication Code=-4` / shield e `-derivedDataPath`) no Passo 4.2. |
| `sdd-builder/agents/sdd-swift-specialist.md` + `copilot-agents/sdd-swift-specialist.agent.md` + `antigravity-agents/sdd-swift-specialist.md` | Modificado / Novo | Especialista Swift/SwiftUI/Xcode | Exigir `-derivedDataPath` explícito e idêntico entre `build`/`build-for-testing` e `test-without-building`, proibir reaproveitamento silencioso de DerivedData distinto, e detalhar pré-checagem/classificação `Soft-fail` ambiental de `LocalAuthentication Code=-4` e `elementWindow < shield` com comando reproduzível. |
| `sdd-builder/agents/sdd-test-specialist.md` + `copilot-agents/sdd-test-specialist.agent.md` + `antigravity-agents/sdd-test-specialist.md` | Modificado / Novo | Especialista de testes e diagnósticos | Exigir verificação de `-derivedDataPath` antes de `test-without-building` (abortando e disparando build no caminho canônico em caso de divergência) e padronizar o diagnóstico/retorno `Soft-fail` para bloqueios `LocalAuthentication Code=-4` e `elementWindow < shield` em `XCUITest` sem marcar E2E como `passed`. |

### Documentação e Suíte de Testes Automatizados

| Caminho do Arquivo | Novo/Modificado | Propósito | Responsabilidades Principais |
| --- | --- | --- | --- |
| `sdd-builder/README.md` | Modificado | Documentação do plugin | Documentar a estrutura de diretórios atualizada (`.antigravity-plugin/plugin.json`, `antigravity-agents/`, `scripts/`, `tests/`), o comando de exportação/instalação para Antigravity CLI, o protocolo de fallback `define_subagent` e os comandos de verificação determinística. |
| `sdd-builder/tests/test_packaging.py` | Novo | Testes determinísticos de empacotamento multi-host | Validar os 4 manifests do plugin, os 4 manifests do marketplace, `opencode/package.json`, a paridade de corpos dos 13 agentes nas 3 árvores, o frontmatter de cada host, a ausência de ferramentas Claude Code em `antigravity-agents/` e o fluxo CLI `--sync-agents` / `--export-bundle` / `--check`. |
| `sdd-builder/tests/test_contracts.py` | Novo | Testes determinísticos de contratos SDD da F08 | Verificar presença e consistência das cláusulas obrigatórias da F08 nas skills, referências e agentes (`subagentToolRegistry`, `dynamicSubagentFallback`, `define_subagent`, `tool-registry-fallback`, distinção single-project vs `mode=solution`, `-derivedDataPath` e `LocalAuthentication Code=-4` / `elementWindow < shield`). |

---

## 5. Contratos de Interface e Protocolos

Como o `sdd-builder-plugin` não expõe API HTTP, os contratos de interface consistem na interface CLI do utilitário de empacotamento, no contrato de protocolo de fallback multi-harness e nos contratos operacionais de validação Xcode/macOS.

### 5.1 Interface CLI: `scripts/antigravity_packaging.py`

**Ponto de entrada:** `python3 sdd-builder/scripts/antigravity_packaging.py <subcomando|flag> [opções]`

| Modo / Flag | Obrigatório | Validação | Descrição |
| --- | --- | --- | --- |
| `--sync-agents` | Mutuamente exclusivo com `--check` e `--export-bundle` | Diretório `agents/` deve conter 13 arquivos `sdd-*.md` com frontmatter YAML válido | Regenera determinística e idempotentemente os 13 arquivos em `antigravity-agents/sdd-*.md` preservando o corpo byte-a-byte e emitindo frontmatter compatível com Antigravity (sem campo `tools:`). |
| `--export-bundle <dest_dir>` | Mutuamente exclusivo | `<dest_dir>` deve ser caminho gravável; `--force` permite substituir bundle pré-existente | Gera bundle Antigravity pronto para instalação contendo `plugin.json` (de `.antigravity-plugin/plugin.json`), `agents/` (cópia dos 13 perfis de `antigravity-agents/`), `skills/` (cópia de `skills/`) e `README.md`. |
| `--check` | Mutuamente exclusivo | Opcional `--json` para relatório estruturado | Executa todas as validações determinísticas de manifests (4 plugin + 4 marketplace + `opencode/package.json`), paridade dos 13 agentes nas 3 árvores e proibição de ferramentas Claude Code em `antigravity-agents/`. |
| `--plugin-root <dir>` | Opcional | Padrão: diretório pai de `scripts/` (`sdd-builder/`) | Permite execução isolada sobre fixtures temporárias em testes unitários e de integração. |
| `--marketplace-root <dir>` | Opcional | Padrão: diretório pai de `--plugin-root` (`markv-ai-plugins/`) | Permite validar os 4 manifests do marketplace contra fixtures temporárias. |

**Exemplo de saída JSON (`--check --json` — sucesso, exit code `0`):**

```json
{
  "status": "ok",
  "plugin": "sdd-builder-plugin",
  "version": "1.6.0",
  "checked": {
    "plugin_manifests": 4,
    "marketplace_manifests": 4,
    "opencode_package": true,
    "agent_count": 13,
    "hosts": ["claude", "cursor", "copilot", "antigravity"],
    "forbidden_antigravity_tools_found": 0
  },
  "errors": []
}
```

**Exemplo de saída JSON (`--check --json` — falha, exit code `1`):**

```json
{
  "status": "error",
  "plugin": "sdd-builder-plugin",
  "version": "1.6.0",
  "checked": {
    "plugin_manifests": 4,
    "marketplace_manifests": 4,
    "opencode_package": true,
    "agent_count": 13,
    "hosts": ["claude", "cursor", "copilot", "antigravity"],
    "forbidden_antigravity_tools_found": 1
  },
  "errors": [
    {
      "code": "AGY001",
      "file": "antigravity-agents/sdd-spec-builder.md",
      "message": "Forbidden Claude Code tool identifier 'Read' declared in Antigravity agent frontmatter."
    }
  ]
}
```

**Códigos de erro determinísticos do validador CLI:**

| Código | Exit Code | Descrição |
| --- | --- | --- |
| `PKG001` | 1 | Manifesto JSON ausente ou inválido sintaticamente em qualquer um dos 4 manifests do plugin, 4 manifests do marketplace ou `opencode/package.json`. |
| `PKG002` | 1 | Drift de metadados comuns (`name`, `version`, `description`, `keywords`, `author`, `license`) entre manifests do plugin, marketplace ou `opencode/package.json`. |
| `PKG003` | 1 | Violação de regra específica de host (ex.: `agents`/`skills` presentes em `.claude-plugin/plugin.json`, `.cursor-plugin/plugin.json` ou `.antigravity-plugin/plugin.json`, ou `plugin.json` sem `"agents": "copilot-agents/"`). |
| `PKG004` | 1 | Contagem ou conjunto de agentes divergente de 13 em `agents/`, `copilot-agents/` ou `antigravity-agents/`. |
| `PKG005` | 1 | Corpo Markdown divergente (paridade byte-a-byte violada) entre `agents/sdd-*.md`, `copilot-agents/sdd-*.agent.md` e `antigravity-agents/sdd-*.md`. |
| `PKG006` | 1 | Frontmatter inválido para o host alvo (ex.: `model:` ou `skills:` em `copilot-agents/`, ausência de `model: inherit` ou `skills:` em `agents/`, ou ausência de `name`/`description` em `antigravity-agents/`). |
| `AGY001` | 1 | Presença de ferramenta Claude Code proibida (`Read`, `Glob`, `Grep`, `Write`, `Edit`, `Bash`, `Task`) ou campo `tools:` incompatível em `antigravity-agents/*.md` ou em bundle exportado. |
| `AGY002` | 2 | Falha de invocação CLI (diretório de destino já existente sem `--force`, caminho de origem inexistente ou combinação inválida de flags). |

### 5.2 Protocolo de Fallback Multi-Harness (`define_subagent`)

**Matriz de decisão contratual:**

| Condição Detectada | `dynamicSubagentFallback` | Modo | Ação Obrigatória | Registro em `orchestration_deviations` |
| --- | --- | --- | --- | --- |
| Agentes pré-declarados resolvem sem erro (`subagentToolRegistry = nativo-compatível`) | Qualquer | Single ou Solution | Despachar diretamente os agentes pré-declarados em janela limpa até `min(max-workers, workerSlotCap)`. | Nenhum. |
| Erro `unknown component: tool "<Nome>" not found in registry` ao invocar agente pré-declarado | `disponível (define_subagent)` | Single ou Solution | Definir worker equivalente via `define_subagent` com `EnableWriteTools` por papel, preservando `model: inherit` (ou override válido), janela limpa não bifurcada, reciclagem de slot, teto `min(max-workers, workerSlotCap)` e contrato integral da skill (`spec-builder` ou `work-unit`). Proibido cair para inline. | Obrigatório: tipo `tool-registry-fallback` com `reason` citando o erro literal e `requeue_opportunity` indicando atualização do bundle Antigravity. |
| Erro de resolução de ferramentas no registro | `indisponível` | Single-project | Registrar limitação no plano/relatório e aplicar degradação sequencial/inline controlada com ciência das restrições, preservando validação final, critérios de aceite e protocolo de roadmap. | Obrigatório: tipo `tool-registry-fallback` + `inline-unit` com `reason` e `requeue_opportunity`. |
| Erro de resolução de ferramentas no registro | `indisponível` | `mode=solution` | Interromper imediatamente sem executar inline no chat da solução e retornar `blocked` com handoff estruturado para nova sessão isolada externa. | Obrigatório: registro de bloqueio/handoff no estado global da solução (nunca inline). |

**Mapeamento padronizado de workers dinâmicos (`define_subagent`):**

| Papel SDD | Nome do Worker Dinâmico | `EnableWriteTools` | Contrato Injetado no Prompt |
| --- | --- | --- | --- |
| Etapa 2 Batch (`spec-builder`) | `spec-builder-worker` | `true` | Steps 1–6 de `skills/spec-builder/SKILL.md`, Auto-Accept Policy, proibição explícita de editar `docs/prd_map_progress.json`, retorno compacto. |
| Revisão Pré-Voo (PRD / Spec Gap Analysis) | `prd-reviewer-worker` | `false` | Modo delegado somente leitura, retorno compacto com divergências `arquivo:linha`, lacunas e decisões propostas. |
| Implementação / Integração por Stack | `<stack>-specialist-worker` | `true` | `skills/work-unit/SKILL.md` + convenções da stack do agente canônico + Pacote Autocontido (`write_files` delimitado). |
| Autoria de Testes (`test-authoring`) | `test-specialist-worker` | `true` | `skills/work-unit/SKILL.md` + convenções de teste da stack + escopo exclusivo de arquivos de teste (`status: pending`). |
| Execução de Testes (`test-execution`) | `test-specialist-worker` | `false` | `skills/work-unit/SKILL.md` (`write_files: []`), gravação de logs/bundles via redirecionamento/flags de comando no diretório de artefatos, parse obrigatório e retorno ≤ 30 linhas vinculado a `tested_commit`. |
| Diagnóstico / Pré-Checagem Passo 4.2 (`diagnostic`) | `diagnostic-worker` | `false` | `skills/work-unit/SKILL.md` (`write_files: []`), sondagem somente leitura de toolchains, assinatura e sessão gráfica macOS. |

### 5.3 Contrato de Validação Apple/Xcode

1. **Invariante de `-derivedDataPath`:**
   - Todo Pacote Autocontido para projetos `*.xcodeproj` ou `*.xcworkspace` inclui o campo explícito `derived_data_path` (padrão: `<git-common-dir>/sdd-runs/<run-id>/artifacts/DerivedData`, ou por feature em Wave Mode: `.../DerivedData-<feature-id>`).
   - Comandos `xcodebuild build` e `xcodebuild build-for-testing` devem receber explicitamente `-derivedDataPath "<derived_data_path>"`.
   - Comandos `xcodebuild test-without-building` só podem ser executados se o pacote confirmar que o build mais recente para o mesmo `base_commit`/`tested_commit` escreveu exatamente naquele `<derived_data_path>`.
   - **Tratamento de erro (divergência ou omissão):** ao detectar `-derivedDataPath` ausente, divergente ou sem artefato `.xctestrun` compatível com o estado atual, `sdd-test-specialist` deve abortar `test-without-building` e executar `build-for-testing` + `test-without-building` (ou `xcodebuild test` completo) no `<derived_data_path>` canônico antes de emitir evidências.
2. **Pré-checagem e classificação ambiental no Passo 4.2 (`LocalAuthentication` / `shield`):**
   - A unidade `diagnostic` do Passo 4.2 em projetos Apple/macOS verifica: `xcodebuild -list`, `xcrun simctl list devices available`, `security find-identity -v -p codesigning` e o estado de desbloqueio da sessão gráfica macOS (sondagem não destrutiva de bloqueio de tela / prompt de autenticação ativo).
   - Assinaturas reconhecidas de bloqueio ambiental em macOS:
     - Erro literal `com.apple.LocalAuthentication Code=-4` (`"System authentication is running."`)
     - Erro de janela ocluída/bloqueada sob shield do sistema (`elementWindow < shield`)
     - Sessão gráfica reportada como bloqueada (`CGSSessionScreenIsLocked`) durante a pré-checagem do Passo 4.2
   - **Comportamento obrigatório:** classificar apenas `XCUITest` como `Soft-fail` ambiental conhecido no Plano Inicial, no `ledger.json` e no Passo 10; manter a execução integral de testes unitários e de integração (`Swift Testing` / `XCTest` não-UI); registrar o comando `xcodebuild` completo e reproduzível (incluindo `-derivedDataPath` e `-resultBundlePath`) para execução em sessão gráfica desbloqueada; **nunca** marcar casos E2E não executados como `passed` nem marcar critérios de aceite dependentes de E2E como `✓`.

---

## 6. Modelo de Dados e Schemas

Os modelos de dados afetados por F08 são schemas JSON/YAML de manifestos, frontmatter de agentes e registro vivo (`ledger.json`). Não há banco de dados relacional nem migrações SQL.

### 6.1 Manifesto Antigravity: `sdd-builder/.antigravity-plugin/plugin.json`

| Campo | Tipo | Obrigatório | Restrições / Paridade | Descrição |
| --- | --- | --- | --- | --- |
| `name` | `string` | Sim | Idêntico a `.claude-plugin/plugin.json`, `.cursor-plugin/plugin.json`, `plugin.json` e entradas dos 4 marketplaces (`sdd-builder-plugin`) | Identificador global único kebab-case do plugin. |
| `displayName` | `string` | Sim | String não vazia | Nome amigável exibido na interface do Antigravity (`SDD Builder`). |
| `description` | `string` | Sim | Idêntica aos demais manifests do plugin e marketplaces | Resumo do propósito do plugin em `pt-BR`. |
| `version` | `string` | Sim | SemVer idêntica aos demais manifests e `opencode/package.json` | Versão sincronizada em lockstep. |
| `author` | `object` | Sim | Idêntico (`name`, `email`) aos demais manifests do plugin | Metadados do autor. |
| `repository` | `string` | Sim | URL `https://` idêntica a `.claude-plugin/plugin.json` | Repositório fonte do marketplace. |
| `license` | `string` | Sim | Idêntica (`MIT`) aos demais manifests | Licença SPDX. |
| `keywords` | `string[]` | Sim | Array idêntico aos demais manifests do plugin e marketplaces | Palavras-chave de descoberta. |

**Campos proibidos em `.antigravity-plugin/plugin.json`:** `agents`, `skills` (evitando herança de ponteiros específicos de Copilot CLI como `"agents": "copilot-agents/"`).

**Exemplo JSON:**

```json
{
  "name": "sdd-builder-plugin",
  "displayName": "SDD Builder",
  "description": "Desenvolvimento orientado a spec para projetos e soluções multiprojeto: PRDs incrementais, contratos por revisão e implementação isolada com líder e artefatos replicados",
  "version": "1.6.0",
  "author": {
    "name": "Alexandre Danelon (Arquiteto Móvel)",
    "email": "alexandre.danelon@outlook.com"
  },
  "license": "MIT",
  "repository": "https://github.com/ArquitetoMovel/markv-ai-plugins",
  "keywords": [
    "sdd",
    "spec-driven-development",
    "prd",
    "spec",
    "feature-builder",
    "roadmap",
    "multi-project",
    "solution"
  ]
}
```

### 6.2 Schema de Frontmatter: `sdd-builder/antigravity-agents/sdd-*.md`

| Campo YAML | Tipo | Obrigatório | Restrições | Descrição |
| --- | --- | --- | --- | --- |
| `name` | `string` | Sim | Idêntico ao `name` em `agents/sdd-*.md` | Identificador do agente (`sdd-*`). |
| `description` | `string` | Sim | Semântica/texto idêntico ao `agents/sdd-*.md` | Descrição de ativação em `pt-BR`. |
| `model` | `string` | Sim | Valor fixo `"inherit"` | Preserva herança de modelo do host. |
| `mainAgent` | `boolean` | Condicional | `true` para coordenadores (`sdd-builder`, `sdd-solution-builder`, `sdd-prd-builder`, `sdd-spec-builder`, `sdd-feature-builder`); omitido ou `false` para especialistas | Indica elegibilidade como agente principal no Antigravity. |
| `subagent` | `boolean` | Sim | `true` para todos os 13 agentes | Indica elegibilidade como subagente invocável. |
| `skills` | `string[]` | Sim | Lista idêntica à declarada em `agents/sdd-*.md` | Referências às skills compartilhadas do plugin. |
| `tools` | — | **PROIBIDO** | Deve estar ausente; nunca pode conter `Read`, `Glob`, `Grep`, `Write`, `Edit`, `Bash`, `Task` | Evita erro `unknown component: tool ... not found in registry` no Antigravity CLI/IDE. |

### 6.3 Extensão do Schema de Capacidades e Desvios (`ledger.json` em `wave-execution.md`)

**Novos campos em `capabilities`:**

| Campo | Tipo | Valores Permitidos | Descrição |
| --- | --- | --- | --- |
| `subagentToolRegistry` | `string` | `"nativo-compatível"`, `"incompatível-claude-tools"`, `"não-aplicável"` | Resultado da detecção de compatibilidade dos agentes pré-declarados com o registro de ferramentas do host. |
| `dynamicSubagentFallback` | `string` | `"disponível (define_subagent)"`, `"disponível (<primitiva>)"`, `"indisponível"` | Disponibilidade de definição dinâmica de subagentes para contornar incompatibilidade de registro sem degradar para inline. |

**Extensão da enumeração `orchestration_deviations[].type`:**

Valores válidos passam a ser: `"worker-reuse"`, `"inline-unit"`, `"missing-clean-fork"`, `"fragmented-validation"`, **`"tool-registry-fallback"`**.

**Exemplo JSON do trecho atualizado de `ledger.json`:**

```json
{
  "capabilities": {
    "harness": "Antigravity CLI",
    "workerSlotCap": 3,
    "cleanContextParam": "define_subagent (sessão isolada sem fork)",
    "contextTelemetry": "heurística",
    "sessionRollover": "handoff manual",
    "subagentToolRegistry": "incompatível-claude-tools",
    "dynamicSubagentFallback": "disponível (define_subagent)"
  },
  "orchestration_deviations": [
    {
      "timestamp": "2026-12-16T21:00:00Z",
      "type": "tool-registry-fallback",
      "unit_id": "F08-P1-U1",
      "reason": "unknown component: tool \"Read\" not found in registry ao invocar sdd-spec-builder; fallback aplicado via define_subagent (spec-builder-worker, EnableWriteTools=true)",
      "requeue_opportunity": "atualizar instalação Antigravity via scripts/antigravity_packaging.py --export-bundle"
    }
  ]
}
```

### 6.4 Extensão do Pacote Autocontido (`work-unit`) para Projetos Apple/Xcode

| Campo no Pacote | Tipo | Obrigatório (Xcode) | Descrição |
| --- | --- | --- | --- |
| `derived_data_path` | `string` | Sim (em projetos `*.xcodeproj` / `*.xcworkspace`) | Caminho explícito e compartilhado passado em `-derivedDataPath` tanto para `build`/`build-for-testing` quanto para `test-without-building`. |
| `ui_test_env_status` | `string` | Opcional (`ready` \| `soft-fail:local-auth-shield`) | Resultado da pré-checagem de sessão gráfica macOS no Passo 4.2, evitando disparo cego de `XCUITest` sob tela bloqueada. |

---

## 7. Estratégia de Testes

### Estrutura de arquivos de teste

| Arquivo de Teste | Tipo | Alvo | Meta de Cobertura |
| --- | --- | --- | --- |
| `sdd-builder/tests/test_packaging.py` | Unit + Integration + E2E CLI | `scripts/antigravity_packaging.py`, `.antigravity-plugin/plugin.json`, `antigravity-agents/`, `agents/`, `copilot-agents/`, manifests de plugin/marketplace e `opencode/package.json` | 100% dos 13 agentes, 4 manifests de plugin, 4 manifests de marketplace, regras de regressão de host e modos CLI (`--sync-agents`, `--export-bundle`, `--check`). |
| `sdd-builder/tests/test_contracts.py` | Unit + Integration | `model-selection.md`, `parallel-execution.md`, `wave-execution.md`, `feature-builder/SKILL.md`, `spec-builder/SKILL.md`, `work-unit/SKILL.md` e agentes coordenadores/Swift/Test nas 3 árvores | 100% das cláusulas contratuais de F08 (`subagentToolRegistry`, `dynamicSubagentFallback`, `define_subagent`, `tool-registry-fallback`, single-project vs `mode=solution`, `-derivedDataPath`, `LocalAuthentication Code=-4` e `elementWindow < shield`). |
| `sdd-builder/opencode/tests/install.test.mjs` e `runtime.test.mjs` | Integration (regressão existente) | Pacote `opencode-sdd-builder` (`npm run check && npm test`) | 100% verde sem regressão após atualização dos corpos dos agentes e skills. |

### Funções de teste especificadas

**`sdd-builder/tests/test_packaging.py`:**

| Função de Teste | Descrição | Asserções Principais |
| --- | --- | --- |
| `test_antigravity_agents_have_no_claude_tools` (`TC01`) | Verifica os 13 perfis em `antigravity-agents/sdd-*.md` | Exatamente 13 arquivos; frontmatter válido com `name`, `description`, `model: inherit`, `subagent: true`, `skills`; ausência do campo `tools:` e de qualquer identificador `Read`, `Glob`, `Grep`, `Write`, `Edit`, `Bash`, `Task`. |
| `test_validator_rejects_forbidden_claude_tool_in_antigravity` (`TC02`) | Cenário negativo com fixture temporária contendo `Read` em `antigravity-agents/` | `--check` retorna exit code `1` e erro `AGY001` apontando o arquivo e a ferramenta proibida. |
| `test_agent_body_parity_and_drift_detection` (`TC03`) | Verifica paridade byte-a-byte entre `agents/`, `copilot-agents/` e `antigravity-agents/` e detecção negativa de drift | Corpos 100% idênticos no repositório real; em fixture com divergência ou agente faltante, `--check` falha com `PKG004`/`PKG005`. |
| `test_manifests_metadata_sync_and_drift_detection` (`TC04`) | Verifica sincronização dos 4 manifests do plugin, 4 do marketplace e `opencode/package.json` | JSON válido, paridade de `name`, `version`, `description`, `keywords`, `author`, `license`, nome correto de `.github/plugin/marketplace.json` (`arquiteto-movel-plugins`); fixture com versão divergente falha com `PKG002`. |
| `test_host_specific_manifest_and_frontmatter_rules` (`TC05`) | Garante zero regressão nos schemas Claude Code, Cursor, Copilot CLI e Antigravity | `.claude-plugin/plugin.json`, `.cursor-plugin/plugin.json` e `.antigravity-plugin/plugin.json` não têm `agents`/`skills`; `plugin.json` mantém `"agents": "copilot-agents/"` e `"skills": ["skills/"]`; `agents/*.md` mantém `model: inherit` e `skills:`; `copilot-agents/*.agent.md` mantém `tools` minúsculas sem `model:`/`skills:`. |
| `test_sync_agents_and_export_bundle_integration` (`TC13`) | Testa `--sync-agents` e `--export-bundle` sobre diretório temporário | Bundle exportado contém `plugin.json` sem `agents`/`skills` Copilot, diretório `agents/` com 13 perfis limpos sem ferramentas Claude Code, `skills/` com todas as 6 skills e `README.md`. |
| `test_cli_packaging_end_to_end_and_idempotency` (`TC18`) | Fluxo CLI completo (`--sync-agents` → `--check --json` → `--export-bundle` → reexecução idempotente e erro sem `--force`) | Reexecução de `--sync-agents` produz conteúdo idêntico; `--export-bundle` sobre destino existente sem `--force` falha com `AGY002` (exit code `2`) e com `--force` substitui de forma limpa; `--check --json` retorna `"status": "ok"`. |

**`sdd-builder/tests/test_contracts.py`:**

| Função de Teste | Descrição | Asserções Principais |
| --- | --- | --- |
| `test_model_selection_documents_tool_registry_capabilities` (`TC06`) | Verifica Seções 2 e 3 de `model-selection.md` e `wave-execution.md` | Presença de `subagentToolRegistry`, `dynamicSubagentFallback`, atualização do exemplo de Plano Inicial, `capabilities` no `ledger.json`/`checkpoint.md` e tipo `tool-registry-fallback`. |
| `test_define_subagent_fallback_contract_in_skills_and_agents` (`TC07`) | Verifica protocolo `define_subagent` em `spec-builder`, `feature-builder`, `parallel-execution.md` e `sdd-builder` (+ espelhos) | Presença do gatilho literal `unknown component: tool`, uso de `define_subagent`, `EnableWriteTools`, preservação de `model: inherit`, janela limpa, teto `min(max-workers, workerSlotCap)` e registro em **Desvios de Orquestração**. |
| `test_define_subagent_forbids_inline_when_available` (`TC08`) | Verifica cláusula negativa contra degradação inline | Todos os documentos de orquestração proíbem explicitamente cair para execução inline quando `define_subagent` estiver disponível e exigem registro `tool-registry-fallback`. |
| `test_fallback_distinguishes_single_project_and_solution_mode` (`TC09`) | Verifica comportamento quando `define_subagent` não existe | Contrato diferencia explicitamente single-project (degradação controlada com registro em Desvios) de `mode=solution` (`blocked` com handoff estruturado, nunca inline) em `spec-builder`, `feature-builder`, `parallel-execution.md`, `sdd-builder` e `sdd-solution-builder`. |
| `test_xcode_derived_data_path_contract` (`TC10`) | Verifica obrigatoriedade de `-derivedDataPath` idêntico e tratamento de divergência | `sdd-swift-specialist`, `sdd-test-specialist` (3 árvores) e `work-unit/SKILL.md` exigem `-derivedDataPath` explícito e idêntico entre `build`/`build-for-testing` e `test-without-building`, e determinam abortar `test-without-building` e refazer build em caso de divergência. |
| `test_macos_local_authentication_preflight_in_step_4_2` (`TC11`) | Verifica expansão do Passo 4.2 em `feature-builder/SKILL.md` e agentes Swift/Test | Presença de pré-checagem de sessão gráfica macOS, reconhecimento de `LocalAuthentication Code=-4` e `elementWindow < shield`, e classificação `Soft-fail` ambiental para `XCUITest` preservando unit/integration. |
| `test_macos_soft_fail_forbids_masking_e2e_as_passed` (`TC12`) | Verifica salvaguarda negativa contra falsos positivos em `XCUITest` | Documentos proíbem marcar casos E2E não executados como `passed` ou `✓` e exigem emissão de comando reproduzível para sessão gráfica desbloqueada. |
| `test_cross_feature_integration_f01_f03_f04_f08` (`TC16`, `TC17`) | Verifica coerência ponta a ponta entre F01, F03, F04 e F08 | Corpos idênticos de `sdd-builder`, `sdd-solution-builder`, `sdd-spec-builder`, `sdd-feature-builder`, `sdd-swift-specialist` e `sdd-test-specialist` nas 3 árvores; coerência entre template do Passo 10 (`feature-builder/SKILL.md`), `model-selection.md` e `wave-execution.md`; documentação atualizada em `README.md`. |

**Verificação de regressão OpenCode e Marketplace (`TC14`, `TC15`):**

- Execução direta de `cd sdd-builder/opencode && npm run check && npm test` validando que `scripts/build.mjs` continua gerando os 13 agentes OpenCode com corpos canônicos atualizados e 100% dos testes em `opencode/tests/install.test.mjs` e `opencode/tests/runtime.test.mjs` passam sem regressão.
- Execução direta de `python3 -m unittest discover -s sdd-builder/tests -v` validando 100% de aprovação dos validadores de Claude Code, Cursor, Copilot CLI e Antigravity.
