import numpy as np
import pytest
from sklift.metrics import perfect_qini_curve, qini_auc_score
from sklift.metrics import qini_curve as library_qini_curve

from uplift import checks, data, evaluate, policy, simulate


@pytest.fixture(scope="module")
def results():
    return simulate.run_all(real_data=data.has_hillstrom_dev())


def assert_estimates_are_right(r):
    # Average estimate within 4 standard errors of the truth.
    assert abs(r["average_estimate"] - r["truth"]) < 4 * r["error_of_average"]


# --- Known truth ----------------------------------------------------------------

@pytest.mark.parametrize("contrast", ["value of match", "match vs nothing", "match vs men's to all"])
@pytest.mark.parametrize("outcome", ["visit", "conversion", "spend"])
def test_policy_estimates_recover_the_truth(results, contrast, outcome):
    r = results["policy"][f"{contrast}, {outcome}"]
    assert_estimates_are_right(r)
    assert r["stated_spread"] == pytest.approx(r["real_spread"], rel=0.06)
    assert r["intervals_with_truth"] == pytest.approx(0.95, abs=0.015)


def test_qini_recovers_the_truth(results):
    r = results["qini"]["Qini, best"]
    assert_estimates_are_right(r)
    assert r["intervals_with_truth"] == pytest.approx(0.95, abs=0.025)


def test_weights_fix_unequal_chance_of_treatment(results):
    fixed = results["unequal"]["treat all, with weights"]
    assert_estimates_are_right(fixed)
    assert fixed["intervals_with_truth"] == pytest.approx(0.95, abs=0.015)
    # Without weights the answer is clearly wrong, so this test has teeth.
    assert results["unequal"]["treat all, no weights"]["intervals_with_truth"] < 0.5


# --- Cases where the answer must be zero --------------------------------------------

@pytest.mark.parametrize("name", ["two random picks of 30%", "match vs nothing, shuffled labels"])
def test_no_gain_from_random_picks_or_shuffled_labels(results, name):
    r = results["zero"][name]
    assert_estimates_are_right(r)
    assert r["intervals_with_truth"] == pytest.approx(0.95, abs=0.015)


@pytest.mark.parametrize("name", ["random", "shuffled labels"])
def test_qini_is_zero_for_random_scores_and_shuffled_labels(results, name):
    r = results["qini"][f"Qini, {name}"]
    assert_estimates_are_right(r)
    assert r["intervals_with_truth"] == pytest.approx(0.95, abs=0.025)


@pytest.mark.skipif(not data.has_hillstrom_dev(), reason="run `make phase1` first")
@pytest.mark.parametrize("outcome", ["visit", "conversion", "spend"])
def test_shuffled_real_data_shows_no_gain(results, outcome):
    r = results["real_shuffled"][f"real data, shuffled labels, {outcome}"]
    assert_estimates_are_right(r)
    assert r["intervals_with_truth"] == pytest.approx(0.95, abs=0.015)


# --- Exact answers ----------------------------------------------------------------

def test_policy_gap_by_hand():
    # Customers 1-40: policy sends A, other sends nothing. Customers 41-60: both send nothing.
    chosen, nothing = ["A"] * 40 + ["none"] * 20, ["none"] * 60
    assigned = ["A"] * 20 + ["none"] * 20 + ["A", "none"] * 10
    y = [1, 0] * 10 + [0] * 20 + [1] * 20
    r = evaluate.policy_gap(chosen, nothing, assigned, y)
    assert r["value"] == pytest.approx(2 / 3 * 0.5)
    assert r["differ"] == pytest.approx(2 / 3)
    # Noise: (2/3)^2 x (variance 5/19, over 20 customers). Mix: (2/3 x 0.25 - (1/3)^2) / 60.
    assert r["se"] == pytest.approx(np.sqrt((2 / 3) ** 2 * 5 / 19 / 20 + (2 / 3 * 0.25 - 1 / 9) / 60))


def test_tiny_groups_are_skipped_and_counted_but_large_ones_are_an_error():
    d = simulate.fake_test(10_000, np.random.default_rng(0))
    chosen, nothing = np.full(10_000, 1), np.zeros(10_000, int)
    plain = evaluate.policy_gap(chosen, nothing, d["assigned"], d["visit"])
    chosen[:3] = 2  # three customers get the other email
    r = evaluate.policy_gap(chosen, nothing, d["assigned"], d["visit"])
    assert plain["skipped"] == 0 and r["skipped"] == pytest.approx(0.0003)
    assert r["value"] == pytest.approx(plain["value"], abs=0.0002)
    with pytest.raises(ValueError):
        evaluate.policy_gap(["A"] * 100, ["none"] * 100, ["none"] * 100, [0, 1] * 50)


def test_email_everyone_equals_the_simple_difference_in_means():
    d = simulate.fake_test(5000, np.random.default_rng(0))
    r = evaluate.policy_gap(np.full(5000, 1), np.full(5000, 0), d["assigned"], d["visit"])
    simple = checks.diff_in_means(d["visit"][d["assigned"] == 1], d["visit"][d["assigned"] == 0])
    assert (r["value"], r["se"]) == pytest.approx((simple["diff"], simple["se"]))


def test_same_policy_twice_has_no_gap_and_no_noise():
    d = simulate.fake_test(500, np.random.default_rng(0))
    r = evaluate.policy_gap(np.full(500, 1), np.full(500, 1), d["assigned"], d["visit"])
    assert (r["value"], r["se"], r["differ"]) == (0, 0, 0)


def test_refuses_to_score_a_choice_nobody_got():
    with pytest.raises(ValueError):
        evaluate.policy_value(["A"] * 4, ["none"] * 4, [0, 1, 0, 1])


def test_real_error_matches_the_phase_1_forecast(results):
    """Phase 1 chose the split with a formula. Check it against the simulated error."""
    kinds_that_differ = simulate.KIND_SHARE[1]  # match and men's-to-all differ here only
    v = [p * (1 - p) for p in simulate.VISIT[[1, 2], 1]]
    forecast = checks.smallest_gap(32_000, kinds_that_differ, *v, 1 / 3, 1 / 3) / 2.8016
    real = results["policy"]["match vs men's to all, visit"]["real_spread"]
    assert real == pytest.approx(forecast, rel=0.06)


def test_top_share():
    assert policy.top_share([1, 5, 3, 4], 0.5, seed=0).tolist() == [False, True, False, True]
    tied = policy.top_share(np.zeros(1000), 0.3, seed=0)
    assert tied.sum() == 300
    assert 100 < tied[:500].sum() < 200  # ties are not simply taken from the top of the file


# --- Same input, established library ---------------------------------------------------

@pytest.mark.parametrize("tied_scores", [False, True])
def test_qini_matches_scikit_uplift(tied_scores):
    rng = np.random.default_rng(6)
    n = 4000
    u, treated = rng.random(n), (rng.random(n) < 0.6).astype(int)
    y = (rng.random(n) < 0.1 + 0.2 * u * treated).astype(int)
    score = u.round(1) if tied_scores else u
    share, gain = evaluate.qini_curve(score, treated, y)
    count, extra = library_qini_curve(y, score, treated)
    # Same curve. Theirs is in counts, ours is per customer.
    assert share * n == pytest.approx(count)
    assert gain * treated.sum() == pytest.approx(extra)
    # Same area. Theirs is divided by the area of a perfect ranking, ours is not.
    x, best = perfect_qini_curve(y, treated)
    perfect_area = np.trapezoid(best, x) - x[-1] * best[-1] / 2
    ours = evaluate.qini(score, treated, y) * n * treated.sum() / perfect_area
    assert ours == pytest.approx(qini_auc_score(y, score, treated))
