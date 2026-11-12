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


# ---------------------------------------------------------------------------------------------------------------
# Bootstrap confidence intervals (notebook 03b). A Poisson bootstrap: each replicate gives every provider of the
# test year a random weight drawn from Poisson(1), which behaves like resampling providers with replacement.
# The ranking itself is fixed (the model is not refitted), so the CIs show how much the metric would move with a
# different sample of providers and fraud cases from the same year. The same weights are used for every method in
# a replicate, so differences between methods are paired (much tighter than comparing two separate CIs).

def weighted_metrics(y_sorted, w, shares=TOP_SHARES):
    """PR-AUC lift and recall at shares for a list already sorted best-first, with case weights w."""
    cw = np.cumsum(w)
    cpos = np.cumsum(w * y_sorted)
    total, pos = cw[-1], cpos[-1]
    # precision at each position; where the first rows have weight 0, cw is 0 there and so is their contribution
    precision = np.divide(cpos, cw, out=np.zeros_like(cpos), where=cw > 0)
    ap = np.sum((w * y_sorted) * precision) / pos
    out = {"pr_auc_lift": ap / (pos / total)}
    for s in shares:
        idx = min(np.searchsorted(cw, s * total), len(cw) - 1)
        out[f"r@{share_label(s)}"] = cpos[idx] / pos
    return out


def bootstrap(y, scores, n_boot=1000, seed=SEED, shares=TOP_SHARES):
    """Paired Poisson bootstrap for several methods scored on one test year.

    scores: {method: score array}. Returns a long DataFrame: replicate, method, pr_auc_lift, r@<share>...
    Replicate 0 is the original sample (all weights 1).
    """
    import pandas as pd
    y = np.asarray(y).astype(float)
    orders = {m: top_k(s, len(s), seed) for m, s in scores.items()}   # each method's ranking, sorted once
    rng = np.random.default_rng(seed)
    rows = []
    for b in range(n_boot + 1):
        w = np.ones(len(y)) if b == 0 else rng.poisson(1.0, len(y)).astype(float)
        for m, order in orders.items():
            # the weight follows the provider, so it is reordered with the labels
            rows.append({"replicate": b, "method": m, **weighted_metrics(y[order], w[order], shares)})
    return pd.DataFrame(rows)


def summarise_bootstrap(boot, metrics, reference=None, level=0.95):
    """Mean over test years with a percentile CI, from bootstrap() results of several years stacked together.

    boot needs a test_year column. Replicate b of every year is averaged into one replicate of the mean over
    years. With `reference`, also the paired difference of every method minus the reference method, and the share
    of replicates in which the method is ahead.
    """
    import pandas as pd
    lo, hi = (1 - level) / 2, 1 - (1 - level) / 2
    mean = boot.groupby(["replicate", "method"])[metrics].mean()
    rows = []
    for m in mean.index.get_level_values("method").unique():
        d = mean.xs(m, level="method")
        row = {"method": m}
        for k in metrics:
            row[k] = d.loc[0, k]
            row[f"{k} lo"], row[f"{k} hi"] = d.loc[1:, k].quantile([lo, hi])
            if reference is not None and m != reference:
                diff = d[k] - mean.xs(reference, level="method")[k]
                row[f"{k} diff"] = diff.loc[0]
                row[f"{k} diff lo"], row[f"{k} diff hi"] = diff.loc[1:].quantile([lo, hi])
                row[f"{k} P(ahead)"] = (diff.loc[1:] > 0).mean()
        rows.append(row)
    return pd.DataFrame(rows).set_index("method")
