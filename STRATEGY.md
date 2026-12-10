# STRATEGY.md — BTC Ledger bot

## The idea

Buy a diversified basket on the very first step, then protect it with a
one-way equity trailing stop. No signals, no re-entry, no optimisation
against the practice candles.

1. **Step 0 — buy the basket.** On each asset's first line, buy that asset
   for a fixed share of total holdings: ETH 50%, SOL 25%, RAY 25%. The
   three buys together invest 100% of the starting 1 BTC.
2. **Every step — mirror the ledger.** The bot tracks its own BTC balance,
   positions, pending orders and each asset's latest close, so it always
   knows total holdings E exactly the way the replay computes it. A pending
   order is settled when the asset's next line arrives exactly one step
   later (it filled at that candle's open, less the 0.3% fee); a later line
   means the order was rejected and is dropped.
3. **Trailing stop — sell everything, stay flat.** Whenever E falls more
   than 4% below the highest E seen so far, the bot sells 100% of every
   position it holds and stays in BTC for the rest of the run. There is
   deliberately no re-entry.

## Why this shape

- **Practice window (1–4 Dec 2026, 288 steps).** All three assets were
  flat for ~3 days, then rallied 7–10% against BTC in the last ~18 hours.
  On that window this bot scores **1.0626** (final 1.08 BTC, worst
  drawdown 2.2%, 3 trades). Plain buy-and-hold of ETH scores 1.0689, a
  30/30/30 basket 1.0496, and the kit's candle-momentum baseline only
  0.6209 (440 trades of whipsaw and fees). EMA trend and Donchian
  breakout bots all scored below 1.01.
- **The live dev leaderboard** is topped by DP-schedule bots (score
  1.4295, final 1.4372 BTC, 0.53% drawdown, ~49 trades): schedules
  optimised with perfect foresight on the practice candles. A fixed
  schedule cannot know the final window's candles — they are recorded
  after entries close — so it is a lottery ticket there. This bot is
  adaptive: it reads the candles as they come.
- **Robustness.** Backtests on the practice window reversed and
  block-shuffled (stand-ins for unseen 72-hour windows) give this bot an
  average score of 0.968 and a worst of 0.862, against 0.949 / 0.815 for
  plain buy-and-hold ETH. Every re-entry rule tested made the shuffled
  windows worse (sell low, buy high, pay fees), so the exit is one-way.
- **Score = final BTC x (1 − worst drawdown).** The 4% brake costs
  nothing in a rally (the practice run never triggers it) and caps the
  damage in a sell-off, which matters twice: it protects both the final
  BTC and the drawdown multiplier.

## What the bot never does

- No randomness, no clock, no network, no files: fully deterministic, so
  its two grading runs agree line for line.
- No float arithmetic on prices or balances: every amount is an exact
  integer (pBTC, or 10^-12 units for quantities).
- No trade smaller than 20% of holdings and no trade after the trailing
  stop has fired.
