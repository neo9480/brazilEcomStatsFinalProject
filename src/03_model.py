"""
Step 3: predicting late delivery.
Chronological split (train on the past, test on the future) as the course
guidance requires - no future information leaks into the training set.
"""

import os, json, sys, warnings

warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    roc_auc_score,
    average_precision_score,
    precision_recall_curve,
    roc_curve,
)
from sklearn.metrics import brier_score_loss
from sklearn.model_selection import (
    TimeSeriesSplit,
    GridSearchCV,
)
from sklearn.calibration import CalibratedClassifierCV
from sklearn.base import clone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import style

style.apply()
A, HI, INK, MUTED = style.ACCENT, style.HI, style.INK, style.MUTED

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIGURES = os.path.join(HERE, "output", "figures")
DOCS = os.path.join(HERE, "output", "docs")
# Continue the shared results object created by the analysis stage.
with open(os.path.join(DOCS, "results.json"), "r", encoding="utf-8") as results_file:
    R = json.load(results_file)

df = pd.read_csv(
    os.path.join(DOCS, "analysis_orders.csv"),
    parse_dates=["order_purchase_timestamp"],
)
df = df.sort_values("order_purchase_timestamp")
# Log transforms reduce skew while preserving zero-valued measurements.
df["log_weight"] = np.log1p(df.weight_g)
df["log_volume"] = np.log1p(df.volume_cm3)
df["log_price"] = np.log1p(df.price)
df["month"] = df.order_purchase_timestamp.dt.month

NUM = [
    "freight_value",
    "log_weight",
    "log_volume",
    "log_price",
    "n_items",
    "n_sellers",
    "n_installments",
    "same_state",
    "month",
]
CAT = ["customer_state", "seller_state"]
y = df.is_late.values

# Reserve the latest quarter for a forward-looking evaluation.
cut = int(len(df) * 0.75)
split_date = df.order_purchase_timestamp.iloc[cut].date()
Xtr, Xte = df.iloc[:cut][NUM + CAT], df.iloc[cut:][NUM + CAT]
ytr, yte = y[:cut], y[cut:]
print(f"chronological split at {split_date}: train={len(Xtr):,} test={len(Xte):,}")
print(f"late rate  train={ytr.mean()*100:.2f}%  test={yte.mean()*100:.2f}%")

# Impute and scale numeric inputs; encode states while allowing unseen values.
num_pipe = Pipeline(
    [("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]
)
pre = ColumnTransformer(
    [
        ("num", num_pipe, NUM),
        ("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=200), CAT),
    ]
)

models = {
    "Logistic regression": Pipeline(
        [
            ("pre", pre),
            ("m", LogisticRegression(max_iter=2000, class_weight="balanced")),
        ]
    ),
    "Random forest": Pipeline(
        [
            ("pre", pre),
            (
                "m",
                RandomForestClassifier(
                    n_estimators=150,
                    min_samples_leaf=20,
                    class_weight="balanced_subsample",
                    random_state=0,
                    n_jobs=-1,
                ),
            ),
        ]
    ),
}

cv = TimeSeriesSplit(n_splits=3)
# Tune each estimator on chronological folds using average precision.
param_grids = {
    "Logistic regression": {"m__C": [0.1, 1.0, 10.0]},
    "Random forest": {
        "m__min_samples_leaf": [10, 20],
        "m__max_depth": [None, 18],
    },
}

res, curves, tuned, calibrated = {}, {}, {}, {}
for name, pipe in models.items():
    search = GridSearchCV(
        pipe,
        param_grids[name],
        cv=cv,
        scoring="average_precision",
        n_jobs=-1,
        refit=True,
    )
    search.fit(Xtr, ytr)
    tuned[name] = search.best_estimator_

    calibrator = CalibratedClassifierCV(
        estimator=search.best_estimator_,
        method="sigmoid",
        cv=cv,
        n_jobs=-1,
    )
    calibrator.fit(Xtr, ytr)
    calibrated[name] = calibrator

    # Estimate probabilities on held-out folds for F1 threshold selection.
    cv_probabilities = np.zeros(len(Xtr))
    cv_probabilities[:] = np.nan
    for train_index, validation_index in cv.split(Xtr):
        fold_calibrator = clone(calibrator)
        fold_calibrator.fit(
            Xtr.iloc[train_index],
            ytr[train_index],
        )
        cv_probabilities[validation_index] = fold_calibrator.predict_proba(
            Xtr.iloc[validation_index]
        )[:, 1]
    valid = np.isfinite(cv_probabilities)
    cv_probabilities = cv_probabilities[valid]
    cv_targets = ytr[valid]
    precision, recall, thresholds = precision_recall_curve(cv_targets, cv_probabilities)
    f1_scores = 2 * precision[:-1] * recall[:-1] / np.maximum(
        precision[:-1] + recall[:-1], np.finfo(float).eps
    )
    threshold = float(thresholds[int(np.argmax(f1_scores))])

    p = calibrator.predict_proba(Xte)[:, 1]
    yh = (p >= threshold).astype(int)
    rep = classification_report(yte, yh, output_dict=True, zero_division=0)
    res[name] = dict(
        accuracy=round(float(rep["accuracy"]), 4),
        precision=round(float(rep["1"]["precision"]), 4),
        recall=round(float(rep["1"]["recall"]), 4),
        f1=round(float(rep["1"]["f1-score"]), 4),
        roc_auc=round(float(roc_auc_score(yte, p)), 4),
        pr_auc=round(float(average_precision_score(yte, p)), 4),
        brier_score=round(float(brier_score_loss(yte, p)), 4),
        threshold=round(threshold, 4),
        cv_pr_auc=round(float(search.best_score_), 4),
        cm=confusion_matrix(yte, yh).tolist(),
        best_parameters=search.best_params_,
    )
    curves[name] = (roc_curve(yte, p), precision_recall_curve(yte, p))
    print(f"\n{name}: {res[name]}")

best = max(res, key=lambda k: res[k]["pr_auc"])
# Add split details and held-out metrics to the results used by the slide deck.
R["model"] = dict(
    split_date=str(split_date),
    n_train=int(len(Xtr)),
    n_test=int(len(Xte)),
    late_rate_train=round(float(ytr.mean() * 100), 2),
    late_rate_test=round(float(yte.mean() * 100), 2),
    baseline_pr_auc=round(float(yte.mean()), 4),
    results=res,
    best=best,
)

# Report random-forest feature importance as a descriptive model summary.
rf = tuned["Random forest"]
names = rf.named_steps["pre"].get_feature_names_out()
imp = pd.Series(rf.named_steps["m"].feature_importances_, index=names).sort_values(
    ascending=False
)
R["model"]["top_features"] = [
    [n.split("__")[-1], round(float(v), 4)] for n, v in imp.head(10).items()
]

fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.6))
ax = axes[0]
for i, (name, ((fpr, tpr, _), _)) in enumerate(curves.items()):
    ax.plot(
        fpr, tpr, color=A[i * 2], lw=2, label=f"{name} (AUC {res[name]['roc_auc']:.3f})"
    )
ax.plot([0, 1], [0, 1], color=MUTED, ls="--", lw=1)
ax.set_title("ROC curve, future orders")
ax.set_xlabel("False positive rate")
ax.set_ylabel("True positive rate")
ax.legend(fontsize=9, loc="lower right")

ax = axes[1]
for i, (name, (_, (prec, rec, _))) in enumerate(curves.items()):
    ax.plot(
        rec,
        prec,
        color=A[i * 2],
        lw=2,
        label=f"{name} (PR-AUC {res[name]['pr_auc']:.3f})",
    )
ax.axhline(yte.mean(), color=MUTED, ls="--", lw=1, label=f"baseline {yte.mean():.3f}")
ax.set_title("Precision-recall curve")
ax.set_xlabel("Recall")
ax.set_ylabel("Precision")
ax.legend(fontsize=9)

ax = axes[2]
top = imp.head(8)[::-1]
ax.barh(
    [n.split("__")[-1].replace("_", " ")[:22] for n in top.index],
    top.values,
    color=A[2],
    height=0.7,
)
ax.set_title(f"Most important variables\n({best})")
ax.set_xlabel("Importance")
ax.grid(axis="y", visible=False)
ax.tick_params(labelsize=9)
fig.suptitle(
    "Block 6 - Tuned, calibrated prediction before dispatch",
    color=INK,
    fontsize=14,
    fontweight="bold",
    y=1.03,
)
style.finish(fig, os.path.join(FIGURES, "06_model.png"))

results_path = os.path.join(DOCS, "results.json")
# Persist the updated results for the presentation builder.
with open(results_path, "w", encoding="utf-8") as results_file:
    json.dump(R, results_file, indent=2, default=str)
print("\nupdated", results_path)
