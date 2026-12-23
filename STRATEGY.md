# Strategy — Hourly Solana Trading Bot (Dec 23)

Universe: FARTCOIN, JITOSOL, POPCAT, RAY, SOL, WETH, WIF (hourly bars).
Capital $10,000, max weight 25%/symbol, fee 10 bps + slippage 5 bps,
min 8 trades, max drawdown guardrail 25%. Final window: 3 UTC days.

## Design
Two entry edges, one exit rule, cash otherwise:
- **Oversold dip**: 24h return < -3% scores by dip depth (mean reversion;
  hourly crypto bars bounce after sharp 24h sell-offs).
- **Uptrend participation**: EMA12 > EMA48 and 24h return > +1% scores by
  trend strength, so a rising final window is not missed sitting in cash.
- **Hold/exit hysteresis**: a held symbol stays while still oversold
  (24h < -1%) unless the bounce is captured (6h > +3% and 24h > -1%: exit).

At most 4 symbols, 23% of equity each (under the 25% cap), rebalanced
every 4 bars with a 4%-of-equity no-trade band to keep fee/slippage drag
low. Orders cap slippage at 300 bps. Fully deterministic.

## Dev-window check (136 hourly bars, house dataset)
Buy-and-hold equal weight: about -8.6%. This strategy family in a local
close-to-close simulation with 15 bps per unit turnover: about +3 to +5%
depending on rebalance step, max drawdown about 3-5%, 35-55 orders —
comfortably above the buy-and-hold baseline and inside guardrails.
Parameters were chosen for robustness across variants (dip -2%/-3%/-4%,
rebalance every 2-6 bars all beat buy-and-hold), not fitted to one peak.
