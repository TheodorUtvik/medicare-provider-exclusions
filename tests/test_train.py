"""Checks of negative subsampling and the probability correction."""
import numpy as np
import pytest

from medfraud.train import correct_probability, subsample_negatives


def test_subsampling_keeps_every_positive_and_only_training_rows():
    rng = np.random.default_rng(0)
    y = (rng.random(100_000) < 0.01).astype(int)
    train = rng.random(len(y)) < 0.7
    keep = subsample_negatives(train, y, rate=0.1)
    assert not (keep & ~train).any()                    # never a test row
    assert (keep[train & (y == 1)]).all()               # every training positive
    share = keep[train & (y == 0)].mean()
    assert share == pytest.approx(0.1, abs=0.01)        # about 10% of training negatives


def test_subsampling_is_reproducible():
    y = np.zeros(1000, int)
    m = np.ones(1000, bool)
    assert (subsample_negatives(m, y, seed=1) == subsample_negatives(m, y, seed=1)).all()


def test_probability_correction_undoes_subsampling_odds():
    # true probability 0.001; keeping 10% of negatives multiplies the odds by 10
    p_true = 0.001
    odds_sub = 10 * p_true / (1 - p_true)
    p_sub = odds_sub / (1 + odds_sub)
    assert correct_probability(p_sub, rate=0.1) == pytest.approx(p_true)
    assert correct_probability(0.0) == 0.0 and correct_probability(1.0) == pytest.approx(1.0)
