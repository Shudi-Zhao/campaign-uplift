import numpy as np
import pandas as pd
import pytest

from uplift import data, final_test, scale


@pytest.mark.skipif(not data.FILES["hillstrom"]["path"].exists(), reason="run `make data` first")
def test_final_test_runs_on_a_split_of_development_data():
    """A rehearsal. The held-back file is not touched."""
    dev = data.load_hillstrom_dev()
    half = np.random.default_rng(0).permutation(len(dev)) < len(dev) // 2
    r = final_test.score(dev[half], dev[~half])
    assert r["customers"] == (~half).sum()
    # Sending the men's email to everyone must match across all the ways it is computed.
    same = [g["value"] for g in r["gains"] if g["volume"] == 1.0 and g["outcome"] == "visit"
            and g["method"] in ("men's to all", "random pick, men's", final_test.COMMON)]
    assert len(same) == 3 and np.ptp(same) == 0
    chosen = next(g["value"] for g in r["gains"] if (g["method"], g["volume"], g["outcome"]) == (final_test.CHOSEN, 1.0, "visit"))
    assert r["main"]["visit"]["value"] == pytest.approx(chosen - same[0], abs=0.004)
    page = final_test.as_markdown({"made_on": "", "code_version": "", "plan_commit": "", "times_opened": 0} | r)
    assert "nan" not in page


def test_verdict():
    assert [final_test.verdict(*i) for i in ((1, 2), (-2, -1), (-1, 1))] == ["better", "worse", "cannot tell"]


def fake_ads(n, seed):
    """Loyal visitors (x0 high) always come. The ad only works on the others with x1 high."""
    rng = np.random.default_rng(seed)
    x = rng.random((n, 12)).astype("float32")
    t = (rng.random(n) < 0.85).astype("int8")
    loyal, open_to_ads = x[:, 0] > 0.7, (x[:, 0] <= 0.7) & (x[:, 1] > 0.6)
    y = (rng.random(n) < 0.02 + 0.5 * loyal + 0.15 * open_to_ads * t).astype(float)
    return x, t, y


def test_study_finds_uplift_when_likely_visitors_do_not_respond():
    x, t, y = fake_ads(60_000, 0)
    x_test, t_test, y_test = fake_ads(60_000, 1)
    scores = scale.fit_scores(x, t, y, x_test, 0)
    rows = pd.DataFrame(scale.score_policies(scores, t_test, y_test, np.ones(len(t_test)), 0))
    rows = rows[(rows.volume == 0.3) & (rows.weighting == "weighted")]
    treat_all = 0.7 * 0.4 * 0.15
    gain = rows[rows.versus == "nobody"].set_index("method")["value"] / treat_all
    assert gain["two-model, LightGBM"] > 0.9 and gain["X-learner, LightGBM"] > 0.9
    assert gain["likely visitors, LightGBM"] < 0.2
    assert (rows[rows.versus != "nobody"]["value"] > 0).all()


def test_reliably_better_needs_both_wins_and_a_clear_average():
    def result(values, se):
        runs = pd.DataFrame({"size": 1, "repeat": range(len(values)), "volume": 0.3, "method": "m", "versus": "r",
                             "weighting": "weighted", "value": values, "se": se})
        return scale.summarize(runs, 1.0).iloc[0]["reliably_better"]
    assert result([1.0, 1.1] * 10, 0.1)
    assert not result([1.0, 1.1] * 10, 1.0)  # test rows are too noisy
    assert not result([5.0] * 17 + [-1.0] * 3, 0.1)  # loses too often
