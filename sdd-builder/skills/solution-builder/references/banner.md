# Banner canônico dos orquestradores SDD

Fonte única do desenho e das regras de emissão da identidade visual dos orquestradores
`solution-builder` e `orchestrator-builder`. O bloco TUI abaixo é normativo: espaços à
esquerda fazem parte da silhueta. A cerca usa `text`.

- `banner_id`: `sdd-orchestrator-canonical`
- `rich_banner_id`: `sdd-orchestrator-rich`
- `format`: `unicode-blocks` (terminal/TUI) com variante `rich-markdown-svg` (interfaces ricas Web/GUI)
- `charset`: `█▀▄▓` mais espaço (perfil TUI)
- `lines`: 13 linhas do PRD (perfil TUI)
- `ansi_optional`: `true` (somente perfil TUI)
- `image_required`: `false`
- `rich_svg_asset`: `assets/banner.svg`
- `rich_svg_url`: `https://raw.githubusercontent.com/ArquitetoMovel/markv-ai-plugins/main/sdd-builder/assets/banner.svg`
- `emit_on`: `solution-builder`, `orchestrator-builder`
- `emit_when`: `first_response_of_invocation`

## Desenho canônico (Terminal / TUI)

O desenho é a cópia literal da Seção 6 do PRD e da Seção 5.2 da especificação F12.
O banner **Retro Arcade** ocupa 13 linhas e até 51 colunas. O robô é simétrico nas
primeiras 22 colunas, com antena centralizada, orelhas laterais, olhos sólidos e
sorriso. As letras largas de `SDD` começam na coluna 27 e ocupam as linhas 7 a 11.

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

O charset permitido no desenho TUI é `█`, `▀`, `▄` e espaço. `▓` permanece permitido
para sombreado futuro; o desenho canônico atual não o introduz.

## Formato principal

O formato principal para ambientes de terminal/TUI é blocos Unicode em fonte
monoespaçada, dentro de cerca `text`. É proibido usar imagem raster, emoji isolado ou
arte ASCII como formato principal. Nenhum arquivo PNG, SVG ou GIF é exigido em runtime:
o perfil TUI dispensa imagens e o perfil rico possui fallback textual em Markdown limpo.
Falha de renderização nunca bloqueia o fluxo. Em terminais, substituir o bloco Unicode
por ASCII, emoji ou imagem é violação de contrato, não fallback.

## Variante rica para interfaces Web / GUI (`sdd-orchestrator-rich`)

Interfaces ricas baseadas na Web/GUI frequentemente aplicam `line-height` alto em
`<pre><code>` e *font fallback* com largura diferente entre espaço (`U+0020`) e
`Block Elements` (`█ ▀ ▄`), quebrando a silhueta TUI. Nesses ambientes, use o **banner
rico** combinando o ícone vetorial do plugin (`assets/logo.svg`) com o lettering pixel
art `SDD` no ativo horizontal compacto [assets/banner.svg](../../../assets/banner.svg)
(`380×80`px).

### Seleção de superfície (exclusividade mútua)

- **Terminal / CLI / TUI** (Claude Code CLI, GitHub Copilot CLI, OpenCode TUI,
  Antigravity CLI, Codex CLI e terminais monoespaçados equivalentes): emita
  **exclusivamente** o bloco Unicode canônico (`sdd-orchestrator-canonical`) dentro de
  cerca `text`. A versão TUI não muda nesses ambientes.
- **Interface rica baseada na Web / GUI** sem suporte confiável ao alinhamento do
  banner TUI — como **ChatGPT** (Web / Codex App), **Claude Desktop** (e Claude Web),
  **Grok Build**, **Antigravity 2** (App/IDE GUI) e chats ricos equivalentes: emita
  **exclusivamente** o banner rico (`sdd-orchestrator-rich`).
- **Nunca** emita os dois banners (TUI + Rico) na mesma resposta.
- Use **Markdown puro** (`![...](...)` + blockquote `>`). **Nunca** emita tags HTML
  cruas (`<img>`, `<div>`, `<table>`), que são sanitizadas ou vazam como texto no
  ChatGPT e no Claude Desktop, e **nunca** emita códigos ANSI em interfaces ricas.

### Origem do SVG e fallback (ordem de prioridade)

1. **Caminho local do plugin (hosts locais GUI que renderizam imagem local em Markdown,
   como Antigravity 2 ou Grok Build):** quando `<plugin_root>/assets/banner.svg` estiver
   acessível localmente e o host suportar renderização de imagem local no chat, use esse
   caminho resolvido em `![...](<caminho-local>/assets/banner.svg)`.
2. **URL pública canônica do GitHub (ChatGPT, Claude Desktop, ambientes Web/Cloud ou
   quando o caminho local não for renderizável no chat):** use
   `https://raw.githubusercontent.com/ArquitetoMovel/markv-ai-plugins/main/sdd-builder/assets/banner.svg`.
3. **Fallback em cabeçalho Markdown limpo (imagens bloqueadas por CSP/rede ou offline
   sem suporte a imagem local):** omita a linha `![...](...)` para não exibir ícone de
   imagem quebrada e emita apenas o cabeçalho blockquote Markdown correspondente abaixo.
   Não tente emitir blocos `█ ▀ ▄` desalinhados em interface rica nem substituir por
   arte ASCII ou emoji isolado.

### Templates canônicos do banner rico

**Para `orchestrator-builder`:**

```markdown
![SDD Retro Arcade — Orchestrator Builder](https://raw.githubusercontent.com/ArquitetoMovel/markv-ai-plugins/main/sdd-builder/assets/banner.svg)

> **SDD · Orchestrator Builder** — Pipeline Contínuo `Spec + Dev` (Projeto Único)
```

**Para `solution-builder`:**

```markdown
![SDD Retro Arcade — Solution Builder](https://raw.githubusercontent.com/ArquitetoMovel/markv-ai-plugins/main/sdd-builder/assets/banner.svg)

> **SDD · Solution Builder** — Coordenação de Solução Multiprojeto
```

*(No fallback sem imagem, emita apenas a linha `> **SDD · ...**`.)*

## ANSI opcional

- O formato principal em terminal é Unicode sem códigos de escape.
- Se o host de terminal/TUI renderizar ANSI, a skill pode envolver o mesmo bloco com
  cores; a silhueta (caracteres e espaços) permanece a do desenho canônico.
- Testes determinísticos validam o desenho Unicode; não exigem ANSI.
- É proibido usar ANSI para redesenhar, compactar ou substituir o banner.
- Host sem ANSI emite o bloco Unicode canônico sem cor e segue o fluxo. A ausência de
  ANSI nunca é falha.
- Em interfaces ricas (`sdd-orchestrator-rich`), nunca aplique códigos ANSI.

## Regras de emissão

1. Na primeira resposta do chat de cada invocação de `solution-builder` /
   `sdd-solution-builder`, emitir o banner adequado à superfície (TUI ou Rico) **antes**
   de descoberta, entrevista, plano ou diagnóstico.
2. Na primeira resposta do chat de cada invocação de `orchestrator-builder` /
   `sdd-orchestrator-builder`, emitir o banner adequado à superfície (TUI ou Rico)
   **antes** do Passo 0, do Plano Inicial ou de qualquer bloqueio.
3. Quando `sdd-builder` delega ou assume `solution-builder` ou `orchestrator-builder`,
   a primeira resposta dessa condução inclui o banner (TUI ou Rico).
4. Respostas subsequentes da mesma invocação não repetem o banner.
5. Nova invocação ou nova sessão após rollover emite o banner uma vez.
6. No perfil TUI, o banner das duas skills é idêntico entre si e idêntico a este arquivo
   e ao PRD. No perfil rico, ambas compartilham o mesmo SVG (`assets/banner.svg`) com o
   cabeçalho blockquote correspondente ao orquestrador ativo.
7. Workers e especialistas nunca emitem o banner (nem TUI nem Rico).
8. `prd-builder`, `spec-builder`, `feature-builder`, `work-unit`, `progress-tracker` e
   `sdd-builder` sem roteamento ativo para os dois orquestradores não incluem o banner.

A primeira resposta inclui o banner mesmo quando o desfecho imediato é entrevista,
redirecionamento do Passo 0 para `solution-builder`, bloqueio `MP001` ou retorno
`blocked`.

## Exclusões

Não emitir o banner (nem TUI nem Rico) em:

- `prd-builder`, `spec-builder`, `feature-builder`, `work-unit` e `progress-tracker`;
- `sdd-builder` quando a sessão não conduz como `solution-builder` nem como
  `orchestrator-builder` (diagnóstico, status de roadmap e roteamento para PRD, spec
  ou feature permanecem sem banner);
- especialistas de stack e de teste;
- workers (`spec-worker`, `work-unit`, `define_subagent`) mesmo quando despachados
  pelos orquestradores. A sessão raiz já emitiu o banner; janelas filhas devolvem
  resumo compacto sem o desenho.

Esta referência não cria 8ª skill nem 14º agente. O arquivo vive em
`skills/solution-builder/references/` e entra no empacotamento pela cópia recursiva de
`skills/`, sem alterar a contagem de 7 skills. O ativo `assets/banner.svg` acompanha
`assets/logo.svg` em `assets/`.

## Limite da mudança

O banner é contrato de apresentação da primeira resposta. Não altera Passo 0, DAG,
single-writer nem isolamento de workers além dessa apresentação.
