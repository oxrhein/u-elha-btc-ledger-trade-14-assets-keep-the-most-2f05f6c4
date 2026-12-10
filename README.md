# BTC Ledger: Trade 3 Assets, Keep the Most BTC

[![make.fun](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/c/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/oxrhein/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/rank.svg)](https://make.fun/c/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/oxrhein/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/reward.svg)](https://make.fun/c/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

A paper-trading bot for the make.fun BTC Ledger bounty. It starts with 1 BTC,
buys a diversified basket on the first step (ETH 50%, SOL 25%, RAY 25% of
total holdings), then guards it with a one-way 4% equity trailing stop: if
total holdings fall more than 4% below their peak, it sells everything back
to BTC and stays flat. No re-entry, no randomness, no fitted schedule.

- Entry point: `main.py` (Python 3, standard library only) — reads one
  15-minute candle per line on stdin, answers one JSON decision per line.
- Strategy: see `STRATEGY.md`.
- Practice-window result (grade-local, dev 1–4 Dec 2026): score **1.0626**,
  final **1.08 BTC**, worst drawdown **2.2%**, 3 trades.
