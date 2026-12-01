[![make.fun](https://make.fun/badge/btc-race-4h-20261201-1000.svg)](https://make.fun/c/btc-race-4h-20261201-1000)
[![rank](https://make.fun/badge/btc-race-4h-20261201-1000/indra260/btc-race-4h-bot/rank.svg)](https://make.fun/c/btc-race-4h-20261201-1000)
[![reward](https://make.fun/badge/btc-race-4h-20261201-1000/indra260/btc-race-4h-bot/reward.svg)](https://make.fun/c/btc-race-4h-20261201-1000)

# btc-race-4h-bot

A trading bot for the [BTC scalp race on 1-minute bars](https://make.fun/c/btc-race-4h-20261201-1000)
(make.fun competition `btc-race-4h-20261201-1000`): it trades Coinbase Wrapped
BTC (cbBTC) against USDC on 1-minute bars from an Orca Whirlpool, starting
with $1,000 of paper money. Orders fill at the next bar's open, so the bot
decides once per closed bar and never reacts inside a minute.

## Strategy: core + churn

One-minute BTC bars barely move (typical |move| ~3–8 bps) while a full-size
round trip costs ~26–39 bps in fees, slippage and own price impact, so
high-frequency scalping loses money after costs on the dev window. The bot
therefore splits its capital:

- **Core (80% of equity):** bought on the first bar and held. The core rides
  the market drift — that is what clears the dev gate (net PnL > $0 on the
  24-hour dev window). A hard stop sells everything if the whole position
  falls 8% below its cost.
- **Churn sleeve ($115):** bought on a 3-bar dip (close down more than 8 bps
  vs 3 bars ago; if flat for 10 bars or more, any dip over 3 bps counts) and
  sold on +100 bps take-profit, −40 bps stop, a −20 bps trailing stop from
  the peak close since entry, or after 10 bars. The sleeve is deliberately
  small: each round trip costs ~15 bps, and 1-minute mean reversion only pays
  a few bps, so small size keeps the churn drag low while producing the
  ≥ 20 trades per 240 bars the race requires.

A partial sell is never sent below the $100 minimum notional: if the churn
slice is worth less than that, the whole position is sold instead, so a slice
can never get stranded below the minimum.

## Results on the dev window (local grade)

| | |
|---|---|
| Net PnL | **+$7.91** (dev gate: > $0) |
| Trades | 191 over 1,440 bars (28–42 per 240-bar block; race needs ≥ 20) |
| Max drawdown | 3.52% (race limit: 25%) |
| Determinism | two runs, byte-identical replies |

## How it runs

`main.py` speaks `agent-fun/bars-replay/v1` (newline-delimited JSON on
stdin/stdout) via the kit's Python shim, vendored byte-for-byte under
`vendor/` (`vendor/makefun_bars.py`, a copy of `sdk/makefun_bars.py` from the
competition kit). Python 3.13 standard library only; no network, no wall
clock, no files outside the repo, no randomness. Every decision is integer
arithmetic on the raw bar prices, so the same bars always produce the same
orders.

Grade it locally with the kit:

```sh
node cli/makefun.mjs grade-local --kit <kit-dir> --bot <this-repo> --driver docker
```

## Layout

- `main.py` — the bot (entrypoint).
- `vendor/makefun_bars.py` — the kit's protocol shim, unmodified.
- `RULES-SUMMARY.md` — a short summary of the competition rules.
- `LICENSE` — MIT.

## License

MIT — see [LICENSE](LICENSE).
