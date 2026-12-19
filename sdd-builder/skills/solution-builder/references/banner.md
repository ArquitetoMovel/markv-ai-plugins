# Banner canônico dos orquestradores SDD

Fonte única do desenho e das regras de emissão da identidade visual dos orquestradores
`solution-builder` e `orchestrator-builder`. O bloco abaixo é normativo: espaços à
esquerda fazem parte da silhueta. A cerca usa `text`.

- `banner_id`: `sdd-orchestrator-canonical`
- `format`: `unicode-blocks`
- `charset`: `█▀▄▓` mais espaço
- `lines`: 13 linhas do PRD
- `ansi_optional`: `true`
- `image_required`: `false`
- `emit_on`: `solution-builder`, `orchestrator-builder`
- `emit_when`: `first_response_of_invocation`

## Desenho canônico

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

O charset permitido no desenho é `█`, `▀`, `▄` e espaço. `▓` permanece permitido para
sombreado futuro; o desenho canônico atual não o introduz.

## Formato principal

O formato principal é blocos Unicode em fonte monoespaçada, dentro de cerca `text`.
É proibido usar imagem raster, emoji isolado ou arte ASCII como formato principal.
Nenhum arquivo PNG, SVG ou GIF é exigido em runtime. Falha de renderização não bloqueia
o fluxo: o orquestrador ainda emite o bloco Unicode canônico. Substituição por ASCII,
emoji ou imagem é violação de contrato, não fallback.

## ANSI opcional

- O formato principal é Unicode sem códigos de escape.
- Se o host renderizar ANSI, a skill pode envolver o mesmo bloco com cores; a silhueta
  (caracteres e espaços) permanece a do desenho canônico.
- Testes determinísticos validam o desenho Unicode; não exigem ANSI.
- É proibido usar ANSI para redesenhar, compactar ou substituir o banner.
- Host sem ANSI emite o bloco Unicode canônico sem cor e segue o fluxo. A ausência de
  ANSI nunca é falha.
- Host com fonte não monoespaçada ainda emite o bloco canônico; não substitui por ASCII.

## Regras de emissão

1. Na primeira resposta do chat de cada invocação de `solution-builder` /
   `sdd-solution-builder`, emitir o banner **antes** de descoberta, entrevista, plano
   ou diagnóstico.
2. Na primeira resposta do chat de cada invocação de `orchestrator-builder` /
   `sdd-orchestrator-builder`, emitir o mesmo banner **antes** do Passo 0, do Plano
   Inicial ou de qualquer bloqueio.
3. Quando `sdd-builder` delega ou assume `solution-builder` ou `orchestrator-builder`,
   a primeira resposta dessa condução inclui o banner.
4. Respostas subsequentes da mesma invocação não repetem o banner.
5. Nova invocação ou nova sessão após rollover emite o banner uma vez.
6. O banner das duas skills é idêntico entre si e idêntico a este arquivo e ao PRD.
7. Workers e especialistas nunca emitem o banner.
8. `prd-builder`, `spec-builder`, `feature-builder`, `work-unit`, `progress-tracker` e
   `sdd-builder` sem roteamento ativo para os dois orquestradores não incluem o banner.

A primeira resposta inclui o banner mesmo quando o desfecho imediato é entrevista,
redirecionamento do Passo 0 para `solution-builder`, bloqueio `MP001` ou retorno
`blocked`.

## Exclusões

Não emitir o banner em:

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
`skills/`, sem alterar a contagem de 7 skills.

## Limite da mudança

O banner é contrato de apresentação da primeira resposta. Não altera Passo 0, DAG,
single-writer nem isolamento de workers além dessa apresentação.
