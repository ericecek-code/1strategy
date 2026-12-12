#!/usr/bin/env python3
"""Prototypový backtest Variantu 1 a 2 na H1 dátach z Yahoo Finance.

Dôležité obmedzenia, čítať pred interpretáciou výsledkov:
- EURUSD=X a GBPUSD=X sú spotové kurzy, GC=F je zlatý futures kontrakt
  a ^NDX je index Nasdaq-100. Nie sú to CFD symboly XAUUSD a NAS100
  z RF-Trader, spread a exekúcia sa budú líšiť.
- H1 sviečka nehovorí poradie SL/TP vnútri sviečky. Ak sú v jednej
  sviečke zasiahnuté obe, počíta sa konzervatívne SL ako prvé.
- Náklady sú modelované ako 0,05R na obchod, nie skutočný spread.
- Výsledok je sanity check logiky, nie dôkaz hrany a nie finančná rada.
- Surové dáta sa neukladajú do Gitu, len lokálna cache v data/.

Použitie:
    python3 src/backtest.py --json results/backtest-prototyp.json
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

SYMBOLS = {
    "EURUSD": "EURUSD=X",
    "GBPUSD": "GBPUSD=X",
    "XAUUSD_proxy_GC": "GC=F",
    "NAS100_proxy_NDX": "^NDX",
}


@dataclass
class Bar:
    ts: int
    open: float
    high: float
    low: float
    close: float

    @property
    def hour_utc(self) -> int:
        return datetime.fromtimestamp(self.ts, tz=timezone.utc).hour


@dataclass
class Trade:
    instrument: str
    variant: str
    entry_ts: int
    direction: int  # +1 long, -1 short
    entry: float
    stop: float
    target: float
    exit_ts: int
    result_r: float
    exit_reason: str


def download_h1(symbol: str, cache_dir: Path) -> list[Bar]:
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_file = cache_dir / (symbol.replace("=", "_").replace("^", "") + "-1h-2y.json")
    if cache_file.exists():
        payload = json.loads(cache_file.read_text(encoding="utf-8"))
    else:
        url = (
            "https://query1.finance.yahoo.com/v8/finance/chart/"
            + urllib.request.quote(symbol)
            + "?range=2y&interval=1h&includePrePost=false"
        )
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
        cache_file.write_text(json.dumps(payload), encoding="utf-8")

    result = payload["chart"]["result"][0]
    timestamps = result["timestamp"]
    quote = result["indicators"]["quote"][0]
    bars: list[Bar] = []
    for ts, o, h, l, c in zip(timestamps, quote["open"], quote["high"], quote["low"], quote["close"]):
        if None in (o, h, l, c):
            continue
        bars.append(Bar(int(ts), float(o), float(h), float(l), float(c)))
    bars.sort(key=lambda b: b.ts)
    return bars


def ema(values: list[float], period: int) -> list[float | None]:
    out: list[float | None] = [None] * len(values)
    if len(values) < period:
        return out
    k = 2.0 / (period + 1)
    current = sum(values[:period]) / period
    out[period - 1] = current
    for i in range(period, len(values)):
        current = values[i] * k + current * (1 - k)
        out[i] = current
    return out


def atr(bars: list[Bar], period: int = 14) -> list[float | None]:
    out: list[float | None] = [None] * len(bars)
    ranges: list[float] = []
    for i, bar in enumerate(bars):
        if i == 0:
            ranges.append(bar.high - bar.low)
        else:
            prev_close = bars[i - 1].close
            ranges.append(max(bar.high - bar.low, abs(bar.high - prev_close), abs(bar.low - prev_close)))
        if i >= period - 1:
            out[i] = sum(ranges[i - period + 1:i + 1]) / period
    return out


def h4_trend(bars: list[Bar]) -> list[int]:
    """Trend z H4 EMA20/50, priradený ku každej H1 sviečke podľa poslednej uzavretej H4."""
    buckets: dict[int, list[Bar]] = {}
    for bar in bars:
        bucket = bar.ts - (bar.ts % (4 * 3600))
        buckets.setdefault(bucket, []).append(bar)
    bucket_keys = sorted(buckets)
    h4_closes = [buckets[key][-1].close for key in bucket_keys]
    ema20 = ema(h4_closes, 20)
    ema50 = ema(h4_closes, 50)
    trend_by_bucket: dict[int, int] = {}
    for i, key in enumerate(bucket_keys):
        if ema20[i] is None or ema50[i] is None:
            trend_by_bucket[key] = 0
        else:
            trend_by_bucket[key] = 1 if ema20[i] > ema50[i] else -1
    trends: list[int] = []
    for bar in bars:
        bucket = bar.ts - (bar.ts % (4 * 3600))
        # Použiť predchádzajúci uzavretý H4 bucket, nie aktuálny neuzavretý
        trends.append(trend_by_bucket.get(bucket - 4 * 3600, 0))
    return trends


def run_trades(instrument: str, variant: str, bars: list[Bar], signals: list[int],
               atr_values: list[float | None], atr_mult: float, rr: float,
               max_hold_bars: int, cost_r: float = 0.05) -> list[Trade]:
    trades: list[Trade] = []
    i = 0
    while i < len(bars) - 1:
        direction = signals[i]
        atr_value = atr_values[i]
        if direction == 0 or atr_value is None or atr_value <= 0:
            i += 1
            continue
        entry_bar = bars[i + 1]
        entry = entry_bar.open
        risk = atr_mult * atr_value
        stop = entry - direction * risk
        target = entry + direction * rr * risk
        result_r = None
        exit_reason = "time"
        exit_ts = entry_bar.ts
        for j in range(i + 1, min(len(bars), i + 1 + max_hold_bars)):
            bar = bars[j]
            exit_ts = bar.ts
            hit_stop = bar.low <= stop if direction > 0 else bar.high >= stop
            hit_target = bar.high >= target if direction > 0 else bar.low <= target
            if hit_stop:  # konzervatívne SL prvé
                result_r = -1.0 - cost_r
                exit_reason = "stop"
                i = j
                break
            if hit_target:
                result_r = rr - cost_r
                exit_reason = "target"
                i = j
                break
        if result_r is None:
            last = bars[min(len(bars) - 1, i + max_hold_bars)]
            result_r = direction * (last.close - entry) / risk - cost_r
            exit_ts = last.ts
            i = i + max_hold_bars
        trades.append(Trade(instrument, variant, entry_bar.ts, direction, entry, stop, target,
                            exit_ts, round(result_r, 4), exit_reason))
        i += 1
    return trades


def variant1_signals(bars: list[Bar]) -> list[int]:
    """Trend-pullback: H4 trend, H1 pullback k EMA20 a uzavretie späť v smere trendu."""
    closes = [b.close for b in bars]
    ema20_h1 = ema(closes, 20)
    trends = h4_trend(bars)
    signals = [0] * len(bars)
    for i in range(1, len(bars)):
        if not (8 <= bars[i].hour_utc <= 17):
            continue
        if ema20_h1[i] is None or ema20_h1[i - 1] is None or trends[i] == 0:
            continue
        if trends[i] > 0 and bars[i - 1].low <= ema20_h1[i - 1] and bars[i].close > ema20_h1[i] and bars[i].close > bars[i].open:
            signals[i] = 1
        elif trends[i] < 0 and bars[i - 1].high >= ema20_h1[i - 1] and bars[i].close < ema20_h1[i] and bars[i].close < bars[i].open:
            signals[i] = -1
    return signals


def variant2_signals(bars: list[Bar], session_hours: range) -> list[int]:
    """Breakout predchádzajúceho dňa high/low v smere H4 trendu, len v session."""
    trends = h4_trend(bars)
    by_day: dict[str, list[Bar]] = {}
    for bar in bars:
        day = datetime.fromtimestamp(bar.ts, tz=timezone.utc).strftime("%Y-%m-%d")
        by_day.setdefault(day, []).append(bar)
    days = sorted(by_day)
    prev_high: dict[str, float] = {}
    prev_low: dict[str, float] = {}
    for idx in range(1, len(days)):
        prev = by_day[days[idx - 1]]
        prev_high[days[idx]] = max(b.high for b in prev)
        prev_low[days[idx]] = min(b.low for b in prev)
    signals = [0] * len(bars)
    traded_days: set[str] = set()
    for i, bar in enumerate(bars):
        day = datetime.fromtimestamp(bar.ts, tz=timezone.utc).strftime("%Y-%m-%d")
        if day in traded_days or bar.hour_utc not in session_hours or trends[i] == 0:
            continue
        if day not in prev_high:
            continue
        if trends[i] > 0 and bar.close > prev_high[day]:
            signals[i] = 1
            traded_days.add(day)
        elif trends[i] < 0 and bar.close < prev_low[day]:
            signals[i] = -1
            traded_days.add(day)
    return signals


def summarise(trades: list[Trade]) -> dict:
    if not trades:
        return {"trades": 0}
    results = [t.result_r for t in trades]
    wins = [r for r in results if r > 0]
    losses = [r for r in results if r <= 0]
    equity = 0.0
    peak = 0.0
    max_dd_r = 0.0
    for r in results:
        equity += r
        peak = max(peak, equity)
        max_dd_r = max(max_dd_r, peak - equity)
    return {
        "trades": len(trades),
        "win_rate": round(len(wins) / len(trades), 4),
        "avg_r": round(statistics.mean(results), 4),
        "total_r": round(sum(results), 2),
        "profit_factor": round(sum(wins) / abs(sum(losses)), 3) if losses and sum(losses) != 0 else None,
        "max_drawdown_r": round(max_dd_r, 2),
        "best_r": round(max(results), 3),
        "worst_r": round(min(results), 3),
        "exit_reasons": {reason: sum(1 for t in trades if t.exit_reason == reason)
                         for reason in sorted({t.exit_reason for t in trades})},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path, default=Path("results/backtest-prototyp.json"))
    parser.add_argument("--cache-dir", type=Path, default=Path("data"))
    args = parser.parse_args()

    report: dict = {
        "source": "Yahoo Finance chart API, H1, range 2y, stiahnuté pri spustení",
        "limitations": [
            "GC=F a ^NDX sú proxy, nie XAUUSD a NAS100 CFD z RF-Trader",
            "SL sa počíta pred TP, ak sú obe v jednej H1 sviečke",
            "náklady modelované 0,05R, nie skutočný spread",
            "prototyp logiky, nie dôkaz hrany",
        ],
        "instruments": {},
    }

    plan = [
        ("EURUSD", "variant1", 1.5, 1.8, 48, None),
        ("XAUUSD_proxy_GC", "variant1", 1.5, 1.8, 48, None),
        ("GBPUSD", "variant2", 1.2, 2.0, 12, range(7, 12)),
        ("NAS100_proxy_NDX", "variant2", 1.2, 2.0, 8, range(14, 17)),
    ]
    for instrument, variant, atr_mult, rr, max_hold, session in plan:
        symbol = SYMBOLS[instrument]
        bars = download_h1(symbol, args.cache_dir)
        atr_values = atr(bars, 14)
        if variant == "variant1":
            signals = variant1_signals(bars)
        else:
            signals = variant2_signals(bars, session or range(0, 24))
        trades = run_trades(instrument, variant, bars, signals, atr_values, atr_mult, rr, max_hold)
        first = datetime.fromtimestamp(bars[0].ts, tz=timezone.utc).isoformat() if bars else None
        last = datetime.fromtimestamp(bars[-1].ts, tz=timezone.utc).isoformat() if bars else None
        split_ts = int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp())
        report["instruments"][instrument] = {
            "symbol": symbol, "variant": variant, "bars": len(bars),
            "from": first, "to": last, **summarise(trades),
            "split_before_2026": summarise([t for t in trades if t.entry_ts < split_ts]),
            "split_from_2026": summarise([t for t in trades if t.entry_ts >= split_ts]),
        }
        print(instrument, variant, report["instruments"][instrument])

    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
