# Plano de Implementação: Adaptação e Override de Subagentes e Ferramentas por Harness Executor

**Pré-requisitos:**
- Python 3.9+ disponível no ambiente (biblioteca padrão apenas, sem dependências externas)
- Node.js 22+ e npm instalados em `sdd-builder/opencode/` para checagem de regressão do adaptador OpenCode 2.2.6
- Dependências F01, F03, F04, F05, F06, F08 e F09 implementadas e sincronizadas no repositório `sdd-builder/`
- Preservação integral dos 13 agentes sincronizados nos 5 empacotamentos físicos existentes e do schema `1.0` de `docs/prd_map_progress.json`

### Fase 1: Matriz dos 6 Harnesses, Capacidades Operacionais e Taxonomia de Desvios

**1. Matriz de Detecção e Perfis dos 6 Harnesses** - Evoluir `sdd-builder/skills/feature-builder/references/model-selection.md` para documentar a detecção determinística e o perfil de ferramentas de todos os seis harnesses executores, incluir as novas capacidades operacionais e atualizar o formato do Plano Inicial. Consultar as Seções 5.1, 6.1 e 6.3 da especificação técnica para os valores canônicos e o mapeamento por harness.

**2. Protocolo de Resolução de Incompatibilidades e Workers Sem Colisão** - Atualizar `sdd-builder/skills/feature-builder/references/parallel-execution.md` para cobrir tanto rejeição explícita no registro quanto ausência silenciosa de ferramentas requeridas pelo papel, separar formalmente workers escritores, de leitura pura e de execução shell imutável eliminando colisões de nomes, e formalizar a auditoria pré/pós-unidade do working tree e o comando completo de atualização do bundle. Consultar as Seções 5.2, 5.3 e 5.4 da especificação técnica para a tabela de workers e regras operacionais.

**3. Schema da Camada 1 e Taxonomia Refinada de Desvios** - Evoluir `sdd-builder/skills/feature-builder/references/wave-execution.md` para incorporar as novas capacidades e a nova classificação de desvio de elevação de shell nos templates de ledger e checkpoint, tornar obrigatórios o identificador da unidade e a classificação de acionabilidade em todo desvio e atualizar os exemplos de oportunidade de reenfileiramento. Consultar as Seções 6.1, 6.2 e 6.3 da especificação técnica para os schemas e exemplos estruturados.

### Fase 2: Contratos de Workers e Skills Orquestradoras

**4. Contrato de Worker e Auditoria de Imutabilidade** - Atualizar `sdd-builder/skills/work-unit/SKILL.md` para incluir a detecção e o reporte imediato de ausência silenciosa de ferramentas pelo worker, distinguir diagnóstico somente leitura de diagnóstico com comandos shell e formalizar o contrato de auditoria pré/pós-unidade do working tree para unidades sem permissão de escrita em hosts com shell acoplado. Consultar as Seções 4, 5.2 e 5.3 da especificação técnica para as regras de imutabilidade e invalidação.

**5. Adaptação por Harness no Batch Mode e Pré-Voo da Etapa 2** - Atualizar `sdd-builder/skills/spec-builder/SKILL.md` para cobrir ambos os modos de incompatibilidade de ferramentas no despacho em lote e na revisão pré-voo, manter a separação entre worker escritor de especificação e worker de revisão somente leitura, exigir rastreabilidade completa nos desvios e padronizar o comando executável de atualização do bundle. Consultar as Seções 4, 5.2 e 5.4 da especificação técnica para os requisitos da Etapa 2.

**6. Adaptação por Harness e Auditoria na Etapa 3** - Atualizar `sdd-builder/skills/feature-builder/SKILL.md` para refletir as novas capacidades no Plano Inicial e no Relatório Final, alinhar a pré-checagem, o planejamento e a execução de fases aos novos nomes de workers sem colisão, integrar a auditoria pré/pós-unidade do working tree e atualizar todos os registros de desvios e comandos de reenfileiramento. Consultar as Seções 4, 5.2, 5.3 e 6 da especificação técnica para o alinhamento entre os passos da Etapa 3.

**7. Alinhamento do Pipeline Contínuo `Spec + Dev`** - Atualizar `sdd-builder/skills/orchestrator-builder/SKILL.md` e `sdd-builder/skills/orchestrator-builder/references/dag-scheduler.md` para adotar as novas capacidades, cobrir ambos os modos de incompatibilidade no pool único, aplicar o mapeamento de workers sem colisão com auditoria pré/pós-unidade e atualizar os schemas e exemplos de desvios na Camada 1. Consultar as Seções 4, 5.2, 5.3 e 6 da especificação técnica para a consistência com o agendador DAG.

### Fase 3: Agentes Coordenadores em Lockstep e Documentação

**8. Sincronização dos Quatro Agentes Coordenadores nas Três Árvores** - Atualizar `sdd-builder/agents/sdd-builder.md`, `sdd-builder/agents/sdd-solution-builder.md`, `sdd-builder/agents/sdd-spec-builder.md` e `sdd-builder/agents/sdd-feature-builder.md` incorporando os dois modos de incompatibilidade, os workers sem colisão, a política de shell imutável auditado e o comportamento obrigatório em modo solução, replicar os corpos byte-a-byte para `sdd-builder/copilot-agents/` e sincronizar os espelhos em `sdd-builder/antigravity-agents/`. Consultar as Seções 4 e 5.2 da especificação técnica para o escopo de cada coordenador.

**9. Documentação Operacional Multi-Harness** - Atualizar `sdd-builder/README.md` para documentar a adaptação em runtime dos seis harnesses sobre os cinco empacotamentos físicos existentes, os novos modos de instalação e auditoria do utilitário Antigravity, a exportação atômica e a taxonomia refinada de desvios e workers. Consultar as Seções 4 e 5 da especificação técnica para os pontos documentais obrigatórios.

### Fase 4: Endurecimento Atômico do Empacotamento e Instalação Antigravity CLI

**10. Exportação Atômica via Staging, Auditoria de Instalação e Atalho `--install`** - Evoluir `sdd-builder/scripts/antigravity_packaging.py` para executar exportações com substituição forçada por meio de diretório temporário irmão e pós-validação completa antes da troca atômica preservando a instalação anterior em caso de falha, adicionar o modo de auditoria do bundle instalado com verificação de integridade e hashes e implementar o atalho composto de sincronização, checagem e exportação atômica. Consultar a Seção 5.4 da especificação técnica para flags, caminhos padrão, formatos de saída e códigos de erro.

**11. Sincronização Final dos Espelhos e Consolidação Multi-Host** - Executar a sincronização determinística dos treze perfis Antigravity após todas as atualizações de agentes e confirmar a integridade cruzada entre os manifestos, as sete skills compartilhadas, os treze agentes sincronizados e os cinco empacotamentos físicos existentes sem introduzir artefatos ou diretórios extras. Consultar as Seções 4 e 5.4 da especificação técnica para os critérios de conformidade multi-host.
