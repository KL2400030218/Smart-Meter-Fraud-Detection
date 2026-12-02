# Mathematical Formulation

This document formalizes the quantities the report previously used only
in prose — fraud probability, risk score, risk classification, the
blockchain recording decision, the hash, and verification — as
requested in faculty review.

## 1. Notation

Let a single meter reading be a feature vector produced by the feature
engineering stage (`ml/preprocess.py`):

```
x = (x_1, x_2, ..., x_11) ∈ R^11
```

corresponding to the 11 engineered features: consumption_change_percentage,
rolling_average, rolling_std, daily_consumption, night_consumption,
peak_consumption, off_peak_consumption, historical_deviation,
voltage_deviation, current_deviation, power_factor_deviation.

Let `y ∈ {0, 1}` be the ground-truth fraud label (1 = fraudulent).

## 2. Fraud Probability

The trained classifier is a function `f_θ` (parameters `θ`) that outputs
a calibrated probability of fraud:

```
p = f_θ(x) = P(y = 1 | x) ,   p ∈ [0, 1]
```

The exact form of `f_θ` depends on the model (see `docs/architecture/model_comparison.md`
for all 8 candidates evaluated):

- **Logistic Regression:**
  `p = σ(w·x + b) = 1 / (1 + e^(-(w·x + b)))`

- **Tree ensembles (Random Forest, XGBoost, LightGBM):**
  `p = (1/T) * Σ_{t=1}^{T} f_t(x)` — the mean of `T` trees' leaf-probability
  outputs (Random Forest averages class-vote fractions; XGBoost/LightGBM
  sum boosted log-odds and pass through a sigmoid).

- **Proposed Model (soft-voting ensemble):**
  `p = (1/3) * (p_RF + p_XGB + p_LGBM)` — unweighted mean of the three
  strongest individual tree-based models' probabilities.

## 3. Risk Score

The fraud probability is mapped onto an integer scale for readability:

```
R = round(100 * p) ,   R ∈ {0, 1, ..., 100}
```

## 4. Risk Classification

Risk score is bucketed into a risk level using configurable thresholds
`τ_low` and `τ_med` (defaults: 30 and 70, `ml/predict.py: RISK_THRESHOLDS`):

```
              ⎧ LOW      if  R ≤ τ_low
Risk Level = ⎨ MEDIUM   if  τ_low < R ≤ τ_med
              ⎩ HIGH     if  R > τ_med
```

The binary prediction shown to the user is:

```
Prediction = SUSPICIOUS  if  (Risk Level = HIGH) ∨ (p ≥ 0.5)
             NORMAL       otherwise
```

## 5. Adaptive Blockchain Decision

Recording every prediction on-chain is unnecessary and wastes gas/storage;
recording nothing defeats the purpose. The system instead uses an
**adaptive decision rule** that records a prediction on-chain when it is
either high-risk OR uncertain enough that an audit trail is valuable.

Define the model's predictive entropy (a measure of confidence — low
entropy means the model is sure, high entropy means it is close to a
coin flip):

```
H(p) = -p·log2(p) - (1-p)·log2(1-p) ,   H(p) ∈ [0, 1]
```

`H(p) = 0` when `p = 0` or `p = 1` (fully confident); `H(p) = 1` when
`p = 0.5` (maximally uncertain).

The adaptive blockchain-recording decision `D(x) ∈ {0, 1}`:

```
D(x) = 1   if   (R > τ_med)   ∨   (H(p) > τ_H  ∧  R > τ_low)
       0   otherwise
```

with default uncertainty threshold `τ_H = 0.75`. In words: **always**
record HIGH-risk predictions (they need a tamper-evident audit trail
regardless of model confidence), and **additionally** record MEDIUM-risk
predictions the model itself is unsure about (high entropy) — those are
exactly the borderline cases most likely to be disputed or need later
re-review, so it's worth paying the on-chain recording cost for them.
LOW-risk, high-confidence predictions are never recorded, since there is
negligible practical value in fingerprinting a reading the system is
confident is normal.

This is implemented in `ml/predict.py: should_record_on_chain()`.

## 6. Hash Generation

Let a fraud record's canonical fields be:

```
record = { meter_id, timestamp, fraud_probability, risk_score, risk_level, prediction }
```

The canonical JSON serialization `C(record)` uses sorted keys and no
extraneous whitespace, so the same logical record always serializes to
the same bytes (`BlockchainClient.canonical_record` /
`compute_hash` in `backend/app/blockchain/blockchain_client.py`):

```
h = SHA256( C(record) ) ,   h ∈ {0,1}^256   (rendered as 64 hex chars)
```

Only `h` and a small amount of non-sensitive metadata (meter_id, risk
score, prediction) are written to the smart contract — never raw
consumer data.

## 7. Verification

At verification time, the current database row for a fraud prediction is
re-serialized and re-hashed to get `h_db`, and the originally-recorded
hash `h_chain` is read back from the smart contract:

```
h_db    = SHA256( C(record_current_from_postgresql) )
h_chain = FraudDetectionRegistry.getFraudRecord(record_id).dataHash

              ⎧ VERIFIED   if  h_db = h_chain
Status =    ⎨
              ⎩ TAMPERED   if  h_db ≠ h_chain
```

Because SHA-256 is a cryptographic hash function, any change to even one
field of `record` — however small — changes `h_db` completely (avalanche
effect), which is what makes this comparison a reliable tamper check
rather than a heuristic one.
