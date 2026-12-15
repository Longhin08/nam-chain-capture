# SPEC 009: `latency_test.py` mede com sinal próprio (correlação) e usa a taxa do dispositivo

Branch/worktree: app-android (a atual) · Modelo: opencode/deepseek-v4.1-flash-free
Rascunho: ainda não aprovada pelo dono. Não disparar worker antes disso.

## Regras (obrigatórias)
- Leia só o que está em Contexto. Não explore o repositório.
- Não acesse nada fora desta pasta do projeto (nem `/tmp`).
- Teste primeiro: escreva os testes, veja falhar, depois mude o script.
- Edite com diffs pequenos; textos em português.
- 2 falhas seguidas no mesmo teste, ou spec ambígua: pare e use o `ask` do preâmbulo.
- Um commit no fim. **Sem push**, sem tag, sem release.
- Os testes **não** abrem placa de áudio: só funções puras.

## Problema (medido no Windows do dono, `--device 21,17`, 2026-12-15)
1. **Os números do "Padrão" não valem nada.** Mediana de 155 a 198 ms, máximo de ~495 ms (a janela
   inteira de 500 ms), pico 0,17 a 0,55 e RMS 0,03 a 0,13 na gravação. Há sinal contínuo na entrada
   (ruído, realimentação ou o som do próprio aparelho no laço) e o detector atual
   (`argmax` da janela, limiar fixo 0,05) pega esse sinal e não o clique de 1 amostra.
2. **O "Rápido" (exclusivo) recusa tudo**: `Invalid sample rate [-9997]`. O exclusivo só aceita a taxa
   nativa do dispositivo, e o script fixa 48000 Hz.
3. ASIO: sem driver nesse PC (fora desta spec).

## Contexto (leia só isto)
- `poc/tools/latency_test.py`: `make_click`, `estimate_delays`, `summarize`, `run` (taxa `sr=48000`),
  `main` (laço que imprime pico/RMS e a linha de resultado).
- `poc/tests/test_latency_test.py`: testes atuais de `make_click`/`estimate_delays`. **Os casos 1 a 4
  da spec 005 mudam com esta spec**: reescreva-os para o comportamento novo (não os apague sem substituto).
- `scipy` já está no `requirements.txt`; use `scipy.signal.correlate` (ou FFT) se precisar. Importar
  `scipy.signal` no topo é ok (não é `sounddevice`).

## Mudança
1. `make_click(sr, n_clicks=10, gap_s=0.5, lead_s=0.5)` passa a gerar **rajadas** em vez de 1 amostra:
   cada rajada é um *chirp* linear de 1 a 8 kHz, 20 ms, amplitude de pico 0,8, com janela de Hann.
   Determinística (sem aleatório). A 1ª rajada começa em `lead_s` (silêncio antes, para medir o ruído);
   as demais a cada `gap_s`. `float32`, mono, com `lead_s + n_clicks * gap_s` segundos.
2. Função pura `noise_floor_rms(recorded, sr, lead_s=0.5) -> float`: RMS dos primeiros `lead_s` segundos
   (descartando os 50 ms iniciais, que podem ter transiente de abertura).
3. `estimate_delays(sent, recorded, sr, gap_s=0.5) -> list[tuple[float, float]]`: para cada rajada
   achada em `sent` (por energia acima de 0,05 agrupada), pega a janela de `recorded` de `pos` até
   `pos + gap`, correlaciona com a rajada enviada e devolve `(atraso_ms, confianca)`, onde
   `confianca = pico_da_correlação / (mediana_do_módulo_da_correlação + 1e-9)`.
   Só entram as rajadas com `confianca >= 8`. Gravação sem rajada (só ruído) → lista vazia.
4. `summarize(list[(atraso, confianca)])` passa a receber a lista nova e devolve também
   `"confianca_min"`. Continua levantando `ValueError` se vazia.
5. Função pura `pick_samplerate(mode, in_info, out_info, default=48000) -> int`:
   `shared` → `default`; `exclusive` → `int(in_info["default_samplerate"])`, **só se** for igual a
   `int(out_info["default_samplerate"])`, senão `ValueError("entrada e saída com taxas diferentes")`.
6. `run()` e `main()`: usar `pick_samplerate` com `sd.query_devices(...)` da entrada e da saída
   (mesma lógica de `in_dev`/`out_dev` da spec 008) e passar a taxa ao `make_click` e ao `sd.Stream`.
   Imprimir a taxa usada na linha do modo (ex.: `Rápido (exclusive)  128  44100 Hz  ...`).
7. `main()` imprime, por rodada: `ruído antes do 1º clique: RMS X` (em vez de só pico/RMS totais),
   e na linha de resultado: `min / mediana / max (ms)  confiança mín Y  n=N de 10`.
   Se `n` for menor que 5 de 10: acrescentar `(medida pouco confiável)`.
8. `poc/README.md`: uma frase dizendo que, se o "ruído antes do 1º clique" for alto, o laço está
   com realimentação ou o aparelho está tocando som próprio (abaixar o ganho/desativar o efeito).

## Casos de teste (`poc/tests/test_latency_test.py`)
| # | Esperado |
|---|---|
| 1 | `make_click(48000)`: `float32`, duração `0,5 + 10*0,5` s, pico ≤ 0,8, 10 rajadas começando em 0,5 s e a cada 0,5 s, silêncio antes de 0,5 s; chamar duas vezes dá o mesmo resultado |
| 2 | gravação = envio atrasado 480 amostras (10 ms) **mais** ruído branco com RMS 0,1: todos os 10 atrasos = 10 ms ±0,1 |
| 3 | gravação = envio atrasado 240 amostras (5 ms) **mais** tom de 60 Hz com amplitude 0,3: todos 5 ms ±0,1 |
| 4 | gravação só de ruído branco (RMS 0,1), sem rajada: lista vazia, sem erro |
| 5 | `noise_floor_rms`: gravação com 0,02 de RMS nos primeiros 0,5 s e rajadas depois → ≈ 0,02 (±10%) |
| 6 | `pick_samplerate("shared", a, b) == 48000`; `("exclusive", {"default_samplerate": 44100.0}, {"default_samplerate": 44100.0}) == 44100`; taxas diferentes → `ValueError` |
| 7 | o módulo continua importando sem `sounddevice` (caso 7 da spec 005) |
| 8 | suíte inteira: `cd poc && ../.venv/bin/python -m pytest -q 2>&1 \| tail -3` — tudo passa |

Conferência manual (o dono, no Windows): `python latency_test.py --device 21,17`; esperado:
o exclusivo deixa de recusar, e o "ruído antes do 1º clique" e a "confiança" aparecem.

## Commit
`latency_test: rajadas com correlação e taxa do dispositivo`
Termine a mensagem com a linha `Spec: docs/sdd/specs/009-medicao-robusta-ao-ruido-e-taxa.md`.

## Relatório (formato do worker_done)
```
Feito: <1 linha>
Testes: <resultado dos casos 1 a 8, 1 linha cada>
Arquivos: <lista>
Commit: <hash>
Pendências: <nenhuma | lista curta>
```
