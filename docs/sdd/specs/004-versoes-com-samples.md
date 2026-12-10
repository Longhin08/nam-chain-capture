# SPEC 004: subir as versões para publicar os samples de baixo

Branch/worktree: app-android (a atual) · Modelo: opencode/deepseek-v4.1-flash-free

## Regras (obrigatórias)
- Leia só o que está em Contexto. Não explore o repositório.
- Não acesse nada fora desta pasta do projeto (nem `/tmp`). Não leia nem crie chave de assinatura.
- Um commit no fim. **Sem push**, sem tag, sem release, sem merge. Não gere APK.
- 2 falhas seguidas, ou spec ambígua: pare e use o `ask` do preâmbulo.

## Objetivo
App de computador passa a `0.1.8`; app Android passa a `0.1.1-beta` com `versionCode 2`
(para atualizar o beta já instalado).

## Contexto (leia só isto)
- `poc/app/version.py`
- `mobile/android/app/build.gradle`: linhas 15 a 25
- `mobile/README.md`: só se citar `0.1.0-beta` (`grep -n "0.1.0" mobile/README.md`)

## Mudança
1. `poc/app/version.py`: `VERSION = "0.1.8"`.
2. `build.gradle`: `versionCode 2`, `versionName "0.1.1-beta"`.
3. Se o `mobile/README.md` citar `0.1.0-beta`, atualize. Nada mais.
4. Esta spec entra no commit.

## Verificação (não há lógica nova, então não há teste novo)
| # | Comando | Esperado |
|---|---|---|
| 1 | `cd poc && ../.venv/bin/python -c "from app.version import VERSION; print(VERSION)"` | `0.1.8` |
| 2 | `grep -nE "version(Code\|Name)" mobile/android/app/build.gradle` | 2 e `0.1.1-beta` |
| 3 | `cd poc && ../.venv/bin/python -m pytest -q 2>&1 \| tail -1` | tudo passa |

## Commit
`Versões 0.1.8 (computador) e 0.1.1-beta (Android)`
Termine a mensagem com a linha `Spec: docs/sdd/specs/004-versoes-com-samples.md`.

## Relatório (formato do worker_done)
```
Feito: <1 linha>
Testes: <resultado dos 3, 1 linha cada>
Commit: <hash>
Pendências: <nenhuma | lista curta>
```
