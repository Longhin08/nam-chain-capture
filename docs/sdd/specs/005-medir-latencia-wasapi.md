# SPEC 005: script que mede o atraso de ida e volta (WASAPI compartilhado, WASAPI exclusivo e ASIO)

Branch/worktree: app-android (a atual) · Modelo: opencode/deepseek-v4.1-flash-free
Rascunho: ainda não aprovada pelo dono. Não disparar worker antes disso.

## Regras (obrigatórias)
- Leia só o que está em Contexto. Não explore o repositório.
- Não acesse nada fora desta pasta do projeto (nem `/tmp`).
- Teste primeiro: escreva os testes, veja falhar, depois escreva o script.
- Edite com diffs pequenos; textos em português.
- 2 falhas seguidas no mesmo teste, ou spec ambígua: pare e use o `ask` do preâmbulo.
- Um commit no fim. **Sem push**, sem tag, sem release. Não gere APK.
- Os testes **não** abrem placa de áudio de verdade: só funções puras.

## Objetivo
Dizer, com número, qual atraso (tocar → ouvir) a entrada USB do M-VAVE Pocket Amp dá no
Windows em três modos: **WASAPI compartilhado**, **WASAPI exclusivo (modo evento)** e **ASIO**. O
resultado decide qual motor ao vivo vale a pena (ver conversa de 2026-12-14/15: C++ do NAM +
WASAPI). É só uma ferramenta de medição, não entra no app.

## Contexto (leia só isto)
- `poc/requirements-desktop.txt`: `sounddevice` já vem no empacotamento; no script, importe
  `sounddevice` **dentro** de `main()` (os testes não podem exigir a lib nem a placa).
- `poc/tests/helpers.py` e `poc/tests/conftest.py`: só para ver o estilo dos testes.
- API do `sounddevice` a usar: `sd.WasapiSettings(exclusive=True)`, `sd.AsioSettings`, `sd.Stream(...)`,
  `sd.query_devices()`, `sd.query_hostapis()`.
- Montagem física (o dono faz): o Pocket Amp é a entrada **e** a saída; ligar a saída de
  fone/line dele de volta à entrada (cabo), ou outra montagem que feche o laço. O script só
  toca um clique e grava; ele não sabe como o laço foi fechado.

## Mudança
Novo arquivo `poc/tools/latency_test.py` (criar a pasta `poc/tools/`, sem `__init__`
se os outros scripts do `poc/` não usam).

Funções puras (as testadas):
1. `make_click(sr, n_clicks=10, gap_s=0.5) -> np.ndarray`: mono float32; cada clique é 1
   amostra em 0,8 e o resto zero; `n_clicks` cliques espaçados por `gap_s`.
2. `estimate_delays(sent, recorded, sr) -> list[float]`: para cada clique enviado, o atraso em
   ms até o pico correspondente na gravação (janela de busca: de 0 a `gap_s`). Cliques sem
   pico acima de 0,05 são ignorados.
3. `summarize(delays_ms) -> dict`: `{"n", "min", "median", "max"}` em ms; levanta
   `ValueError` se a lista estiver vazia.
4. `MODE_LABELS = {"shared": "Padrão", "exclusive": "Rápido", "asio": "Mínimo (ASIO)"}` e `mode_label(mode) -> str`: devolve `"Padrão (shared)"`, `"Rápido (exclusive)"` ou `"Mínimo (ASIO) (asio)"`; modo desconhecido levanta `ValueError`. São os nomes do painel "Tocar ao vivo" (futura spec 006).

Parte com placa (não testada):
5. `run(mode, device, buffer, sr=48000)`: `mode` é `"shared"`, `"exclusive"` ou `"asio"`. Abre um
   `sd.Stream` full duplex: em `shared`/`exclusive` com `sd.WasapiSettings(exclusive=(mode == "exclusive"))`; em `asio` com o dispositivo da API ASIO (sem `extra_settings`), `blocksize`
   igual a `buffer` e `latency="low"`, toca `make_click` e grava ao mesmo tempo. Devolve
   `(sent, recorded)`.
6. `main()` com `argparse`: `--list` imprime os dispositivos dos hosts WASAPI e ASIO (host, índice, nome,
   canais, buffers mínimos reportados); `--device N`; `--buffers 64,128,256,480` (padrão);
   `--modes shared,exclusive,asio` (padrão; `asio` é pulado com a mensagem `sem driver ASIO instalado` se `sd.query_hostapis()` não listar ASIO). Para cada modo e buffer: roda, estima, imprime uma linha
   `mode_label(modo)  buffer  min / mediana / max (ms)`. Se `run` falhar (modo ou buffer recusado pelo
   driver), imprime `mode_label(modo)  buffer  recusado: <motivo>` e segue.
7. No fim, imprime a nota: "Compartilhado mede o que o PortAudio entrega; `IAudioClient3`
   (buffer pequeno no compartilhado) não é testado aqui. Veja a seção Limites da spec 005."
8. Imprime também o pico e o RMS da gravação de cada rodada, para o dono ver se o sinal que
   chega é o limpo (sem simulação do aparelho).

`poc/README.md`: uma linha na seção de ferramentas (ou a mais próxima), com o comando de uso.

## Limites (para quem for ler o resultado)
- **ASIO precisa de driver ASIO instalado.** O Pocket Amp, como USB genérico, provavelmente não tem. Para testar ASIO com ele, instale o FlexASIO ou o ASIO4ALL (o dono decide); o resultado vale para esse driver, não para o aparelho. O `--device` é por modo: o mesmo aparelho aparece com um índice por host.
- O PortAudio do `sounddevice` não usa `IAudioClient3`, então o "compartilhado" aqui mostra
  o atraso do compartilhado **padrão** do Windows, que é pior que o possível com
  `IAudioClient3`. Se o compartilhado vier alto e o exclusivo bom, a decisão é entre exclusivo
  e escrever o motor com `IAudioClient3` direto.
- O número é de ida e volta (saída + entrada) **com o laço físico**; inclui o USB do aparelho.
- Mede só o aparelho. Não inclui o tempo do NAM; some depois o tempo por bloco medido à parte.

## Casos de teste
| # | Onde | Esperado |
|---|---|---|
| 1 | `poc/tests/test_latency_test.py` | `make_click(48000)`: 10 picos de 0,8, espaçados 24000 amostras, `float32`, resto zero |
| 2 | idem | `estimate_delays` com a gravação = envio atrasado em 480 amostras (48 kHz): todos 10 ms (±0,05) |
| 3 | idem | gravação com ruído de 0,01 e atraso de 240 amostras: todos 5 ms (±0,05) |
| 4 | idem | gravação toda zero: lista vazia (nenhum erro) |
| 5 | idem | `summarize([5, 6, 7])` = min 5, mediana 6, max 7, n 3 |
| 6 | idem | `summarize([])` levanta `ValueError` |
| 7 | idem | importar o módulo **não** importa `sounddevice` (rodar com `sounddevice` ausente em `sys.modules` = `None`) |
| 8 | idem | `mode_label("shared")` = `"Padrão (shared)"`, `"exclusive"` = `"Rápido (exclusive)"`, `"asio"` = `"Mínimo (ASIO) (asio)"`; `mode_label("x")` levanta `ValueError` |
| 9 | suíte inteira: `cd poc && ../.venv/bin/python -m pytest -q 2>&1 \| tail -3` | tudo passa |

Conferência manual (o dono, depois, no Windows com o Pocket Amp ligado):
`python poc/tools/latency_test.py --list`, depois
`python poc/tools/latency_test.py --device N`. Guardar a saída em `docs/` numa nota.

## Commit
`Script que mede o atraso de ida e volta no WASAPI`
Termine a mensagem com a linha `Spec: docs/sdd/specs/005-medir-latencia-wasapi.md`.

## Relatório (formato do worker_done)
```
Feito: <1 linha>
Testes: <resultado dos casos 1 a 9, 1 linha cada>
Arquivos: <lista>
Commit: <hash>
Pendências: <nenhuma | lista curta>
```
