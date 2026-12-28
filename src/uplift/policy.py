"""Turn scores into a choice of who gets an email."""

import numpy as np


def top_share(score, share: float, seed: int) -> np.ndarray:
    """True for the highest-scoring share of customers. Ties are broken at random.

    With one equal score for everyone, this is random selection at the same volume.
    """
    score = np.asarray(score, float)
    shuffle = np.random.default_rng(seed).random(len(score))
    order = np.lexsort((shuffle, -score))
    picked = np.zeros(len(score), bool)
    picked[order[: round(len(score) * share)]] = True
    return picked
