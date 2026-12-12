#!/usr/bin/env python3
"""Monte Carlo simulátor jednej fázy RebelsFunding Copper.

Modeluje presne parametre z návrhu 2 variantov, vrátane denného stopu,
denného cieľa, celkového stopu, nákladov a kontroly konzistentnosti.
Žiadne tajomstvá, žiadne reálne účty, len simulácia.

Použitie:
    python3 src/monte_carlo.py --sims 20000 --seed 20261212 \
        --json results/monte-carlo.json --csv results/monte-carlo.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import statistics
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class Config:
    name: str
    risk_pct: float          # risk na obchod v % účtu
    rr: float                # R:R, výhra v násobkoch risku pred nákladmi
    trades_per_day: int
    win_rate: float
    cost_r: float = 0.05     # náklady na obchod v R, strhávajú sa z výhry aj prehry
    daily_stop_pct: float = -1.2
    daily_target_pct: float = 1.8
    total_stop_pct: float = -4.0
    phase_target_pct: float = 5.0
    daily_dd_limit_pct: float = 5.0
    overall_dd_limit_pct: float = 10.0
    max_days: int = 60

    @property
    def win_pct(self) -> float:
        return (self.rr - self.cost_r) * self.risk_pct

    @property
    def loss_pct(self) -> float:
        return -(1.0 + self.cost_r) * self.risk_pct

    @property
    def expectancy_r(self) -> float:
        return self.win_rate * (self.rr - self.cost_r) - (1.0 - self.win_rate) * (1.0 + self.cost_r)


@dataclass
class PhaseResult:
    outcome: str             # success | strategy_stop | daily_breach | overall_breach | timeout
    days: int
    trades: int
    final_pct: float
    max_drawdown_pct: float  # najväčší pokles od vrcholu equity v rámci fázy
    best_day_pct: float
    worst_day_pct: float

    @property
    def consistency_ratio(self) -> float | None:
        if self.outcome != "success" or self.final_pct <= 0:
            return None
        return self.best_day_pct / self.final_pct


def simulate_phase(cfg: Config, rng: random.Random) -> PhaseResult:
    equity = 0.0
    peak = 0.0
    max_dd = 0.0
    best_day = 0.0
    worst_day = 0.0
    trades = 0

    for day in range(1, cfg.max_days + 1):
        daily_pnl = 0.0
        for _ in range(cfg.trades_per_day):
            pnl = cfg.win_pct if rng.random() < cfg.win_rate else cfg.loss_pct
            equity += pnl
            daily_pnl += pnl
            trades += 1
            peak = max(peak, equity)
            max_dd = max(max_dd, peak - equity)

            if equity <= -cfg.overall_dd_limit_pct:
                return PhaseResult("overall_breach", day, trades, equity, max_dd,
                                   max(best_day, daily_pnl), min(worst_day, daily_pnl))
            if daily_pnl <= -cfg.daily_dd_limit_pct:
                return PhaseResult("daily_breach", day, trades, equity, max_dd,
                                   max(best_day, daily_pnl), min(worst_day, daily_pnl))
            if equity >= cfg.phase_target_pct:
                return PhaseResult("success", day, trades, equity, max_dd,
                                   max(best_day, daily_pnl), min(worst_day, daily_pnl))
            if equity <= cfg.total_stop_pct:
                return PhaseResult("strategy_stop", day, trades, equity, max_dd,
                                   max(best_day, daily_pnl), min(worst_day, daily_pnl))
            if daily_pnl <= cfg.daily_stop_pct or daily_pnl >= cfg.daily_target_pct:
                break
        best_day = max(best_day, daily_pnl)
        worst_day = min(worst_day, daily_pnl)

    return PhaseResult("timeout", cfg.max_days, trades, equity, max_dd, best_day, worst_day)


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return float("nan")
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(round(pct / 100.0 * (len(ordered) - 1)))))
    return ordered[index]


def run_config(cfg: Config, sims: int, seed: int) -> dict:
    rng = random.Random(seed)
    results = [simulate_phase(cfg, rng) for _ in range(sims)]
    successes = [r for r in results if r.outcome == "success"]
    outcomes: dict[str, int] = {}
    for r in results:
        outcomes[r.outcome] = outcomes.get(r.outcome, 0) + 1

    def rate(name: str) -> float:
        return outcomes.get(name, 0) / sims

    summary = {
        "config": asdict(cfg),
        "expectancy_r_per_trade": round(cfg.expectancy_r, 4),
        "expectancy_pct_per_trade": round(cfg.expectancy_r * cfg.risk_pct, 4),
        "max_daily_gain_pct": round(cfg.trades_per_day * cfg.win_pct, 4),
        "max_daily_loss_pct": round(cfg.trades_per_day * cfg.loss_pct, 4),
        "sims": sims,
        "seed": seed,
        "success_rate": round(rate("success"), 4),
        "strategy_stop_rate": round(rate("strategy_stop"), 4),
        "timeout_rate": round(rate("timeout"), 4),
        "daily_breach_rate": round(rate("daily_breach"), 4),
        "overall_breach_rate": round(rate("overall_breach"), 4),
        "median_days_success": statistics.median([r.days for r in successes]) if successes else None,
        "p90_days_success": percentile([float(r.days) for r in successes], 90) if successes else None,
        "median_trades_success": statistics.median([r.trades for r in successes]) if successes else None,
        "median_max_drawdown_pct": round(statistics.median([r.max_drawdown_pct for r in results]), 3),
        "p95_max_drawdown_pct": round(percentile([r.max_drawdown_pct for r in results], 95), 3),
        "median_best_day_pct": round(statistics.median([r.best_day_pct for r in results]), 3),
        "consistency_breach_rate_success": (
            round(sum(1 for r in successes if (r.consistency_ratio or 0) > 0.40) / len(successes), 4)
            if successes else None
        ),
        "four_phase_success_if_independent": round(rate("success") ** 4, 4),
    }
    return summary


def default_configs() -> list[Config]:
    configs: list[Config] = []
    for win_rate in (0.40, 0.45, 0.50, 0.55):
        configs.append(Config("variant1-trend-pullback", 0.35, 1.8, 2, win_rate))
        configs.append(Config("variant2-breakout", 0.30, 2.0, 2, win_rate))
    # Citlivosť na náklady pri win rate 50 %
    for cost_r in (0.0, 0.15):
        configs.append(Config("variant1-trend-pullback", 0.35, 1.8, 2, 0.50, cost_r=cost_r))
        configs.append(Config("variant2-breakout", 0.30, 2.0, 2, 0.50, cost_r=cost_r))
    return configs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sims", type=int, default=20000)
    parser.add_argument("--seed", type=int, default=20261212)
    parser.add_argument("--json", type=Path, default=Path("results/monte-carlo.json"))
    parser.add_argument("--csv", type=Path, default=Path("results/monte-carlo.csv"))
    args = parser.parse_args()

    summaries = []
    for index, cfg in enumerate(default_configs()):
        # Iný, ale deterministický seed pre každú konfiguráciu
        summaries.append(run_config(cfg, args.sims, args.seed + index))

    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(summaries, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    fieldnames = [
        "name", "win_rate", "cost_r", "risk_pct", "rr", "expectancy_r_per_trade",
        "success_rate", "strategy_stop_rate", "timeout_rate",
        "median_days_success", "p90_days_success", "median_trades_success",
        "median_max_drawdown_pct", "p95_max_drawdown_pct",
        "consistency_breach_rate_success", "four_phase_success_if_independent",
    ]
    with args.csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for summary in summaries:
            row = {key: summary["config"].get(key, summary.get(key)) for key in fieldnames}
            writer.writerow(row)

    for summary in summaries:
        cfg = summary["config"]
        print(
            f"{cfg['name']} WR={cfg['win_rate']:.0%} cost={cfg['cost_r']}R "
            f"success={summary['success_rate']:.1%} stop={summary['strategy_stop_rate']:.1%} "
            f"timeout={summary['timeout_rate']:.1%} median_days={summary['median_days_success']} "
            f"4phase={summary['four_phase_success_if_independent']:.1%}"
        )


if __name__ == "__main__":
    main()
