# ARA 826 · Teatro

![demo](assets/demo.gif)

<img src="assets/logo.svg" width="96" alt="Logo do ARA 826: arco do proscênio, cortina e máscara">

> **Dramaturgia, direção e produção de peças** — da plateia, sem sair da máquina.

O ARA 826 é o palco italiano local da companhia: lê o texto teatral,
mapeia atos, cenas, rubricas e falas, mostra quem entra e quem sai em
cada cena, estima o tempo de palco, numera as cues de luz e som, monta
o cronograma de ensaios a partir da estreia e exporta a ficha de
produção. Python só com stdlib, **zero dependências**, 100% local e
privado: o texto da peça nunca sai desta máquina.

![O palco italiano: cortina vermelha, refletores, os três atores e a ribalta](assets/print.png)

## O que ele faz

- **Parser de texto teatral** — formato simples e legível:
  `ATO I`, `CENA 1 - título`, `[rubrica]`, `[LUZ: ...]`, `[SOM: ...]`
  e `NOME: fala` (linhas seguintes continuam a fala). Veja
  `exemplo/peca.txt`.
- **Mapa de entradas e saídas** — presença de cada personagem por cena
  e os eventos de entrada/saída entre cenas vizinhas, para a direção
  marcar bloqueios sem reler a peça inteira.
- **Tempo estimado de cena** — falas a 130 palavras/minuto + 4 s por
  rubrica (pausa de ação) + 20 s de transição por cena.
- **Cues de luz e som** — rubricas `[LUZ: ...]` e `[SOM: ...]` viram
  cues numeradas `LX1, LX2…` e `SQ1, SQ2…`, com ato e cena.
- **Cronograma de ensaios** — montagem regressiva a partir da estreia:
  leitura de mesa, marcação, ensaio de cenas, corridos, técnico e
  gerais, com data e dia da semana.
- **Ficha de produção exportável** — elenco por volume de texto, cues,
  cenas e cronograma em texto ou JSON.

## Demonstração (valores conferidos)

`./bin/ara826 demo` é determinística e offline, com a peça embutida
*A Última Sessão* (a mesma de `exemplo/peca.txt`):

```
Peça demo: A Última Sessão · 2 atos · 4 cenas · 13 falas · 105 palavras · 9 rubricas
Duração estimada: 2min44s (falas a 130 palavras/min + pausas de rubrica + transições)

Elenco (por volume de texto):
  Marina: 5 falas, 39 palavras, 4 cena(s)
  Lia: 4 falas, 34 palavras, 3 cena(s)
  Teo: 4 falas, 32 palavras, 4 cena(s)

Presença por cena:
  Ato I · Cena 1 — A bilheteria: Marina, Teo
  Ato I · Cena 2 — A sala de espera: Lia, Marina, Teo
  Ato II · Cena 1 — O palco vazio: Lia, Marina, Teo
  Ato II · Cena 2 — A partida encenada: Lia, Marina, Teo

Cues:
  LX1 (ato I, cena 1): meia-luz âmbar sobre a bilheteria
  SQ1 (ato I, cena 1): sino da estação, ao longe
  LX2 (ato I, cena 2): luz fria de janela, fim de tarde
  LX3 (ato II, cena 1): um único foco central, poeira no feixe
  SQ2 (ato II, cena 1): piano desafinado, três notas
  LX4 (ato II, cena 2): amanhecer dourado tomando o palco
  SQ3 (ato II, cena 2): apito de trem, agora perto
```

Para a estreia demo de **2026-12-20**, o cronograma tem 11 sessões:
começa na leitura de mesa de **2026-11-15** (domingo), passa por
marcação, ensaio técnico em 2026-12-10 e dois gerais (17 e 19/12) até
a estreia.

![Presença de personagens por cena, gerada pelo próprio código](assets/grafico.svg)

O `assets/grafico.svg` acima é a matriz de presença da peça demo —
ponto dourado onde o personagem está em cena — gerado por
`./bin/ara826 grafico`, byte a byte estável (o CI confere com `diff`).

## Como rodar

Requer Python 3.10+ (sem `pip install`, só stdlib).

```sh
./bin/ara826 demo                              # demonstração determinística
./bin/ara826 demo --json                       # a mesma demo em JSON
./bin/ara826 analisar exemplo/peca.txt
./bin/ara826 analisar - < minha-peca.txt
./bin/ara826 ensaios --estreia 2026-12-20
./bin/ara826 ficha exemplo/peca.txt --estreia 2026-12-20
./bin/ara826 grafico > assets/grafico.svg
./bin/ara826 serve                             # http://127.0.0.1:8260/
```

## Interface web — o palco italiano

`./bin/ara826 serve` sobe **só em `127.0.0.1:8260`** o palco visto da
plateia: arco do proscênio dourado, bandô e cortina vermelha com
pregas nas coxias, feixes de refletor (dá para apagar e acender),
tábuas do palco, ribalta de lâmpadas na boca de cena e os atores
entrando conforme a cena escolhida, com a cue da cena anunciada no
cenário. Embaixo, no fosso da orquestra, fica a mesa de direção:
botões de cena, análise do texto, cronograma e ficha. HTML/CSS/JS
inline, sem CDN e sem fonte externa.

## API JSON (local)

| Rota | O que faz |
| --- | --- |
| `GET /api/health` | `{ ok: true, agente: "ARA 826 Teatro", porta: 8260 }` |
| `GET /api/demo` | a demonstração completa em JSON |
| `POST /api/analisar` | `{ "texto": "..." }` → atos, cenas, elenco, presença, cues, tempos |
| `GET /api/ensaios?estreia=2026-12-20` | cronograma regressivo de ensaios |
| `POST /api/ficha` | `{ "texto": "...", "estreia": "2026-12-20" }` → ficha + texto formatado |

Erros de domínio voltam `400` com `{ ok: false, erro: "..." }`; rota
desconhecida, `404`.

## Testes

```sh
python3 -m unittest discover -s tests -v   # ou: make test
make check                                  # testes + grafico byte a byte + demo
```

15 testes cobrindo o parser (estrutura, elenco, presença,
entradas/saídas com reentrada, cues, tempos, fala continuada, erros),
cronograma e ficha, demo/grafico determinísticos e o servidor
(health, analisar, ensaios, 400/404) em porta efêmera. O CI
(`.github/workflows/ci.yml`, ubuntu-24.04, Python 3.12) roda testes,
demo e o `diff` do gráfico.

## Privacidade

Local e privado por construção: servidor só em `127.0.0.1`, nenhuma
chamada de rede, nenhuma dependência externa, nenhum dado gravado sem
você pedir. A peça em ensaio fica entre você e a ribalta.

## Licença

MIT © 2026 allyxzs — veja [LICENSE](LICENSE).
