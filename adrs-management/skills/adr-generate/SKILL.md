---
name: adr-generate
description: >
  Gera documentos formais de ADR no padrao MADR a partir de arquivos de ADR potencial (Fase 3). Suporta execucao paralela por decisao, numeracao sequencial, deteccao de relacoes e marcadores [NEEDS INPUT].
disable-model-invocation: true
---

# Geracao de ADRs Formais (Fase 3)

## Objetivo

Transformar arquivos de ADRs potenciais (da Fase 2) em documentos formais padronizados no formato MADR com numeracao sequencial, contextualizacao estrategica e marcacao precisa de lacunas para revisao humana.

## Parametros

- `[modules]`: Modulos a serem processados (ex: `AUTH`, `API`, `DATA`).
- `--include-consider`: Inclui decisoes da pasta `consider/` alem de `must-document/`.
- `--context-dir=<path>`: Diretorio com documentos estrategicos adicionais.
- `--language=<code>`: Idioma do documento (padrao: `pt-BR`, `en`, etc.).
- `--output-dir=<path>`: Diretorio base de saida (padrao: `docs/adrs`).

## Convencao Obrigatoria de Nomenclatura de Arquivos

Todo ADR formal gerado DEVE obedecer estritamente ao formato canonico:

`ADR-NNN-titulo-em-kebab-case.md`

- **Regex obrigatoria**: `^ADR-\d{3}-[a-z0-9]+(-[a-z0-9]+)*\.md$`
- **Prefixo**: `ADR-` em maiusculas (obrigatorio).
- **Numeracao (`NNN`)**: exatamente **3 digitos** sequenciais com zero a esquerda (`001`, `002`, ..., `010`, ..., `999`).
- **Slug (`titulo-em-kebab-case`)**: apenas letras ASCII minusculas (`a-z`), digitos (`0-9`) e hifens simples (`-`), sem acentos, cedilha, espacos, underscores ou caracteres especiais (normalizar `ç -> c`, `ã/á/à/â -> a`, `é/ê -> e`, `í -> i`, `ó/ô/õ -> o`, `ú -> u`).
- **Exemplos validos**: `ADR-001-outbox-no-mysql.md`, `ADR-004-hmac-sha256-por-endpoint.md`.
- **Exemplos invalidos (proibidos)**: `0001-outbox-no-mysql.md` (sem prefixo `ADR-` e com 4 digitos), `adr-001-outbox.md` (prefixo minusculo), `ADR-1-outbox.md` (sem 3 digitos), `ADR-001-decisão-mysql.md` (acento no nome), `ADR-XXX-outbox.md` (placeholder nao resolvido).

### Regras de Numeracao, Precedencia e Consistencia

1. **Coerencia entre arquivo e titulo H1**: O identificador no nome do arquivo (`ADR-NNN-...md`) DEVE coincidir exatamente com o titulo H1 do documento (`# ADR-NNN: [Titulo da Decisao]`).
2. **Calculo do proximo numero (`NNN`)**: Antes de gravar, inspecionar `{OUTPUT_DIR}` (incluindo `{OUTPUT_DIR}/generated/` e subpastas) buscando arquivos `ADR-(\d{3})-*.md` e tambem eventuais legados `(\d{3,4})-*.md` para definir o proximo numero como `max(N) + 1` sem colisao, gerando sempre o novo arquivo no padrao `ADR-NNN-titulo-em-kebab-case.md`.
3. **Consolidacao de execucao paralela**: Nunca entregar arquivos com placeholder literal `ADR-XXX` no nome nem no titulo H1. Caso `ADR-XXX` seja usado temporariamente em rascunhos paralelos, consolidar obrigatoriamente para `ADR-NNN` sequencial unico (e atualizar referencias cruzadas) antes de finalizar.
4. **Precedencia diante de conflitos no repositorio**:
   1. Convencao explicita informada pelo usuario ou pela especificacao da tarefa.
   2. Padrao canonico deste plugin: `ADR-NNN-titulo-em-kebab-case.md`.
   3. Exemplos genericos em `README.md` de boilerplate (ex.: `docs/adrs/README.md` citando `0001-titulo-da-decisao.md`) **nao sobrescrevem** o padrao canonico nem requisitos explicitos do usuario; quando houver conflito, seguir o padrao canonico e registrar o alerta ao usuario.
5. **Reuso do slug da Fase 2**: Reaproveitar o slug ASCII em kebab-case do ADR potencial correspondente, normalizando-o caso contenha acentos ou caracteres fora de `[a-z0-9-]`.

## Principios Fundamentais

1. **Auto-Preenchimento e Lacunas**: Gerar 70% a 80% do conteudo automaticamente a partir das evidencias do codigo e marcar 20% a 30% como `[NEEDS INPUT: ...]` quando envolver fatores de negocio, custos ou regulatorios.
2. **Sem Codigo no Corpo do ADR**: O documento formal de ADR foca na decisao arquitetural, trade-offs e consequencias. Nao incluir blocos de codigo no corpo; utilizar apenas referencias a arquivos com linhas.
3. **Limite de Tamanho**: Cada ADR formal deve ter entre 100 e 250 linhas.
4. **Opcoes Consideradas**: Maximo de 3 opcoes.
5. **Referencias**: Maximo de 3 a 5 arquivos representativos.
6. **Marcadores de Lacuna**: Maximo de 4 marcadores `[NEEDS INPUT: ...]` por ADR.

## Formato MADR Estrito (7 Secoes)

O documento gerado deve conter apenas o cabecalho permitido e exatamente as 7 secoes do MADR:

```markdown
# ADR-NNN: [Titulo da Decisao]

**Status:** Accepted | Proposed | Deprecated | Superseded
**Date:** YYYY-MM-DD
**Related ADRs:** ADR-NNN, ADR-NNN (opcional)

## Context and Problem Statement
[2 a 3 paragrafos contextualizando o cenario e o problema que motivou a decisao]

## Decision Drivers
- [Driver 1: Requisito de escalabilidade, seguranca, padronizacao ou custo]
- [Driver 2: Requisito operacional ou arquitetural]
- [Driver 3: Restricao tecnologica ou de integracao]

## Considered Options
1. [Opcao Escolhida]
2. [Alternativa Principal Considerada]
3. [Outra Alternativa (opcional, maximo 3 opcoes no total)]

## Decision Outcome
Chosen option: "[Nome da Opcao]", because [justificativa tecnica e estrategica principal].

## Pros and Cons of the Options

### [Opcao Escolhida]
- Good, because [vantagem 1]
- Good, because [vantagem 2]
- Bad, because [desvantagem ou custo operacional]

### [Alternativa Considerada]
- Good, because [vantagem]
- Bad, because [motivo da rejeicao]

## Consequences
[2 a 3 paragrafos detalhando impactos positivos, restricoes operacionais e limitacoes decorrentes da escolha]

## References
- `caminho/do/arquivo1.ext:10-35`
- `caminho/do/arquivo2.ext:45-80`
```

## Classificacao em Tiers de Saida

- **Tier 1 (Decisao Completa)**: `{OUTPUT_DIR}/generated/{MODULE}/ADR-NNN-titulo-em-kebab-case.md`
  - Decisoes puramente tecnicas com evidencias completas e sem lacunas criticas de negocio.
- **Tier 2 (Decisao com Lacunas)**: `{OUTPUT_DIR}/generated/{MODULE}/needs-input/ADR-NNN-titulo-em-kebab-case.md`
  - Decisoes que dependem de confirmacao de custos, contratos, conformidade regulatoria (LGPD/GDPR) ou direcionamento de negocio.
  - Contem marcadores `[NEEDS INPUT: pergunta especifica]`.
- **Saida plana (quando solicitada)**: Caso o usuario solicite gravacao direta em `{OUTPUT_DIR}` sem subpastas de modulo, aplicar exatamente o mesmo padrao `{OUTPUT_DIR}/ADR-NNN-titulo-em-kebab-case.md`.

## Checklist de Validacao Antes de Concluir

Antes de reportar conclusao ao usuario, validar todos os arquivos gerados:

- [ ] Nome do arquivo corresponde estritamente a `^ADR-\d{3}-[a-z0-9]+(-[a-z0-9]+)*\.md$`.
- [ ] Nenhum arquivo ou titulo H1 permaneceu com o placeholder `ADR-XXX`.
- [ ] O numero `ADR-NNN` do nome do arquivo coincide com o titulo `# ADR-NNN:` interno.
- [ ] Nao ha colisao de numeracao com ADRs ja existentes em `{OUTPUT_DIR}`.
- [ ] Todos os links relativos para outros ADRs apontam para os nomes finais `ADR-NNN-titulo-em-kebab-case.md`.

## Arquivamento de Arquivos Processados

Apos a geracao bem-sucedida do ADR formal, o arquivo de ADR potencial correspondente deve ser movido para a pasta de conclusao:
- De: `{OUTPUT_DIR}/potential-adrs/{must-document|consider}/{MODULE}/arquivo.md`
- Para: `{OUTPUT_DIR}/potential-adrs/done/{MODULE}/arquivo.md`

## Proximos Passos

Apos a geracao dos documentos formais, utilize a skill `adr-link` para descobrir dependencias e gerar links bidirecionais entre todos os ADRs gerados.
