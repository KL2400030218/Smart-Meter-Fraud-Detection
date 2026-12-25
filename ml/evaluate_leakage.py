"""
evaluate_leakage.py
===================
Non-destructive audit script that quantifies potential data leakage in the
synthetic-data evaluation without modifying or overwriting any production
model artifacts in ml/models/.

Compares three evaluation protocols for the Proposed Ensemble (RF + XGB + LGBM):
  1. Row-level 5-fold StratifiedKFold (baseline from train_v2.py)
  2. Meter-grouped 5-fold StratifiedGroupKFold (unseen meters in each test fold,
     preprocessing fit separately on train vs test partitions)
  3. Chronological 75/25 split per meter (baselines & preprocessing fit on
     the first 75% of timestamps, evaluated on the final 25% without crossing
     the temporal boundary)
"""
import os
import warnings
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier, VotingClassifier
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier

from preprocess import FEATURE_COLUMNS, build_features, build_features_for_meter, clean_readings, compute_meter_baseline

warnings.filterwarnings("ignore")
SEED = 42


def make_ensemble(seed=SEED):
    rf = RandomForestClassifier(
        n_estimators=200, max_depth=12, class_weight="balanced", random_state=seed, n_jobs=-1
    )
    xgb = XGBClassifier(
        n_estimators=200, max_depth=6, learning_rate=0.1, eval_metric="logloss",
        random_state=seed, n_jobs=-1, verbosity=0,
    )
    lgbm = LGBMClassifier(
        n_estimators=200, max_depth=6, learning_rate=0.1, random_state=seed, n_jobs=-1, verbose=-1,
    )
    return VotingClassifier(estimators=[("rf", rf), ("xgb", xgb), ("lgbm", lgbm)], voting="soft", n_jobs=-1)


def score(y_true, y_pred, y_prob):
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
    }


def eval_row_level_cv(readings_df):
    features_df, _ = build_features(readings_df)
    X = features_df[FEATURE_COLUMNS].fillna(0)
    y = features_df["is_fraud"].astype(int)
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    fold_scores = []
    for tr, te in skf.split(X, y):
        m = make_ensemble()
        m.fit(X.iloc[tr], y.iloc[tr])
        fold_scores.append(score(y.iloc[te], m.predict(X.iloc[te]), m.predict_proba(X.iloc[te])[:, 1]))
    return {k: round(float(np.mean([f[k] for f in fold_scores])), 4) for k in fold_scores[0]}


def eval_meter_grouped_cv(readings_df):
    cleaned = clean_readings(readings_df)
    groups = cleaned["meter_id"]
    y_raw = cleaned["is_fraud"].astype(int)
    sgkf = StratifiedGroupKFold(n_splits=5)
    fold_scores = []
    for tr_idx, te_idx in sgkf.split(cleaned, y_raw, groups):
        tr_df, _ = build_features(cleaned.iloc[tr_idx].copy(), skip_cleaning=True)
        te_df, _ = build_features(cleaned.iloc[te_idx].copy(), skip_cleaning=True)
        m = make_ensemble()
        m.fit(tr_df[FEATURE_COLUMNS].fillna(0), tr_df["is_fraud"].astype(int))
        X_te = te_df[FEATURE_COLUMNS].fillna(0)
        y_te = te_df["is_fraud"].astype(int)
        fold_scores.append(score(y_te, m.predict(X_te), m.predict_proba(X_te)[:, 1]))
    return {k: round(float(np.mean([f[k] for f in fold_scores])), 4) for k in fold_scores[0]}


def eval_chronological_split(readings_df, train_frac=0.75):
    cleaned = clean_readings(readings_df)
    cleaned["timestamp"] = pd.to_datetime(cleaned["timestamp"], format="mixed", utc=True)
    tr_frames, te_frames = [], []
    for _, g in cleaned.groupby("meter_id"):
        g = g.sort_values("timestamp").reset_index(drop=True)
        cut = int(len(g) * train_frac)
        tr_g = g.iloc[:cut].copy()
        te_g = g.iloc[cut:].copy()
        baseline = compute_meter_baseline(tr_g)
        tr_frames.append(build_features_for_meter(tr_g, baseline))
        te_frames.append(build_features_for_meter(te_g, baseline))

    tr_df = pd.concat(tr_frames, ignore_index=True)
    te_df = pd.concat(te_frames, ignore_index=True)
    m = make_ensemble()
    m.fit(tr_df[FEATURE_COLUMNS].fillna(0), tr_df["is_fraud"].astype(int))
    X_te = te_df[FEATURE_COLUMNS].fillna(0)
    y_te = te_df["is_fraud"].astype(int)
    return score(y_te, m.predict(X_te), m.predict_proba(X_te)[:, 1])


def main():
    data_path = os.path.join(os.path.dirname(__file__), "data", "readings.csv")
    readings = pd.read_csv(data_path, parse_dates=["timestamp"])
    print("Running non-destructive leakage audit on", len(readings), "synthetic readings...")
    row_res = eval_row_level_cv(readings)
    grp_res = eval_meter_grouped_cv(readings)
    chr_res = eval_chronological_split(readings)
    print("1. Row-level 5-fold CV (baseline):", row_res)
    print("2. Meter-grouped 5-fold CV:       ", grp_res)
    print("3. Chronological 75/25 split:     ", chr_res)


if __name__ == "__main__":
    main()
