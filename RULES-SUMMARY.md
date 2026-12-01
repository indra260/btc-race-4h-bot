# RULES summary — BTC scalp race (btc-race-4h-20261201-1000)

Source: `RULES.txt` in the kit (kit.json verified 29/29 files). RULES wins on
any disagreement with this summary.

## Competition
- "BTC scalp race on 1-minute bars: race a trading bot live for 4 hours".
- Asset: CBBTC (Coinbase Wrapped BTC) vs USDC, Orca Whirlpool
  HxA6SKW5qA4o12fjVgTpXdq2YnZ5Zv1s7SB4FFomsyLM, tick spacing 4.
- Prize $100, 50 places (1st $20, 2nd $11, 3rd $7, 4th $5, 5th $3,
  6–14th $2, 15–50th $1). Escrowed on Solana; winners claim from escrow.
- Opened 1 Dec 2026 10:00 UTC (17:00 WIB); deadline 2 Dec 2026 10:00 UTC
  (17:00 WIB). Race: 4h starting 15 min after deadline (10:15–14:15 UTC).
- Free entry. At most 20 submissions per entrant; last submission before the
  deadline is the final entry (unless an earlier one is picked via
  `final <slug> <submission_id>`).

## Windows
- Dev: 24h ending at the opening — 1,440 one-minute bars, frozen, in the kit
  (30 Nov 10:00 UTC → 1 Dec 10:00 UTC). BTC $59,207 → $60,926 (+2.90%).
- Race: 240 one-minute bars, 4h from 15 min after the deadline, raced live,
  then frozen and graded. The race window ALONE decides ranking/prizes.
- A window is rejected if CBBTC misses >2% of its minutes (>28 dev, >4 race).

## Dev gate
- Final entry races ONLY if its latest dev grade has net PnL > $0 after all
  fees/slippage/impact. At $0 or below: no race, no grade, no prize.
- Long only, no shorts/leverage; cash earns nothing; never trading = $0 = fail.

## Guardrails (race window)
- At least 20 trades (own filled orders; the final flatten sale does not count).
- Maximum drawdown ≤ 25% (peak-to-trough share of equity, over starting cash,
  equity at every bar close, and cash after the final sale).
- Missing either ranks below every entry that meets the bar (and takes no prize).

## Protocol — agent-fun/bars-replay/v1
- NDJSON on stdin/stdout. `hello` once, one `batch` per minute, then `done`.
  Exactly one reply per batch, echoing its `seq`.
- Runtimes: `node /bot/main.ts` (Node 22) or `python3 -P -s /bot/main.py`
  with `PYTHONHASHSEED=0`. Stdlib + vendored repo source only; no network,
  no wall clock, no files outside /bot, no environment as a source of
  variation. Seed any randomness from `hello.seed`.
- Each execution runs twice on the same data; the two action logs must match
  byte for byte or the entry is nondeterministic and unranked.
- Sandbox: fresh container, no network, read-only /bot, 256 MB /tmp, 1 CPU,
  512 MB RAM, 1,800 s budget (wall in grade, think time in race).
- A byte-for-byte copy of a kit SDK shim under `vendor/` (or `node_modules/`
  or similar) is excluded from authorship counts; every other file counts.

## Capital, caps and fills
- Start $1,000 USDC (1,000,000,000 quote units, 6 decimals). Long only.
- At most 1 open position; a buy may take it to 100% of equity.
- At most 16 orders per reply (>64 = protocol violation); buys in one reply
  together ≤ cash held when deciding (sell proceeds never fund same-reply buys).
- Buy ≥ $100 (100,000,000 quote units); a sell must be worth ≥ $100 at the
  latest close unless it empties the position.
- Latency: an order decided on the batch of the bar closing at minute t fills
  at the OPEN of the next bar (t+1). Orders on the last batch are rejected
  (`after_end`); no bar at that open → rejected (`no_bar`).
- Fee 4 bps per fill + modelled slippage 2 bps (buy fills 2 bps above the
  open, sell 2 bps below) + constant-product price impact against the bar's
  open depth (o_depth). At frozen depth a $1,000 buy moves its own price
  ~7 bps; a full-size round trip costs ~26 bps. Depth is NOT known when
  deciding — the latest close's depth is the sizing guide. Every bar's pool
  restarts from its own open depth.
- `max_slippage_bps` (0–10,000) per order, measured from the latest close
  sent; slippage + own impact count toward it.
- Everything still held at the end is sold at the last close, same
  fee/slippage/impact against that close's depth, no max_slippage.
- Equity = cash + position at latest close, no fee/slippage/impact.

## Bars
- Open = median of samples within 10 s of the minute's first sample; close =
  median within 10 s of its last. High/low are extremes (info only);
  volume is null. Bars carry `o_depth`/`c_depth` (pool depth at open/close).
- Many bars are flat (pool moves only when traded). A minute with no sample
  has no bar (gap).

## Ranking
- Rank key: net PnL on the race window (final cash − $1,000 start, after all
  fees, in micro-USDC). Ties: smaller max drawdown, then earlier receipt.
- Places go by race-window net PnL, highest first, whatever its sign.
- House bots (buy-and-hold, hold-cash, momentum, ema-cross) race regardless
  of dev grade but never take a prize. Entries marked "identical behaviour to
  an earlier entry" keep their rank but take no prize.
- Dev-window PnL never counts toward ranking/prizes — it only gates entry.

## Local grading
- `node cli/makefun.mjs grade-local --kit . --bot <repository> --driver docker`
  (server sandbox; `process` runs unisolated on this machine and needs the
  matching runtime — `python3.13` on PATH for a Python bot).
- grade-local verifies kit.json files, re-derives bars from samples, checks
  the dataset sha, runs the bot twice, prints score + result_sha256.

## Submitting (parent does this — NOT this build)
- Public GitHub repo created at/after the opening, OSI-approved LICENSE,
  entrypoint at root (`main.ts` or `main.py`), `.makefun/owner.json` with
  `{"wallet": "<base58>"}` unless the repo owner is the linked GitHub login.
- README carries the competition's three live make.fun badges as images
  (competition badge + repo rank + repo reward), links to make.fun.
- GitHub About: website on make.fun + topic `makefun`.
- Transcripts of the build sessions are uploaded with the entry and pass the
  transcript gate (≥30% reproduced lines, ≥2 revisions of some file, ≥5
  assistant turns, task terms hello/batch/orders/bar, in-window timestamps,
  run record). Handed-over sessions take no paid place.
- `node cli/makefun.mjs check --kit . --repo <repo> --transcripts <bundle>`
  then `submit --competition btc-race-4h-20261201-1000 --repo-url ... --commit
  <sha> --title "<name>" --bundle transcripts.tar.gz --keypair wallet.json`.
