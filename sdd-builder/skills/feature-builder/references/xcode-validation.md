# Pré-checagem e Validação Apple / Xcode (macOS)

Referência detalhada para projetos `*.xcodeproj` / `*.xcworkspace` nos Passos 4.2, 7.4 e 10 de [feature-builder](../SKILL.md) e na Seção 1.2 de [orchestrator-builder](../../orchestrator-builder/SKILL.md).

## 1. Pré-checagem não destrutiva no Passo 4.2

Além das verificações padrão de toolchain (`xcodebuild -list`, `xcrun simctl list devices available`, `security find-identity -v -p codesigning` para confirmar assinatura local e evitar travamentos indefinidos de runners sem assinatura):

- Execute pré-checagem não destrutiva de sessão gráfica macOS desbloqueada inspecionando `CGSSessionScreenIsLocked` via `CGSessionCopyCurrentDictionary` ou a presença de `SecurityAgent`/prompt de autenticação ativo.
- Defina explicitamente no pacote `work-unit`:
  - `derived_data_path`: caminho canônico compartilhado em `-derivedDataPath`:
    - Single-feature: `<git-common-dir>/sdd-runs/<run-id>/artifacts/DerivedData`
    - Wave Mode / DAG: `<git-common-dir>/sdd-runs/<run-id>/artifacts/DerivedData-<feature-id>`
  - `ui_test_env_status`:
    - `ready` — sessão gráfica desbloqueada e livre de bloqueio de autenticação.
    - `soft-fail:local-auth-shield` — tela bloqueada (`CGSSessionScreenIsLocked`), `SecurityAgent`/autenticação ativa ou ocorrência em runtime de `com.apple.LocalAuthentication Code=-4` (`"System authentication is running."`) ou `elementWindow < shield`.

## 2. Regras de `DerivedData` compartilhado (Passo 7.4)

- Todas as execuções de `xcodebuild build`, `xcodebuild build-for-testing` e `xcodebuild test-without-building` da feature DEVEM compartilhar exatamente o mesmo `-derivedDataPath` explícito.
- É proibido reaproveitar silenciosamente um `DerivedData` distinto ou disparar `test-without-building` sem `.xctestrun` válido para o commit atual.
- Se houver divergência de `DerivedData`, aborte a tentativa de validação em vez de reutilizar artefato obsoleto.

## 3. Comportamento diante de bloqueio ambiental macOS

Gatilhos: `CGSSessionScreenIsLocked`, `com.apple.LocalAuthentication Code=-4` (`"System authentication is running."`), `elementWindow < shield`.

- Classifique **apenas `XCUITest`** como `Soft-fail` ambiental conhecido no Plano Inicial, no `ledger.json` e na seção `Soft-fails` do relatório final.
- Preserve integralmente a execução das suítes unitárias e de integração (`Swift Testing` / `XCTest` não-UI), que não dependem de sessão gráfica desbloqueada.
- Registre o comando `xcodebuild` completo e reproduzível — incluindo `-derivedDataPath` e `-resultBundlePath` — para execução posterior em sessão gráfica desbloqueada.
- **Nunca** marque casos E2E não executados como `passed` nem critérios de aceite dependentes de E2E como `✓`.

## 4. Parse obrigatório de `.xcresult`

O `test-runner-worker` deve gravar logs/bundles no diretório de artefatos da Camada 1 e fazer o parse estruturado completo do `.xcresult` antes de concluir o retorno vinculado ao `tested_commit` SHA. Um bundle não analisado não constitui evidência válida.
