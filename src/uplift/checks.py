"""Was the test fair, what were the average effects, and how small a gap can we see?"""

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

Z95 = stats.norm.ppf(0.975)


# --- Average effects ----------------------------------------------------------

def diff_in_means(treated: np.ndarray, control: np.ndarray) -> dict:
    """Difference in averages with a 95% interval. The groups may vary differently."""
    treated, control = np.asarray(treated, float), np.asarray(control, float)
    diff = treated.mean() - control.mean()
    se = np.sqrt(treated.var(ddof=1) / len(treated) + control.var(ddof=1) / len(control))
    return {"diff": diff, "low": diff - Z95 * se, "high": diff + Z95 * se, "se": se}


def bootstrap_interval(treated, control, seed: int, repeats: int = 2000) -> tuple[float, float]:
    """The same interval by resampling customers. A check for uneven results like spend."""
    rng = np.random.default_rng(seed)

    def resampled_means(x):
        x = np.asarray(x, float)
        return np.array([x[rng.integers(0, len(x), len(x))].mean() for _ in range(repeats)])

    low, high = np.percentile(resampled_means(treated) - resampled_means(control), [2.5, 97.5])
    return low, high


# --- Balance ------------------------------------------------------------------

def standardized_gap(a: np.ndarray, b: np.ndarray) -> float:
    """Gap between two averages, in standard deviations. Below 0.1 is usually called small."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    return (a.mean() - b.mean()) / np.sqrt((a.var(ddof=1) + b.var(ddof=1)) / 2)


def balance_table(features: pd.DataFrame, groups: pd.Series) -> pd.DataFrame:
    """Average of each feature by group, and the largest gap between any two groups."""
    names = sorted(groups.unique())
    parts = {g: features[groups == g] for g in names}
    rows = []
    for col in features:
        gaps = [
            abs(standardized_gap(parts[a][col], parts[b][col]))
            for i, a in enumerate(names) for b in names[i + 1:]
        ]
        rows.append(
            {"feature": col, **{g: parts[g][col].mean() for g in names}, "largest_gap": max(gaps)}
        )
    return pd.DataFrame(rows).set_index("feature")


def group_size_p_value(counts, expected_shares) -> float:
    """Chance of group sizes this uneven if people were assigned as planned."""
    counts = np.asarray(counts)
    return float(stats.chisquare(counts, counts.sum() * np.asarray(expected_shares)).pvalue)


def joint_balance_p_value(features: pd.DataFrame, groups: pd.Series) -> float:
    """One test of all features together: do they help guess the group at all?

    Compares a model that guesses the group from the features with one that ignores
    them. A small value means the groups looked different before the email.
    """
    x = sm.add_constant((features - features.mean()) / features.std())
    fit = sm.MNLogit(groups.astype("category").cat.codes, x).fit(disp=False)
    return float(fit.llr_pvalue)


# --- Smallest gap this data can detect -------------------------------------------

def smallest_gap(
    n: int, differ: float, variance_a: float, variance_b: float,
    share_a: float, share_b: float, power: float = 0.8,
) -> float:
    """Smallest true gap between two policies that a test of n customers would usually catch.

    Two policies only differ for the customers they treat differently (`differ`, a share).
    Of those, only the ones who happened to be assigned what policy A or policy B wanted
    tell us anything (`share_a`, `share_b`). The gap is per customer in the whole test.
    "Usually" means 80% of the time, with a 95% interval that leaves out zero.
    """
    useful = n * differ
    se_among_differing = np.sqrt(variance_a / (useful * share_a) + variance_b / (useful * share_b))
    return (Z95 + stats.norm.ppf(power)) * differ * se_among_differing
