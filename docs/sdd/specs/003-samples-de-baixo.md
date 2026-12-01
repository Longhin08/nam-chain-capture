# SPEC 003: três áudios de teste de baixo (PC e Android)

Branch/worktree: app-android (a atual) · Modelo: opencode/deepseek-v4.1-flash-free

## Regras (obrigatórias)
- Leia só o que está em Contexto. Não explore o repositório.
- Não acesse nada fora desta pasta do projeto (nem `/tmp`).
- Teste primeiro: escreva os testes, veja falhar, depois mude o resto.
- Edite com diffs pequenos; textos em português.
- 2 falhas seguidas no mesmo teste, ou spec ambígua: pare e use o `ask` do preâmbulo.
- Um commit no fim. **Sem push**, sem tag, sem release. Não gere APK.
- Não commite nada de `.samples-work/`.

## Objetivo
Três gravações de baixo feitas pelo autor do projeto passam a ser áudios de teste da prévia,
com os nomes "Baixo 1", "Baixo 2" e "Baixo 3", no app de computador e no de Android.
O áudio padrão continua sendo o de guitarra de hoje.

## Contexto (leia só isto)
- Entrada: `.samples-work/baixo-1.wav`, `-2`, `-3` (mono, 48 kHz, float 32 bits).
- `poc/packaging/make_demo_dis.py`: funções `trim_silence` e `best_window` (reuse, importando).
- `poc/tests/test_server.py`: `test_preview_uses_only_builtin_test_audio` (hoje espera 3 embutidos).
- `poc/tests/test_mobile.py`: só o começo (imports).
- `mobile/www/index.html`: o `<select id="di">`.
- `poc/app/static/index.html`: botão `id="play-di"` ("Ouvir guitarra crua").
- `README.md`: seção "Licença", item "DIs de exemplo". `poc/README.md`: linha "Ouvir cadeia".
- `grep -rn "guitarra crua" poc/app/static` para achar outros textos do botão.

## Mudança
1. **PC** `poc/app/assets/di/Baixo 1.wav`, `Baixo 2.wav`, `Baixo 3.wav`: a gravação **inteira**,
   mono, 48 kHz, PCM 16 bits. **Sem** mudar o volume, sem normalizar, cortar, EQ ou fade.
   Só limite as amostras a [-1, 1] antes de converter (há pouquíssimas acima de 1).
2. **Android** `mobile/www/di/baixo-1.wav`, `baixo-2.wav`, `baixo-3.wav`: trecho de **8,0 s**
   (`best_window(trim_silence(x), 8)`), mesmo formato, volume original (mesmo limite), só com
   fades de 10 ms nas pontas.
3. O script de conversão é descartável: fica em `.samples-work/`.
4. `mobile/www/index.html`: três `<option>` "Baixo 1/2/3" depois das três que já existem.
5. `poc/app/static`: o texto "Ouvir guitarra crua" vira "Ouvir sem efeitos" (também onde o
   script restaura o texto do botão, se houver).
6. `README.md`: no item dos DIs, deixar claro que o texto sobre Freesound/CC0 vale para os três
   de **guitarra**, e acrescentar: "Baixo 1, 2 e 3 são gravações do autor do projeto."
   **Não** declare licença para os de baixo.
7. `poc/README.md`: a linha "Ouvir cadeia" deixa de dizer que são só três gravações de guitarra em CC0.
8. Esta spec entra no commit.

## Casos de teste
| # | Onde | Esperado |
|---|---|---|
| 1 | `test_server.py` | 6 embutidos; "Baixo 1.wav", "Baixo 2.wav", "Baixo 3.wav" entre eles; cada um responde 200 em `/api/di-clip`; padrão inalterado |
| 2 | `test_mobile.py` (novo teste) | toda `<option>` do `#di` aponta para um arquivo que existe, WAV mono 48 kHz 16 bits; há 6 opções |
| 3 | `test_mobile.py` (novo teste) | os três `baixo-N.wav` do Android têm 8,0 s |
| 4 | conferência manual (script) | duração de cada WAV do PC difere da entrada em menos de 0,01 s |
| 5 | conferência manual (script) | no PC, diferença máxima para a entrada limitada a [-1, 1] ≤ 2/32767 (volume intacto) |
| 6 | suíte inteira: `cd poc && ../.venv/bin/python -m pytest -q 2>&1 \| tail -3` | tudo passa |

## Commit
`Áudios de teste de baixo no PC e no Android`
Termine a mensagem com a linha `Spec: docs/sdd/specs/003-samples-de-baixo.md`.

## Relatório (formato do worker_done)
```
Feito: <1 linha>
Testes: <resultado dos casos 1 a 6, 1 linha cada>
Arquivos: <lista>
Commit: <hash>
Pendências: <nenhuma | lista curta>
```
