"""How much data does uplift need before it beats the common approach? (Criteo)

Run with `make scale`. Train on random samples of growing size, repeat each size, and
score every model on the same 4 million test rows that are never trained on.

FIXED BEFORE ANY RESULT WAS SEEN:
  * Main volume: treat the top 30%. Also reported: 10% and 50%.
  * Main comparison: each uplift method against the likely visitors model of the same
    family (LightGBM or logistic).
  * Uplift is "reliably better" at a size when it wins in at least 95% of the repeats
    AND the 95% interval for the average difference is above zero. That interval covers
    both the luck of the training sample and the luck of the test rows.
  * Model settings are the same at every size.

ADDED AFTER SEEING THE FIRST RESULTS, as checks on them:
  * The 10% comparison without weights. At first only 30% had this check.
  * A few runs with larger trees, in case small trees held the uplift models back.

Criteo changed the sampling, so results are shown as the share of all extra visits
that a policy captures. They say nothing about how well the ads really worked.
"""

import datetime as dt
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

import lightgbm as lgb
import numpy as np
import pandas as pd

from uplift import checks, config, data, evaluate, policy
from uplift.models import TREES, lift_model, visit_model

SIZES = {10_000: 20, 30_000: 20, 100_000: 20, 300_000: 20, 1_000_000: 10, 3_000_000: 5}  # size: repeats
VOLUMES = (0.1, 0.3, 0.5)
MAIN_VOLUME = 0.3
RIVAL = {
    "two-model, logistic": "likely visitors, logistic",
    "two-model, LightGBM": "likely visitors, LightGBM",
    "X-learner, LightGBM": "likely visitors, LightGBM",
}
LARGER_TREES = {"n_estimators": 300, "num_leaves": 31}
LARGER_TREE_RUNS = {1_000_000: 5}
PROPENSITY_ROWS = 2_000_000
FOLDER = config.WORK_DIR / "criteo_arrays"


# --- Arrays on disk, shared by all processes -----------------------------------------

def prepare() -> None:
    """Save training pool and test rows as plain arrays, and work out test weights."""
    if (FOLDER / "test_weight.npy").exists():
        return
    FOLDER.mkdir(parents=True, exist_ok=True)
    df = data.load_criteo([*data.CRITEO_FEATURES, "treatment", "visit"])
    is_test = np.zeros(len(df), bool)
    is_test[data.criteo_test_rows(len(df))] = True
    x = df[data.CRITEO_FEATURES].to_numpy("float32")
    for name, rows in (("train", ~is_test), ("test", is_test)):
        np.save(FOLDER / f"{name}_x.npy", x[rows])
        np.save(FOLDER / f"{name}_t.npy", df["treatment"].to_numpy()[rows])
        np.save(FOLDER / f"{name}_y.npy", df["visit"].to_numpy()[rows])
    del df, x
    np.save(FOLDER / "test_weight.npy", test_weights())


def test_weights() -> np.ndarray:
    """1 / (chance of the group each test row got), learned from the training pool.

    Phase 1 found that features partly predict treatment, so test rows need weights.
    """
    x, t = load("train_x"), load("train_t")
    rows = np.sort(np.random.default_rng(config.SEED_CHECKS).choice(len(t), PROPENSITY_ROWS, replace=False))
    model = lgb.LGBMClassifier(**TREES | {"n_jobs": 6}, random_state=config.SEED_CHECKS).fit(x[rows], t[rows])
    chance = model.predict_proba(load("test_x"))[:, 1]
    return 1 / np.where(load("test_t") == 1, chance, 1 - chance)


def load(name: str) -> np.ndarray:
    return np.load(FOLDER / f"{name}.npy", mmap_mode="r")


# --- One training run ----------------------------------------------------------------

def fit_scores(x, t, y, x_test, seed: int, trees: dict | None = None) -> dict[str, np.ndarray]:
    """Scores for the test rows from each method. Higher means treat first."""
    def visits(kind):
        model = visit_model(kind, seed)
        return model.set_params(**trees) if trees and kind == "lightgbm" else model

    def lifts():
        model = lift_model("lightgbm", seed)
        return model.set_params(**trees) if trees else model

    def in_parts(predict, rows):
        """Predict half a million rows at a time, to keep memory low."""
        return np.concatenate([predict(rows[i:i + 500_000]) for i in range(0, len(rows), 500_000)])

    def chance(model, rows):
        return in_parts(lambda part: model.predict_proba(part)[:, 1], rows)

    on = t == 1
    out = {}
    for kind, label in (("logistic", "logistic"), ("lightgbm", "LightGBM")):
        treated, untreated = visits(kind).fit(x[on], y[on]), visits(kind).fit(x[~on], y[~on])
        # The likely visitors model is the treated group's visit model, used on its own.
        out[f"likely visitors, {label}"] = chance(treated, x_test)
        out[f"two-model, {label}"] = out[f"likely visitors, {label}"] - chance(untreated, x_test)
    # X-learner. The lift learned from untreated rows leans on the model of the much larger
    # treated group, so it gets the larger weight (the share treated).
    lift_treated = lifts().fit(x[on], y[on] - chance(untreated, x[on]))
    lift_untreated = lifts().fit(x[~on], chance(treated, x[~on]) - y[~on])
    share = on.mean()
    out["X-learner, LightGBM"] = (
        share * in_parts(lift_untreated.predict, x_test) + (1 - share) * in_parts(lift_treated.predict, x_test))
    return out


def score_policies(scores: dict, t, y, w, seed) -> list[dict]:
    """Gain of each method against treating nobody, and each uplift method against its rival."""
    place = {name: policy.ranking(s, seed) for name, s in scores.items()}
    nobody, rows = np.zeros(len(t), np.int8), []
    for v in VOLUMES:
        pick = {name: (p < round(len(t) * v)).astype(np.int8) for name, p in place.items()}
        pairs = [(name, None) for name in pick] + list(RIVAL.items())
        for name, rival in pairs:
            for weighting, weights in (("weighted", w), ("unweighted", None)):
                if weighting == "unweighted" and v > MAIN_VOLUME:
                    continue
                g = evaluate.policy_gap(pick[name], pick[rival] if rival else nobody, t, y, weights)
                rows.append({"volume": v, "method": name, "versus": rival or "nobody", "weighting": weighting,
                             "value": g["value"], "se": g["se"]})
    return rows


def run_one(size: int, repeat: int, trees: dict | None = None) -> list[dict]:
    start = time.time()
    x, t, y = load("train_x"), load("train_t"), load("train_y")
    rng = np.random.default_rng((config.SEED_CV, size, repeat))
    rows = np.sort(rng.choice(len(t), size, replace=False))
    scores = fit_scores(x[rows], t[rows], y[rows].astype(float), load("test_x"), repeat, trees)
    out = score_policies(scores, load("test_t"), load("test_y"), load("test_weight"), (config.SEED_POLICY, size, repeat))
    return [{"size": size, "repeat": repeat, "seconds": round(time.time() - start, 1)} | r for r in out]


# --- Summary -------------------------------------------------------------------------

def summarize(runs: pd.DataFrame, treat_all: float) -> pd.DataFrame:
    """Average over repeats, as a share of all extra visits in this file."""
    rows = []
    for key, g in runs.groupby(["weighting", "volume", "method", "versus", "size"]):
        value, repeats = g["value"].to_numpy(), len(g)
        # Test noise is shared by all repeats, so averaging does not reduce it.
        se = np.sqrt(np.mean(g["se"] ** 2) + value.var(ddof=1) / repeats)
        low, high = value.mean() - checks.Z95 * se, value.mean() + checks.Z95 * se
        wins = float((value > 0).mean())
        rows.append(dict(zip(["weighting", "volume", "method", "versus", "size"], key)) | {
            "repeats": repeats, "captured": value.mean() / treat_all, "low": low / treat_all, "high": high / treat_all,
            "worst_repeat": value.min() / treat_all, "best_repeat": value.max() / treat_all, "wins": wins,
            "reliably_better": bool(wins >= 0.95 and low > 0) if key[3] != "nobody" else None})
    return pd.DataFrame(rows)


def run_study(sizes: dict[int, int], trees: dict | None = None, workers: int = 6) -> pd.DataFrame:
    """Largest jobs first, so that no core is left waiting on a big one at the end."""
    out, start = [], time.time()
    with ProcessPoolExecutor(workers) as pool:
        jobs = [pool.submit(run_one, s, r, trees) for s in sorted(sizes, reverse=True) for r in range(sizes[s])]
        for i, job in enumerate(as_completed(jobs), 1):
            out += job.result()
            if i % 10 == 0 or i == len(jobs):
                print(f"{i} of {len(jobs)} runs done, {time.time() - start:.0f} seconds", flush=True)
    return pd.DataFrame(out).sort_values(["size", "repeat"], kind="stable").reset_index(drop=True)


def as_markdown(r: dict) -> str:
    s = pd.DataFrame(r["summary"])
    size = lambda n: f"{n:,}"
    cell = lambda g: f"{g.captured:.1%} ({g.low:.1%} to {g.high:.1%})"
    pct = lambda g: f"{g.captured * 100:+.1f} ({g.low * 100:+.1f} to {g.high * 100:+.1f}), wins {g.wins:.0%}" + (" **reliable**" if g.reliably_better else "")
    out = ["# Sample-size study (Criteo)", "",
           f"Made by `make scale` on {r['made_on']}, code version `{r['code_version']}`. Scored on the same {r['test_rows']:,} test rows every time.", "",
           "Numbers are the share of all extra visits in this file that a policy captures. Random picks capture the same share as "
           "they treat, so 30% at 30%. Criteo changed the sampling, so this says nothing about how well the ads really worked.", ""]
    for v in VOLUMES:
        part = s[(s.weighting == "weighted") & (s.volume == v)]
        gains, gaps = part[part.versus == "nobody"], part[part.versus != "nobody"]
        out += [f"## Treat the top {v:.0%}{' (main volume)' if v == MAIN_VOLUME else ''}", "", "Share of extra visits captured:", "",
                "| Training rows | " + " | ".join(gains.method.unique()) + " |", "|---|" + "---|" * gains.method.nunique()]
        out += [f"| {size(n)} | " + " | ".join(cell(x) for x in g.itertuples()) + " |" for n, g in gains.groupby("size")]
        out += ["", "Uplift minus likely visitors, in percentage points of extra visits captured:", "",
                "| Training rows | Repeats | " + " | ".join(gaps.method.unique()) + " |", "|---|---|" + "---|" * gaps.method.nunique()]
        out += [f"| {size(n)} | {g.repeats.iloc[0]} | " + " | ".join(pct(x) for x in g.itertuples()) + " |" for n, g in gaps.groupby("size")]
        out.append("")
    out += ["## Checks added after seeing the first results", ""]
    for v in (0.1, MAIN_VOLUME):
        raw = s[(s.weighting == "unweighted") & (s.versus != "nobody") & (s.volume == v)]
        out += [f"**Without weights for the chance of treatment, top {v:.0%}:**", "",
                "| Training rows | " + " | ".join(raw.method.unique()) + " |", "|---|" + "---|" * raw.method.nunique()]
        out += [f"| {size(n)} | " + " | ".join(pct(x) for x in g.itertuples()) + " |" for n, g in raw.groupby("size")]
        out.append("")
    big = pd.DataFrame(r["larger_trees"])
    big = big[(big.weighting == "weighted") & (big.versus != "nobody") & big.method.str.contains("LightGBM")]
    out += [f"**Larger trees ({LARGER_TREES['n_estimators']} trees of {LARGER_TREES['num_leaves']} leaves), {size(big['size'].iloc[0])} training rows, "
            f"{big.repeats.iloc[0]} repeats:**", "", "| Treated | " + " | ".join(big.method.unique()) + " |", "|---|" + "---|" * big.method.nunique()]
    out += [f"| {v:.0%} | " + " | ".join(pct(x) for x in g.itertuples()) + " |" for v, g in big.groupby("volume")]
    return "\n".join(out) + "\n"


def main() -> None:
    prepare()
    t, y, w = load("test_t"), load("test_y"), load("test_weight")
    one, none = np.ones(len(t), np.int8), np.zeros(len(t), np.int8)
    treat_all = evaluate.policy_gap(one, none, t, y, w)
    runs = run_study(SIZES)
    runs.to_csv(config.WORK_DIR / "scale_runs.csv", index=False)
    summary = summarize(runs, treat_all["value"])
    larger = summarize(run_study(LARGER_TREE_RUNS, LARGER_TREES), treat_all["value"])
    r = {"made_on": f"{dt.date.today()}", "code_version": data.code_version(), "test_rows": len(t),
         "seeds": {"samples": config.SEED_CV, "ties": config.SEED_POLICY, "test_rows": config.SEED_CRITEO_SPLIT},
         "treat_all_gap_in_this_file": treat_all, "summary": json.loads(summary.to_json(orient="records")),
         "larger_trees": json.loads(larger.to_json(orient="records"))}
    (config.RESULTS_DIR / "scale.json").write_text(json.dumps(r, indent=1) + "\n")
    (config.RESULTS_DIR / "scale.md").write_text(as_markdown(r))
    print(as_markdown(r))


if __name__ == "__main__":
    main()
