"""Compare targeting methods on the development customers only.

Run with `make phase3`. The held-back customers are never loaded here.

HOW THE UPLIFT METHOD IS CHOSEN. Written before any real comparison was run:
  1. The measure is extra visits against no email, averaged over the four volumes.
  2. Find the method with the highest average.
  3. Choose the simplest method that is within one standard error of it, using the
     order in models.UPLIFT. A complex method has to earn its place.
"""

import datetime as dt
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from sklearn.model_selection import StratifiedKFold

from uplift import checks, config, data, evaluate, models, policy
from uplift.data import MENS, NONE, WOMENS

VOLUMES = (0.1, 0.3, 0.5, 1.0)
REPEATS, FOLDS = 10, 5
OUTCOMES = ("visit", "conversion", "spend")
RANDOM, RULE = "random pick, men's", "simple rule"


# --- Repeated cross-validation ----------------------------------------------------

def folds(arm: np.ndarray, repeat: int) -> list[tuple[np.ndarray, np.ndarray]]:
    cv = StratifiedKFold(FOLDS, shuffle=True, random_state=config.SEED_CV + repeat)
    return list(cv.split(arm, arm))


def predict_fold(x, arm, y, repeat: int, fold: int) -> dict:
    """Train on four fifths and predict the other fifth. Runs in its own process."""
    train, test = folds(arm, repeat)[fold]
    args = (x[train], arm[train], y[train], x[test], config.SEED_CV + 100 * repeat + fold)
    return {name: method(*args) for name, method in (models.UPLIFT | models.LIKELY).items()}


def out_of_fold(x, arm, y, repeats: int = REPEATS) -> list[dict]:
    """For each repeat, predictions for every customer from models that never saw them."""
    with ProcessPoolExecutor(7) as pool:
        jobs = {(r, f): pool.submit(predict_fold, x, arm, y, r, f)
                for r in range(repeats) for f in range(FOLDS)}
        out = []
        for r in range(repeats):
            full = {}
            for f, (_, test) in enumerate(folds(arm, r)):
                for name, p in jobs[r, f].result().items():
                    full.setdefault(name, np.full((len(arm), *p.shape[1:]), np.nan))[test] = p
            out.append(full)
    return out


def all_choices(predictions: dict, bought_mens, recency, arm, repeat: int) -> dict:
    """Every policy at every volume. Top shares are taken inside each fold, because
    scores from different models are not on exactly the same scale."""
    n = len(arm)
    out = {}
    for v in VOLUMES:
        picks = {name: np.zeros(n, int) for name in [RANDOM, RULE, *models.LIKELY, *models.UPLIFT]}
        for f, (_, test) in enumerate(folds(arm, repeat)):
            seed = (config.SEED_POLICY, repeat, f)
            picks[RANDOM][test] = policy.random_pick(len(test), v, seed)
            picks[RULE][test] = policy.simple_rule(bought_mens[test], recency[test], v, seed)
            for name in models.LIKELY:
                picks[name][test] = policy.likely_visitor_pick(predictions[name][test], v, seed)
            for name in models.UPLIFT:
                picks[name][test] = policy.uplift_pick(predictions[name][test], v, seed)
        out |= {(name, v): p for name, p in picks.items()}
    return out


def over_repeats(results: list[dict]) -> dict:
    """Average over the repeats. The interval covers the luck of who was in the test.

    `split_sd` shows how much the answer moves when only the random split changes.
    """
    value = np.array([r["value"] for r in results])
    se = float(np.sqrt(np.mean([r["se"] ** 2 for r in results])))
    mean = float(value.mean())
    return {"value": mean, "low": mean - checks.Z95 * se, "high": mean + checks.Z95 * se, "se": se,
            "split_sd": float(value.std(ddof=1)), "split_min": float(value.min()),
            "split_max": float(value.max()), "differ": float(np.mean([r["differ"] for r in results])),
            "skipped": float(np.mean([r["skipped"] for r in results]))}


def choose_method(gains: dict, gap_to_best) -> tuple[str, str, dict]:
    """Apply the rule at the top of this file. `gains` maps method to its average gain."""
    best = max(gains, key=gains.get)
    detail = {}
    for name in gains:
        behind, se = (0.0, 0.0) if name == best else gap_to_best(name, best)
        detail[name] = {"average_gain": gains[name], "behind_best": behind, "se": se}
    chosen = next(n for n in gains if detail[n]["behind_best"] <= detail[n]["se"])
    return chosen, best, detail


# --- Do predictions match what happened? ----------------------------------------------

def calibration(lift, arm, y, a: int, b: int) -> dict:
    """Compare predicted and real lift of email `a` over `b`.

    Slope: 1 means predicted differences between customers are the right size, 0 means
    they are noise, and between 0 and 1 means they point the right way but are too big.
    """
    use = (arm == a) | (arm == b)
    lift_used, sent, y_used = lift[use], (arm[use] == a).astype(float), y[use]
    centered = lift_used - lift_used.mean()
    fit = sm.OLS(y_used, np.column_stack([np.ones(len(y_used)), centered, sent, sent * centered])).fit(cov_type="HC1")
    low, high = fit.conf_int()[3]
    fifth = pd.qcut(pd.Series(lift_used).rank(method="first"), 5, labels=False).to_numpy()
    table = []
    for q in range(5):
        m = fifth == q
        table.append({"predicted": float(lift_used[m].mean())}
                     | checks.diff_in_means(y_used[m & (sent == 1)], y_used[m & (sent == 0)]))
    return {"slope": float(fit.params[3]), "low": float(low), "high": float(high), "fifths": table}


# --- Who responds? ----------------------------------------------------------------

def customer_kinds(df: pd.DataFrame) -> dict[str, pd.Series]:
    """Simple groups, fixed in advance."""
    bought = np.select([(df["mens"] == 1) & (df["womens"] == 1), df["mens"] == 1], ["both", "men's only"], "women's only")
    recency = pd.cut(df["recency"], [0, 4, 8, 12], labels=["1 to 4 months", "5 to 8 months", "9 to 12 months"])
    return {
        "bought before": pd.Series(bought, df.index),
        "last purchase": recency.astype(str),
        "past-year spend": pd.Series(np.where(df["history"] > df["history"].median(), "above the middle", "below the middle"), df.index),
        "new customer": df["newbie"].map({1: "new", 0: "not new"}),
        "channel": df["channel"],
        "area": df["zip_code"].replace("Surburban", "Suburban"),
    }


CONTRASTS = {"men's vs none": (MENS, NONE), "women's vs none": (WOMENS, NONE), "men's vs women's": (MENS, WOMENS)}


def who_responds(df, arm, y, halves: int = 500) -> dict:
    """Lift by kind of customer, with a test of whether it really differs between kinds.

    `same_sign`: how often a random half of the customers gives the same direction.
    """
    rng = np.random.default_rng(config.SEED_CHECKS)
    half = [rng.permutation(len(df)) < len(df) // 2 for _ in range(halves)]
    out = {}
    for feature, level in customer_kinds(df).items():
        level = level.to_numpy()
        out[feature] = {}
        for contrast, (a, b) in CONTRASTS.items():
            rows = {}
            for name in sorted(set(level)):
                sent, not_sent = (level == name) & (arm == a), (level == name) & (arm == b)
                r = checks.diff_in_means(y[sent], y[not_sent])
                signs = [np.sign(y[sent & h].mean() - y[not_sent & h].mean()) for h in half]
                rows[name] = r | {"customers": int((level == name).sum()),
                                  "same_sign": float(np.mean(np.array(signs) == np.sign(r["diff"])))}
            d, w = np.array([r["diff"] for r in rows.values()]), np.array([r["se"] ** -2 for r in rows.values()])
            spread = float(np.sum(w * (d - np.average(d, weights=w)) ** 2))
            out[feature][contrast] = {"levels": rows, "p": float(stats.chi2.sf(spread, len(d) - 1))}
    return out


# --- Report ---------------------------------------------------------------------

def build_report() -> dict:
    df = data.load_hillstrom_dev()
    x, arm = data.hillstrom_features(df).to_numpy(), df["segment"].map(data.EMAIL_CODES).to_numpy()
    y = {o: df[o].to_numpy(float) for o in OUTCOMES}
    n, nobody = len(df), np.zeros(len(df), int)

    predictions = out_of_fold(x, arm, y["visit"])
    choices = [all_choices(p, df["mens"].to_numpy(), df["recency"].to_numpy(), arm, r) for r, p in enumerate(predictions)]
    methods = [RANDOM, RULE, *models.LIKELY, *models.UPLIFT]

    def gap(one, other, o="visit"):
        """`one` and `other` are (method, volume), or a fixed choice for everyone."""
        pick = lambda c, k: c[k] if isinstance(k, tuple) else k
        return over_repeats([evaluate.policy_gap(pick(c, one), pick(c, other), arm, y[o]) for c in choices])

    everyone = {"men's to all": np.full(n, MENS), "women's to all": np.full(n, WOMENS)}
    gains = [{"method": m, "volume": 1.0, "outcome": o} | gap(p, nobody, o) for m, p in everyone.items() for o in OUTCOMES]
    gains += [{"method": m, "volume": v, "outcome": o} | gap((m, v), nobody, o)
              for m in methods for v in VOLUMES for o in OUTCOMES]

    average = {m: float(np.mean([g["value"] for g in gains if g["method"] == m and g["outcome"] == "visit"])) for m in models.UPLIFT}

    def gap_to_best(name, best):
        parts = [gap((best, v), (name, v)) for v in VOLUMES]
        # Adding the errors as if they always move together gives the cautious answer.
        return float(np.mean([p["value"] for p in parts])), float(np.mean([p["se"] for p in parts]))

    chosen, best, selection = choose_method(average, gap_to_best)
    head_to_head = [{"versus": m, "volume": v, "outcome": o} | gap((chosen, v), (m, v), o)
                    for m in [RANDOM, RULE, *models.LIKELY] for v in VOLUMES for o in OUTCOMES]

    lift = {m: np.mean([p[m] for p in predictions], axis=0) for m in models.UPLIFT}
    column = {MENS: 0, WOMENS: 1}
    slopes = {m: {c: calibration(lift[m][:, column[a]] - (lift[m][:, column[b]] if b else 0), arm, y["visit"], a, b)
                  for c, (a, b) in CONTRASTS.items()} for m in models.UPLIFT}
    womens_share = {m: float(np.mean([(c[m, 1.0] == WOMENS).mean() for c in choices])) for m in [RULE, *models.UPLIFT]}
    return {
        "customers": n, "repeats": REPEATS, "folds": FOLDS, "chosen": chosen, "highest_average": best,
        "selection": selection, "gains": gains, "head_to_head": head_to_head, "calibration": slopes,
        "share_given_womens_email_at_100": womens_share, "who_responds": who_responds(df, arm, y["visit"]),
    }


def as_markdown(r: dict) -> str:
    k = 1000
    rng = lambda g, m=k, f=".1f": f"{g['value'] * m:{f}} ({g['low'] * m:{f}} to {g['high'] * m:{f}})"
    get = lambda m, v, o: next(g for g in r["gains"] if (g["method"], g["volume"], g["outcome"]) == (m, v, o))
    methods = [RANDOM, RULE, *models.LIKELY, *models.UPLIFT]
    out = ["# Phase 3 results: targeting methods, development customers only", "",
           f"Made by `make phase3` on {r['made_on']}, code version `{r['code_version']}`. {r['customers']:,} customers, "
           f"{r['folds']}-fold cross-validation repeated {r['repeats']} times. The held-back customers were not used.", "",
           "Intervals are 95%. They cover the luck of who was in the test. **These results helped choose the method, "
           "so they are not the final answer.**", "",
           "## Extra visits per 1,000 customers, compared with no email", "",
           "| Method | " + " | ".join(f"Email {v:.0%}" for v in VOLUMES) + " |", "|---|" + "---|" * len(VOLUMES)]
    for m in methods:
        out.append(f"| {m} | " + " | ".join(rng(get(m, v, "visit")) for v in VOLUMES) + " |")
    for m in ("men's to all", "women's to all"):
        out.append(f"| {m} | | | | {rng(get(m, 1.0, 'visit'))} |")
    out += ["", "How much each answer moves when only the random split changes (standard deviation over repeats):", "",
            "| Method | " + " | ".join(f"Email {v:.0%}" for v in VOLUMES) + " |", "|---|" + "---|" * len(VOLUMES)]
    for m in methods:
        out.append(f"| {m} | " + " | ".join(f"{get(m, v, 'visit')['split_sd'] * k:.1f}" for v in VOLUMES) + " |")
    out += ["", "## Which uplift method was chosen", "",
            f"Highest average: **{r['highest_average']}**. Chosen by the rule fixed in advance (simplest within one standard "
            f"error of the highest): **{r['chosen']}**.", "",
            "| Method, simplest first | Average gain over volumes | Behind the highest | Standard error |", "|---|---|---|---|"]
    for m, d in r["selection"].items():
        out.append(f"| {m} | {d['average_gain'] * k:.1f} | {d['behind_best'] * k:.1f} | {d['se'] * k:.1f} |")
    out += ["", f"## {r['chosen']} against the simpler policies, same number of emails", ""]
    for o, m, f, label in (("visit", k, ".1f", "Extra visits per 1,000"), ("conversion", k, ".1f", "Extra buyers per 1,000"),
                           ("spend", 1, ".2f", "Extra spend per customer, $")):
        out += [f"**{label}**", "", "| Compared with | " + " | ".join(f"Email {v:.0%}" for v in VOLUMES) + " |", "|---|" + "---|" * len(VOLUMES)]
        for other in [RANDOM, RULE, *models.LIKELY]:
            cells = [rng(next(h for h in r["head_to_head"] if (h["versus"], h["volume"], h["outcome"]) == (other, v, o)), m, f) for v in VOLUMES]
            out.append(f"| {other} | " + " | ".join(cells) + " |")
        out.append("")
    most = max(g["skipped"] for g in r["gains"] + r["head_to_head"])
    out += [f"Groups too small to score hold at most {most:.3%} of customers in any comparison and count as no difference.", "",
            "At 100%, random pick and likely visitors are the same as sending the men's email to everyone.", "",
            "Share given the women's email when everyone gets one: "
            + ", ".join(f"{m} {s:.0%}" for m, s in r["share_given_womens_email_at_100"].items()) + ".", "",
            "## Do predicted lifts match real ones?", "",
            "Slope of real on predicted lift. 1 is right, 0 is noise, between 0 and 1 is the right direction but exaggerated.", "",
            "| Method | " + " | ".join(CONTRASTS) + " |", "|---|---|---|---|"]
    for m, c in r["calibration"].items():
        out.append(f"| {m} | " + " | ".join(f"{s['slope']:.2f} ({s['low']:.2f} to {s['high']:.2f})" for s in c.values()) + " |")
    out += ["", f"{r['chosen']}, customers in fifths from lowest to highest predicted lift. Visits per 1,000:", "",
            "| Comparison | Fifth | Predicted | Real |", "|---|---|---|---|"]
    for c, s in r["calibration"][r["chosen"]].items():
        for i, q in enumerate(s["fifths"], 1):
            out.append(f"| {c} | {i} | {q['predicted'] * k:.1f} | {q['diff'] * k:.1f} ({q['low'] * k:.1f} to {q['high'] * k:.1f}) |")
    tests = sum(len(c) for c in r["who_responds"].values())
    out += ["", "## Who responds", "",
            f"Extra visits per 1,000. The p value asks whether lift differs between the kinds. With {tests} such tests, "
            f"only p below {0.05 / tests:.4f} is treated as real. The last column is how often a random half of the customers "
            "shows the same direction.", "", "| Customers | Comparison | Kind | Number | Extra visits | p | Same direction |", "|---|---|---|---|---|---|---|"]
    for feature, contrasts in r["who_responds"].items():
        for c, t in contrasts.items():
            for name, q in t["levels"].items():
                out.append(f"| {feature} | {c} | {name} | {q['customers']:,} | {q['diff'] * k:.1f} ({q['low'] * k:.1f} to {q['high'] * k:.1f}) "
                           f"| {t['p']:.4f} | {q['same_sign']:.0%} |")
    return "\n".join(out) + "\n"


def main() -> None:
    report = {"made_on": f"{dt.date.today()}", "code_version": data.code_version()} | build_report()
    (config.RESULTS_DIR / "phase3.json").write_text(json.dumps(report, indent=1) + "\n")
    (config.RESULTS_DIR / "phase3.md").write_text(as_markdown(report))
    print(f"Wrote {config.RESULTS_DIR / 'phase3.md'}")


if __name__ == "__main__":
    main()
