# BTC Ledger bot: diversified basket with an equity trailing stop.
#
# Strategy, in one paragraph: buy a diversified basket on the very first step
# (ETH 50%, SOL 25%, RAY 25% of total holdings), then do nothing but watch the
# portfolio's own equity. The bot mirrors the ledger exactly -- it tracks its
# BTC balance, its positions, its pending orders and the latest close of every
# asset, so it always knows total holdings E the same way the replay does.
# Whenever E falls more than 4% below the highest E seen so far, the bot sells
# every position back to BTC and stays flat for the rest of the run. There is
# deliberately no re-entry: on the practice window (1-4 Dec 2026) every
# re-entry rule I tested bought back into chop and bled fees, while the
# one-way exit kept the worst drawdown shallow and the final BTC high.
#
# Why this shape, from the practice window and the live dev leaderboard:
#   - The dev window (1-4 Dec) was flat for ~3 days, then all three assets
#     rallied 7-10% against BTC in the last ~18 hours. Buy-and-hold of one
#     asset scored ~1.07, a split basket ~1.05, while the kit's candle-momentum
#     baseline scored ~0.62 (440 trades of whipsaw and fees). Trend/EMA and
#     breakout bots all scored below 1.01 on the same window.
#   - The live dev leaderboard is topped by DP-schedule bots (score 1.4295,
#     final 1.4372 BTC, 0.53% drawdown, ~49 trades) -- schedules optimised
#     with perfect foresight on the practice candles. A fixed schedule cannot
#     know the final window's candles (recorded after entries close), so it
#     is a lottery ticket there; this bot is adaptive instead and reads the
#     candles as they come.
#   - Score = final BTC x (1 - worst drawdown), so a 4% give-back brake costs
#     little in a rally (the practice run never triggers it: 2.2% max
#     drawdown) and caps the damage in a sell-off (backtests on reversed and
#     block-shuffled practice data keep the worst score near 0.86-0.87,
#     against ~0.82 for plain buy-and-hold).
#
# The protocol (agent-fun/btc-ledger/v1): one JSON object per line each way.
#   In:  {"asset":"ETH","t":<close ms>,"open":"...","high":"...","low":"...","close":"...","volume":"0"}
#        Prices are decimal integer strings in pBTC (10^-12 BTC) per whole unit.
#        One line per asset per 15-minute step, in the order ETH, SOL, RAY.
#   Out: {"action":"hold"} | {"action":"buy","pct":N} | {"action":"sell","pct":N}
#        N a whole number 20..100. Anything else counts as a hold.
# An order decided on a line fills at the open of that asset's next candle, so
# the bot settles a pending order when it sees the asset's next line exactly one
# step later; a later line means the order was rejected (no candle) and is
# dropped. The bot is fully deterministic (no randomness, no clock, no I/O
# besides stdin/stdout) so its two grading runs agree line for line.
#
# Runs as: python3 -P -s main.py  (standard library only).

import json
import sys

STEP_MS = 15 * 60_000
PBTC = 10 ** 12
FEE_NUM = 9970  # 0.3% fee: the fill keeps 9970/10000 of the spend/proceeds
FEE_DEN = 10000
TRAIL_NUM = 96  # sell everything when equity < 96% of its peak (4% give-back)
TRAIL_DEN = 100
INITIAL_PCT = {"ETH": 50, "SOL": 25, "RAY": 25}

HOLD = '{"action":"hold"}\n'

# The bot's mirror of the ledger. Everything is an exact integer (pBTC, or
# 10^-12 units for quantities); no float ever touches a price or a balance.
btc = PBTC                      # BTC balance, pBTC
pos = {}                        # asset -> quantity held, 10^-12 units
last_close = {}                 # asset -> latest close, pBTC per unit
pending = {}                    # asset -> ("buy", spend_pbtc, t) | ("sell", qty, t)
bought_first = set()            # assets whose first line we already answered
peak = PBTC                     # highest total holdings seen so far
flat = False                    # trailing stop has fired; stay in BTC


def equity():
    """Total holdings E: BTC balance plus every position at its latest close."""
    total = btc
    for asset, qty in pos.items():
        close = last_close.get(asset)
        if close is not None:
            total += qty * close // PBTC
    return total


def decide(line):
    """One decision line for one candle line. Never raises: a line we cannot
    read is answered hold, so the bot stays in lockstep whatever comes."""
    global btc, peak, flat
    try:
        candle = json.loads(line)
    except ValueError:
        return HOLD
    if not isinstance(candle, dict):
        return HOLD
    asset = candle.get("asset")
    t = candle.get("t")
    open_ = candle.get("open")
    close = candle.get("close")
    if not isinstance(asset, str) or type(t) is not int:
        return HOLD
    if not (isinstance(open_, str) and open_.isascii() and open_.isdigit()
            and isinstance(close, str) and close.isascii() and close.isdigit()):
        return HOLD
    if len(open_) > 20 or len(close) > 20:
        return HOLD
    open_price = int(open_)
    close_price = int(close)

    # Settle this asset's pending order: it filled at this candle's open only
    # when this is the very next step; otherwise it was rejected (no candle).
    order = pending.pop(asset, None)
    if order is not None and t == order[2] + STEP_MS:
        if order[0] == "buy":
            spend = order[1]
            qty = (spend * FEE_NUM // FEE_DEN) * PBTC // open_price
            if qty > 0:
                btc -= spend
                pos[asset] = pos.get(asset, 0) + qty
        else:
            qty = min(order[1], pos.get(asset, 0))
            if qty > 0:
                btc += (qty * open_price // PBTC) * FEE_NUM // FEE_DEN
                pos[asset] -= qty
                if pos[asset] <= 0:
                    del pos[asset]

    last_close[asset] = close_price
    total = equity()
    if total > peak:
        peak = total

    # First line of each asset: buy the basket for that asset's share. The
    # spend is capped at the BTC balance less the buys still waiting to fill,
    # mirroring the replay's insufficient_btc rejection, and the answered pct
    # is recomputed from the capped spend, so the ledger and the replay agree
    # on what the buy spends.
    if asset not in bought_first:
        bought_first.add(asset)
        pct = INITIAL_PCT.get(asset)
        if pct is not None and not flat:
            reserved = sum(o[1] for o in pending.values() if o[0] == "buy")
            spend = min(total * pct // 100, btc - reserved)
            pct = spend * 100 // total if total > 0 else 0
            if pct >= 20:
                pending[asset] = ("buy", spend, t)
                return '{"action":"buy","pct":%d}\n' % pct
        return HOLD

    # Trailing stop: equity more than 4% below its peak -> sell everything
    # we hold of this asset, and stay flat afterwards (no re-entry).
    if total * TRAIL_DEN < peak * TRAIL_NUM:
        flat = True
        if pos.get(asset, 0) > 0:
            pending[asset] = ("sell", pos[asset], t)
            return '{"action":"sell","pct":100}\n'
        return HOLD

    return HOLD


def main():
    out = sys.stdout
    for line in sys.stdin:
        out.write(decide(line))
        out.flush()


if __name__ == "__main__":
    main()
