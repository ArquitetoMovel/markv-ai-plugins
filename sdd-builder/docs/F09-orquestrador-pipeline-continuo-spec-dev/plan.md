# Plano de Implementação: Orquestrador de Pipeline Contínuo Spec + Dev em Projeto Único

**Pré-requisitos:**
- Python 3.9+ disponível no ambiente (biblioteca padrão apenas, sem dependências externas)
- Node.js 22+ e npm com dependências instaladas em `sdd-builder/opencode/` para validação de regressão do adaptador OpenCode
- Dependências F01, F03, F04, F05, F06 e F08 implementadas e sincronizadas em `sdd-builder/`
- Preservação integral dos 13 agentes sincronizados nos 5 hosts e do schema `1.0` de `docs/prd_map_progress.json`

### Fase 1: Skill Compartilhada `orchestrator-builder` e Referência do Agendador DAG

**1. Referência do Agendador DAG e Máquina de Estados** - Criar o documento de referência `sdd-builder/skills/orchestrator-builder/references/dag-scheduler.md` formalizando a máquina de estados por feature, as barreiras de elegibilidade para especificação e desenvolvimento, a ordem de prioridade do pool único de workers, o isolamento de falhas por ramo e a extensão retrocompatível dos artefatos de execução da Camada 1. Consultar as Seções 5.3, 6.2 e 6.3 da especificação técnica para os estados, prioridades e schemas.

**2. Skill Principal `orchestrator-builder`** - Criar a skill compartilhada `sdd-builder/skills/orchestrator-builder/SKILL.md` definindo o fluxo operacional completo do pipeline contínuo em projeto único, incluindo a sonda obrigatória de precedência do `solution-builder` no Passo 0, a composição pura sobre os contratos existentes de especificação, implementação e fallback dinâmico de ferramentas, a serialização de operações Git/worktrees e o protocolo de checkpoint, rollover e relatório final consolidado. Consultar as Seções 5.1, 5.2, 5.3, 5.4 e 6.1 da especificação técnica para parâmetros, matriz de precedência e regras de frontmatter.

### Fase 2: Integração de Contratos Compartilhados e Roteamento `sdd-builder`

**3. Atualização do Protocolo Single-Writer e Camada 1** - Atualizar `sdd-builder/skills/progress-tracker/SKILL.md` para registrar `orchestrator-builder` como escritor autorizado exclusivamente no modo single-project preservando o schema `1.0` e o lock POSIX, e atualizar `sdd-builder/skills/feature-builder/references/wave-execution.md` para documentar a extensão aditiva retrocompatível de `ledger.json` e `checkpoint.md` para o modo pipeline contínuo. Consultar as Seções 4, 6.2 e 6.3 da especificação técnica para o escopo exato de cada arquivo.

**4. Alinhamento do Roteador `sdd-builder` nas Três Árvores** - Atualizar `sdd-builder/agents/sdd-builder.md` incorporando a referência à nova skill e o roteamento sob demanda para o pipeline contínuo exclusivamente após a checagem prioritária de solução, replicar o corpo em lockstep para `sdd-builder/copilot-agents/sdd-builder.agent.md` e sincronizar `sdd-builder/antigravity-agents/sdd-builder.md` por meio do utilitário determinístico de empacotamento. Consultar a Seção 4 da especificação técnica para o contrato de paridade entre as três árvores.

### Fase 3: Documentação e Consolidação Multi-Host

**5. Documentação Comparativa do Plugin** - Atualizar `sdd-builder/README.md` para incluir a nova skill na estrutura multiplataforma, explicar o comando de invocação do pipeline contínuo e apresentar de forma clara a separação entre orquestração de soluções multiprojeto, pipeline contínuo em projeto único e execução de etapas isoladas. Consultar a Seção 4 da especificação técnica para os itens documentais esperados.

**6. Alinhamento de Empacotamento e Verificação Multi-Host** - Atualizar as referências de catálogo de skills nos validadores existentes do plugin e do adaptador OpenCode para reconhecer a 7ª skill compartilhada mantendo os 13 agentes inalterados, executar a sincronização final de espelhos e confirmar conformidade integral em todos os cinco hosts. Consultar as Seções 4 e 7 da especificação técnica para os critérios de conformidade multi-host.
