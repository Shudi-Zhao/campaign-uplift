"""Predict how much each email changes a customer's chance of visiting.

Every uplift method returns two columns: the predicted lift from the men's email and
from the women's email, each compared with no email. Settings were fixed in advance
and are the same everywhere. They were not tuned to improve the results.
"""

import lightgbm as lgb
import numpy as np
from econml.grf import CausalForest
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from uplift.data import MENS, NONE, WOMENS

# Small, slow-learning trees with large leaves, because the effects are small and noisy.
TREES = dict(n_estimators=100, learning_rate=0.05, num_leaves=8, min_child_samples=200,
             n_jobs=1, verbose=-1, deterministic=True, force_row_wise=True)


def visit_model(kind: str, seed: int):
    if kind == "logistic":
        return make_pipeline(StandardScaler(), LogisticRegression())
    return lgb.LGBMClassifier(**TREES, random_state=seed)


def lift_model(kind: str, seed: int):
    return LinearRegression() if kind == "logistic" else lgb.LGBMRegressor(**TREES, random_state=seed)


def likely_visitors(kind, x, arm, y, x_new, seed):
    """The common approach: chance of a visit, learned from customers who got an email."""
    emailed = arm != NONE
    return visit_model(kind, seed).fit(x[emailed], y[emailed]).predict_proba(x_new)[:, 1]


def two_model(kind, x, arm, y, x_new, seed):
    """One visit model per group. Lift is the difference between their predictions."""
    p = {a: visit_model(kind, seed).fit(x[arm == a], y[arm == a]).predict_proba(x_new)[:, 1]
         for a in (NONE, MENS, WOMENS)}
    return np.column_stack([p[MENS] - p[NONE], p[WOMENS] - p[NONE]])


def x_learner(kind, x, arm, y, x_new, seed):
    """Estimate each customer's lift using the other group's model, then learn that lift.

    An emailed customer's lift is their real result minus the predicted result without
    an email. For a customer with no email it is the other way around. The two lift
    models are averaged equally because the groups are the same size.
    """
    visit = {a: visit_model(kind, seed).fit(x[arm == a], y[arm == a]) for a in (NONE, MENS, WOMENS)}
    x_none, y_none = x[arm == NONE], y[arm == NONE]
    lifts = []
    for a in (MENS, WOMENS):
        x_sent, y_sent = x[arm == a], y[arm == a]
        lift_sent = y_sent - visit[NONE].predict_proba(x_sent)[:, 1]
        lift_none = visit[a].predict_proba(x_none)[:, 1] - y_none
        from_sent = lift_model(kind, seed).fit(x_sent, lift_sent).predict(x_new)
        from_none = lift_model(kind, seed).fit(x_none, lift_none).predict(x_new)
        lifts.append((from_sent + from_none) / 2)
    return np.column_stack(lifts)


def causal_forest(x, arm, y, x_new, seed):
    """Outside check from econml. Trees split where the lift differs most.

    Each group had a known one in three chance, so that is subtracted, not estimated.
    """
    got = np.column_stack([arm == MENS, arm == WOMENS]) - 1 / 3
    forest = CausalForest(n_estimators=500, min_samples_leaf=100, n_jobs=1, random_state=seed)
    return forest.fit(x, got, y - y.mean()).predict(x_new)


# Ordered from simplest to most complex. The choice rule in phase3.py depends on this order.
UPLIFT = {
    "two-model, logistic": lambda *a: two_model("logistic", *a),
    "X-learner, linear": lambda *a: x_learner("logistic", *a),
    "two-model, LightGBM": lambda *a: two_model("lightgbm", *a),
    "X-learner, LightGBM": lambda *a: x_learner("lightgbm", *a),
    "causal forest": causal_forest,
}
LIKELY = {
    "likely visitors, logistic": lambda *a: likely_visitors("logistic", *a),
    "likely visitors, LightGBM": lambda *a: likely_visitors("lightgbm", *a),
}
