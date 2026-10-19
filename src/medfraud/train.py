"""Training helpers: negative subsampling and the matching probability correction.

Imbalance strategy (decided 2026-10-19, decisions.md): in the training years only, keep every positive and a random
share of the negatives (RATE). Test years are never subsampled. Uniform subsampling of negatives barely changes the
order of a ranking, but it raises predicted probabilities; `correct_probability` undoes that (Dal Pozzolo et al.
2015), which matters for the calibration check, not for the ranking metrics.
"""
import numpy as np

SEED = 42
RATE = 0.10


def subsample_negatives(train_mask, y, rate=RATE, seed=SEED):
    """Boolean mask: the training rows to fit on (all positives, a seeded random `rate` share of negatives)."""
    y = np.asarray(y)
    draw = np.random.default_rng(seed).random(len(y)) < rate
    return np.asarray(train_mask) & ((y == 1) | draw)


def correct_probability(p, rate=RATE):
    """Map a probability from a model trained on subsampled negatives back to the full-data scale.

    With negatives kept at rate beta, the odds the model learns are 1/beta times too high:
    p_full = beta * p / (beta * p - p + 1). Only valid for a model trained without class weights.
    """
    p = np.asarray(p, dtype=float)
    return rate * p / (rate * p - p + 1)
