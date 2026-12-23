"""Hourly Solana trading bot: oversold-dip buying plus uptrend participation.

Strategy (see STRATEGY.md): every 4 bars, score each symbol by
  - dip score: 24h return below -3% (mean-reversion entry), or
  - trend score: EMA12 > EMA48 and 24h return above +1% (uptrend participation),
keep a held symbol while it is still oversold, exit after a captured bounce,
hold at most 4 symbols at 23% of equity each (under the 25% weight cap),
and stay in cash when nothing qualifies. Deterministic: no clock, no random.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

HISTORY = {}
BARS_SEEN = 0
TARGET_WEIGHT = 0.23
MAX_POSITIONS = 4
REBALANCE_EVERY = 4
DIP_THRESHOLD = -0.03
BAND = 0.04


def ema(values, period):
    alpha = 2.0 / (period + 1)
    out = values[0]
    for v in values[1:]:
        out = alpha * v + (1 - alpha) * out
    return out


def target_weights(state):
    scores = {}
    for symbol, closes in HISTORY.items():
        if len(closes) < 25:
            continue
        r24 = closes[-1] / closes[-25] - 1
        r6 = closes[-1] / closes[-7] - 1
        held = symbol in state.positions
        score = 0.0
        if r24 < DIP_THRESHOLD:
            score = max(score, -r24)
        if ema(closes, 12) > ema(closes, 48) and r24 > 0.01:
            score = max(score, r24 * 0.8)
        if held and r24 < -0.01 and r6 < 0.025:
            score = max(score, 0.02)
        if held and r6 > 0.03 and r24 > -0.01:
            score = 0.0
        if score > 0:
            scores[symbol] = score
    ranked = sorted(scores, key=lambda s: (-scores[s], s))[:MAX_POSITIONS]
    return {s: TARGET_WEIGHT for s in ranked}


def on_batch(state, batch):
    global BARS_SEEN
    for bar in batch["bars"]:
        HISTORY.setdefault(bar["symbol"], []).append(int(bar["c"]))
    BARS_SEEN += 1
    if state.warming_up or BARS_SEEN % REBALANCE_EVERY != 0:
        return []
    targets = target_weights(state)
    equity = state.equity
    if equity <= 0:
        return []
    orders = []
    symbols = sorted(set(targets) | set(state.positions))
    for symbol in symbols:
        held = state.positions.get(symbol)
        held_value = state.value(symbol, held.qty) if held else 0
        current_w = held_value / equity
        target_w = targets.get(symbol, 0.0)
        if abs(target_w - current_w) <= BAND:
            continue
        if target_w > current_w:
            spend = int((target_w - current_w) * equity)
            spend = min(spend, state.cash, state.weight_room(symbol))
            if spend >= 1_000_000:
                orders.append({
                    "side": "buy",
                    "symbol": symbol,
                    "notional_quote_units": spend,
                    "max_slippage_bps": 300,
                })
        elif held and held.qty > 0:
            frac = (current_w - target_w) / current_w if current_w > 0 else 1.0
            qty = held.qty if frac >= 0.999 else int(held.qty * frac)
            if qty > 0:
                orders.append({
                    "side": "sell",
                    "symbol": symbol,
                    "qty": qty,
                    "max_slippage_bps": 300,
                })
    return orders


if __name__ == "__main__":
    makefun_bars.run(on_batch)
