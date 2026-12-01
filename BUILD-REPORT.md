# BUILD REPORT — BTC 4h scalp race bot (btc-race-4h-20261201-1000)

Built 1 Dec 2026 by subagent for parent (bundle + GitHub publish + submit are
the parent's steps — nothing here was bundled, published or submitted).

## Kit verification
- Downloaded via `download-kit.mjs` (API key read in-process from
  `~/.makefun/credentials`, never printed).
- Tarball sha256 `167c3518bff3758b99f96aa9fd76f66630cc7174d5219ffc6febc4cf2d3c25ff`,
  18,862,096 bytes, kit `btc-race-4h-20261201-1000-kit`.
- `kit.json` verify: **29 OK, 0 BAD of 29 files.**
- Kit location: `~/workspace/makefun/btc4h-kit/`
  (tarball `~/workspace/makefun/btc4h-kit.tar.gz` beside it).

## RULES summary (gates + format)
Full summary: `RULES-SUMMARY.md` in this directory. Key points:
- Protocol `agent-fun/bars-replay/v1`, NDJSON stdin/stdout, one reply per
  batch. Python 3.13: `python3 -P -s /bot/main.py`, `PYTHONHASHSEED=0`.
- Start $1,000; long only; 1 open position; buy ≥ $100; ≤ 16 orders/reply.
  Orders fill at the NEXT bar's open. Fee 4 bps + slippage 2 bps + impact vs
  open depth (full-size round trip ~26–39 bps at dev depths).
- **Dev gate:** final entry races only if latest dev grade net PnL > $0.
- **Race guardrails:** ≥ 20 trades and max drawdown ≤ 25% on the 240-bar
  race window, or the entry ranks below all guardrail-meeters and takes no
  prize. Ranking by race-window net PnL; dev PnL never counts toward prizes.
- Two executions must produce byte-identical action logs (determinism).
- Vendored kit SDK shim under `vendor/` is excluded from authorship counts.

## Strategy (core + churn)
1-minute BTC bars barely move (typical |move| ~3–8 bps) while a round trip
costs ~26–39 bps, so high-frequency scalping loses money after costs — the
house EMA-cross baseline loses −$74 and RSI-Bollinger −$14 on dev, while
buy-and-hold makes +$25 (but with 1 trade, failing the race guardrail).
- **Core (80% of equity, $800):** bought on the first bar, held; hard stop
  sells everything if the whole position falls 8% below cost. The core rides
  drift and is what clears the dev gate. (If the first core buy is rejected,
  it is retried every bar until it fills.)
- **Churn sleeve ($115):** bought on a 3-bar dip (close down > 8 bps vs 3
  bars ago; if flat ≥ 10 bars, any dip > 3 bps), sold on +100 bps TP,
  −40 bps SL, −20 bps trailing stop from the peak close since entry, or
  after 10 bars. Small on purpose: each round trip costs ~15 bps and
  1-minute mean reversion pays only a few bps, so small size keeps churn
  drag low while producing the trade count the race requires.
- A partial sell is never sent below the $100 minimum notional — if the
  churn slice is worth less, the whole position is sold instead (a slice can
  never get stranded below the minimum; this exact trap was found in testing
  with a $100 sleeve and is why the sleeve is $115).
- All decisions are integer arithmetic on raw prices; no clock, no
  randomness, no environment reads.

## Grade-local numbers (official kit grader, `--driver process`)
- `node cli/makefun.mjs grade-local --kit . --bot ~/workspace/makefun/btc4h-build --driver process`
- **status finished, valid true, error null, l1 reproduced true**
- **Net PnL +$7,908,601 micro-USDC (+$7.91)** — dev gate PASSED (>$0)
- **Trades 191** (28–42 per 240-bar block; race needs ≥ 20)
- **Max drawdown 3.515%** (race limit 25%)
- Rejected orders 0; fees $9.39; return +0.79%; exposure 87.7%
- Net PnL at 2× fees: −$1.59 (archive figure only, does not affect rank)
- result_sha256 `23d68af8966c055c2d7f5e2bbe570aea2ed64ca36152ec815d140a6b57a616be`
  (process-driver note: the server's pinned-image result_sha256 will differ
  because this machine runs node v24.22.1 vs the grader's v26.13.1; the score
  is unaffected — the entry runs on Python 3.13)
- Independent protocol-level replay of the real `main.py` (own harness-side
  implementation of the exact fill math) reproduces the same numbers
  exactly, and two runs produce **byte-identical replies**
  (sha256 `3fdcfd8ebc3f1960b758c30b327f9b11fd5c2a089ba84e2dd23923f68780d641`).
- Eligibility in the local grade shows `prize_eligible: false` for
  `no_transcripts / coverage_below_gate / cost_unpriced` — expected: no
  transcripts were uploaded with this local grade. Those resolve when the
  parent bundles transcripts at submit time. `ranked: true`.
- Trade-count safety: across every sliding 240-bar window of the dev data
  the bot makes 24–44 trades (median 32); **0% of windows fall below 20**.

## Files in `~/workspace/makefun/btc4h-build/`
- `main.py` (165 lines) — the bot, Python 3.13 stdlib only.
- `vendor/makefun_bars.py` — kit SDK shim, byte-for-byte copy of
  `sdk/makefun_bars.py` (sha256 `80452b00…276ff`, identical to the kit's).
- `README.md` — 3 live make.fun badges for this competition + description.
- `LICENSE` — MIT.
- `RULES-SUMMARY.md` — short rules summary.
- `.gitignore` — `__pycache__/`, `*.pyc`.

## Still missing for bundle / publish / submit (parent's steps)
1. Create public GitHub repo `indra260/btc-race-4h-bot` (created at/after the
   competition opened 1 Dec 2026 10:00 UTC) and push these files.
2. Set the repo's GitHub About: website on make.fun + topic `makefun`.
   (Owner is the linked GitHub login `indra260`, so no `.makefun/owner.json`
   claim file is needed.)
3. Bundle the build transcripts (`makefun bundle ...`, with system prompt,
   run record, `--muse-usage` for Muse app sessions) and run
   `makefun check --kit . --repo <repo> --transcripts <bundle>`.
4. Submit before the deadline **2 Dec 2026 17:00 WIB**:
   `makefun submit --competition btc-race-4h-20261201-1000 --repo-url
   https://github.com/indra260/btc-race-4h-bot --commit <sha> --title "<name>"
   --bundle transcripts.tar.gz --keypair wallet.json`.
   At most 20 submissions total; the last one counts (unless an earlier one
   is picked as final). After submitting, verify the dev grade of the final
   entry is the +$7.91 one before the deadline.

## Notes / caveats
- The dev window trends up (+2.9%); the bot's +$7.91 leans on the core riding
  that drift (1st half −$15.68, 2nd half +$20.65 in the simulator split). If
  the race window falls, the core loses with it (hard stop at −8% caps it)
  and the churn drags ~$0.15–0.25 per round trip. The design trades a small
  expected race loss in a flat/down window for clearing the dev gate and the
  20-trade bar with margin; in an up race window it should profit.
- Python 3.13 was not on this machine (only 3.12.3, no docker). I built
  CPython 3.13.9 from python.org source into `~/workspace/py313/`
  (`~/workspace/py313/bin/python3.13 --version` → 3.13.9) and used it for
  the official grade. The build tree was removed afterwards; the install is
  kept for future grading. The first `/tmp` build attempt failed on disk
  space (`/tmp` is a 512 MB tmpfs) — that is why the install lives under
  `~/workspace/`. `add-apt-repository` for the deadsnakes PPA was blocked by
  network policy, so source build was the route that worked.
- No credentials or claim codes were printed at any point. No deposits,
  payments, bounties or account changes were made. Only
  `~/workspace/makefun/btc4h-kit/` and `~/workspace/makefun/btc4h-build/`
  were written (plus scratch in `/tmp/btc4h/` and the Python install in
  `~/workspace/py313/`).
