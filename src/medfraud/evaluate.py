"""Ranking metrics for an audit list: PR-AUC, ROC-AUC, and precision / recall / lift in the top of the list.

Every metric takes the true labels of one test year and a score (higher = more suspicious). Only the order
of the scores matters, so rules (percentiles) and models (probabilities) are compared on the same footing.

The top of the list is measured as a share of the year's providers (top 0.1%, 1%, 5%), not as a fixed k:
with about 1 positive in 10,000 providers, a top-100 or top-1,000 list holds 0-2 positives for any method,
too few to tell methods apart (found in notebook 03, 2026-10-11).
"""
import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

SEED = 42
TOP_SHARES = (0.001, 0.01, 0.05)


def top_k(score, k, seed=SEED):
    """Indices of the k highest scores. Ties are broken at random (seeded), never by row order."""
    score = np.asarray(score, dtype=float)
    tiebreak = np.random.default_rng(seed).random(len(score))
    order = np.lexsort((tiebreak, -score))   # sort by -score, then by the random tiebreak
    return order[:k]


def share_label(share):
    return f"{share * 100:g}%"


def evaluate(y, score, shares=TOP_SHARES, seed=SEED):
    """All metrics for one test year, as a flat dict.

    pr_auc_lift is PR-AUC divided by the base rate: a random ranking scores about 1.
    For each share s of the year's providers: k (the list length), hits, precision p@s, recall r@s, lift@s.
    """
    y = np.asarray(y).astype(int)
    n_pos = int(y.sum())
    base = n_pos / len(y)
    ap = average_precision_score(y, score)
    out = {"n": len(y), "n_pos": n_pos, "base_rate": base, "pr_auc": ap, "pr_auc_lift": ap / base,
           "roc_auc": roc_auc_score(y, score)}
    for s in shares:
        k = int(round(s * len(y)))
        hits = int(y[top_k(score, k, seed)].sum())
        lab = share_label(s)
        out[f"k@{lab}"] = k
        out[f"hits@{lab}"] = hits
        out[f"p@{lab}"] = hits / k
        out[f"r@{lab}"] = hits / n_pos
        out[f"lift@{lab}"] = (hits / k) / base
    return out


def tied_at_cutoff(score, k):
    """How many rows share the k-th highest score (if > 1, the top-k list depends on the tiebreak)."""
    score = np.asarray(score, dtype=float)
    kth = np.sort(score)[::-1][k - 1]
    return int((score == kth).sum())
