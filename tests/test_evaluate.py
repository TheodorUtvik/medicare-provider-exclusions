"""Checks of the ranking metrics on small, hand-checkable examples."""
import numpy as np
import pytest
from sklearn.metrics import average_precision_score

from medfraud.evaluate import bootstrap, evaluate, summarise_bootstrap, top_k, weighted_metrics


def test_top_k_breaks_ties_at_random_not_by_row_order():
    score = np.zeros(1000)                         # all tied
    first = set(top_k(score, 10, seed=1))
    assert first != set(range(10))                 # not simply the first rows
    assert first == set(top_k(score, 10, seed=1))  # but reproducible


def test_top_k_puts_highest_scores_first():
    score = np.array([0.1, 0.9, 0.5, 0.7])
    assert list(top_k(score, 4)) == [1, 3, 2, 0]


def test_perfect_ranking():
    y = np.array([0] * 990 + [1] * 10)
    score = y.astype(float)
    r = evaluate(y, score, shares=(0.01, 0.05))    # top 1% = 10 rows = all positives
    assert r["r@1%"] == 1.0 and r["p@1%"] == 1.0
    assert r["pr_auc"] == pytest.approx(1.0)
    assert r["pr_auc_lift"] == pytest.approx(100.0)  # 1 / base rate of 1%
    assert r["roc_auc"] == 1.0


def test_random_ranking_is_near_the_share_audited():
    rng = np.random.default_rng(0)
    y = (rng.random(200_000) < 0.01).astype(int)
    r = evaluate(y, rng.random(len(y)), shares=(0.05,))
    assert r["r@5%"] == pytest.approx(0.05, abs=0.015)
    assert r["pr_auc_lift"] == pytest.approx(1.0, abs=0.1)


def test_weighted_metrics_with_unit_weights_match_evaluate_and_sklearn():
    rng = np.random.default_rng(3)
    y = (rng.random(50_000) < 0.002).astype(int)
    score = rng.random(len(y)) + 0.5 * y           # some signal, no ties
    order = top_k(score, len(y))
    w = weighted_metrics(y[order].astype(float), np.ones(len(y)), shares=(0.01, 0.05))
    e = evaluate(y, score, shares=(0.01, 0.05))
    assert w["pr_auc_lift"] == pytest.approx(average_precision_score(y, score) / y.mean())
    assert w["r@1%"] == pytest.approx(e["r@1%"]) and w["r@5%"] == pytest.approx(e["r@5%"])


def test_bootstrap_replicate_zero_is_the_original_and_ci_covers_it():
    rng = np.random.default_rng(5)
    y = (rng.random(100_000) < 0.002).astype(int)
    scores = {"good": rng.random(len(y)) + y, "random": rng.random(len(y))}
    boot = bootstrap(y, scores, n_boot=100, shares=(0.05,))
    orig = boot[boot["replicate"] == 0].set_index("method")
    assert orig.loc["good", "r@5%"] == pytest.approx(evaluate(y, scores["good"], shares=(0.05,))["r@5%"])
    boot["test_year"] = 2018
    summ = summarise_bootstrap(boot, ["r@5%"], reference="random")
    assert summ.loc["good", "r@5% lo"] <= summ.loc["good", "r@5%"] <= summ.loc["good", "r@5% hi"]
    assert summ.loc["good", "r@5% P(ahead)"] > 0.95          # a strong signal beats random in ~every replicate


def test_bootstrap_pr_auc_is_never_nan_even_when_top_rows_get_weight_zero():
    rng = np.random.default_rng(7)
    y = (rng.random(20_000) < 0.01).astype(int)
    boot = bootstrap(y, {"m": rng.random(len(y)) + y}, n_boot=200, shares=(0.05,))
    assert boot["pr_auc_lift"].notna().all()


def test_weighted_ap_with_a_zero_weight_on_top_equals_ap_without_that_row():
    y = np.array([1, 0, 1, 0, 0, 1, 0, 0], dtype=float)   # already sorted best-first
    w = np.ones(len(y)); w[0] = 0
    expected = weighted_metrics(y[1:], np.ones(len(y) - 1), shares=(0.5,))["pr_auc_lift"]
    assert weighted_metrics(y, w, shares=(0.5,))["pr_auc_lift"] == pytest.approx(expected)
