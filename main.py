"""BTC 4h scalp race bot (make.fun btc-race-4h-20261201-1000).

Strategy: "core + churn", long only, one symbol (CBBTC), integer math only.
  - Core: 80% of equity bought on the first bar and held; hard stop sells
    everything if the whole position falls 8% below its cost. The core rides
    the market drift; it is what clears the dev gate.
  - Churn sleeve: $115 bought on a 3-bar dip (close down > 8 bps vs 3 bars
    ago; if flat for 10 bars or more, any dip > 3 bps counts), sold on
    +100 bps take-profit, -40 bps stop, -20 bps trailing stop from the peak
    close since entry, or after 10 bars. The sleeve is small on purpose:
    each round trip costs ~15 bps in fees/slippage/impact, and 1-minute
    mean reversion only pays a few bps, so small size keeps the churn drag
    low while it produces the >= 20 trades per 240 bars the race requires.
  - A partial sell is never sent below the minimum notional: if the churn
    slice is worth less than that, the whole position is sold instead, so a
    slice can never get stranded below the minimum.

Everything is deterministic: closes are integers, all decisions are integer
comparisons, no clock, no randomness, no environment reads, no network.
The same bars always produce the same orders.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"

# --- strategy constants (all in integer units) ---------------------------
CORE_FRAC_BPS = 8000        # core buy = 80% of equity
CHURN_NOTIONAL = 115_000_000  # $115 in quote units (min notional is $100)
CHURN_LOOKBACK = 3          # dip measured over this many bars
CHURN_THR_BPS = 8           # dip threshold in bps (3-bar close return < -8)
STALE_BARS = 10             # flat this long -> relax the dip threshold
STALE_THR_BPS = 3           # relaxed dip threshold in bps
CHURN_TP_BPS = 100          # take profit on the churn sleeve
CHURN_SL_BPS = 40           # stop loss on the churn sleeve
CHURN_TRAIL_BPS = 20        # trailing stop from peak close since entry
CHURN_HOLD_MAX = 10         # bars after the fill bar, then exit
CORE_SL_BPS = 800           # hard stop on the whole position vs its cost
MAX_SLIPPAGE_BPS = 100      # 1% past the close the order was decided on

# --- state (mutated only inside on_batch, in batch order) ----------------
closes = []          # CBBTC closes seen, oldest first
core_qty = 0         # qty of the core buy still held
core_bought = False  # the core buy has filled at least once
churn_qty = 0        # qty of the churn sleeve still held
churn_cost = 0       # notional (quote units) spent on the churn qty held
churn_bar = -1       # seq of the batch whose open filled the churn buy
churn_peak = 0       # highest close since the churn buy filled
flat_since = 0       # batches spent flat in churn (for the stale rule)
min_notional = 100_000_000  # from hello.fees, $100 default


def _reconcile_fills(state, batch):
    """Fold this batch's fills into core/churn bookkeeping."""
    global core_qty, core_bought, churn_qty, churn_cost, churn_bar, churn_peak
    for fill in batch.get("fills", []):
        if fill.get("symbol") != SYMBOL or fill.get("status") != "filled":
            continue
        qty = int(fill["qty"])
        if fill["side"] == "buy":
            if not core_bought:
                core_qty = qty
                core_bought = True
            else:
                churn_qty += qty
                churn_cost += int(fill["notional_quote_units"])
                churn_bar = state.seq
                churn_peak = state.close(SYMBOL)
        else:  # sell: churn first, then core
            take = qty if qty < churn_qty else churn_qty
            if churn_qty > 0:
                if churn_qty - take > 0:
                    churn_cost = churn_cost * (churn_qty - take) // churn_qty
                else:
                    churn_cost = 0
                churn_qty -= take
            if qty > take:
                core_qty -= qty - take


def on_batch(state, batch):
    """One reply per batch: at most one order. Returns a list of orders."""
    global core_qty, core_bought, churn_qty, churn_cost, churn_bar, churn_peak, flat_since
    _reconcile_fills(state, batch)

    close = state.close(SYMBOL)
    if close is None:
        return []  # no bar for CBBTC this minute: nothing to decide on
    closes.append(close)

    if len(closes) <= CHURN_LOOKBACK:
        # No dip history yet. Buy the core on the very first bar seen.
        if not core_bought and len(closes) == 1:
            amount = state.equity * CORE_FRAC_BPS // 10_000
            if amount >= min_notional and amount <= state.cash:
                return [{"side": "buy", "symbol": SYMBOL,
                         "notional_quote_units": amount,
                         "max_slippage_bps": MAX_SLIPPAGE_BPS}]
        return []

    # 3-bar close return, in bps (integer, truncating toward zero).
    ret_bps = (close - closes[-CHURN_LOOKBACK - 1]) * 10_000 // closes[-CHURN_LOOKBACK - 1]

    held = state.positions.get(SYMBOL)
    if core_bought and held is not None:
        # Hard stop on the whole position: value 8% under its cost.
        if state.value(SYMBOL, held.qty) * 10_000 <= held.cost * (10_000 - CORE_SL_BPS):
            return [{"side": "sell", "symbol": SYMBOL, "qty": held.qty,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]

    if not core_bought:
        # The first core buy was rejected (e.g. the next open jumped past
        # the slippage cap): retry it on every bar until it fills. Without
        # a core there is nothing to churn, so nothing else is sent.
        amount = state.equity * CORE_FRAC_BPS // 10_000
        if amount >= min_notional and amount <= state.cash:
            return [{"side": "buy", "symbol": SYMBOL,
                     "notional_quote_units": amount,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
        return []

    if churn_qty > 0:
        if close > churn_peak:
            churn_peak = close
        churn_value = state.value(SYMBOL, churn_qty)
        take_profit = churn_value * 10_000 >= churn_cost * (10_000 + CHURN_TP_BPS)
        stop_loss = churn_value * 10_000 <= churn_cost * (10_000 - CHURN_SL_BPS)
        trailing = close * 10_000 <= churn_peak * (10_000 - CHURN_TRAIL_BPS)
        timed_out = (state.seq - churn_bar) >= CHURN_HOLD_MAX
        if take_profit or stop_loss or trailing or timed_out:
            if churn_value < min_notional:
                # A partial sell below the minimum would be rejected and
                # strand the slice: sell the whole position instead.
                return [{"side": "sell", "symbol": SYMBOL, "qty": held.qty,
                         "max_slippage_bps": MAX_SLIPPAGE_BPS}]
            return [{"side": "sell", "symbol": SYMBOL, "qty": churn_qty,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
        return []

    flat_since += 1
    thr = CHURN_THR_BPS if flat_since < STALE_BARS else STALE_THR_BPS
    if core_bought and ret_bps < -thr and state.cash >= CHURN_NOTIONAL:
        # The buy must fit under the max-weight cap: position value plus
        # this notional may not exceed equity (max_weight_bps is 10000).
        held_value = state.value(SYMBOL, held.qty) if held is not None else 0
        if held_value + CHURN_NOTIONAL <= state.equity:
            flat_since = 0
            return [{"side": "buy", "symbol": SYMBOL,
                     "notional_quote_units": CHURN_NOTIONAL,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
    return []


def on_hello(state):
    global min_notional
    fees = state.hello.get("fees", {})
    if "min_notional_quote_units" in fees:
        min_notional = int(fees["min_notional_quote_units"])


makefun_bars.run(on_batch, on_hello=on_hello)
