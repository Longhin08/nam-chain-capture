# SPEC 008: `latency_test.py` aceita entrada e saída em dispositivos separados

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

## Problema (medido no Windows do dono, 2026-12-15)
No WASAPI o Pocket Amp aparece como **dois** dispositivos: saída `[17] Speakers (2- USB-Audio)`
(0 in / 2 out) e entrada `[21] Microphone (2- USB-Audio)` (2 in / 0 out). O script passa **um**
índice e `channels=1` ao `sd.Stream`; o lado sem canais falha com
`Invalid number of channels [PaErrorCode -9998]`. Todas as combinações foram recusadas. Não há host ASIO nesse PC.

## Contexto (leia só isto)
- `poc/tools/latency_test.py`: `run()` (linhas ~94-135), `_asio_device()` (~63), `main()` com
  `--device` (~168) e `_list_devices()` (~138); funções puras no topo.
- `poc/tests/test_latency_test.py`: o estilo dos testes e o caso de "importar sem `sounddevice`".
- API do `sounddevice`: `sd.Stream(device=(entrada, saída), channels=(n_in, n_out), ...)` aceita
  um par; `sd.query_devices(i)` devolve `max_input_channels` e `max_output_channels`.

## Mudança
1. Função pura `parse_device(text) -> int | tuple[int, int] | None`: `None` ou `""` → `None`;
   `"17"` → `17`; `"21,17"` → `(21, 17)` (entrada, saída); qualquer outra coisa (letras, 3 números, vazio entre vírgulas) → `ValueError("--device: use N ou ENTRADA,SAÍDA")`.
2. Função pura `channels_for(in_info, out_info) -> tuple[int, int]`: `(min(2, in_info["max_input_channels"]), min(2, out_info["max_output_channels"]))`;
   se algum der 0, `ValueError("dispositivo sem canais de entrada" | "...de saída")`.
   Quando for um índice só, `in_info` e `out_info` são o mesmo dispositivo.
3. `main()`: `--device` passa por `parse_device` (erro vira mensagem e saída com código 2).
4. `run()`:
   - Com par `(i, o)`: `device=(i, o)` e `channels=channels_for(query_devices(i), query_devices(o))`.
     Com índice único: igual a hoje, mas com `channels_for` do mesmo dispositivo (em vez de `channels=1` fixo).
   - O clique toca no **canal 0** da saída; grava o **canal 0** da entrada (os demais canais ficam zerados / ignorados).
   - `WasapiSettings` (compartilhado e exclusivo) com `auto_convert=True` no compartilhado.
   - ASIO: continua só com índice único (um par é recusado com `recusado: ASIO usa um dispositivo só`).
5. `--list`: no fim, uma linha de dica: "Aparelho USB aparece em dois dispositivos (entrada e saída): use `--device ENTRADA,SAÍDA`."
6. `poc/README.md`: onde a linha do script cita `--device N`, acrescentar `ou --device ENTRADA,SAÍDA`.

## Casos de teste (`poc/tests/test_latency_test.py`)
| # | Esperado |
|---|---|
| 1 | `parse_device("21,17") == (21, 17)` e `parse_device("17") == 17`; `parse_device(None) is None` |
| 2 | `parse_device("a,b")`, `parse_device("1,2,3")` e `parse_device("1,")` levantam `ValueError` |
| 3 | `channels_for({"max_input_channels": 2, "max_output_channels": 0}, {"max_input_channels": 0, "max_output_channels": 2}) == (2, 2)` |
| 4 | idem com entrada de 1 canal e saída de 8 → `(1, 2)` |
| 5 | entrada com 0 canais de entrada → `ValueError` com "entrada"; saída com 0 → `ValueError` com "saída" |
| 6 | o módulo continua importando sem `sounddevice` (caso 7 da spec 005 segue passando) |
| 7 | suíte inteira: `cd poc && ../.venv/bin/python -m pytest -q 2>&1 \| tail -3` — tudo passa |

Conferência manual (o dono, no Windows): `python latency_test.py --device 21,17`
(entrada `[21]`, saída `[17]`, os índices da conversa de 2026-12-15; confirmar com `--list`).

## Commit
`latency_test: entrada e saída em dispositivos separados`
Termine a mensagem com a linha `Spec: docs/sdd/specs/008-medicao-entrada-e-saida-separadas.md`.

## Relatório (formato do worker_done)
```
Feito: <1 linha>
Testes: <resultado dos casos 1 a 7, 1 linha cada>
Arquivos: <lista>
Commit: <hash>
Pendências: <nenhuma | lista curta>
```
