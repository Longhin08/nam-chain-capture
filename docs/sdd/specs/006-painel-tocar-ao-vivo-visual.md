# SPEC 006-a: painel "Tocar ao vivo" no app de computador (só a tela, sem som)

Branch/worktree: app-android (a atual) · Modelo: opencode/deepseek-v4.1-flash-free
Rascunho: ainda não aprovada pelo dono. Não disparar worker antes disso.

## Regras (obrigatórias)
- Leia só o que está em Contexto. Não explore o repositório.
- Não acesse nada fora desta pasta do projeto (nem `/tmp`).
- Teste primeiro: escreva o teste, veja falhar, depois mude o resto.
- Edite com diffs pequenos; textos em português.
- 2 falhas seguidas no mesmo teste, ou spec ambígua: pare e use o `ask` do preâmbulo.
- Um commit no fim. **Sem push**, sem tag, sem release. Não gere APK.
- **Não** abra placa de áudio, não importe `sounddevice`, não crie rota nova no servidor.

## Objetivo
O dono quer **ver** no app de computador onde se escolhe o tipo de entrada de áudio. Esta spec
só põe a tela no app: a escolha de modo, buffer e o botão funcionam na tela, mas **não tocam
som** (o motor ao vivo é a spec 006-b, depois da medição do atraso). Tudo que for número de
atraso na tela é **exemplo** e deve estar marcado como tal.

## Contexto (leia só isto)
- `poc/app/static/index.html` linhas 49-72: o `<section class="panel">` "Ouvir antes de treinar"
  dentro de `<div class="panels">`. O painel novo entra **logo depois dele**, como outro `<section class="panel">`.
- `poc/app/static/style.css` linhas 387-397: `.panels`, `.panel`, `.row`, `.field`, `.note`
  (reuse; só acrescente o que faltar, no fim do arquivo, em bloco com comentário `/* ---------- tocar ao vivo ---------- */`).
- `poc/app/static/app.js`: `const $ = ...` (linha 3), `function setupPreview()` (linha 1015)
  e a chamada `setupPreview();` (linha 1300). Crie `function setupLive()` ao lado e chame-a logo depois de `setupPreview();`.
- `poc/tests/test_server.py` linha 135: `test_static_ui_is_served` (estilo do teste).

## Mudança
1. **`index.html`**: painel `<section class="panel" aria-labelledby="live-title">`, título
   `<h2 id="live-title">Tocar ao vivo</h2>`, com:
   - `<select id="live-in">` "Entrada" e `<select id="live-out">` "Saída", cada um com uma opção fixa de exemplo: "Pocket Amp (USB)" e "Alto-falantes" (a lista de verdade vem na 006-b).
   - Três botões de modo dentro de `<div class="modes" id="live-modes">`, cada um `<button type="button" class="mode" data-mode="shared|exclusive|asio" aria-pressed="...">` com o nome em `<b>` e uma linha em `<small>`:
     `Padrão` ("Convive com os outros sons"), `Rápido` ("O app toma a placa só para ele"), `Mínimo (ASIO)` ("Precisa de driver ASIO").
     Padrão começa com `aria-pressed="true"`. O botão ASIO começa `disabled`, com `<small>` "Sem driver ASIO instalado".
   - `<p class="note" id="live-hint">` com a dica do modo escolhido.
   - `<select id="live-buffer">` "Buffer" com 64, 128 (selecionado), 256 e 480 "amostras".
   - `<b id="live-latency">` "Atraso estimado": texto `~N ms (exemplo)`.
   - `<button type="button" id="live-toggle" class="primary">Ligar</button>` e `<span class="note" id="live-state">Desligado</span>`.
   - Dois medidores simples (`<div class="meter"><i></i></div>`) "Entrada" e "Saída", parados em 0%.
   - `<p class="note">Tela de demonstração: ainda não toca som. Os atrasos são exemplos, não medidas.</p>`
2. **`app.js` `setupLive()`**:
   - Clicar num modo (que não esteja `disabled`) troca o `aria-pressed` e atualiza `#live-hint` e `#live-latency`.
   - Dicas: shared "Padrão: atraso maior, mas o som do computador continua funcionando."; exclusive "Rápido: atraso menor. Outros programas ficam sem som enquanto estiver ligado."; asio "Mínimo: o menor atraso. Precisa de driver ASIO."
   - Atraso de exemplo: `base[modo] + buffer / 48 * fator`, com base `{shared: 10, exclusive: 3, asio: 2}` e fator `1.5` no shared e `2` nos outros; arredondado. Mudar o buffer recalcula.
   - `#live-toggle` alterna o texto "Ligar"/"Desligar" e `#live-state` "Desligado"/"Ligado (demonstração)". Não faz mais nada.
3. **`style.css`**: `.modes` (3 colunas), `.mode` (borda, `aria-pressed="true"` com a cor `--accent`, `:disabled` com opacidade), `.meter` (barra de 8 px). Só variáveis de cor que já existem.

## Casos de teste
| # | Onde | Esperado |
|---|---|---|
| 1 | `poc/tests/test_server.py` (novo teste) | `GET /` contém `id="live-title"`, `id="live-modes"`, `id="live-buffer"`, `id="live-toggle"`; e os três nomes `Padrão`, `Rápido`, `Mínimo (ASIO)` |
| 2 | idem | em `GET /`, o botão `data-mode="asio"` tem `disabled`; o `data-mode="shared"` tem `aria-pressed="true"` |
| 3 | idem | `GET /app.js` contém `function setupLive` e **não** contém `sounddevice` |
| 4 | idem | `GET /` contém o aviso "ainda não toca som" |
| 5 | suíte inteira: `cd poc && ../.venv/bin/python -m pytest -q 2>&1 \| tail -3` | tudo passa |

Conferência manual (o dono): abrir o app (`cd poc && ../.venv/bin/python desktop_main.py`), ver o painel
ao lado de "Ouvir antes de treinar", clicar nos modos e no buffer.

## Commit
`Painel Tocar ao vivo no app (só a tela, sem som)`
Termine a mensagem com a linha `Spec: docs/sdd/specs/006-painel-tocar-ao-vivo-visual.md`.

## Relatório (formato do worker_done)
```
Feito: <1 linha>
Testes: <resultado dos casos 1 a 5, 1 linha cada>
Arquivos: <lista>
Commit: <hash>
Pendências: <nenhuma | lista curta>
```
