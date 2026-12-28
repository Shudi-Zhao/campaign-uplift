import numpy as np
import pytest

from uplift import evaluate, models, phase3, policy, simulate
from uplift.data import MENS, NONE, WOMENS


def fake_customers(n, seed, shuffle=False):
    rng = np.random.default_rng(seed)
    d = simulate.fake_test(n, rng)
    kind = d["kind"]
    x = np.column_stack([kind != 1, kind != 0, rng.random(n), rng.random(n)]).astype(float)
    arm = rng.permutation(d["assigned"]) if shuffle else d["assigned"]
    return x, arm, d["visit"].astype(float), kind


@pytest.mark.parametrize("name", models.UPLIFT)
def test_uplift_methods_find_the_right_email(name):
    """In the artificial world each kind of customer has a known best email and lift."""
    x, arm, y, _ = fake_customers(30_000, 0)
    x_new, _, _, kind = fake_customers(3_000, 1)
    lift = models.UPLIFT[name](x, arm, y, x_new, 0)
    truth = (simulate.VISIT[[MENS, WOMENS]] - simulate.VISIT[NONE])[:, kind].T
    # Predictions for one person are noisy, so check the average for each kind. With about
    # 4,500 customers per kind and email, luck alone moves these averages by about 0.008.
    for k in (0, 1):
        assert lift[kind == k].mean(axis=0) == pytest.approx(truth[kind == k][0], abs=0.03)
    clear = kind != 2  # the two emails are almost equal for customers who bought both
    right = np.where(kind == 0, MENS, WOMENS)
    assert (policy.uplift_pick(lift, 1.0, 0) == right)[clear].mean() > 0.98


def test_predictions_never_come_from_a_model_that_saw_the_customer():
    """With shuffled labels there is no lift to find. A leak would show up as a gain."""
    x, arm, y, _ = fake_customers(12_000, 2, shuffle=True)
    gaps = []
    for train, test in phase3.folds(arm, 0):
        assert not set(train) & set(test)
        lift = models.UPLIFT["two-model, LightGBM"](x[train], arm[train], y[train], x[test], 0)
        pick = policy.uplift_pick(lift, 0.3, 0)
        gaps.append(evaluate.policy_gap(pick, np.zeros(len(test)), arm[test], y[test]))
    mean, se = np.mean([g["value"] for g in gaps]), np.sqrt(np.sum([g["se"] ** 2 for g in gaps])) / 5
    assert abs(mean) < 3 * se


def test_policies_send_the_right_number_of_the_right_email():
    lifts = np.array([[0.3, 0.1], [0.0, 0.2], [0.05, 0.01], [-0.1, -0.2]])
    assert policy.uplift_pick(lifts, 0.5, 0).tolist() == [MENS, WOMENS, NONE, NONE]
    assert policy.simple_rule([1, 0, 1, 0], [9, 2, 1, 5], 0.5, 0).tolist() == [NONE, WOMENS, MENS, NONE]
    assert policy.likely_visitor_pick([0.1, 0.9], 0.5, 0).tolist() == [NONE, MENS]
    assert (policy.random_pick(1000, 0.3, 0) == MENS).sum() == 300


def test_choice_rule_prefers_the_simplest_method_close_to_the_best():
    gains = {"simple": 0.9, "middle": 0.5, "complex": 1.0}
    pick = lambda se: phase3.choose_method(gains, lambda name, best: (gains[best] - gains[name], se))[:2]
    assert pick(0.2) == ("simple", "complex")
    assert pick(0.05) == ("complex", "complex")


def test_calibration_slope():
    rng = np.random.default_rng(3)
    n = 60_000
    arm, lift = rng.integers(0, 2, n), rng.uniform(0, 0.2, n)
    y = (rng.random(n) < 0.1 + lift * (arm == MENS)).astype(float)
    right = phase3.calibration(lift, arm, y, MENS, NONE)
    assert right["low"] < 1 < right["high"] and right["low"] > 0.5
    exaggerated = phase3.calibration(2 * lift, arm, y, MENS, NONE)
    assert exaggerated["slope"] == pytest.approx(right["slope"] / 2)
    noise = phase3.calibration(rng.random(n), arm, y, MENS, NONE)
    assert noise["low"] < 0 < noise["high"]
