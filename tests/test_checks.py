import numpy as np
import pandas as pd
import pytest

from uplift import checks


def test_diff_in_means_known_answer():
    out = checks.diff_in_means([1, 1, 0, 0], [0, 0, 0, 0])
    assert out["diff"] == pytest.approx(0.5)
    # Variance of [1,1,0,0] is 1/3, over 4 customers.
    assert out["se"] == pytest.approx(np.sqrt(1 / 12))
    assert out["high"] - out["low"] == pytest.approx(2 * 1.959964 * out["se"], rel=1e-6)


def test_bootstrap_agrees_with_formula():
    rng = np.random.default_rng(0)
    a, b = rng.normal(1, 1, 3000), rng.normal(0, 2, 3000)
    exact = checks.diff_in_means(a, b)
    low, high = checks.bootstrap_interval(a, b, seed=1)
    assert low == pytest.approx(exact["low"], abs=0.01)
    assert high == pytest.approx(exact["high"], abs=0.01)


def make_groups(shift, seed=0, n=6000):
    rng = np.random.default_rng(seed)
    groups = pd.Series(rng.choice(["a", "b", "c"], n))
    x = pd.DataFrame({"x": rng.normal(size=n), "y": rng.normal(size=n)})
    x["x"] += shift * (groups == "a")
    return x, groups


def test_balance_check_passes_fair_groups_and_catches_unfair_ones():
    assert checks.joint_balance_p_value(*make_groups(0)) > 0.01
    assert checks.joint_balance_p_value(*make_groups(0.3)) < 1e-6
    assert checks.balance_table(*make_groups(0.3)).loc["x", "largest_gap"] == pytest.approx(0.3, abs=0.08)


def test_joint_check_false_alarms_are_about_five_percent():
    p = np.array([checks.joint_balance_p_value(*make_groups(0, seed=s, n=600)) for s in range(400)])
    assert 0.02 < (p < 0.05).mean() < 0.09


def test_group_size_check():
    assert checks.group_size_p_value([100, 100, 100], [1 / 3] * 3) == pytest.approx(1)
    assert checks.group_size_p_value([1000, 800, 1000], [1 / 3] * 3) < 0.001


def test_smallest_gap_is_caught_80_percent_of_the_time():
    """Simulate many tests where the true gap is exactly the smallest detectable one."""
    n, differ, base = 30_000, 0.5, 0.15
    gap = checks.smallest_gap(n, differ, base * (1 - base), base * (1 - base), 1 / 3, 1 / 3)
    rng = np.random.default_rng(3)
    caught = 0
    for _ in range(2000):
        n_a, n_b = rng.multinomial(n, [differ / 3, differ / 3, 1 - 2 * differ / 3])[:2]
        # The whole gap comes from the customers treated differently.
        p_a = rng.binomial(n_a, base + gap / differ / 2) / n_a
        p_b = rng.binomial(n_b, base - gap / differ / 2) / n_b
        se = np.sqrt(p_a * (1 - p_a) / n_a + p_b * (1 - p_b) / n_b)
        caught += (p_a - p_b) / se > checks.Z95
    assert caught / 2000 == pytest.approx(0.8, abs=0.03)
