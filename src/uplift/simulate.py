"""Check the measuring tools on artificial customers whose true answers are known.

Run with `make phase2`. The tests use the same functions, so the report and the
tests cannot disagree. No targeting model is trained or scored here.
"""

import datetime as dt
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from uplift import config, data, evaluate, policy
from uplift.data import MENS, NONE, WOMENS


# Three kinds of customer: bought men's before, women's before, or both.
KIND_SHARE = np.array([0.45, 0.45, 0.10])
# True chance of a visit, by email (rows) and kind of customer (columns).
VISIT = np.array([[0.10, 0.10, 0.14], [0.21, 0.13, 0.24], [0.11, 0.19, 0.22]])
BUY_IF_VISIT = 0.06
# Spend of buyers is uneven, like the real data: log-normal, mean about $115.
SPEND_MU, SPEND_SIGMA = 4.4, 0.83
MEAN_SPEND = float(np.exp(SPEND_MU + SPEND_SIGMA**2 / 2))
SCALE = {"visit": 1.0, "conversion": BUY_IF_VISIT, "spend": BUY_IF_VISIT * MEAN_SPEND}

MATCH = np.array([MENS, WOMENS, MENS])  # policy: match the email to past purchases


def fake_test(n: int, rng) -> dict:
    kind = rng.choice(3, n, p=KIND_SHARE)
    assigned = rng.integers(0, 3, n)
    visit = rng.random(n) < VISIT[assigned, kind]
    bought = visit & (rng.random(n) < BUY_IF_VISIT)
    spend = bought * rng.lognormal(SPEND_MU, SPEND_SIGMA, n)
    return {"kind": kind, "assigned": assigned, "visit": visit, "conversion": bought, "spend": spend}


def true_value(choice_by_kind, outcome: str) -> float:
    visits = np.sum(KIND_SHARE * VISIT[choice_by_kind, np.arange(3)])
    return float(visits * SCALE[outcome])


def summary(truth: float, results: list[dict]) -> dict:
    """Is the average estimate right, is the stated error right, do intervals hold?"""
    value, se, low, high = (np.array([r.get(k, np.nan) for r in results]) for k in ("value", "se", "low", "high"))
    return {
        "truth": truth, "average_estimate": float(value.mean()),
        "error_of_average": float(value.std(ddof=1) / np.sqrt(len(value))),
        "real_spread": float(value.std(ddof=1)), "stated_spread": float(se.mean()),
        "intervals_with_truth": float(((low <= truth) & (truth <= high)).mean()),
        "tests": len(results),
    }


def policy_coverage(n: int = 32_000, tests: int = 2000, seed: int = 1) -> dict:
    """Repeat the whole email test many times, at the size of the held-back set."""
    rng = np.random.default_rng(seed)
    everyone = {name: np.full(3, name) for name in (NONE, MENS)}
    contrasts = {"match vs nothing": everyone[NONE], "match vs men's to all": everyone[MENS]}
    found = {(c, o): [] for c in [*contrasts, "value of match"] for o in SCALE}
    for _ in range(tests):
        d = fake_test(n, rng)
        chosen = MATCH[d["kind"]]
        for o in SCALE:
            found["value of match", o].append(evaluate.policy_value(chosen, d["assigned"], d[o]))
            for c, other in contrasts.items():
                found[c, o].append(evaluate.policy_gap(chosen, other[d["kind"]], d["assigned"], d[o]))
    out = {}
    for (c, o), results in found.items():
        truth = true_value(MATCH, o) - (true_value(contrasts[c], o) if c in contrasts else 0)
        out[f"{c}, {o}"] = summary(truth, results)
    return out


def random_and_shuffled(n: int = 32_000, tests: int = 2000, seed: int = 2) -> dict:
    """Two cases where the right answer is zero gain."""
    rng = np.random.default_rng(seed)
    found = {"two random picks of 30%": [], "match vs nothing, shuffled labels": []}
    for i in range(tests):
        d = fake_test(n, rng)
        one, two = (
            np.where(policy.top_share(np.zeros(n), 0.3, seed=(seed, i, j)), MENS, NONE) for j in (0, 1)
        )
        found["two random picks of 30%"].append(evaluate.policy_gap(one, two, d["assigned"], d["visit"]))
        found["match vs nothing, shuffled labels"].append(evaluate.policy_gap(
            MATCH[d["kind"]], np.full(n, NONE), rng.permutation(d["assigned"]), d["visit"]))
    return {name: summary(0.0, results) for name, results in found.items()}


def unequal_chance(n: int = 20_000, tests: int = 2000, seed: int = 3) -> dict:
    """Like Criteo: active customers were treated more often. Weights should fix it."""
    rng = np.random.default_rng(seed)
    found = {"no weights": [], "with weights": []}
    for _ in range(tests):
        active = rng.random(n) < 0.3
        chance = np.where(active, 0.9, 0.7)
        treated = rng.random(n) < chance
        y = rng.random(n) < np.where(active, 0.20, 0.05) + treated * np.where(active, 0.04, 0.01)
        w = 1 / np.where(treated, chance, 1 - chance)
        for name, weights in (("no weights", None), ("with weights", w)):
            found[name].append(evaluate.policy_gap(np.ones(n), np.zeros(n), treated, y, weights))
    return {f"treat all, {k}": summary(0.3 * 0.04 + 0.7 * 0.01, v) for k, v in found.items()}


QINI_TRUTH = {"best": 1 / 60, "random": 0.0, "shuffled labels": 0.0}


def qini_tests(ranking: str, part: int, n: int = 3000, tests: int = 250) -> list[dict]:
    """The effect is 0.2 x u with u spread evenly from 0 to 1, so true areas are exact.

    Best ranking: the curve is 0.2 (s - s^2 / 2), the line is 0.1 s, the area is 1/60.
    """
    rng = np.random.default_rng([4, list(QINI_TRUTH).index(ranking), part])
    results = []
    for i in range(tests):
        u, treated = rng.random(n), rng.random(n) < 0.5
        y = rng.random(n) < 0.1 + 0.2 * u * treated
        if ranking == "shuffled labels":
            treated = rng.permutation(treated)
        score = rng.random(n) if ranking == "random" else u
        results.append(evaluate.qini_interval(score, treated, y, seed=(part, i), repeats=400))
    return results


def shuffled_real_data(tests: int = 2000, seed: int = 5) -> dict:
    """Shuffle who got which email in the real development data. Nothing should be found.

    The policy is the fixed "match past purchases" rule. Its real result is not looked at.
    """
    df = data.load_hillstrom_dev()
    assigned = df["segment"].map(data.EMAIL_CODES).to_numpy()
    chosen = np.where(df["mens"] == 1, MENS, WOMENS)
    nobody = np.full(len(df), NONE)
    rng = np.random.default_rng(seed)
    found = {o: [] for o in SCALE}
    for _ in range(tests):
        shuffled = rng.permutation(assigned)
        for o in SCALE:
            found[o].append(evaluate.policy_gap(chosen, nobody, shuffled, df[o].to_numpy()))
    return {f"real data, shuffled labels, {o}": summary(0.0, r) for o, r in found.items()}


QINI_PARTS = 4  # each Qini check is split so that all processor cores stay busy


def run_all(real_data: bool = True) -> dict:
    """The check on shuffled real customers needs the file made by `make phase1`."""
    with ProcessPoolExecutor(8) as pool:
        qini = {
            r: [pool.submit(qini_tests, r, part) for part in range(QINI_PARTS)] for r in QINI_TRUTH
        }
        jobs = {
            "policy": pool.submit(policy_coverage), "zero": pool.submit(random_and_shuffled),
            "unequal": pool.submit(unequal_chance),
        }
        if real_data:
            jobs["real_shuffled"] = pool.submit(shuffled_real_data)
        out = {name: job.result() for name, job in jobs.items()}
        out["qini"] = {
            f"Qini, {r}": summary(QINI_TRUTH[r], [x for part in parts for x in part.result()])
            for r, parts in qini.items()
        }
    return out


def main() -> None:
    results = run_all()
    version = data.code_version()
    lines = [
        "# Phase 2 results: do the measuring tools work?", "",
        f"Made by `make phase2` on {dt.date.today()}, code version `{version}`. "
        "Every row repeats a whole experiment many times on data with a known answer. "
        "No targeting model is scored here.", "",
        "Good looks like this: the average estimate matches the truth, the stated error matches "
        "the real one, and about 95% of intervals contain the truth.", "",
        "All values are per 1,000 customers. For spend, that is dollars per 1,000 customers.", "",
        "| Check | Truth | Average estimate | Real error | Stated error | Intervals with the truth | Repeats |",
        "|---|---|---|---|---|---|---|",
    ]
    for group in results.values():
        for name, r in group.items():
            stated = "from resampling" if np.isnan(r["stated_spread"]) else f"{r['stated_spread'] * 1000:.2f}"
            lines.append(
                f"| {name} | {r['truth'] * 1000:.2f} | {r['average_estimate'] * 1000:.2f} | {r['real_spread'] * 1000:.2f} "
                f"| {stated} | {r['intervals_with_truth']:.1%} | {r['tests']:,} |")
    lines += ["", '"treat all, no weights" is meant to fail. It shows what goes wrong when the chance '
              "of treatment differs between customers and is ignored."]
    (config.RESULTS_DIR / "phase2.md").write_text("\n".join(lines) + "\n")
    clean = {g: {k: {a: None if b != b else b for a, b in r.items()} for k, r in v.items()} for g, v in results.items()}
    (config.RESULTS_DIR / "phase2.json").write_text(
        json.dumps({"made_on": f"{dt.date.today()}", "code_version": version, **clean}, indent=1) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
