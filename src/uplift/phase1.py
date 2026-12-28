"""Phase 1 report: data checks, balance, average effects, smallest gap, split.

Run with `make phase1`. Writes docs/results/phase1.json and phase1.md.
"""

import datetime as dt
import json
import subprocess
from concurrent.futures import ProcessPoolExecutor

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from uplift import checks, config, data

MENS, WOMENS, NONE = "Mens E-Mail", "Womens E-Mail", "No E-Mail"
OUTCOMES = ["visit", "conversion", "spend"]


def hillstrom_features(df: pd.DataFrame) -> pd.DataFrame:
    """Pre-email columns as numbers. history_segment is left out: it repeats history."""
    x = df[["recency", "history", "mens", "womens", "newbie"]].astype(float)
    dummies = pd.get_dummies(df[["zip_code", "channel"]], dtype=float)
    return x.join(dummies)


def hillstrom_report() -> dict:
    df = data.load_hillstrom_raw()
    x, group = hillstrom_features(df), df["segment"]
    by_group = {g: df[group == g] for g in (MENS, WOMENS, NONE)}

    band_edges = df.groupby("history_segment")["history"].agg(["min", "max"]).sort_index()
    quality = {
        "rows": len(df),
        "missing_values": int(df.isna().sum().sum()),
        "rows_identical_to_an_earlier_row": int(df.drop(columns="customer").duplicated().sum()),
        "customers_at_lowest_history_29.99": int((df["history"] == 29.99).sum()),
        "bought_without_visit": int(((df["conversion"] == 1) & (df["visit"] == 0)).sum()),
        "spend_and_purchase_disagree": int(((df["spend"] > 0) != (df["conversion"] == 1)).sum()),
        "no_past_mens_or_womens_purchase": int(((df["mens"] == 0) & (df["womens"] == 0)).sum()),
        "history_bands_overlap": bool((band_edges["min"].iloc[1:].values <= band_edges["max"].iloc[:-1].values).any()),
        "recency_range": [int(df["recency"].min()), int(df["recency"].max())],
        "largest_spend": float(df["spend"].max()),
        "buyers": int(df["conversion"].sum()),
    }
    table = {
        g: {"customers": len(d), **{o: float(d[o].mean()) for o in OUTCOMES}}
        for g, d in by_group.items()
    }
    # One level of each category is dropped here, since the rest imply it.
    independent = x.drop(columns=["zip_code_Rural", "channel_Multichannel"])
    balance = {
        "group_size_p": checks.group_size_p_value([len(d) for d in by_group.values()], [1 / 3] * 3),
        "joint_p": checks.joint_balance_p_value(independent, group),
        "table": checks.balance_table(x, group).reset_index().to_dict("records"),
    }
    effects = []
    for a, b in ((MENS, NONE), (WOMENS, NONE), (MENS, WOMENS)):
        for o in OUTCOMES:
            row = {"email": a, "versus": b, "outcome": o}
            row |= checks.diff_in_means(by_group[a][o], by_group[b][o])
            low, high = checks.bootstrap_interval(by_group[a][o], by_group[b][o], config.SEED_BOOTSTRAP)
            effects.append(row | {"boot_low": low, "boot_high": high})

    variance = {g: {o: float(d[o].var()) for o in OUTCOMES} for g, d in by_group.items()}
    gaps = [
        {
            "held_back_share": s, "customers": round(len(df) * s), "differ": d, "outcome": o,
            "gap": checks.smallest_gap(len(df) * s, d, variance[MENS][o], variance[WOMENS][o], 1 / 3, 1 / 3),
        }
        for s in (0.2, 0.3, 0.4, 0.5, 0.6, 0.7) for d in (0.25, 0.5, 1.0) for o in OUTCOMES
    ]
    return {
        "quality": quality, "groups": table, "balance": balance, "effects": effects,
        "smallest_gaps": gaps, "split": data.write_hillstrom_split(),
    }


def criteo_report() -> dict:
    df = data.load_criteo()
    features = data.CRITEO_FEATURES
    treated = df["treatment"] == 1
    n = len(df)

    # Blocks: stretches of 1,000 rows that are all treated or all untreated.
    share = df["treatment"].to_numpy()[: n // 1000 * 1000].reshape(-1, 1000).mean(axis=1)
    quality = {
        "rows": n,
        "features": len(features),
        "missing_values": int(df.isna().sum().sum()),
        "rows_sharing_all_features_with_another_row": int(
            pd.util.hash_pandas_object(df[features], index=False).duplicated(keep=False).sum()
        ),
        "converted_without_visit": int(((df["conversion"] == 1) & (df["visit"] == 0)).sum()),
        "untreated_but_exposed": int(((df["exposure"] == 1) & ~treated).sum()),
        "share_of_1000_row_stretches_with_one_group_only": float(np.isin(share, [0, 1]).mean()),
        "share_treated": float(treated.mean()),
    }
    groups = {
        name: {"rows": int(m.sum()), "visit": float(df.loc[m, "visit"].mean()),
               "conversion": float(df.loc[m, "conversion"].mean())}
        for name, m in (("treated", treated), ("untreated", ~treated))
    }
    balance = checks.balance_table(df[features], df["treatment"]).rename(columns={0: "untreated", 1: "treated"})

    # Can treatment be guessed from the features? Learn on 1M rows, check on 5M others.
    rng = np.random.default_rng(config.SEED_CHECKS)
    rows = rng.choice(n, 6_000_000, replace=False)
    learn = df.iloc[rows[:1_000_000]]
    check = df.iloc[rows[1_000_000:]][[*features, "treatment", "visit", "conversion"]]
    del df
    models = {
        "lightgbm": lgb.LGBMClassifier(
            n_estimators=100, min_child_samples=500, n_jobs=6, verbose=-1,
            random_state=config.SEED_CHECKS, deterministic=True, force_row_wise=True,
        ),
        "logistic": make_pipeline(StandardScaler(), LogisticRegression()),
    }
    n1 = int(check["treatment"].sum())
    n0 = len(check) - n1
    chance_sd = float(np.sqrt((n1 + n0 + 1) / (12 * n1 * n0)))
    guess = {}
    for name, model in models.items():
        p = model.fit(learn[features], learn["treatment"]).predict_proba(check[features])[:, 1]
        guess[name] = {"auc": float(roc_auc_score(check["treatment"], p))}
        if name == "lightgbm":
            chance_treated = p
    guess["sd_of_auc_if_no_link"] = chance_sd

    # Compare treated and untreated rows only within bands of similar chance of treatment.
    band = pd.qcut(chance_treated, 10, labels=False, duplicates="drop")
    compare = {}
    for o in ("visit", "conversion"):
        on = check["treatment"].to_numpy() == 1
        y = check[o].to_numpy()
        raw = checks.diff_in_means(y[on], y[~on])
        parts = [checks.diff_in_means(y[on & (band == b)], y[~on & (band == b)]) for b in range(band.max() + 1)]
        w = np.bincount(band) / len(band)
        diff = float(sum(wi * p["diff"] for wi, p in zip(w, parts)))
        se = float(np.sqrt(sum((wi * p["se"]) ** 2 for wi, p in zip(w, parts))))
        compare[o] = {"raw": raw, "adjusted": {
            "diff": diff, "low": diff - checks.Z95 * se, "high": diff + checks.Z95 * se}}
    by_band = check.groupby(band)["treatment"].mean()

    v1, v0 = (g["visit"] * (1 - g["visit"]) for g in (groups["treated"], groups["untreated"]))
    gaps = [
        {"test_rows": m, "differ": d, "gap": checks.smallest_gap(m, d, v1, v0, 0.85, 0.15)}
        for m in (1_000_000, 2_000_000, 4_000_000) for d in (0.1, 0.3, 0.5)
    ]
    test_rows = data.criteo_test_rows(n)
    np.save(config.WORK_DIR / "criteo_test_rows.npy", test_rows)
    return {
        "quality": quality, "groups": groups,
        "balance": {
            "group_size_p": checks.group_size_p_value(
                [groups["treated"]["rows"], groups["untreated"]["rows"]], [0.85, 0.15]),
            "table": balance.reset_index().to_dict("records"),
            "guess_treatment": guess,
            "share_treated_lowest_band": float(by_band.min()),
            "share_treated_highest_band": float(by_band.max()),
        },
        "treated_minus_untreated": compare,
        "smallest_gaps": gaps,
        "split": {"seed": config.SEED_CRITEO_SPLIT, "test": len(test_rows),
                  "training_pool": n - len(test_rows), "fingerprint": data.fingerprint(test_rows)},
    }


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=config.REPO_DIR, capture_output=True, text=True).stdout.strip()


def as_markdown(r: dict) -> str:
    h, c = r["hillstrom"], r["criteo"]
    unit = {"visit": ("extra visits per 1,000", 1000, ".1f"),
            "conversion": ("extra buyers per 1,000", 1000, ".1f"),
            "spend": ("extra spend per customer, $", 1, ".2f")}
    out = [
        "# Phase 1 results", "",
        f"Made by `make phase1` on {r['made_on']}, code version `{r['code_version']}`. "
        "Full numbers are in `phase1.json`.", "",
        "## Hillstrom email test", "",
        "| Group | Customers | Visited | Bought | Spend per customer |", "|---|---|---|---|---|",
    ]
    for g, t in h["groups"].items():
        out.append(f"| {g} | {t['customers']:,} | {t['visit']:.2%} | {t['conversion']:.2%} | ${t['spend']:.2f} |")
    out += ["", "### Average effects, with 95% intervals", "",
            "| Comparison | Measure | Difference | 95% interval | Interval by resampling |", "|---|---|---|---|---|"]
    for e in h["effects"]:
        label, k, f = unit[e["outcome"]]
        out.append(f"| {e['email']} vs {e['versus']} | {label} | {e['diff'] * k:{f}} "
                   f"| {e['low'] * k:{f}} to {e['high'] * k:{f}} | {e['boot_low'] * k:{f}} to {e['boot_high'] * k:{f}} |")
    out += ["", "### Balance before the email", "",
            f"Group sizes, p = {h['balance']['group_size_p']:.2f}. All features together, p = {h['balance']['joint_p']:.2f}.",
            "", "| Feature | Men's email | Women's email | No email | Largest gap (standard deviations) |", "|---|---|---|---|---|"]
    for b in h["balance"]["table"]:
        out.append(f"| {b['feature']} | {b[MENS]:.3f} | {b[WOMENS]:.3f} | {b[NONE]:.3f} | {b['largest_gap']:.3f} |")
    out += ["", "### Smallest gap between two policies the held-back data can detect", "",
            "80% chance of catching it with a 95% interval. Shown for two policies that send a different "
            "email to half of the customers.", "",
            "| Held back | Customers | Visits per 1,000 | Buyers per 1,000 | Spend per customer |", "|---|---|---|---|---|"]
    half = [g for g in h["smallest_gaps"] if g["differ"] == 0.5]
    for s in sorted({g["held_back_share"] for g in half}):
        v, b, m = (next(g for g in half if g["held_back_share"] == s and g["outcome"] == o) for o in OUTCOMES)
        out.append(f"| {s:.0%} | {v['customers']:,} | {v['gap'] * 1000:.1f} | {b['gap'] * 1000:.1f} | ${m['gap']:.2f} |")
    out += ["", "With the chosen split, by how many customers get different treatment:", "",
            "| Customers treated differently | Visits per 1,000 | Buyers per 1,000 | Spend per customer |", "|---|---|---|---|"]
    for d in (0.25, 0.5, 1.0):
        v, b, m = (next(g for g in h["smallest_gaps"] if g["held_back_share"] == data.HELD_BACK_SHARE
                        and g["differ"] == d and g["outcome"] == o) for o in OUTCOMES)
        out.append(f"| {d:.0%} | {v['gap'] * 1000:.1f} | {b['gap'] * 1000:.1f} | ${m['gap']:.2f} |")
    s = h["split"]
    out += ["", f"**Split:** {s['development']:,} development, {s['held_back']:,} held back. "
            f"Seed {s['seed']}, fingerprint `{s['fingerprint'][:16]}`.", "",
            "## Criteo ad test", "",
            "Criteo changed the sampling on purpose, so these gaps are **not** the real effect of the ads.", "",
            "| Group | Rows | Visited | Converted |", "|---|---|---|---|"]
    for g, t in c["groups"].items():
        out.append(f"| {g} | {t['rows']:,} | {t['visit']:.2%} | {t['conversion']:.3%} |")
    b = c["balance"]
    out += ["", "### Balance", "", "| Feature | Treated | Untreated | Gap (standard deviations) |", "|---|---|---|---|"]
    for f in b["table"]:
        out.append(f"| {f['feature']} | {f['treated']:.3f} | {f['untreated']:.3f} | {f['largest_gap']:.3f} |")
    g = b["guess_treatment"]
    out += ["", f"Guessing treatment from the features: AUC {g['lightgbm']['auc']:.4f} (LightGBM), "
            f"{g['logistic']['auc']:.4f} (logistic). No link would give 0.5000, give or take {2 * g['sd_of_auc_if_no_link']:.4f}.", "",
            f"Share treated runs from {b['share_treated_lowest_band']:.1%} to {b['share_treated_highest_band']:.1%} "
            "across ten bands of predicted chance of treatment.", "",
            "| Measure | Treated minus untreated, per 1,000 | After comparing like with like |", "|---|---|---|"]
    for o, t in c["treated_minus_untreated"].items():
        cell = lambda x: f"{x['diff'] * 1000:.2f} ({x['low'] * 1000:.2f} to {x['high'] * 1000:.2f})"
        out.append(f"| {o} | {cell(t['raw'])} | {cell(t['adjusted'])} |")
    s = c["split"]
    out += ["", f"**Split:** {s['test']:,} fixed test rows, {s['training_pool']:,} for training. "
            f"Seed {s['seed']}, fingerprint `{s['fingerprint'][:16]}`.", "",
            "## File checks", "", "| Check | Hillstrom | Criteo |", "|---|---|---|"]
    for key in dict.fromkeys([*h["quality"], *c["quality"]]):
        cell = lambda q: f"{q[key]:,}" if isinstance(q.get(key), (int, float)) and not isinstance(q[key], bool) else str(q.get(key, ""))
        out.append(f"| {key.replace('_', ' ')} | {cell(h['quality'])} | {cell(c['quality'])} |")
    return "\n".join(out) + "\n"


def main() -> None:
    with ProcessPoolExecutor(2) as pool:
        jobs = {"hillstrom": pool.submit(hillstrom_report), "criteo": pool.submit(criteo_report)}
        report = {name: job.result() for name, job in jobs.items()}
    version = git("rev-parse", "--short", "HEAD") + ("-edited" if git("status", "--porcelain", "src") else "")
    report = {"made_on": f"{dt.date.today()}", "code_version": version, **report}
    config.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (config.RESULTS_DIR / "phase1.json").write_text(json.dumps(report, indent=1, default=float) + "\n")
    (config.RESULTS_DIR / "phase1.md").write_text(as_markdown(report))
    print(f"Wrote {config.RESULTS_DIR / 'phase1.md'}")


if __name__ == "__main__":
    main()
