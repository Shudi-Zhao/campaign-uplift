"""Turn scores into a choice of who gets which email."""

import numpy as np

from uplift.data import MENS, NONE, WOMENS


def top_share(score, share: float, seed) -> np.ndarray:
    """True for the highest-scoring share of customers. Ties are broken at random.

    With one equal score for everyone, this is random selection at the same volume.
    """
    score = np.asarray(score, float)
    shuffle = np.random.default_rng(seed).random(len(score))
    order = np.lexsort((shuffle, -score))
    picked = np.zeros(len(score), bool)
    picked[order[: round(len(score) * share)]] = True
    return picked


def random_pick(n: int, share: float, seed) -> np.ndarray:
    """Men's email, the better one on average, to a random share."""
    return np.where(top_share(np.zeros(n), share, seed), MENS, NONE)


def simple_rule(bought_mens, months_since_purchase, share: float, seed) -> np.ndarray:
    """Match the email to past purchases, most recent customers first.

    Anyone who bought men's items before gets the men's email, including those who
    bought both. The rest only bought women's items and get the women's email.
    """
    email = np.where(np.asarray(bought_mens) == 1, MENS, WOMENS)
    return np.where(top_share(-np.asarray(months_since_purchase, float), share, seed), email, NONE)


def likely_visitor_pick(chance_of_visit, share: float, seed) -> np.ndarray:
    """Men's email to those most likely to visit."""
    return np.where(top_share(chance_of_visit, share, seed), MENS, NONE)


def uplift_pick(lifts, share: float, seed) -> np.ndarray:
    """The better email for each person, to those with the largest predicted lift."""
    email = np.where(lifts[:, 0] >= lifts[:, 1], MENS, WOMENS)
    return np.where(top_share(lifts.max(axis=1), share, seed), email, NONE)
