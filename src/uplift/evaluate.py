"""Score targeting policies using the random assignment.

A policy is one choice per customer, such as "men's email" or "no email". Nobody got
every option, so we never see a policy's full result. But because emails were assigned
at random, the customers who happened to get what the policy wanted are a fair sample.

`weights` is only for data where the chance of treatment was not the same for everyone
(Criteo). Use 1 / (chance of getting the group they got). Leave it out for Hillstrom.
"""

import numpy as np

from uplift.checks import Z95


def _mean_and_variance(y: np.ndarray, w: np.ndarray) -> tuple[float, float]:
    """Average of y, and how uncertain that average is (its squared standard error)."""
    n = len(y)
    if n < 2:
        raise ValueError("Fewer than 2 customers got one of the choices. Cannot score this.")
    mean = np.sum(w * y) / np.sum(w)
    return mean, np.sum((w * (y - mean)) ** 2) / np.sum(w) ** 2 * n / (n - 1)


def _combine(shares, values, variances, n: int) -> dict:
    """Add up groups of customers by their share, with a 95% interval."""
    shares, values, variances = map(np.asarray, (shares, values, variances))
    total = float(np.sum(shares * values))
    # First part: noise inside each group. Second part: another sample of customers
    # would have a slightly different mix of groups.
    mix = np.sum(shares * values**2) - total**2
    se = float(np.sqrt(np.sum(shares**2 * variances) + mix / n))
    return {"value": total, "low": total - Z95 * se, "high": total + Z95 * se, "se": se}


def policy_value(policy, assigned, y, weights=None) -> dict:
    """Average result per customer if everyone got what the policy chose."""
    policy, assigned, y = np.asarray(policy), np.asarray(assigned), np.asarray(y, float)
    w = np.ones(len(y)) if weights is None else np.asarray(weights, float)
    shares, values, variances = [], [], []
    for choice in np.unique(policy):
        chosen = policy == choice
        got_it = chosen & (assigned == choice)
        mean, variance = _mean_and_variance(y[got_it], w[got_it])
        shares.append(chosen.mean()), values.append(mean), variances.append(variance)
    return _combine(shares, values, variances, len(y))


MIN_USEFUL = 5  # customers needed on each side before a small group is scored
MAX_SKIPPED = 0.005


def policy_gap(policy, other, assigned, y, weights=None) -> dict:
    """How much better `policy` is than `other`, per customer, with a 95% interval.

    Customers who get the same choice from both add exactly zero, so their noise is left
    out. That makes this tighter than subtracting two separate policy values. To compare
    with sending nothing, let `other` be "no email" for everyone.

    A rare pair of choices may cover only a few customers, too few to score. Those count
    as no difference, and `skipped` gives their share. Over 0.5% skipped is an error.
    """
    policy, other = np.asarray(policy), np.asarray(other)
    assigned, y = np.asarray(assigned), np.asarray(y, float)
    w = np.ones(len(y)) if weights is None else np.asarray(weights, float)
    differ = policy != other
    shares, values, variances, skipped = [1 - differ.mean()], [0.0], [0.0], 0.0
    for a in np.unique(policy[differ]):
        for b in np.unique(other[differ & (policy == a)]):
            cell = (policy == a) & (other == b)
            got_a, got_b = cell & (assigned == a), cell & (assigned == b)
            if min(got_a.sum(), got_b.sum()) < MIN_USEFUL:
                shares[0] += cell.mean()
                skipped += cell.mean()
                continue
            mean_a, var_a = _mean_and_variance(y[got_a], w[got_a])
            mean_b, var_b = _mean_and_variance(y[got_b], w[got_b])
            shares.append(cell.mean()), values.append(mean_a - mean_b)
            variances.append(var_a + var_b)
    if skipped > MAX_SKIPPED:
        raise ValueError(f"{skipped:.1%} of customers are in groups too small to score.")
    out = _combine(shares, values, variances, len(y))
    return out | {"differ": float(differ.mean()), "skipped": float(skipped)}


# --- Qini -----------------------------------------------------------------------

class _Ranked:
    """Customers sorted from highest score to lowest. Equal scores move together."""

    def __init__(self, score, treated, y, weights=None):
        score, treated, y = np.asarray(score), np.asarray(treated) == 1, np.asarray(y, float)
        w = np.ones(len(y)) if weights is None else np.asarray(weights, float)
        order = np.argsort(-score, kind="stable")
        self.ends = np.r_[np.flatnonzero(np.diff(score[order])), len(y) - 1]
        t, y, w = treated[order], y[order], w[order]
        # Rows: customers, treated, untreated, results of treated, results of untreated.
        self.columns = np.array([np.ones(len(y)), w * t, w * ~t, w * t * y, w * ~t * y])

    def curve(self, copies=None) -> tuple[np.ndarray, np.ndarray]:
        """`copies` says how many times each customer appears in a resample."""
        columns = self.columns if copies is None else self.columns * copies
        totals = np.zeros((5, len(self.ends) + 1))
        totals[:, 1:] = np.cumsum(columns, axis=1)[:, self.ends]
        n, t, c, ty, cy = totals
        control_rate = np.divide(cy, c, out=np.zeros_like(cy), where=c > 0)
        return n / n[-1], (ty - t * control_rate) / t[-1]


def _area_above_random(share, gain) -> float:
    return float(np.trapezoid(gain, share) - gain[-1] / 2)


def qini_curve(score, treated, y, weights=None) -> tuple[np.ndarray, np.ndarray]:
    """Extra results per customer when treating the top share, from 0% to 100%.

    This is Radcliffe's Qini curve divided by the number of treated customers.
    The last point is the average effect of treating everyone.
    """
    return _Ranked(score, treated, y, weights).curve()


def qini(score, treated, y, weights=None) -> float:
    """Area between the Qini curve and a straight line, which is what random picks give.

    Zero means the ranking is no better than random. It is in results per customer, not
    divided by a perfect score as some libraries do.
    """
    return _area_above_random(*qini_curve(score, treated, y, weights))


def qini_interval(score, treated, y, seed: int, weights=None, repeats: int = 1000) -> dict:
    """Qini with a 95% interval from resampling customers."""
    ranked, n = _Ranked(score, treated, y, weights), len(y)
    rng = np.random.default_rng(seed)
    draws = [
        _area_above_random(*ranked.curve(np.bincount(rng.integers(0, n, n), minlength=n)))
        for _ in range(repeats)
    ]
    low, high = np.percentile(draws, [2.5, 97.5])
    return {"value": _area_above_random(*ranked.curve()), "low": float(low), "high": float(high)}
