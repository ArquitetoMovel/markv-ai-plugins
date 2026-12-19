# Plano de Implementação: Banner em pixel art dos orquestradores SDD

**Pré-requisitos:**
- Python 3.9+ disponível no ambiente (biblioteca padrão apenas, sem dependências externas)
- Node.js 22+ e npm com dependências instaladas em `sdd-builder/opencode/` para regressão do adaptador OpenCode 2.2.6
- Dependências F06 e F09 implementadas e presentes em `sdd-builder/skills/solution-builder/` e `sdd-builder/skills/orchestrator-builder/`
- Preservação integral dos 13 agentes sincronizados, das 7 skills compartilhadas, dos 5 empacotamentos físicos e do schema `1.0` de `docs/prd_map_progress.json`

### Fase 1: Contrato canônico do banner e skills orquestradoras

**1. Referência canônica do banner** - Criar `sdd-builder/skills/solution-builder/references/banner.md` como fonte única do desenho confirmado no PRD, das regras de primeira resposta, da não repetição, das exclusões e da cor ANSI opcional. Consultar as Seções 5.2, 5.3, 5.4 e 6 da especificação técnica para o bloco normativo e os predicados.

**2. Contrato de primeira resposta em `solution-builder`** - Atualizar `sdd-builder/skills/solution-builder/SKILL.md` para emitir o banner canônico na primeira resposta de cada invocação, antes de descoberta, entrevista ou diagnóstico, apontando para a referência e incorporando o mesmo bloco. Consultar as Seções 4 e 5 da especificação técnica para o posicionamento e as regras de emissão.

**3. Contrato de primeira resposta em `orchestrator-builder`** - Atualizar `sdd-builder/skills/orchestrator-builder/SKILL.md` para emitir o mesmo banner na primeira resposta, antes do Passo 0, do Plano Inicial ou de qualquer bloqueio, e para proibir a emissão em workers. Consultar as Seções 4 e 5 da especificação técnica para a integração com o pipeline contínuo sem alterar o DAG.

### Fase 2: Entry-points nas três árvores e documentação

**4. Instrução do entry-point `sdd-solution-builder`** - Atualizar `sdd-builder/agents/sdd-solution-builder.md` para exigir o banner da skill na primeira resposta, replicar o corpo em lockstep para `sdd-builder/copilot-agents/sdd-solution-builder.agent.md` e sincronizar `sdd-builder/antigravity-agents/sdd-solution-builder.md` pelo utilitário determinístico, sem embutir o desenho no agente. Consultar a Seção 4 da especificação técnica para o escopo do entry-point.

**5. Roteamento condicional em `sdd-builder`** - Atualizar `sdd-builder/agents/sdd-builder.md` para emitir o banner somente quando a sessão passar a conduzir como `solution-builder` ou `orchestrator-builder`, manter diagnóstico e etapas locais sem banner, e replicar o corpo nas outras duas árvores. Consultar as Seções 4 e 5.3 da especificação técnica para a regra de roteamento.

**6. Documentação operacional no `README.md`** - Atualizar `sdd-builder/README.md` para documentar onde o banner aparece, onde não aparece, o formato Unicode canônico, a cor ANSI opcional e a preservação de 13 agentes, 7 skills e 5 hosts. Consultar as Seções 4 e 5 da especificação técnica para os tópicos obrigatórios.

### Fase 3: Paridade multi-host e consolidação do empacotamento

**7. Inclusão da referência no bundle Antigravity** - Garantir que a cópia recursiva de `skills/` leve `references/banner.md` ao bundle sem alterar a contagem de 7 skills nem introduzir 14º agente. Consultar as Seções 4 e 6 da especificação técnica para as constraints de empacotamento.

**8. Descoberta OpenCode da referência sem novo recurso** - Confirmar que o adaptador continua expondo 8 recursos (7 skills + `sdd-opencode`) e 13 agentes, com a referência disponível nos assets copiados de `skills/`. Consultar as Seções 2 e 4 da especificação técnica para o impacto nulo na contagem de recursos.

**9. Preservação dos contratos F06 e F09** - Revisar `solution-builder` e `orchestrator-builder` para que o banner seja apenas apresentação da primeira resposta, sem mudar precedência de solução, Passo 0, DAG, single-writer ou isolamento de workers. Consultar as Seções 1 e 5 da especificação técnica para o limite da mudança.

**10. Alinhamento final dos cinco empacotamentos** - Sincronizar espelhos, conferir paridade dos corpos dos dois agentes alterados e confirmar que os cinco hosts continuam instaláveis com o mesmo banner canônico em blocos Unicode. Consultar as Seções 4, 6 e 7 da especificação técnica para os critérios de conformidade multi-host.
