# Plano de Implementação: Compatibilidade Multi-Harness Antigravity e Endurecimento de Validação Apple/Xcode

**Pré-requisitos:**
- Python 3.10+ disponível no ambiente (biblioteca padrão apenas, sem dependências pip externas)
- Node.js 22+ e npm instalados para validação de regressão do pacote `sdd-builder/opencode/`
- Dependências F01, F03 e F04 implementadas e sincronizadas em `sdd-builder/` e nos 4 manifests do marketplace `markv-ai-plugins`
- Acesso de leitura/escrita em `sdd-builder/` preservando intactos os schemas de Claude Code, Cursor, Copilot CLI e OpenCode

### Fase 1: Camada de Empacotamento e Perfis Antigravity

**1. Manifesto Antigravity** - Criar o manifesto dedicado `.antigravity-plugin/plugin.json` com metadados sincronizados aos demais manifests do plugin e do marketplace, respeitando estritamente os campos suportados pelo loader nativo do Antigravity sem introduzir campos específicos de outros hosts. Consultar a Seção 6.1 da especificação técnica para os campos obrigatórios e proibidos.

**2. Utilitário Determinístico de Empacotamento e Validação** - Implementar o utilitário CLI `sdd-builder/scripts/antigravity_packaging.py` com suporte à sincronização determinística dos perfis Antigravity a partir dos agentes canônicos, à exportação de bundle pronto para instalação no Antigravity e à verificação de integridade de manifests e paridade entre hosts. Consultar a Seção 5.1 da especificação técnica para flags, códigos de erro e formato de relatório.

**3. Geração da Árvore `antigravity-agents/`** - Gerar os treze perfis de agentes em `sdd-builder/antigravity-agents/sdd-*.md` por meio do utilitário determinístico, assegurando paridade exata dos corpos em relação aos agentes canônicos e frontmatter livre de identificadores de ferramentas incompatíveis com o registro do Antigravity. Consultar a Seção 6.2 da especificação técnica para o contrato de frontmatter.

### Fase 2: Matriz de Capacidades e Protocolo Oficial de Fallback `define_subagent`

**4. Extensão da Matriz de Capacidades e Schemas de Execução** - Atualizar `skills/feature-builder/references/model-selection.md` e `skills/feature-builder/references/wave-execution.md` para incorporar a detecção de compatibilidade de registro de ferramentas e disponibilidade de fallback dinâmico no Plano Inicial, no registro vivo e nos checkpoints, além de formalizar o novo tipo de desvio de orquestração correspondente. Consultar as Seções 5.2 e 6.3 da especificação técnica para nomenclatura e valores permitidos.

**5. Protocolo de Fallback em `spec-builder` e `feature-builder`** - Atualizar `skills/spec-builder/SKILL.md`, `skills/feature-builder/SKILL.md` e `skills/feature-builder/references/parallel-execution.md` para padronizar o acionamento determinístico de `define_subagent` diante de erro de ferramenta desconhecida no registro, preservando herança de modelos, janelas limpas, limite de slots e registro obrigatório em desvios sem degradação inline indevida. Incluir a distinção obrigatória entre modo single-project e modo solução quando a primitiva dinâmica não estiver disponível, conforme a Seção 5.2 da especificação técnica.

**6. Alinhamento dos Agentes Coordenadores nas Três Árvores** - Atualizar os corpos canônicos de `sdd-builder`, `sdd-solution-builder`, `sdd-spec-builder` e `sdd-feature-builder` com as regras de detecção de capacidades e fallback dinâmico, propagando as mesmas alterações em lockstep para `copilot-agents/` e sincronizando `antigravity-agents/`. Consultar as Seções 4 e 5.2 da especificação técnica para o escopo de cada agente.

### Fase 3: Endurecimento da Validação Apple/Xcode

**7. Contrato de `-derivedDataPath` e Bloqueio Ambiental em `work-unit` e Passo 4.2** - Atualizar `skills/work-unit/SKILL.md` e o Passo 4.2 de `skills/feature-builder/SKILL.md` para exigir caminho explícito e idêntico de DerivedData entre etapas de build e execução de testes em projetos Xcode, bem como incluir pré-checagem e tratamento de bloqueios de autenticação do sistema macOS e janelas sob shield. Consultar as Seções 5.3 e 6.4 da especificação técnica para as regras de aborto de divergência e classificação de soft-fail ambiental.

**8. Atualização dos Especialistas Swift e de Testes nas Três Árvores** - Atualizar `sdd-swift-specialist` e `sdd-test-specialist` em `agents/`, replicando em lockstep para `copilot-agents/` e sincronizando `antigravity-agents/`, para incorporar as regras de compartilhamento obrigatório de DerivedData, a pré-checagem de sessão gráfica macOS e a emissão de comando reproduzível sem mascarar casos de interface não executados como aprovados. Consultar a Seção 5.3 da especificação técnica para os requisitos detalhados de cada especialista.

### Fase 4: Documentação e Consolidação Multi-Host

**9. Atualização da Documentação do Plugin** - Atualizar `sdd-builder/README.md` para refletir a estrutura de diretórios atualizada com suporte ao Antigravity, o fluxo de geração e instalação do bundle Antigravity, o comportamento de fallback dinâmico entre harnesses e o comando de verificação de integridade do empacotamento. Consultar a Seção 4 da especificação técnica para os itens documentais esperados.

**10. Sincronização Final e Verificação Multi-Host** - Executar a sincronização final entre as três árvores de agentes e validar a integridade completa do empacotamento, dos contratos de orquestração e da compatibilidade sem regressão nos manifests de Claude Code, Cursor, Copilot CLI, Antigravity e no adaptador OpenCode. Consultar as Seções 5.1 e 7 da especificação técnica para os critérios de conformidade.
