# SPEC 007: o painel "Tocar ao vivo" lista as entradas e saídas de áudio de verdade

Branch/worktree: app-android (a atual) · Modelo: opencode/deepseek-v4.1-flash-free
Rascunho: ainda não aprovada pelo dono. Não disparar worker antes disso.

## Regras (obrigatórias)
- Leia só o que está em Contexto. Não explore o repositório.
- Não acesse nada fora desta pasta do projeto (nem `/tmp`).
- Teste primeiro: escreva os testes, veja falhar, depois mude o resto.
- Edite com diffs pequenos; textos em português.
- 2 falhas seguidas no mesmo teste, ou spec ambígua: pare e use o `ask` do preâmbulo.
- Um commit no fim. **Sem push**, sem tag, sem release. Não gere APK.
- **Só listar** dispositivos. Não abra stream, não toque nem grave nada. Os testes não usam
  placa de áudio de verdade (use um `sounddevice` falso).

## Objetivo
Hoje o painel (spec 006-a) tem "Pocket Amp (USB)" e "Alto-falantes" fixos. O app deve
perguntar ao computador quais entradas e saídas existem e mostrar essas, e só habilitar os
modos que o computador suporta.

## Contexto (leia só isto)
- `poc/app/server.py`: rotas simples como `@app.get("/api/di-clip")` (linha ~358) e
  `@app.post("/api/ping")` (~425); `from typing import ...` e `import sys` já existem no topo.
- `poc/app/static/index.html`: o painel `aria-labelledby="live-title"`, com `<select id="live-in">`
  e `<select id="live-out">` e os botões `.mode` `data-mode="shared|exclusive|asio"` (o ASIO nasce `disabled`).
- `poc/app/static/app.js`: `function setupLive()` (criada na spec 006-a), `const $ = ...` (linha 3),
  `DI_KEY` e o uso de `localStorage` em `setupPreview()` (como exemplo de guardar a escolha), e `api(...)` (helper de chamadas).
- `poc/tests/test_server.py`: `client = TestClient(...)` e o estilo dos testes (`monkeypatch`).
- `sounddevice` (já vem no empacotamento do app): `sd.query_devices()` devolve dicts com
  `name`, `hostapi`, `max_input_channels`, `max_output_channels`; `sd.query_hostapis()` devolve dicts com `name`.

## Mudança
1. **`server.py`**: `_audio_devices() -> dict` e `@app.get("/api/audio-devices")` que devolve JSON:
   ```
   {"available": bool,
    "inputs":  [{"name": str}, ...],
    "outputs": [{"name": str}, ...],
    "modes":   {"shared": bool, "exclusive": bool, "asio": bool}}
   ```
   - `import sounddevice` **dentro** da função, em `try/except Exception`. Se falhar, ou se `query_*` falhar:
     `{"available": false, "inputs": [], "outputs": [], "modes": {todos false}}` (resposta 200, nunca 500).
   - `modes.shared` e `modes.exclusive` = há um host API cujo nome contém `WASAPI` (sem diferenciar maiúsculas).
     `modes.asio` = há um host cujo nome contém `ASIO`.
   - Dispositivos: se existir host WASAPI ou ASIO, só os desses hosts; senão, todos (ex.: Linux, ALSA).
     `inputs` = `max_input_channels > 0`; `outputs` = `max_output_channels > 0`. **Sem repetir o nome**
     (o mesmo aparelho aparece uma vez por host), na ordem em que aparecem.
2. **`index.html`**: tirar as opções fixas de `#live-in` e `#live-out`; cada um começa com uma
   única `<option value="">Procurando…</option>`.
3. **`app.js`** em `setupLive()`: chamar `api("/api/audio-devices")` ao abrir.
   - Preencher `#live-in` e `#live-out` com os nomes (`value` = nome). Lista vazia: uma opção
     desabilitada "Nenhuma entrada encontrada" / "Nenhuma saída encontrada".
   - Guardar a escolha de cada um em `localStorage` (chaves `live-in` e `live-out`) e, ao abrir,
     selecionar a guardada se ainda existir na lista.
   - Habilitar/desabilitar os botões `.mode` conforme `modes`. A `<small>` do botão desabilitado
     vira: ASIO "Sem driver ASIO instalado"; Padrão e Rápido "Só no Windows". Se o modo escolhido
     ficar desabilitado, escolher o primeiro habilitado; se nenhum, nenhum fica pressionado e a
     dica diz "Nenhum modo de baixa latência neste computador."
   - Se a chamada falhar ou `available` for false: uma `.note` "Não consegui listar os dispositivos de áudio." no painel; o resto da tela não quebra.

## Casos de teste (em `poc/tests/test_server.py`, com `sounddevice` falso via `monkeypatch.setitem(sys.modules, "sounddevice", <objeto>)`)
| # | Esperado |
|---|---|
| 1 | Falso com hosts `Windows WASAPI` e `ASIO4ALL`, aparelho "Pocket Amp" em ambos e "Microfone" só no WASAPI: `GET /api/audio-devices` → `inputs` = ["Pocket Amp", "Microfone"] (sem repetir), `modes` todos true |
| 2 | Sem host ASIO: `modes.asio` false; `shared` e `exclusive` true |
| 3 | Aparelho só de saída (0 canais de entrada) não aparece em `inputs` e aparece em `outputs` |
| 4 | Só host `ALSA`: todos os dispositivos listados; `shared` e `exclusive` false; `asio` false |
| 5 | `sys.modules["sounddevice"] = None` (import falha): 200, `available` false, listas vazias, modos false |
| 6 | `query_devices` levantando exceção: 200, `available` false |
| 7 | `GET /` não contém "Pocket Amp (USB)"; `GET /app.js` contém `/api/audio-devices` e **não** contém `sounddevice` |
| 8 | suíte inteira: `cd poc && ../.venv/bin/python -m pytest -q 2>&1 \| tail -3` — tudo passa |

Conferência manual (o dono): abrir o app (`cd poc && ../.venv/bin/python desktop_main.py`) e ver
as entradas e saídas reais do computador nas listas do painel.

## Commit
`Painel Tocar ao vivo lista os dispositivos de áudio de verdade`
Termine a mensagem com a linha `Spec: docs/sdd/specs/007-lista-dispositivos-de-audio.md`.

## Relatório (formato do worker_done)
```
Feito: <1 linha>
Testes: <resultado dos casos 1 a 8, 1 linha cada>
Arquivos: <lista>
Commit: <hash>
Pendências: <nenhuma | lista curta>
```
