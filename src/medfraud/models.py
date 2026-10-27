"""The frozen models (decided and frozen 2026-10-25, decisions.md "Final (headline) model").

Headline: random forest, tuned in notebook 04 and checked in notebook 04c. Benchmark: logistic regression, tuned in
notebook 04. Both use MODEL_FEATURES plus the specialty one-hot, and are trained on all positives and 10% of the
negatives of their training years (medfraud.train). Nothing here may change after the lockbox has been opened.
"""
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from medfraud.features import MODEL_FEATURES

SEED = 42
FOREST = dict(n_estimators=300, min_samples_leaf=50, max_features=0.3, class_weight="balanced_subsample")
LOGREG_C = 0.001


def frozen_forest(seed=SEED):
    """The headline model. Expects a frame with MODEL_FEATURES and a string column 'specialty'."""
    return make_pipeline(
        ColumnTransformer([("num", SimpleImputer(strategy="median", add_indicator=True), MODEL_FEATURES),
                           ("specialty", OneHotEncoder(handle_unknown="ignore", sparse_output=False), ["specialty"])]),
        RandomForestClassifier(**FOREST, n_jobs=-1, random_state=seed))


def frozen_logreg():
    """The benchmark model. Same input frame as frozen_forest."""
    num = make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler())
    return make_pipeline(
        ColumnTransformer([("num", num, MODEL_FEATURES),
                           ("specialty", OneHotEncoder(handle_unknown="ignore"), ["specialty"])], sparse_threshold=0.3),
        LogisticRegression(C=LOGREG_C, class_weight="balanced", max_iter=5000))
