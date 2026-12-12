#!/usr/bin/env python3
"""Testy Monte Carlo simulátora. Spustenie: python3 -m pytest tests/ alebo python3 tests/test_monte_carlo.py"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from monte_carlo import Config, run_config, simulate_phase  # noqa: E402


class AlwaysWin(random.Random):
    def random(self):  # noqa: D102
        return 0.0


class AlwaysLose(random.Random):
    def random(self):  # noqa: D102
        return 0.999999


def test_always_win_succeeds():
    cfg = Config("v1", 0.35, 1.8, 2, 0.50)
    result = simulate_phase(cfg, AlwaysWin())
    assert result.outcome == "success"
    # výhra netto (1,8-0,05)*0,35 = 0,6125 %; na +5 % treba 9 výhier
    assert result.trades == 9
    assert result.days == 5
    assert result.best_day_pct <= 2 * cfg.win_pct + 1e-9


def test_always_lose_hits_strategy_stop_not_breach():
    cfg = Config("v1", 0.35, 1.8, 2, 0.50)
    result = simulate_phase(cfg, AlwaysLose())
    assert result.outcome == "strategy_stop"
    # prehra netto -(1,05)*0,35 = -0,3675 %; stop -4 % po 11 prehrách
    assert result.trades == 11
    assert result.final_pct > -10.0


def test_expectancy_formula():
    cfg = Config("v1", 0.35, 1.8, 2, 0.50, cost_r=0.05)
    assert abs(cfg.expectancy_r - 0.35) < 1e-9
    cfg2 = Config("v2", 0.30, 2.0, 2, 0.45, cost_r=0.05)
    assert abs(cfg2.expectancy_r - (0.45 * 1.95 - 0.55 * 1.05)) < 1e-9


def test_daily_limits_not_binding_at_proposed_risk():
    # Pri 2 obchodoch denne denný cieľ +1,8 % ani stop -1,2 % nemôžu nastať.
    # Test to dokumentuje, aby to v správe nebolo prehliadnuté.
    v1 = Config("v1", 0.35, 1.8, 2, 0.50)
    assert 2 * v1.win_pct < v1.daily_target_pct
    assert 2 * v1.loss_pct > v1.daily_stop_pct
    v2 = Config("v2", 0.30, 2.0, 2, 0.50)
    assert 2 * v2.win_pct < v2.daily_target_pct
    assert 2 * v2.loss_pct > v2.daily_stop_pct


def test_run_config_reproducible():
    cfg = Config("v1", 0.35, 1.8, 2, 0.50)
    first = run_config(cfg, 2000, 123)
    second = run_config(cfg, 2000, 123)
    assert first == second
    assert 0.0 < first["success_rate"] < 1.0


if __name__ == "__main__":
    test_always_win_succeeds()
    test_always_lose_hits_strategy_stop_not_breach()
    test_expectancy_formula()
    test_daily_limits_not_binding_at_proposed_risk()
    test_run_config_reproducible()
    print("OK 5 tests")
