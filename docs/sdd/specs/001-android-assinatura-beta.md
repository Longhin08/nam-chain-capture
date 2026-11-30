# SPEC 001: APK beta do Android com assinatura fixa

Branch/worktree: app-android (a atual) · Modelo: opencode/deepseek-v4.1-flash-free

## Regras (obrigatórias)
- Leia só o que está em Contexto. Não explore o repositório.
- Teste primeiro: rode os casos 1 e 4 **antes** de mudar o código e confirme o resultado atual.
- Edite com diffs pequenos; comentários em português, poucos.
- 2 falhas seguidas no mesmo teste, ou spec ambígua: pare e use o `ask` do preâmbulo.
- Um commit no fim. **Sem push**, sem criar tag nem release, sem `gh secret`.
- **Nunca** crie, procure ou leia a chave de assinatura de verdade. Para testar, use só uma chave
  descartável criada em `/tmp/spec001/` e apague a pasta no fim.
- Não ligue emulador. Sem laços de espera.

## Objetivo
`./gradlew assembleRelease` passa a gerar um APK assinado com a chave indicada por variáveis de
ambiente, com a versão `0.1.0-beta`. Sem as variáveis, o release **falha** com uma mensagem clara
(nunca gera APK sem assinatura). O `assembleDebug` continua funcionando sem variável nenhuma.

## Contexto (leia só isto)
- `mobile/android/app/build.gradle` (inteiro, é curto)
- `mobile/README.md`: seção "APK de teste"

## Mudança
Arquivos que podem ser alterados (nenhum outro):
- `mobile/android/app/build.gradle`:
  - `versionName "0.1.0-beta"` (o `versionCode` continua 1);
  - `signingConfigs.release` lido de `CHAINCAP_KEYSTORE` (caminho do arquivo),
    `CHAINCAP_KEYSTORE_PASSWORD`, `CHAINCAP_KEY_ALIAS` e `CHAINCAP_KEY_PASSWORD`,
    aplicado ao `buildTypes.release` só quando as quatro existem;
  - se for pedida uma tarefa de release e faltar alguma variável (ou o arquivo não existir),
    falhar dizendo quais faltam. Nunca imprimir o valor das senhas.
- `mobile/README.md`: seção curta "APK beta assinado": as quatro variáveis, o comando, e o aviso de
  guardar a chave e a senha fora do git (sem elas não dá para atualizar o app instalado).
- Esta spec (`docs/sdd/specs/001-android-assinatura-beta.md`) entra no commit.

## Ambiente
```
export JAVA_HOME=$HOME/android-teste/jdk ANDROID_HOME=$HOME/android-teste/sdk \
  ANDROID_SDK_ROOT=$HOME/android-teste/sdk GRADLE_USER_HOME=$HOME/android-teste/gradle \
  ANDROID_USER_HOME=$HOME/android-teste/home
cd mobile && npx cap sync android && cd android
```
`node_modules` já existe. Ferramentas: `$ANDROID_HOME/build-tools/35.0.0/{apksigner,aapt2}`.
O `cap sync` não pode deixar mudança no git; confira com `git status --short`.

## Casos de teste
| # | Situação | Esperado |
|---|---|---|
| 1 | `./gradlew assembleDebug --no-daemon -q` sem variáveis | gera o APK de debug |
| 2 | `assembleRelease` sem variáveis | falha; a mensagem cita as 4 variáveis; não existe APK de release |
| 3 | `assembleRelease` com só 3 variáveis | falha citando a que falta |
| 4 | `assembleRelease` com as 4 (chave descartável) | gera `app/build/outputs/apk/release/app-release.apk` |
| 5 | `apksigner verify --print-certs` no APK do caso 4 | verifica; o certificado é o da chave descartável |
| 6 | `aapt2 dump badging` no APK do caso 4 | `versionName='0.1.0-beta'`, sem `application-debuggable` |
| 7 | saída dos casos 2 a 4 | não contém a senha usada no teste |

Chave descartável: `$JAVA_HOME/bin/keytool -genkeypair -keystore /tmp/spec001/t.jks -alias t -keyalg RSA -keysize 2048 -validity 30 -storepass teste-descartavel -keypass teste-descartavel -dname CN=teste`
Antes do caso 2, apague `app/build/outputs/apk/release/`.

Suíte do projeto, uma vez no fim, na raiz: `cd poc && ../.venv/bin/python -m pytest -q 2>&1 | tail -3`

## Commit
`App de celular: APK beta com assinatura fixa`
Termine a mensagem com a linha `Spec: docs/sdd/specs/001-android-assinatura-beta.md`.

## Relatório (formato do worker_done)
```
Feito: <1 linha>
Testes: <resultado dos casos 1 a 7, 1 linha cada> · pytest: <última linha>
Arquivos: <lista>
Commit: <hash>
Pendências: <nenhuma | lista curta>
```
