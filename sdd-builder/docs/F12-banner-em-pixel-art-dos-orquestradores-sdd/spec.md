# Especificação Técnica: Banner em pixel art dos orquestradores SDD

## 1. Visão Técnica Geral

### O quê

Esta especificação define a identidade visual canônica dos dois orquestradores do `sdd-builder-plugin`: um **banner em pixel art** (`SDD` + ícone robótico em blocos Unicode) emitido na **primeira resposta do chat** de cada invocação de `solution-builder` e de `orchestrator-builder`. O desenho é o confirmado na Seção 6 do PRD, legível em fonte monoespaçada, idêntico nos **5 empacotamentos físicos** (Claude Code, Cursor / Agent do Grok Build, GitHub Copilot CLI, OpenCode 2.2.6 e Antigravity CLI) e nos **6 harnesses executores**, sem 14º agente e sem arquivo de imagem em runtime.

A entrega é estritamente aditiva sobre F06 e F09:

1. Referência canônica única do banner e das regras de emissão.
2. Inclusão obrigatória do banner no início operacional de `skills/solution-builder/SKILL.md` e `skills/orchestrator-builder/SKILL.md`.
3. Instrução de entry-point em `sdd-solution-builder` e regra de roteamento em `sdd-builder`, sincronizadas nas 3 árvores (`agents/`, `copilot-agents/`, `antigravity-agents/`), preservando exatamente 13 agentes.
4. Exclusão explícita do banner em `prd-builder`, `spec-builder`, `feature-builder`, `work-unit`, `progress-tracker`, `sdd-builder` sem roteamento ativo para os dois orquestradores, especialistas e workers.
5. Suíte determinística `tests/test_banner_contracts.py` (Python 3.9+, stdlib + `unittest`) que comprova presença exclusiva, identidade do desenho e regressão de empacotamento.

### Por quê

Hoje a primeira resposta de `solution-builder` e `orchestrator-builder` não identifica visualmente o fluxo SDD, o que dificulta distinguir esses coordenadores das demais skills. Um banner genérico em todas as skills poluiria PRD, spec e implementação. A identidade precisa ficar restrita aos dois orquestradores, inclusive quando `sdd-builder` roteia a sessão para um deles, sem alterar o pipeline contínuo nem a coordenação multiprojeto.

### Escopo

**Incluído (escopo integral de F12 — sem divisão Core/Full no PRD):**

- **Contratos consumidos:**
  - **F06:** skill `skills/solution-builder/SKILL.md`, referências `contracts.md` / `publication.md`, agente `sdd-solution-builder` nas 3 árvores e regra de coordenador global único.
  - **F09:** skill compartilhada `skills/orchestrator-builder/SKILL.md` e `references/dag-scheduler.md`, inclusive Passo 0 de precedência de `solution-builder`.
  - **F01/F05/F08 (infraestrutura já presente):** 13 agentes sincronizados, 7 skills compartilhadas, 5 empacotamentos físicos, `scripts/antigravity_packaging.py` (`EXPECTED_SKILL_COUNT = 7`, cópia recursiva de `skills/`) e descoberta OpenCode em `opencode/src/resources.ts` (7 skills + `sdd-opencode` = 8 recursos).
- Referência canônica nova `sdd-builder/skills/solution-builder/references/banner.md`.
- Atualização de `skills/solution-builder/SKILL.md` e `skills/orchestrator-builder/SKILL.md` com a regra de primeira resposta.
- Atualização em lockstep de `sdd-solution-builder` e `sdd-builder` nas 3 árvores.
- Atualização de `sdd-builder/README.md`.
- Nova suíte `sdd-builder/tests/test_banner_contracts.py`.
- Cor ANSI opcional quando o host a renderizar, sem alterar a silhueta Unicode.

**Excluído (Fora do escopo):**

- Exibir o banner em `prd-builder`, `spec-builder`, `feature-builder`, `work-unit`, `progress-tracker`, `sdd-builder` (sem roteamento ativo para os dois orquestradores) ou nos especialistas de stack/teste.
- Exibir o banner em workers (`spec-worker`, `work-unit`, `define_subagent`) mesmo quando despachados pelos orquestradores.
- Substituir o banner canônico em blocos Unicode por imagem raster, emoji isolado ou arte ASCII como formato principal.
- Criar 14º agente (`sdd-orchestrator-builder`), 8ª skill compartilhada ou diretórios físicos extras para Codex/Pi.
- Alterar o schema `1.0` de `docs/prd_map_progress.json`, o pipeline DAG de F09 ou os portões/contratos de F06.
- Exigir arquivo PNG/SVG/GIF em runtime.

**Contratos fornecidos (Provides):** o PRD não declara bloco Provides para F12; nenhum artefato de F12 é consumido por feature posterior.

---

## 2. Impacto Arquitetural

A arquitetura preserva os dois orquestradores mutuamente exclusivos por escopo. O banner é um contrato de **apresentação da primeira resposta**, não um novo runtime. As skills compartilhadas continuam sendo a fonte canônica carregada pelos 5 hosts; o OpenCode copia `skills/` recursivamente e descobre recursos apenas por `SKILL.md`, portanto um arquivo em `references/` não altera a contagem de 8 recursos.

### Componentes afetados

- **Referência canônica:** `sdd-builder/skills/solution-builder/references/banner.md` (novo).
- **Skills orquestradoras:** `sdd-builder/skills/solution-builder/SKILL.md` (modificado) e `sdd-builder/skills/orchestrator-builder/SKILL.md` (modificado).
- **Agentes sincronizados nas 3 árvores:** `sdd-solution-builder` e `sdd-builder` (2 slugs × 3 árvores = 6 arquivos). Os outros 11 agentes permanecem intactos.
- **Documentação:** `sdd-builder/README.md` (modificado).
- **Testes:** `sdd-builder/tests/test_banner_contracts.py` (novo). Suítes existentes permanecem como regressão.

### Fluxo de emissão do banner

```mermaid
graph TD
    User["Invocação do usuário"] --> Entry{"Ponto de entrada"}
    Entry -->|"sdd-solution-builder ou solution-builder"| Sol["solution-builder"]
    Entry -->|"orchestrator-builder / sdd-orchestrator-builder"| Orch["orchestrator-builder"]
    Entry -->|"sdd-builder"| Route{"Roteamento"}
    Route -->|"solução / multiprojeto / diretório neutro"| Sol
    Route -->|"pipeline contínuo Spec + Dev"| Orch
    Route -->|"PRD, spec, feature ou diagnóstico"| Other["Skills sem banner"]
    Sol --> First{"Primeira resposta desta invocação?"}
    Orch --> First
    First -->|"sim"| Banner["Emitir banner canônico em blocos Unicode"]
    First -->|"não"| Rest["Resposta objetiva sem repetir o banner"]
    Banner --> Rest
    Other --> NoBanner["Resposta sem banner"]
```

### Superfície de exclusão

```mermaid
graph TD
    Scan["Varredura contratual"] --> Allow["Permitido: banner.md + SKILL das 2 orquestradoras"]
    Scan --> DenySkills["Proibido: prd-builder, spec-builder, feature-builder, work-unit, progress-tracker"]
    Scan --> DenyAgents["Proibido: especialistas e agentes de etapa"]
    Scan --> Cond["sdd-builder: instrução condicional, sem o desenho embutido"]
```

---

## 3. Decisões Técnicas e Premissas

### Tecnologia primária detectada

Pelo Pattern Discovery em duas camadas sobre o código real em `sdd-builder/` (plugin `2.0.0`, F06 e F09 `done`), a tecnologia primária é:

1. **Artefatos declarativos Markdown/YAML + JSON multi-host** (`skills/*/SKILL.md`, `skills/*/references/*.md`, `agents/sdd-*.md`, `copilot-agents/sdd-*.agent.md`, `antigravity-agents/sdd-*.md`, 4 manifests de plugin).
2. **Python 3.9+ (`stdlib` pura + `unittest`, zero dependências externas)** em `scripts/antigravity_packaging.py` e `tests/` (decisão `D02`).
3. **Node.js / TypeScript ESM (`node:test`)** em `opencode/` apenas como regressão do adaptador OpenCode 2.2.6.

`feature-builder` deve tratar Markdown de skills/agentes + testes Python `unittest` como stack primária; Node só entra na regressão OpenCode.

### Padrões observados no Pattern Discovery (Camadas 1 e 2)

**Camada 1 — baseline**

- Runtime: plugin sem build global; Markdown/JSON portável; Python 3.9+ nos validadores; Node só em `opencode/`.
- Layout: 7 skills em `skills/<nome>/SKILL.md`; referências em `skills/<nome>/references/`; 13 agentes em 3 árvores com corpos byte-a-byte idênticos e frontmatter por host.
- Persistência: `docs/prd_map_progress.json` schema `1.0` — F12 não o altera.
- Auth: não aplicável.
- Entry-point: skills invocáveis + agentes coordenadores; OpenCode expõe `sdd-<skill>`.
- Validação: suítes `unittest` que leem Markdown e comparam corpos/artefatos; `--check --json`; `npm run check && npm test`.
- Testes: um arquivo `tests/test_<feature>_*.py` por feature recente (`test_orchestrator_contracts.py`, `test_harness_adaptation.py`, `test_model_plan.py`).
- Erros: contratos textuais com bloqueio explícito; testes falham por asserção, sem fallback silencioso.
- Pastas: `docs/F<ID>-<kebab>/` para specs; código do plugin na raiz de `sdd-builder/`.

**Camada 2 — exploração ampla**

- `solution-builder` já possui `references/contracts.md` e `references/publication.md`; `orchestrator-builder` referencia `solution-builder` e possui `references/dag-scheduler.md`.
- `sdd-solution-builder` manda seguir integralmente a skill `solution-builder`; o banner na skill cobre o entry-point, e o agente ainda precisa instruir a primeira resposta porque alguns hosts carregam o agente antes da skill.
- `sdd-builder` roteia solução antes do diagnóstico local e aciona `orchestrator-builder` só sob pedido explícito de pipeline contínuo; sem esse roteamento, a resposta deve permanecer sem banner.
- `orchestrator-builder` não tem agente dedicado (decisão `D03`); a skill é o contrato de emissão nesse fluxo, inclusive no OpenCode via `sdd-orchestrator-builder`.
- `antigravity_packaging.py` copia `skills/` recursivamente e exige exatamente 7 diretórios com `SKILL.md`; arquivo novo em `references/` entra no bundle sem mudar `EXPECTED_SKILL_COUNT`.
- `opencode/src/resources.ts` enumera pastas de `skills/` com `SKILL.md`; `install.test.mjs` exige 8 recursos.
- Skills atuais começam pelo contrato operacional; nenhuma emite identidade visual.
- README documenta as 7 skills, os 13 agentes e os 5 hosts; F12 deve acrescentar a regra do banner sem mudar essas contagens.
- Workers (`spec-worker`, `work-unit`) operam em janela limpa e devolvem resumo compacto ao orquestrador; a primeira resposta visível ao usuário pertence à sessão raiz do orquestrador.

### Decisões técnicas

| Decisão | Abordagem escolhida | Alternativa considerada | Trade-off |
| --- | --- | --- | --- |
| Fonte canônica do desenho | Um único arquivo `skills/solution-builder/references/banner.md` com o desenho da Seção 6 do PRD, regras de emissão, exclusão e ANSI opcional. As duas skills orquestradoras incorporam o mesmo bloco `text` e apontam para a referência. | Criar 8ª skill `banner` ou duplicar o desenho só nas skills, sem referência. | Mantém 7 skills e 8 recursos OpenCode; a referência única evita drift. Incorporar o bloco nas skills garante que a primeira resposta não dependa de o modelo abrir outro arquivo. |
| Local da referência | Sob `solution-builder`, que já concentra referências compartilhadas e tem precedência absoluta sobre o pipeline. | Sob `orchestrator-builder` ou na raiz de `skills/`. | `orchestrator-builder` já depende de `solution-builder`; colocar a referência no coordenador de precedência evita inversão de dependência. |
| Entry-points | `sdd-solution-builder` instrui emitir o banner da referência na primeira resposta. `sdd-builder` instrui: se a sessão passar a conduzir como `solution-builder` ou `orchestrator-builder`, a primeira resposta dessa condução inclui o banner; caso contrário, não inclui. O desenho **não** é copiado para os agentes. | Embutir o desenho nos corpos dos agentes. | Testes de exclusão ficam determinísticos (o desenho só aparece nos contratos das duas skills + referência). Agentes continuam finos e sincronizáveis. |
| Formato principal | Blocos Unicode `█ ▀ ▄ ▓` em cerca monoespaçada `text`, idêntico ao PRD. ANSI é opcional e só pode colorir, nunca redesenhar. | Imagem, emoji ou ASCII como formato principal. | Portável nos 5 hosts sem asset binário; hosts sem ANSI ainda mostram a silhueta. |
| Repetição | Uma emissão por invocação/sessão de condução. Respostas seguintes da mesma invocação não repetem. Nova invocação ou rollover para nova sessão emite de novo. | Repetir em todo Plano Inicial / Relatório Final. | Cumpre o critério de aceite de não repetição e evita poluir o restante da sessão. |
| Workers | Pacotes de `spec-worker` e `work-unit` proíbem o banner; a sessão raiz já o emitiu. | Deixar workers livres para “reforçar” a identidade. | Evita banner em janelas filhas e em retornos compactos. |
| Suíte de testes | Novo `tests/test_banner_contracts.py`, no padrão de F09/F11, sem inflar suítes anteriores. | Acrescentar casos em `test_orchestrator_contracts.py`. | Isola a feature e mantém regressão independente. |

### Premissas e rastreabilidade (Auto-Accept Policy)

Todas as premissas abaixo foram aplicadas pela **Auto-Accept Policy** (sem entrevista), com rastreio ao PRD F12 e ao código:

1. **Escopo integral** *(Feature sem divisão Core/Full)* — F12 não possui blocos Core/Full; entram todas as capacidades, a experiência, os 5 critérios da Seção 9 e a integração `F06/F09 → F12`. O pacote do worker confirmou escopo completo.
2. **Desenho canônico confirmado** *(PRD Seção 6 F12 + pacote do worker)* — o bloco da Seção 6 é a única silhueta aceita; testes comparam igualdade literal após normalizar apenas a cerca Markdown.
3. **ANSI opcional** *(PRD Capacidades + pacote do worker)* — a spec permite sequências ANSI ao redor do mesmo desenho quando o host as renderizar; a ausência de ANSI nunca é falha; a presença de ANSI não autoriza alterar espaços, largura ou caracteres do desenho.
4. **Charset permitido** *(PRD: `█ ▀ ▄ ▓`)* — o desenho confirmado usa `█`, `▀` e `▄`; `▓` permanece permitido para sombreado futuro, mas F12 não o introduz no desenho canônico.
5. **Primeira resposta inclui redirecionamentos e bloqueios** *(Experiência: “antes do diagnóstico, do plano ou da entrevista”)* — a primeira mensagem da invocação de qualquer um dos dois orquestradores traz o banner mesmo quando o desfecho imediato é entrevista, `MP001`, Passo 0 redirecionando para `solution-builder`, ou `blocked`.
6. **`sdd-builder` só emite quando conduz como um dos dois orquestradores** *(Capacidades + AC 3 + Fora de escopo)* — diagnóstico, status de roadmap e roteamento para PRD/spec/feature permanecem sem banner.
7. **Rollover e nova invocação** *(“cada invocação”)* — nova sessão após rollover conta como nova invocação e emite o banner uma vez.
8. **PRD sem bloco Error Handling** *(Auto-Accept: especificação parcial)* — falhas de renderização não bloqueiam o fluxo; o orquestrador ainda emite o bloco Unicode canônico. Substituição por ASCII/emoji/imagem é violação de contrato, não fallback.
9. **PRD sem bloco Provides** — F12 não publica artefato consumido por outra feature.
10. **Sem 8ª skill** *(padrão F09/F11: preservar 7 skills)* — a referência vive em `solution-builder/references/`.
11. **Idioma `pt-BR`** *(roadmap `lang: "pt-BR"`)* — prosa em pt-BR; identificadores, paths e o desenho permanecem na forma original.
12. **Foundation complete** — F01 está `done`; F06 e F09 estão `done` e presentes em `skills/solution-builder/` e `skills/orchestrator-builder/`.
13. **Contagens preservadas** — 13 agentes, 7 skills, 5 empacotamentos, 8 recursos OpenCode.

Rastreio PRD → spec:

| Bloco PRD | Destino nesta spec |
| --- | --- |
| Consumes F06/F09 | Seção 1 Escopo + Seção 5 contratos de entrada |
| Capabilities | Seção 5 regras de emissão, desenho, exclusão, hosts, ANSI |
| Experience | Seção 5 fluxo de UX da primeira resposta |
| Error Handling (ausente) | Seção 5.6, premissa 8 |
| AC Seção 9 F12 | Seção 7 + `tests.md` |
| Integração F06/F09 → F12 | Seção 7 testes de integração |

---

## 4. Visão Geral de Componentes

### Skills e referências

| Caminho | Novo/Modificado | Propósito | Responsabilidades |
| --- | --- | --- | --- |
| `sdd-builder/skills/solution-builder/references/banner.md` | Novo | Fonte canônica do banner e das regras | Desenho idêntico ao PRD; charset; primeira resposta; não repetição; exclusões; ANSI opcional; proibição de raster/emoji/ASCII principal |
| `sdd-builder/skills/solution-builder/SKILL.md` | Modificado | Contrato de `solution-builder` | Seção inicial obrigatória: emitir o banner canônico na primeira resposta, antes de descoberta/entrevista; apontar para `references/banner.md`; incorporar o bloco `text` |
| `sdd-builder/skills/orchestrator-builder/SKILL.md` | Modificado | Contrato de `orchestrator-builder` | Mesma seção inicial, antes do Passo 0; mesmo bloco `text`; workers não emitem o banner |

### Agentes (3 árvores, 13 no total)

| Caminho canônico | Novo/Modificado | Propósito | Responsabilidades |
| --- | --- | --- | --- |
| `sdd-builder/agents/sdd-solution-builder.md` | Modificado | Entry-point multiprojeto | Instruir primeira resposta com o banner da skill/referência; não embutir o desenho |
| `sdd-builder/copilot-agents/sdd-solution-builder.agent.md` | Modificado | Espelho Copilot | Corpo idêntico ao canônico |
| `sdd-builder/antigravity-agents/sdd-solution-builder.md` | Modificado | Espelho Antigravity | Corpo idêntico; frontmatter sem `tools:` |
| `sdd-builder/agents/sdd-builder.md` | Modificado | Roteador da jornada | Banner somente quando a sessão conduz como um dos dois orquestradores |
| `sdd-builder/copilot-agents/sdd-builder.agent.md` | Modificado | Espelho Copilot | Corpo idêntico |
| `sdd-builder/antigravity-agents/sdd-builder.md` | Modificado | Espelho Antigravity | Corpo idêntico; frontmatter sem `tools:` |

Os demais 11 agentes (`sdd-prd-builder`, `sdd-spec-builder`, `sdd-feature-builder` e 8 especialistas) não são alterados e não podem conter o desenho.

### Documentação e testes

| Caminho | Novo/Modificado | Propósito | Responsabilidades |
| --- | --- | --- | --- |
| `sdd-builder/README.md` | Modificado | Documentar a identidade visual | Onde o banner aparece, onde não aparece, formato Unicode, ANSI opcional, 13 agentes / 7 skills / 5 hosts |
| `sdd-builder/tests/test_banner_contracts.py` | Novo | Contratos determinísticos F12 | Identidade do desenho, exclusão, paridade de agentes, contagens, regressão de empacotamento |

Arquivos deliberadamente intactos: schema do roadmap, `dag-scheduler.md` (exceto se uma frase de worker for necessária — preferir a regra na skill), `opencode/src/*.ts`, manifests, especialistas, `prd-builder`, `spec-builder`, `feature-builder`, `work-unit`, `progress-tracker`.

---

## 5. Contratos de Interface e Protocolos

Não há API HTTP. Os contratos abaixo substituem endpoints: invocação de skill/agente, payload visual da primeira resposta e regras de exclusão.

### 5.1 Contrato de invocação

| Campo | Tipo | Obrigatório | Validação | Descrição |
| --- | --- | --- | --- | --- |
| `entry` | string | Sim | um de: `solution-builder`, `sdd-solution-builder`, `orchestrator-builder`, `sdd-orchestrator-builder`, `sdd-builder` | Ponto de entrada da sessão |
| `routing` | string | Não | `solution` \| `orchestrator` \| `local-stage` \| `diagnose` | Só para `sdd-builder` |
| `invocation_id` | string | Implícito | sessão/invocação corrente | Delimita “primeira resposta” |
| `ansi_supported` | boolean | Não | host renderiza ANSI | Habilita cor opcional |

**Exemplo de invocação (solution-builder):**

```json
{
  "entry": "sdd-solution-builder",
  "routing": "solution",
  "first_response": true,
  "ansi_supported": false
}
```

**Exemplo de primeira resposta (forma lógica):**

```json
{
  "banner_emitted": true,
  "banner_format": "unicode-blocks",
  "banner_id": "sdd-orchestrator-canonical",
  "ansi_applied": false,
  "body_follows": true
}
```

**Exemplo de invocação excluída:**

```json
{
  "entry": "sdd-spec-builder",
  "first_response": true,
  "banner_emitted": false
}
```

### 5.2 Desenho canônico (cópia literal do PRD Seção 6)

O bloco abaixo é normativo. Espaços à esquerda fazem parte da silhueta. A cerca usa `text`.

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

O banner **Retro Arcade** ocupa 13 linhas e até 51 colunas. O robô é simétrico nas primeiras 22 colunas, com antena centralizada, orelhas laterais, olhos sólidos e sorriso. As letras largas de `SDD` começam na coluna 27 e ocupam as linhas 7 a 11.

### 5.3 Regras de emissão

1. Na primeira resposta do chat de cada invocação de `solution-builder` / `sdd-solution-builder`, emitir o banner **antes** de descoberta, entrevista, plano ou diagnóstico.
2. Na primeira resposta do chat de cada invocação de `orchestrator-builder` / `sdd-orchestrator-builder`, emitir o mesmo banner **antes** do Passo 0, do Plano Inicial ou de qualquer bloqueio.
3. Quando `sdd-builder` delega ou assume `solution-builder` ou `orchestrator-builder`, a primeira resposta dessa condução inclui o banner.
4. Respostas subsequentes da mesma invocação não repetem o banner.
5. Nova invocação ou nova sessão após rollover emite o banner uma vez.
6. O banner das duas skills é idêntico entre si e idêntico a `references/banner.md` e ao PRD.
7. Workers e especialistas nunca emitem o banner.
8. `prd-builder`, `spec-builder`, `feature-builder`, `work-unit`, `progress-tracker` e `sdd-builder` sem roteamento ativo para os dois orquestradores não incluem o banner.

### 5.4 ANSI opcional

- Formato principal: Unicode sem códigos de escape.
- Se o host renderizar ANSI, a skill pode envolver o mesmo bloco com cores; a silhueta (caracteres e espaços) permanece a da Seção 5.2.
- Testes determinísticos validam o desenho Unicode; não exigem ANSI.
- É proibido usar ANSI para redesenhar, compactar ou substituir o banner.

### 5.5 Códigos de contrato (não HTTP)

| Código | Situação | Descrição |
| --- | --- | --- |
| `BAN001` | Banner ausente na primeira resposta de orquestrador | Violação de AC 1 ou 2 |
| `BAN002` | Banner presente em skill/agente excluído | Violação de AC 3 |
| `BAN003` | Desenho divergente do PRD | Violação de identidade canônica |
| `BAN004` | Banner repetido em resposta subsequente | Violação de AC 5 |
| `BAN005` | Formato principal raster/emoji/ASCII | Violação de fora de escopo |
| `BAN006` | 14º agente ou 8ª skill introduzidos | Violação de empacotamento |
| `BAN007` | Arquivo de imagem exigido em runtime | Violação de AC 4 |

### 5.6 Tratamento de erros (premissa Auto-Accept)

| Cenário | Comportamento |
| --- | --- |
| Host não renderiza ANSI | Emitir o bloco Unicode canônico sem cor; seguir o fluxo |
| Host com fonte não monoespaçada | Ainda emitir o bloco canônico; não substituir por ASCII |
| Skill orquestradora sem o bloco | Falha de contrato (`BAN001`/`BAN003`); a implementação não está concluída |
| Tentativa de banner genérico em todas as skills | Falha de contrato (`BAN002`) |
| `orchestrator-builder` redireciona no Passo 0 | Primeira resposta ainda traz o banner, depois o redirecionamento |
| `--model-plan` com `MP001` na primeira resposta | Banner primeiro, depois o payload de bloqueio |

---

## 6. Modelo de Dados e Schemas

Não há tabelas SQL. O “modelo” é o artefato Markdown do banner e o predicado de emissão.

### Artefato: banner canônico

| Campo | Tipo | Nulo | Default | Descrição |
| --- | --- | --- | --- | --- |
| `banner_id` | string | Não | `sdd-orchestrator-canonical` | Identificador estável |
| `format` | string | Não | `unicode-blocks` | Formato principal |
| `charset` | string | Não | `█▀▄▓` mais espaço | Caracteres permitidos no desenho |
| `lines` | lista de strings | Não | 13 linhas do PRD | Silhueta normativa |
| `ansi_optional` | boolean | Não | `true` | Cor só se o host renderizar |
| `image_required` | boolean | Não | `false` | Nenhum PNG/SVG/GIF em runtime |
| `emit_on` | lista | Não | `solution-builder`, `orchestrator-builder` | Únicos emissores |
| `emit_when` | string | Não | `first_response_of_invocation` | Momento único |

**Índices / predicados de teste:**

| Nome | Alvo | Tipo | Propósito |
| --- | --- | --- | --- |
| `ix_banner_canonical_equality` | `banner.md`, as duas `SKILL.md`, bloco do PRD | igualdade literal | Impede drift |
| `ix_banner_exclusion_skills` | demais `skills/*/SKILL.md` | ausência do desenho | AC 3 |
| `ix_banner_exclusion_agents` | 13 agentes × 3 árvores, exceto menção sem desenho | ausência do desenho | AC 3 |
| `ix_packaging_counts` | 13 agentes, 7 skills, 8 recursos OpenCode | igualdade | AC 4 |

**Constraints:**

| Nome | Tipo | Definição | Propósito |
| --- | --- | --- | --- |
| `ck_banner_no_14th_agent` | CHECK | contagem de agentes = 13 | Empacotamento |
| `ck_banner_seven_skills` | CHECK | `EXPECTED_SKILL_COUNT = 7` | Empacotamento |
| `ck_banner_bodies_lockstep` | CHECK | corpos de `sdd-builder` e `sdd-solution-builder` idênticos nas 3 árvores | Paridade multi-host |
| `ck_banner_unicode_primary` | CHECK | formato principal = blocos Unicode | Fora de escopo |

Não há migração de banco. A “migração” é a inclusão aditiva da referência e das seções nas skills/agentes.

---

## 7. Estratégia de Testes

Testes novos: Python 3.9+, stdlib + `unittest`, no padrão de `tests/test_orchestrator_contracts.py` e `tests/test_model_plan.py`. A comprovação é contratual (leitura de Markdown), porque o runtime de chat dos hosts não é um processo determinístico local. A regressão cobre `unittest discover`, `antigravity_packaging.py --check --json` e `opencode` `npm run check && npm test`.

### Estrutura de arquivos de teste

| Arquivo | Tipo | Alvo | Meta |
| --- | --- | --- | --- |
| `sdd-builder/tests/test_banner_contracts.py` | Unitário, integração e E2E contratual | Banner, exclusão, agentes, README, empacotamento | 100% dos AC F12 + integração F06/F09 |
| `sdd-builder/tests/test_packaging.py` | Regressão | 13 agentes, 7 skills, 5 hosts | 100% verde |
| `sdd-builder/tests/test_orchestrator_contracts.py` | Regressão | Contratos F09 | 100% verde |
| `sdd-builder/tests/test_contracts.py` | Regressão | Contratos F08 | 100% verde |
| `sdd-builder/tests/test_harness_adaptation.py` | Regressão | Contratos F10 | 100% verde |
| `sdd-builder/tests/test_model_plan.py` | Regressão | Contratos F11 | 100% verde |
| `sdd-builder/opencode/tests/{install,runtime}.test.mjs` | Regressão | 13 agentes, 8 recursos | 100% verde |

### Funções em `tests/test_banner_contracts.py` (`TestBannerContracts`)

| Função | Casos | Descrição | Asserções |
| --- | --- | --- | --- |
| `test_canonical_banner_matches_prd_drawing` | TC01 | Identidade do desenho | `banner.md` contém o bloco literal da Seção 6; 13 linhas; charset permitido |
| `test_orchestrator_builder_first_response_emits_canonical_banner` | TC02 | AC 1 | `orchestrator-builder/SKILL.md` exige banner na primeira resposta, antes do Passo 0, com o bloco canônico |
| `test_solution_builder_first_response_emits_canonical_banner` | TC03 | AC 2 | `solution-builder/SKILL.md` exige o mesmo banner na primeira resposta |
| `test_both_orchestrators_share_identical_banner_block` | TC04 | Identidade entre orquestradores | Blocos extraídos das duas skills e da referência são iguais |
| `test_excluded_skills_do_not_contain_banner` | TC05 | AC 3 skills | `prd-builder`, `spec-builder`, `feature-builder`, `work-unit`, `progress-tracker` não contêm o desenho |
| `test_excluded_agents_and_specialists_do_not_contain_banner` | TC06 | AC 3 agentes | Especialistas e agentes de etapa nas 3 árvores não contêm o desenho |
| `test_sdd_builder_emits_banner_only_when_routing_to_orchestrators` | TC07 | Roteamento | `sdd-builder` nas 3 árvores condiciona o banner à condução como `solution-builder` ou `orchestrator-builder` e não embute o desenho |
| `test_solution_builder_agent_instructs_first_response_banner` | TC08 | Entry-point | `sdd-solution-builder` nas 3 árvores instrui a primeira resposta com o banner da skill |
| `test_subsequent_responses_do_not_repeat_banner` | TC09 | AC 5 | As duas skills e a referência proíbem repetição na mesma invocação |
| `test_workers_must_not_emit_banner` | TC10 | Janelas filhas | Skills orquestradoras proíbem banner em `spec-worker` / `work-unit` |
| `test_optional_ansi_does_not_replace_unicode_silhouette` | TC11 | ANSI | Referência declara ANSI opcional e silhueta imutável |
| `test_primary_format_is_unicode_not_raster_emoji_or_ascii` | TC12 | Fora de escopo | Referência proíbe raster/emoji/ASCII como formato principal; nenhum PNG/SVG obrigatório |
| `test_packaging_keeps_thirteen_agents_seven_skills_five_hosts` | TC13 | AC 4 | 13 agentes, 7 skills, sem 14º agente, `--check --json` ok |
| `test_banner_charset_and_robot_landmarks` | TC14 | Legibilidade | Desenho usa blocos Unicode; landmarks do robô e `SDD` presentes |
| `test_altered_or_missing_banner_fails_contract` | TC15 | Negativo | Fixture com desenho alterado ou skill sem bloco falha as asserções de identidade |
| `test_sdd_builder_without_orchestrator_routing_has_no_banner_art` | TC16 | Negativo AC 3 | Corpo de `sdd-builder` não contém o desenho |
| `test_redirect_and_block_first_responses_still_require_banner` | TC17 | Fronteira | Passo 0 / `MP001` / `blocked` não dispensam o banner na primeira resposta |
| `test_new_invocation_emits_banner_again` | TC18 | Fronteira | Referência distingue nova invocação/rollover de resposta subsequente |
| `test_cross_feature_f06_f09_banner_only_on_orchestrators` | TC19 | Integração F06/F09 → F12 | Skills F06/F09 atualizadas; pipeline e contratos de solução intactos; banner só nos dois orquestradores |
| `test_agent_body_parity_and_readme_banner_docs` | TC20 | Multi-host | Paridade byte-a-byte dos 2 agentes nas 3 árvores; README documenta o banner |
| `test_opencode_and_antigravity_regression_with_banner_reference` | TC21 | 5 hosts | Bundle inclui `banner.md`; OpenCode continua com 8 recursos e 13 agentes |
| `test_full_banner_contract_e2e_chain` | TC22 | Integração da cadeia | Cadeia referência → skills → agentes → README → `--check --json` |
| descoberta `unittest` completa | TC23 | E2E contratual | Suíte F12 + regressão Python anterior verdes |
| invocação manual no chat | TC24 | E2E manual | Primeira resposta dos orquestradores mostra o banner; demais skills não |

Comandos de verificação:

- `python3 -m unittest discover -s sdd-builder/tests -v`
- `python3 sdd-builder/scripts/antigravity_packaging.py --check --json`
- `cd sdd-builder/opencode && npm run check && npm test`

A jornada visual real no chat de cada harness permanece verificação manual complementar (`tests.md`, fora do escopo automatizado), porque os hosts não expõem um runner determinístico da primeira resposta do modelo.
