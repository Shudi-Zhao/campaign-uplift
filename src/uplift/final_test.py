"""Score the held-back customers, following docs/analysis-plan.md.

Run with `make final-test REASON="why"`. Every run is written to the openings log.
The first run is the result. Later runs only reproduce it.
"""

import datetime as dt
import json
import sys

import numpy as np
from scipy import stats

from uplift import checks, config, data, evaluate, models, policy
from uplift.data import MENS, NONE, WOMENS
from uplift.phase3 import OUTCOMES, RANDOM, RULE, VOLUMES

CHOSEN = "two-model, logistic"
COMMON = "likely visitors, LightGBM"
Z_THREE_LOOKS = stats.norm.ppf(1 - 0.05 / 3 / 2)  # 98.3% intervals


def verdict(low: float, high: float) -> str:
    return "better" if low > 0 else "worse" if high < 0 else "cannot tell"


def score(dev, held) -> dict:
    """Train on `dev`, score on `held`."""
    arm = held["segment"].map(data.EMAIL_CODES).to_numpy()
    y = {o: held[o].to_numpy(float) for o in OUTCOMES}
    n, seed = len(held), config.SEED_POLICY
    nobody, mens_to_all, womens_to_all = (np.full(n, c) for c in (NONE, MENS, WOMENS))

    x_dev, x_held = (data.hillstrom_features(d).to_numpy() for d in (dev, held))
    train = (x_dev, dev["segment"].map(data.EMAIL_CODES).to_numpy(), dev["visit"].to_numpy(float), x_held, config.SEED_CV)
    predicted = {name: method(*train) for name, method in (models.UPLIFT | models.LIKELY).items()}

    picks = {}
    for v in VOLUMES:
        picks[RANDOM, v] = policy.random_pick(n, v, seed)
        picks[RULE, v] = policy.simple_rule(held["mens"], held["recency"], v, seed)
        picks |= {(m, v): policy.likely_visitor_pick(predicted[m], v, seed) for m in models.LIKELY}
        picks |= {(m, v): policy.uplift_pick(predicted[m], v, seed) for m in models.UPLIFT}
    picks["men's to all", 1.0], picks["women's to all", 1.0] = mens_to_all, womens_to_all

    main = {o: evaluate.policy_gap(picks[CHOSEN, 1.0], mens_to_all, arm, y[o]) for o in OUTCOMES}
    main["visit"]["verdict"] = verdict(main["visit"]["low"], main["visit"]["high"])

    fewer = []
    for v in (0.1, 0.3, 0.5):
        g = evaluate.policy_gap(picks[CHOSEN, v], picks[COMMON, v], arm, y["visit"])
        g["low"], g["high"] = (g["value"] + s * Z_THREE_LOOKS * g["se"] for s in (-1, 1))
        fewer.append({"volume": v} | g | {"verdict": verdict(g["low"], g["high"])})

    mens, womens = held["mens"].to_numpy() == 1, held["womens"].to_numpy() == 1
    kinds = {"men's only": mens & ~womens, "women's only": womens & ~mens, "both": mens & womens}
    lifts = {k: {"customers": int(m.sum())} | {
        c: checks.diff_in_means(y["visit"][m & (arm == a)], y["visit"][m & (arm == NONE)])
        for c, a in (("men's vs none", MENS), ("women's vs none", WOMENS))} for k, m in kinds.items()}
    one, two = (lifts[k]["women's vs none"] for k in ("women's only", "men's only"))
    diff, se = one["diff"] - two["diff"], float(np.hypot(one["se"], two["se"]))
    pattern = {"value": diff, "low": diff - checks.Z95 * se, "high": diff + checks.Z95 * se, "se": se}
    pattern["holds"] = bool(pattern["low"] > 0)

    qini = {}
    for m in models.UPLIFT:
        for column, (label, a) in enumerate((("men's email", MENS), ("women's email", WOMENS))):
            use = (arm == a) | (arm == NONE)
            qini[f"{m}, {label}"] = evaluate.qini_interval(
                predicted[m][use, column], arm[use] == a, y["visit"][use], config.SEED_BOOTSTRAP, repeats=500)
    return {
        "customers": n, "main": main, "fewer_emails": fewer, "pattern": pattern, "lift_by_kind": lifts,
        "gains": [{"method": m, "volume": v, "outcome": o} | evaluate.policy_gap(p, nobody, arm, y[o])
                  for (m, v), p in picks.items() for o in OUTCOMES],
        "other_uplift_methods_vs_mens_to_all": {
            m: evaluate.policy_gap(picks[m, 1.0], mens_to_all, arm, y["visit"]) for m in models.UPLIFT if m != CHOSEN},
        "qini": qini,
    }


def as_markdown(r: dict) -> str:
    cell = lambda g, k=1000, f=".1f", key="value": f"{g[key] * k:{f}} ({g['low'] * k:{f}} to {g['high'] * k:{f}})"
    m = r["main"]
    out = ["# The final test: held-back customers", "",
           f"Made by `make final-test` on {r['made_on']}, code version `{r['code_version']}`, analysis plan `{r['plan_commit'][:7]}`. "
           f"{r['customers']:,} customers that no model or decision had seen. Times opened: {r['times_opened']}.", "",
           "## Main comparison: uplift model against the men's email for everyone", "",
           "| Measure | Uplift model minus men's email to all | Use |", "|---|---|---|",
           f"| Extra visits per 1,000 | **{cell(m['visit'])}** | Decides the result: **{m['visit']['verdict']}** |",
           f"| Extra buyers per 1,000 | {cell(m['conversion'])} | Reported only |",
           f"| Extra spend per customer, $ | {cell(m['spend'], 1, '.2f')} | Reported only |", "",
           f"The two policies differ for {m['visit']['differ']:.0%} of customers.", "",
           "## Second question 1: uplift model against the likely visitors model", "",
           "98.3% intervals, because there are three tries.", "", "| Emailed | Difference in visits per 1,000 | Result |", "|---|---|---|"]
    out += [f"| {g['volume']:.0%} | {cell(g)} | {g['verdict']} |" for g in r["fewer_emails"]]
    out += ["", "## Second question 2: does the pattern hold?", "",
            "Extra visits per 1,000 from each email, compared with no email:", "",
            "| Bought before | Customers | Men's email | Women's email |", "|---|---|---|---|"]
    out += [f"| {k} | {g['customers']:,} | {cell(g[c1], key='diff')} | {cell(g[c2], key='diff')} |"
            for k, g in r["lift_by_kind"].items() for c1, c2 in [("men's vs none", "women's vs none")]]
    out += ["", f"Lift of the women's email, women's only buyers minus men's only buyers: **{cell(r['pattern'])}**. "
            f"The pattern {'holds' if r['pattern']['holds'] else 'does not hold'}.", "",
            "## All policies against no email", "", "Extra visits per 1,000, with 95% intervals.", "",
            "| Policy | " + " | ".join(f"Email {v:.0%}" for v in VOLUMES) + " |", "|---|" + "---|" * len(VOLUMES)]
    for name in dict.fromkeys(g["method"] for g in r["gains"]):
        g = {g["volume"]: g for g in r["gains"] if g["method"] == name and g["outcome"] == "visit"}
        out.append(f"| {name} | " + " | ".join(cell(g[v]) if v in g else "" for v in VOLUMES) + " |")
    out += ["", "## Other uplift methods against the men's email for everyone", "",
            "Reported so that nothing is hidden. These cannot replace the chosen method.", "",
            "| Method | Difference in visits per 1,000 |", "|---|---|"]
    out += [f"| {k} | {cell(g)} |" for k, g in r["other_uplift_methods_vs_mens_to_all"].items()]
    out += ["", "## Qini, in extra visits per 1,000", "", "Zero means the ranking is no better than random.", "",
            "| Method and email | Qini |", "|---|---|"]
    out += [f"| {k} | {cell(g)} |" for k, g in r["qini"].items()]
    return "\n".join(out) + "\n"


def main() -> None:
    reason = " ".join(sys.argv[1:]).strip()
    if not reason:
        raise SystemExit('Say why the held-back data is being opened: make final-test REASON="..."')
    version = data.code_version()
    if "edited" in version:
        raise SystemExit("Commit the code first, so the result can be traced to it.")
    held = data.open_held_back(reason)
    r = {"made_on": f"{dt.date.today()}", "code_version": version, "plan_commit": data.committed_plan_version(),
         "times_opened": len(data.OPENINGS_LOG.read_text().splitlines()) - 1} | score(data.load_hillstrom_dev(), held)
    (config.RESULTS_DIR / "final-test.json").write_text(json.dumps(r, indent=1) + "\n")
    (config.RESULTS_DIR / "final-test.md").write_text(as_markdown(r))
    print(as_markdown(r))


if __name__ == "__main__":
    main()
