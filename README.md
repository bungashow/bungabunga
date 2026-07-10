# CallScout 📈

Mini bot di analisi azionaria che scansiona un universo di titoli alla ricerca
di segnali di potenziale "esplosione" e, quando ne trova, suggerisce una call
option da valutare. **Solo alert: non piazza mai ordini.**

## Come funziona

Per ogni ticker il bot combina tre famiglie di segnali in uno score 0–100:

| Famiglia | Peso | Cosa guarda |
|---|---|---|
| **Tecnica** | 45% | Spike di volume vs media 20gg, breakout sopra il massimo a 20gg, momentum a 5gg, RSI in zona 50–78, crossover MACD rialzista |
| **Flusso opzioni** | 35% | Volume call anomalo rispetto all'open interest (posizionamento fresco), rapporto call/put, strike "caldi" con volume > 2× OI |
| **News** | 20% | Sentiment delle headline Yahoo Finance (lessico finanziario) |

I ticker sopra la soglia di alert (default 55) vengono segnalati con una call
suggerita: scadenza ~45 giorni, strike ~5% out-of-the-money, con open interest
sufficiente per essere tradabile. Il report mostra mid, spread, costo per
contratto e breakeven.

## Installazione

```bash
pip install -r requirements.txt
```

Dati da Yahoo Finance via `yfinance` — gratis, nessuna API key (ritardo ~15 min).

## Uso

```bash
python -m callscout scan                          # scansiona la watchlist
python -m callscout scan --sector semiconductors  # scansiona un settore
python -m callscout scan --tickers NVDA,AMD,PLTR  # ticker a scelta
python -m callscout scan --min-score 30 -v        # filtra e mostra il log
python -m callscout scan --json                   # output JSON (per automazioni)
python -m callscout sectors                       # elenca i preset settoriali
```

## Configurazione

Tutto in [`config.yaml`](config.yaml):

- **`watchlist`** — i tuoi ticker, scansionati di default
- **`sectors`** — preset settoriali (semiconduttori, energia, biotech, difesa, ...):
  aggiungi settori o ticker liberamente
- **`signals`** — soglie dei segnali (rapporto di spike volume, DTE del flusso opzioni, ...)
- **`scoring`** — pesi delle famiglie e soglia di alert
- **`call_picker`** — DTE target, % OTM dello strike, open interest minimo

## Esempio di output

```
[ALERT] NVDA   score  62.3   spot 210.96
        technical  54.1 | options flow  66.4 | news  60.0
        - +8.3% in 5 days
        - fresh MACD bullish crossover
        - call/put volume ratio 2.3
        >> suggested call: NVDA260821C00225000  strike 225 exp 2026-08-21 (42 DTE)
           mid 5.90 (bid 5.85/ask 5.95, OI 20408)  ~$590/contract
           breakeven 230.90 (+9.5% from spot by expiry)
```

## ⚠️ Disclaimer

Questo è uno **screener**, non consulenza finanziaria. Nessun segnale prevede
il futuro: le opzioni possono scadere senza valore e la perdita massima è il
100% del premio. Valida i segnali in paper trading prima di rischiare denaro
reale.
