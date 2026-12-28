# markV AI Plugins

Catálogo de plugins de IA multiplataforma com suporte a **Claude Code**, **GitHub Copilot CLI** e **Cursor**.

O `sdd-builder` também possui uma [adaptação para OpenCode 2.2.6](sdd-builder/opencode/README.md).

Cada plugin é publicado simultaneamente para os três hosts a partir do mesmo repositório, reaproveitando *skills* compartilhadas e disponibilizando agentes adaptados ao formato de cada plataforma.

## Política de modelos

Os agentes herdam o modelo do host por padrão, com `model: inherit` nos perfis
Claude/Cursor e herança implícita nos perfis Copilot. Iniciar um fluxo não exige escolher
modelos nem usar modelos distintos. Preferências e overrides válidos têm prioridade
sobre o padrão; não se presume menor capacidade para autoria ou diagnóstico de testes.

No SDD, `implementation-model` e `test-model` são overrides opcionais e independentes:
informar somente um mantém o outro herdado. O plano é apresentado e a execução continua
sem confirmação de modelos. Uma escolha incompatível ou restrição não atendida exige
resolução apenas quando não houver fallback já autorizado. Roteamento automático entre
modelos depende de política previamente aceita no escopo. Veja o
[contrato de modelos do SDD](sdd-builder/skills/feature-builder/references/model-selection.md).

## Catálogo

| Plugin | Categoria | Descrição | Plataformas |
| --- | --- | --- | --- |
| [`dotnet-unity-tests-plugin`](./dotnet-unity-tests) | testing | Planejador, revisor e criador de testes unitários para .NET (xUnit / MSTest v3). | Claude Code · Copilot CLI · Cursor |
| [`design-docs-plugin`](./design-docs) | documentation | Assistente de entrevista estruturada para gerar PRDs (Geral e Funcional) e HLDs em Markdown, com exportação opcional em JSON. | Claude Code · Copilot CLI · Cursor |
| [`dev-guideline-plugin`](./dev-guideline) | documentation | Gerador de guidelines de desenvolvimento por linguagem, com entrevista guiada e pesquisa em fontes oficiais. | Claude Code · Copilot CLI · Cursor |
| [`plugin-creator-plugin`](./plugin-creator) | development | Assistente de entrevista para criar plugins de IA multiplataforma (Claude Code, Copilot CLI e Cursor). | Claude Code · Copilot CLI · Cursor |
| [`sdd-builder-plugin`](./sdd-builder) | development | SDD local e multiprojeto: PRDs incrementais, contratos por revisão, líder e artefatos de solução replicados, com implementação isolada. | Claude Code · Copilot CLI · Cursor · OpenCode |
| [`adrs-management-plugin`](./adrs-management) | documentation | Gestão completa de Architecture Decision Records (ADRs): mapeamento do codebase, identificação com scoring e histórico git, geração MADR e vínculos bidirecionais. | Claude Code · Copilot CLI · Cursor |
| [`swe-dependency-map-plugin`](./swe-dependency-map) | development | Mapeia dependências entre LIBs e módulos, calcula CA/CE, instabilidade, abstração e Zona de Dor e gera relatórios determinísticos. | Claude Code · Copilot CLI · Cursor |

## Plugins

### dotnet-unity-tests-plugin

Automação completa do ciclo de testes unitários em soluções .NET.

- **Agentes:** `dotnet-tester-reviewer` (analisa a solução e gera `test-plan.md`) e `dotnet-tester-creator` (implementa os testes conforme o plano, com meta de 80% de cobertura).
- **Skills:** `dotnet-mstest` (para `net472`) e `dotnet-xunit` (para `net8.0+`).
- **Palavras-chave:** `dotnet`, `unit-tests`, `xunit`, `mstest`, `testing`, `csharp`.
- **Instalação e detalhes:** [`dotnet-unity-tests/README.md`](./dotnet-unity-tests/README.md).

### design-docs-plugin

Entrevista estruturada para geração de documentos técnicos e de produto em Markdown.

- **Agentes:** `design-docs` (orquestrador que pergunta qual tipo de PRD e conduz a entrevista) e `hld-builder` (gerador de HLDs com entrevista estruturada sobre arquitetura, componentes, integração, segurança e escalabilidade).
- **Skills:** `prd-geral` (PRD de alto nível sobre o produto, com enriquecimento opcional via histórico Git), `prd-funcional` (PRD acionável de feature em doze etapas, com exportação opcional em JSON de chaves em inglês) e `new-hld` (HLD descrevendo arquitetura, componentes, fluxos de dados e interfaces, com exportação opcional em JSON).
- **Palavras-chave:** `prd`, `hld`, `product-requirements`, `high-level-design`, `documentation`, `interview`, `product-management`.
- **Instalação e detalhes:** [`design-docs/README.md`](./design-docs/README.md).

### dev-guideline-plugin

Geração de documentos de guidelines de desenvolvimento para uma linguagem específica.

- **Agentes:** `dev-guideline` (entrevista o usuário para mapear a stack do projeto, pesquisa fontes oficiais e gera o documento `<lang>-development-guidelines.md` com 1000-1500 linhas, exemplos de código em stdlib e comandos executáveis).
- **Skills:** `generate-guideline` (entrevista de stack, pesquisa em no mínimo 5 fontes oficiais, template de 26 seções com opcionais por linguagem e regras de validação do documento final).
- **Palavras-chave:** `guidelines`, `development-guidelines`, `coding-standards`, `best-practices`, `style-guide`, `documentation`.
- **Instalação e detalhes:** [`dev-guideline/README.md`](./dev-guideline/README.md).

### plugin-creator-plugin

Assistente para scaffold de novos plugins de IA multiplataforma neste repositório.

- **Agentes:** `plugin-creator` (entrevista nome, agentes, skills e destino; confirma `PLUGIN CONFIGURATION`; gera manifests, agents, copilot-agents, skills, README e entradas de marketplace).
- **Skills:** `create-ai-plugin` (layout obrigatório, templates de manifest por host, diferenças de frontmatter Claude/Cursor vs Copilot, registro em lockstep nos quatro `marketplace.json` e checklist de validação).
- **Palavras-chave:** `plugin`, `plugin-creator`, `scaffold`, `marketplace`, `claude`, `copilot`, `cursor`, `agents`, `skills`.
- **Instalação e detalhes:** [`plugin-creator/README.md`](./plugin-creator/README.md).

### sdd-builder-plugin

<img src="./assets/sdd-builder.png" alt="Robô em pixel art do SDD Builder" width="80" height="80">

Jornada completa de desenvolvimento orientado a spec, do PRD até a feature implementada, com o roadmap `docs/prd_map_progress.json` amarrando as três etapas.

- **Modo solução (1.4.0):** workspace pode não ter Git; um projeto líder mantém os artefatos globais e publica cópias em `docs/solutions/<solution-id>/` de todos os participantes. PRDs, roadmaps, features e SPECs permanecem no `docs/` de cada projeto.
- **Agentes:** `sdd-builder` (roteia a etapa ou solução), `sdd-solution-builder` (líder, contratos, incrementos e integração), `sdd-prd-builder` (PRD e roadmap), `sdd-spec-builder` (`spec.md`, `plan.md` e `tests.md` por feature), `sdd-feature-builder` (plano, modelos, unidades e verificação), `sdd-test-specialist` (autoria e execução de testes) e sete especialistas de implementação: `sdd-dotnet-specialist`, `sdd-python-specialist`, `sdd-node-angular-specialist`, `sdd-plsql-specialist`, `sdd-java-specialist`, `sdd-go-specialist` e `sdd-swift-specialist`.
- **Skills:** `solution-builder` (coordenação multiprojeto, replicação e retomada), `prd-builder` (PRD e evolução incremental), `spec-builder` (specs e testes rastreáveis), `feature-builder` (execução e verificação), `work-unit` (contrato dos workers) e `progress-tracker` (schema e escritor único do roadmap).
- **Palavras-chave:** `sdd`, `spec-driven-development`, `prd`, `spec`, `feature-builder`, `roadmap`, `multi-project`, `solution`.
- **Instalação e detalhes:** [`sdd-builder/README.md`](./sdd-builder/README.md).

### adrs-management-plugin

Gestão estruturada de Architecture Decision Records (ADRs), desde a descoberta até a criação do grafo de relacionamentos navegável.

- **Agentes:** `adr-analyzer` (mapeia a arquitetura e identifica ADRs potenciais com scoring e histórico git), `adr-generator` (transforma decisões em documentos formais no padrão MADR de 7 seções) e `adr-linker` (descobre relacionamentos temporais/técnicos e cria links bidirecionais clicáveis).
- **Skills:** `adr-map` (mapeamento modular da base de código gerando `mapping.md`), `adr-identify` (regras de filtragem Passo 0 e Red Flags com pontuação até 150 pontos), `adr-generate` (padrão MADR estrito, Tiers 1/2 e marcadores `[NEEDS INPUT]`) e `adr-link` (detecção de conexões Supersedes, Depends on, Related to e Amends com relatórios de validação).
- **Palavras-chave:** `adr`, `architecture`, `madr`, `documentation`, `codebase-analysis`, `decision-records`.
- **Instalação e detalhes:** [`adrs-management/README.md`](./adrs-management/README.md).

### swe-dependency-map-plugin

Mapeamento determinístico das dependências e análise do acoplamento em soluções .NET, Java, TypeScript, Python e Go.

- **Agente:** `dependency-analyzer` (executa os scripts, verifica as evidências e interpreta o relatório).
- **Skill:** `dependency-map` (coletores offline, grafos de LIBs e módulos, CA/CE, instabilidade, abstração, Zona de Dor e ciclos).
- **Scripts:** Python 3.11+ com biblioteca padrão, sem build ou execução do código analisado.
- **Relatórios:** `dependencies.json`, `report.md` e `report.html`, com gráficos SVG de quatro quadrantes A × I, métricas, diagnóstico, relações, evidências e limitações.
- **Instalação e detalhes:** [`swe-dependency-map/README.md`](./swe-dependency-map/README.md).

## Instalação genérica

Substitua `<plugin-name>` pelo nome do plugin desejado.

```bash
# Claude Code
/plugin marketplace add ArquitetoMovel/markv-ai-plugins
/plugin install <plugin-name>@markv-ai-plugins

# GitHub Copilot CLI
copilot plugin marketplace add ArquitetoMovel/markv-ai-plugins
copilot plugin install <plugin-name>
```

Para **Cursor**, importe este repositório em *Dashboard → Settings → Plugins → Team Marketplaces → Import*.

## Como contribuir com um novo plugin

1. Siga a estrutura documentada em [`CLAUDE.md`](./CLAUDE.md) (manifests por host, pastas `agents/`, `copilot-agents/`, `skills/`).
2. Acrescente o plugin nos quatro `marketplace.json` do repositório (`./marketplace.json`, `.claude-plugin/`, `.cursor-plugin/`, `.github/plugin/`).
3. Adicione uma linha na tabela **Catálogo** e uma subseção em **Plugins** neste arquivo.

## Autor

Alexandre Danelon (Arquiteto Móvel) — MIT License
