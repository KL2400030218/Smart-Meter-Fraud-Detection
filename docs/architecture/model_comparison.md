# Model Comparison Results

Addresses faculty feedback items 3 and 5: comparison against 8 models
using 5-fold stratified cross-validation, reporting F1, Recall, latency,
and storage cost (blockchain-transaction and verification timing are
covered separately in `blockchain_performance.md`, since those are
properties of the recording/verification step, not the classifier).

## Evaluation protocol

- **5-fold stratified cross-validation** (chosen over a single 70/15/15
  split, per the feedback's stated preference) — every model is trained
  and evaluated 5 times on different train/test partitions of the full
  dataset, so every reported number is a mean ± standard deviation
  across folds, not a single lucky/unlucky split.
- Dataset: 28,800 engineered feature rows (40 meters × 30 days hourly),
  11 features, class balance 3,480 fraud / 25,320 normal (12.1%).
- Latency = average wall-clock time to score **one** reading
  (`predict_proba` on a single row), matching how `predict.py` scores
  incoming readings one at a time in production — not batch throughput.
- Storage = size in KB of the fitted model file on disk (`joblib.dump`),
  i.e. what actually has to be loaded into the FastAPI backend's memory
  and shipped as a deployment artifact.
- All 8 models were trained and evaluated in the same run
  (`ml/train_v2.py`) against the identical feature set and CV folds, so
  the comparison is apples-to-apples.

## Results (mean ± std across 5 folds)

| Model | F1 | Recall | Precision | Accuracy | ROC-AUC | Latency (ms) | Storage (KB) |
|---|---|---|---|---|---|---|---|
| Logistic Regression | 0.5599 ± 0.0156 | 0.6759 ± 0.0204 | 0.4780 ± 0.0134 | 0.8716 ± 0.0046 | 0.8491 ± 0.0092 | 0.845 | 1.4 |
| Decision Tree | 0.9440 ± 0.0467 | 0.9727 ± 0.0084 | 0.9213 ± 0.0849 | 0.9853 ± 0.0134 | 0.9925 ± 0.0033 | 0.949 | 13.4 |
| Random Forest | 0.9929 ± 0.0021 | 0.9885 ± 0.0037 | 0.9974 ± 0.0011 | 0.9983 ± 0.0005 | 0.9999 ± 0.0000 | 15.455 | 3383.3 |
| SVM (RBF) | 0.9903 ± 0.0023 | 0.9876 ± 0.0025 | 0.9931 ± 0.0033 | 0.9977 ± 0.0006 | 0.9992 ± 0.0006 | 0.821 | 134.9 |
| XGBoost | 0.9957 ± 0.0010 | 0.9945 ± 0.0014 | 0.9968 ± 0.0025 | 0.9990 ± 0.0002 | 1.0000 ± 0.0000 | 1.296 | 351.2 |
| LightGBM | 0.9957 ± 0.0016 | 0.9948 ± 0.0017 | 0.9966 ± 0.0027 | 0.9990 ± 0.0004 | 1.0000 ± 0.0000 | 1.076 | 654.2 |
| Neural Network (MLP) | 0.9945 ± 0.0015 | 0.9911 ± 0.0031 | 0.9980 ± 0.0015 | 0.9987 ± 0.0004 | 0.9993 ± 0.0004 | 0.903 | 38.7 |
| **Proposed Model** (RF+XGB+LGBM soft-voting) | **0.9965 ± 0.0013** | **0.9957 ± 0.0020** | 0.9974 ± 0.0019 | **0.9992 ± 0.0003** | 1.0000 ± 0.0000 | 17.852 | 4390.6 |

*Raw per-fold numbers: `ml/models/model_comparison_v2.json`. Reproduce with `python ml/train_v2.py`.*

## Discussion

**Logistic Regression** is a weak baseline here (F1 = 0.56) — this
dataset's fraud signal is non-linear (e.g. a night-time anomaly is a
*conditional* pattern involving hour-of-day AND consumption together,
which a linear decision boundary cannot separate well). It's included
specifically to demonstrate that gap, not as a deployment candidate.

**Decision Tree** already reaches strong F1 (0.944) but with high
variance across folds (± 0.047) — a single tree overfits differently
depending on which rows land in its training fold, which is exactly the
instability ensembling is meant to fix.

**Random Forest, XGBoost, LightGBM, SVM, and the MLP** are all
competitive (F1 > 0.99), which is expected — this task's engineered
features (rolling deviations, historical baselines) make the fraud
patterns fairly separable once the right features exist; the choice
between these five is more about the **operating constraints** in the
last two columns than accuracy:

- **SVM and the MLP are the fastest to score** (sub-millisecond) and
  smallest to store, but SVM's advantage disappears at training time on
  larger data (kernel methods scale worse than tree ensembles as row
  count grows — see `scalability_results.md`).
- **Random Forest is 10-15× slower per prediction** than XGBoost/LightGBM
  and ~10× larger on disk, for no accuracy advantage over them at this
  dataset size — this is why the *originally selected* production model
  (`ml/train.py`, chosen before this expanded comparison existed) is a
  reasonable but not optimal choice; XGBoost or LightGBM are strictly
  better on the latency/storage axes at equal or better F1.
- **The Proposed Model** (unweighted soft-voting average of Random
  Forest + XGBoost + LightGBM probabilities) achieves the best F1 and
  Recall of all 8 candidates, but at the highest latency and storage
  cost of any option — it pays for that improvement by calling all
  three underlying models on every prediction. Whether that trade is
  worth it depends on deployment constraints: for this project's
  single-reading-at-a-time API pattern, ~18ms is still comfortably fast
  enough for interactive use, so the Proposed Model is the
  recommended choice when maximum recall (catching the most true fraud
  cases) matters more than shaving milliseconds — which is the
  reasonable priority for a fraud-detection system, where a missed
  fraud case is more costly than a slightly slower API response.

## What still needs doing

`ml/train.py` (the script that produces the model actually loaded by
the FastAPI backend, `ml/models/random_forest.joblib`) has **not** been
repointed at the Proposed Model yet — the backend is still serving the
original single-model Random Forest. Swapping the production model to
the Proposed Model (or to XGBoost/LightGBM, given the latency/storage
discussion above) means: retraining and saving it under
`ml/models/`, updating `ml/predict.py`'s `load_artifacts()` to load it,
and re-verifying the live end-to-end demo still works. Left as a next
step.
