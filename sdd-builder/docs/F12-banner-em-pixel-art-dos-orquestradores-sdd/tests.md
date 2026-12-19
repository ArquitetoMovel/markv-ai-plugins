# Casos de Teste: F12 Banner em pixel art dos orquestradores SDD

## Resumo de cobertura

| Tipo | Casos | Meta |
| --- | --- | --- |
| Unitário | 18 | 100% das regras de emissão, identidade do desenho, exclusão, ANSI opcional, não repetição e cenários negativos/fronteira |
| Integração | 4 | Contratos F06/F09 → F12, paridade dos 2 agentes nas 3 árvores, 13 agentes / 7 skills / 5 hosts e regressão OpenCode |
| E2E | 2 | Cadeia contratual da suíte F12, mais verificação manual da primeira resposta no chat |

## Rastreabilidade

| Critério de aceitação (PRD Seção 9) | Casos de teste |
| --- | --- |
| A primeira resposta do chat de `orchestrator-builder` contém o banner canônico em blocos Unicode com o ícone robótico e o texto `SDD`, idêntico ao desenho da Seção 6 | TC01, TC02, TC04, TC14, TC17 |
| A primeira resposta do chat de `solution-builder` contém o mesmo banner canônico | TC01, TC03, TC04, TC08 |
| `prd-builder`, `spec-builder`, `feature-builder`, `sdd-builder` (sem roteamento ativo para os dois orquestradores) e os especialistas não incluem o banner | TC05, TC06, TC07, TC16 |
| O banner permanece legível em fonte monoespaçada nos 5 empacotamentos físicos, sem 14º agente e sem arquivo de imagem obrigatório em runtime | TC12, TC13, TC14, TC20, TC21 |
| Respostas subsequentes da mesma invocação não repetem o banner | TC09, TC18 |
| **Integração F06/F09 → F12:** o banner canônico em pixel art é emitido somente na primeira resposta do chat de `solution-builder` (F06) e `orchestrator-builder` (F09), inclusive quando `sdd-builder` roteia para um desses orquestradores, sem alterar o pipeline contínuo nem a coordenação multiprojeto | TC07, TC10, TC19, TC22 |

## Casos de teste unitários

### TC01 — Desenho canônico idêntico ao PRD Seção 6
- **Alvo:** `sdd-builder/tests/test_banner_contracts.py::TestBannerContracts::test_canonical_banner_matches_prd_drawing`
- **Tipo:** unit
- **Pré-condições:** `skills/solution-builder/references/banner.md` criado; `docs/PRD.md` contém o bloco da Seção 6 F12.
- **Passos:** Extrair o bloco `text` da referência e o bloco correspondente do PRD; comparar linha a linha; conferir 13 linhas e charset.
- **Resultado esperado:** Os blocos são iguais; só aparecem espaço e os blocos Unicode permitidos; o texto `SDD` e a silhueta do robô estão presentes.
- **Cobre:** AC 1, AC 2 e identidade canônica.

### TC02 — Primeira resposta de `orchestrator-builder` exige o banner
- **Alvo:** `sdd-builder/tests/test_banner_contracts.py::TestBannerContracts::test_orchestrator_builder_first_response_emits_canonical_banner`
- **Tipo:** unit
- **Pré-condições:** `skills/orchestrator-builder/SKILL.md` atualizado.
- **Passos:** Ler a skill e localizar a regra de primeira resposta e o bloco canônico, verificando que a emissão precede o Passo 0.
- **Resultado esperado:** A skill exige o banner canônico na primeira resposta de cada invocação, antes de diagnóstico, plano ou Passo 0, com o desenho da Seção 6.
- **Cobre:** AC 1.

### TC03 — Primeira resposta de `solution-builder` exige o mesmo banner
- **Alvo:** `sdd-builder/tests/test_banner_contracts.py::TestBannerContracts::test_solution_builder_first_response_emits_canonical_banner`
- **Tipo:** unit
- **Pré-condições:** `skills/solution-builder/SKILL.md` atualizado.
- **Passos:** Ler a skill e localizar a regra de primeira resposta, a referência a `banner.md` e o bloco canônico.
- **Resultado esperado:** A skill exige o mesmo banner na primeira resposta, antes de descoberta, entrevista ou diagnóstico.
- **Cobre:** AC 2.

### TC04 — Os dois orquestradores compartilham bloco idêntico
- **Alvo:** `sdd-builder/tests/test_banner_contracts.py::TestBannerContracts::test_both_orchestrators_share_identical_banner_block`
- **Tipo:** unit
- **Pré-condições:** Referência e as duas skills atualizadas.
- **Passos:** Extrair o bloco canônico de `banner.md`, `solution-builder/SKILL.md` e `orchestrator-builder/SKILL.md`.
- **Resultado esperado:** Os três blocos são idênticos entre si e ao PRD.
- **Cobre:** AC 1 e AC 2.

### TC05 — Skills excluídas não contêm o desenho
- **Alvo:** `sdd-builder/tests/test_banner_contracts.py::TestBannerContracts::test_excluded_skills_do_not_contain_banner`
- **Tipo:** unit
- **Pré-condições:** Árvore `skills/` no estado pós-F12.
- **Passos:** Varrer `prd-builder`, `spec-builder`, `feature-builder`, `work-unit` e `progress-tracker` (SKILL e referências) em busca do desenho canônico.
- **Resultado esperado:** Nenhuma dessas skills contém o bloco nem a sequência distintiva da silhueta.
- **Cobre:** AC 3.

### TC06 — Especialistas e agentes de etapa não contêm o desenho
- **Alvo:** `sdd-builder/tests/test_banner_contracts.py::TestBannerContracts::test_excluded_agents_and_specialists_do_not_contain_banner`
- **Tipo:** unit
- **Pré-condições:** 13 agentes presentes nas 3 árvores.
- **Passos:** Ler `sdd-prd-builder`, `sdd-spec-builder`, `sdd-feature-builder` e os 8 especialistas nas 3 árvores.
- **Resultado esperado:** Nenhum desses corpos contém o desenho canônico.
- **Cobre:** AC 3.

### TC07 — `sdd-builder` só orienta o banner quando roteia aos orquestradores
- **Alvo:** `sdd-builder/tests/test_banner_contracts.py::TestBannerContracts::test_sdd_builder_emits_banner_only_when_routing_to_orchestrators`
- **Tipo:** unit
- **Pré-condições:** `sdd-builder` atualizado nas 3 árvores.
- **Passos:** Ler os três corpos e verificar a regra condicional de roteamento para `solution-builder` e `orchestrator-builder`.
- **Resultado esperado:** O agente declara emissão apenas quando conduz como um dos dois orquestradores; o desenho não está embutido no corpo.
- **Cobre:** AC 3 e integração F06/F09 → F12.

### TC08 — Entry-point `sdd-solution-builder` instrui o banner na primeira resposta
- **Alvo:** `sdd-builder/tests/test_banner_contracts.py::TestBannerContracts::test_solution_builder_agent_instructs_first_response_banner`
- **Tipo:** unit
- **Pré-condições:** `sdd-solution-builder` atualizado nas 3 árvores.
- **Passos:** Ler os três corpos e verificar a instrução de primeira resposta apontando para a skill/referência.
- **Resultado esperado:** Os três corpos instruem emitir o banner canônico na primeira resposta e permanecem byte-a-byte alinhados.
- **Cobre:** AC 2.

### TC09 — Respostas subsequentes não repetem o banner
- **Alvo:** `sdd-builder/tests/test_banner_contracts.py::TestBannerContracts::test_subsequent_responses_do_not_repeat_banner`
- **Tipo:** unit
- **Pré-condições:** Referência e as duas skills atualizadas.
- **Passos:** Localizar a regra de não repetição na mesma invocação.
- **Resultado esperado:** Os três documentos proíbem repetir o banner em respostas posteriores da mesma invocação.
- **Cobre:** AC 5.

### TC10 — Workers não emitem o banner
- **Alvo:** `sdd-builder/tests/test_banner_contracts.py::TestBannerContracts::test_workers_must_not_emit_banner`
- **Tipo:** unit
- **Pré-condições:** Skills orquestradoras atualizadas.
- **Passos:** Verificar a proibição explícita de banner em `spec-worker`, `work-unit` e demais janelas filhas.
- **Resultado esperado:** A sessão raiz emite o banner; workers devolvem resumo sem o desenho.
- **Cobre:** Integração F06/F09 → F12 e exclusão de especialistas/workers.

### TC11 — ANSI opcional preserva a silhueta Unicode
- **Alvo:** `sdd-builder/tests/test_banner_contracts.py::TestBannerContracts::test_optional_ansi_does_not_replace_unicode_silhouette`
- **Tipo:** unit
- **Pré-condições:** `references/banner.md` criado.
- **Passos:** Ler as regras de ANSI na referência.
- **Resultado esperado:** ANSI é opcional; a silhueta Unicode permanece o formato principal; ausência de ANSI não é falha.
- **Cobre:** Capacidade de cor ANSI opcional do PRD.

### TC12 — Formato principal não é raster, emoji ou ASCII
- **Alvo:** `sdd-builder/tests/test_banner_contracts.py::TestBannerContracts::test_primary_format_is_unicode_not_raster_emoji_or_ascii`
- **Tipo:** unit
- **Pré-condições:** Referência criada; árvore do plugin sem asset de imagem obrigatório para o banner.
- **Passos:** Verificar a proibição de formato principal alternativo e a ausência de PNG/SVG/GIF exigido em runtime.
- **Resultado esperado:** O contrato fixa blocos Unicode; não há arquivo de imagem obrigatório.
- **Cobre:** AC 4 e fora de escopo.

### TC13 — Empacotamento preserva 13 agentes, 7 skills e 5 hosts
- **Alvo:** `sdd-builder/tests/test_banner_contracts.py::TestBannerContracts::test_packaging_keeps_thirteen_agents_seven_skills_five_hosts`
- **Tipo:** unit
- **Pré-condições:** Plugin com F12 aplicada; `scripts/antigravity_packaging.py` disponível.
- **Passos:** Contar agentes e skills; executar `--check --json`.
- **Resultado esperado:** 13 agentes, 7 skills, exit code 0, `status: "ok"`, sem 14º agente.
- **Cobre:** AC 4.

### TC14 — Charset Unicode e landmarks do robô
- **Alvo:** `sdd-builder/tests/test_banner_contracts.py::TestBannerContracts::test_banner_charset_and_robot_landmarks`
- **Tipo:** unit
- **Pré-condições:** Desenho canônico presente na referência.
- **Passos:** Conferir a simetria das primeiras 22 colunas, a antena centralizada, as orelhas, os olhos sólidos, o sorriso e o texto `SDD` nas colunas 27 a 51 das linhas 7 a 11.
- **Resultado esperado:** O robô Retro Arcade e as letras de `SDD` preservam as proporções do PRD em 13 linhas de até 51 colunas.
- **Cobre:** AC 1 e AC 4.

### TC15 — Negativo: desenho alterado ou skill sem bloco falha o contrato
- **Alvo:** `sdd-builder/tests/test_banner_contracts.py::TestBannerContracts::test_altered_or_missing_banner_fails_contract`
- **Tipo:** unit
- **Pré-condições:** Funções de extração/comparação disponíveis no teste.
- **Passos:** Aplicar as mesmas asserções de TC01/TC04 a uma fixture com linha alterada e a uma skill sem o bloco.
- **Resultado esperado:** As asserções falham (`BAN003` / `BAN001`); o contrato não aceita silhueta divergente nem omissão.
- **Cobre:** AC 1, AC 2 e cenário negativo de identidade.

### TC16 — Negativo: `sdd-builder` sem o desenho embutido
- **Alvo:** `sdd-builder/tests/test_banner_contracts.py::TestBannerContracts::test_sdd_builder_without_orchestrator_routing_has_no_banner_art`
- **Tipo:** unit
- **Pré-condições:** `sdd-builder` atualizado nas 3 árvores.
- **Passos:** Buscar o bloco canônico nos três corpos de `sdd-builder`.
- **Resultado esperado:** O desenho não aparece; a emissão depende da regra condicional de roteamento.
- **Cobre:** AC 3.

### TC17 — Fronteira: redirecionamento e bloqueio ainda exigem banner na primeira resposta
- **Alvo:** `sdd-builder/tests/test_banner_contracts.py::TestBannerContracts::test_redirect_and_block_first_responses_still_require_banner`
- **Tipo:** unit
- **Pré-condições:** Skills orquestradoras atualizadas.
- **Passos:** Verificar que Passo 0, `MP001` e retornos `blocked` não dispensam o banner quando são a primeira resposta.
- **Resultado esperado:** A regra de primeira resposta vale também para redirecionamento e bloqueio.
- **Cobre:** AC 1, AC 2 e experiência do PRD.

### TC18 — Fronteira: nova invocação emite o banner de novo
- **Alvo:** `sdd-builder/tests/test_banner_contracts.py::TestBannerContracts::test_new_invocation_emits_banner_again`
- **Tipo:** unit
- **Pré-condições:** `references/banner.md` criado.
- **Passos:** Distinguir no contrato “mesma invocação” versus “nova invocação / rollover”.
- **Resultado esperado:** Nova invocação ou nova sessão emite o banner uma vez; a mesma invocação não repete.
- **Cobre:** AC 5 e capacidade “cada invocação”.

## Casos de teste de integração

### TC19 — Integração F06/F09 → F12 sem alterar os orquestradores
- **Alvo:** `skills/solution-builder/SKILL.md` + `skills/orchestrator-builder/SKILL.md` + contratos F06/F09
- **Tipo:** integration
- **Pré-condições:** F06 e F09 implementadas; F12 aplicada nas duas skills.
- **Passos:** Confirmar presença do banner nas duas skills; confirmar que Passo 0, precedência de solução, DAG e single-writer continuam declarados; confirmar exclusão nas demais skills.
- **Resultado esperado:** O banner aparece só nos dois orquestradores; pipeline contínuo e coordenação multiprojeto permanecem intactos.
- **Cobre:** Integração F06/F09 → F12.

### TC20 — Paridade dos agentes nas 3 árvores e README
- **Alvo:** `sdd-builder` e `sdd-solution-builder` em `agents/`, `copilot-agents/`, `antigravity-agents/` + `README.md`
- **Tipo:** integration
- **Pré-condições:** Fase 2 concluída.
- **Passos:** Comparar corpos byte-a-byte após o frontmatter; conferir ausência de `tools:` no Antigravity; ler o README.
- **Resultado esperado:** Corpos idênticos nas 3 árvores; README documenta o banner, as exclusões e as contagens 13/7/5.
- **Cobre:** AC 4.

### TC21 — Bundle Antigravity e OpenCode incluem a referência sem novo recurso
- **Alvo:** `scripts/antigravity_packaging.py --check --json` + `opencode` `npm run check && npm test`
- **Tipo:** integration
- **Pré-condições:** `banner.md` presente em `skills/solution-builder/references/`; adaptador OpenCode buildável.
- **Passos:** Validar o bundle; conferir que `banner.md` entra na cópia de `skills/`; conferir 8 recursos e 13 agentes no OpenCode.
- **Resultado esperado:** `--check --json` ok; OpenCode permanece com 8 recursos e 13 agentes; a referência está nos assets.
- **Cobre:** AC 4.

### TC22 — Cadeia contratual ponta a ponta
- **Alvo:** referência → skills → agentes → README → `--check --json`
- **Tipo:** integration
- **Pré-condições:** Todas as fases de F12 aplicadas.
- **Passos:** Percorrer a cadeia e reexecutar a suíte `test_banner_contracts.py` junto da regressão Python existente.
- **Resultado esperado:** Todos os elos da cadeia estão presentes e coerentes; regressão anterior permanece verde.
- **Cobre:** Integração F06/F09 → F12 e AC 4.

## Casos de teste E2E

### TC23 — E2E contratual da suíte F12
- **Alvo:** `python3 -m unittest discover -s sdd-builder/tests -v`
- **Tipo:** e2e
- **Pré-condições:** Implementação F12 completa no working tree.
- **Passos:** Executar a descoberta completa de `unittest` no diretório de testes do plugin.
- **Resultado esperado:** `test_banner_contracts.py` e as suítes anteriores passam; nenhum AC de F12 fica órfão.
- **Cobre:** Todos os AC F12 no nível contratual automatizado.

### TC24 — E2E manual da primeira resposta no chat
- **Alvo:** Invocação real de `orchestrator-builder`, `solution-builder` e `sdd-builder` em um host
- **Tipo:** e2e
- **Pré-condições:** Plugin instalado no harness; sessão de chat disponível.
- **Passos:** Invocar cada orquestrador e observar a primeira mensagem; enviar uma segunda mensagem; invocar `spec-builder` ou `sdd-builder` só para status.
- **Resultado esperado:** A primeira mensagem dos orquestradores mostra o banner; a segunda não repete; `spec-builder` e `sdd-builder` sem roteamento não mostram o banner.
- **Cobre:** AC 1, AC 2, AC 3 e AC 5 na superfície de chat.

## Fora do escopo automatizado

- Renderização visual pixel a pixel em cada um dos 6 harnesses: os hosts não oferecem runner determinístico da primeira resposta do modelo; a suíte valida o contrato Markdown, e a aparência no chat fica no TC24 manual.
- Fidelidade de cor ANSI em terminais específicos: ANSI é opcional e não faz parte do formato principal.
- Homologação interativa completa do OpenCode 2.2.6 com LLM: a regressão automatizada cobre empacotamento e recursos, sem chamar modelos.
