
# Demo Script — GridWatch

Smart Meter Fraud Detection and Blockchain Verification System

Estimated demonstration duration: 7–8 minutes.

## 1. Before the Demonstration

Follow QUICKSTART.md to configure and start the application.

Ensure that:

- PostgreSQL is running.
- The local Hardhat blockchain is running.
- The FraudDetectionRegistry contract is deployed.
- The FastAPI backend is running.
- The React frontend is accessible.
- The trained ML model loads successfully.
- The demonstration dataset is available.

Application: http://127.0.0.1:5173

API documentation: http://127.0.0.1:8000/docs

This walkthrough assumes a compatible, functioning local environment.

## 2. Dashboard — 30 seconds

Introduce GridWatch as a machine learning and blockchain-based
smart meter fraud detection prototype.

Demonstrate:

- Total monitored meters
- Fraud detection statistics
- Risk distribution
- Dashboard visualizations

The demonstration uses synthetic smart meter data.

## 3. Smart Meter Monitoring — 30 seconds

Navigate to the Smart Meters page.

Select a meter and examine:

- Historical electricity consumption
- Voltage and current readings
- Meter information
- Risk classification

Explain how historical readings provide a baseline for identifying
unusual consumption patterns.

## 4. Fraud Detection — 2 minutes

Navigate to the Fraud Detection page.

Example input:

- Meter ID: M1002
- Timestamp: Between 12 AM and 4 AM
- Consumption: 2.1 kWh
- Voltage: 231 V
- Current: 9.2 A
- Power factor: 0.95

Click Analyze Meter.

The prediction module is configured to prioritize the proposed
soft-voting ensemble consisting of:

- Random Forest
- XGBoost
- LightGBM

Explain the resulting:

- Fraud probability
- Risk score
- Risk classification
- Normal or suspicious prediction
- Rule-based explanation
- Blockchain recording recommendation

The actual prediction depends on the input features and historical
meter readings.

### Risk Classification

- LOW: 0–30
- MEDIUM: 31–70
- HIGH: 71–100

### Adaptive Blockchain Decision

The system recommends recording high-risk predictions and
medium-risk predictions with high predictive uncertainty.

Binary predictive entropy is used to estimate uncertainty.

Blockchain recording is performed through a separate application
action.

## 5. Blockchain Recording — 1 minute

For an eligible fraud record, click Record on Blockchain.

Demonstrate the returned:

- Transaction hash
- Block number
- Transaction confirmation
- On-chain record information

Explain that the system records a cryptographic fingerprint of the
fraud record using a Solidity smart contract on a local
Ethereum-compatible blockchain.

## 6. Integrity Verification — 1.5 minutes

Navigate to the Verification page.

Select a previously recorded fraud record.

Click Verify Integrity.

A matching database and blockchain hash indicates that the record
has not changed relative to its stored fingerprint.

If the development-only tampering simulation is available:

1. Simulate tampering.
2. Verify the record again.
3. Observe the integrity verification result.

A hash mismatch indicates that the database record no longer
matches its original on-chain fingerprint.

Blockchain verification detects record modification; it does not
independently prove that an ML fraud prediction is correct.

## 7. Machine Learning Evaluation — 1 minute

Navigate to the ML Model page.

The extended experimental evaluation compares eight models:

1. Logistic Regression
2. Decision Tree
3. Random Forest
4. Support Vector Machine
5. XGBoost
6. LightGBM
7. Multilayer Perceptron
8. Proposed RF + XGBoost + LightGBM Soft-Voting Ensemble

### Five-Fold Cross-Validation Results

Proposed ensemble:

- Accuracy: 99.92%
- F1-score: 99.65%
- Recall: 99.57%
- Precision: 99.74%

### Held-Out Test Results

- Accuracy: 99.88%
- F1-score: 99.48%
- Recall: 99.66%
- Precision: 99.31%
- Test samples: 7,200

These are reported experimental results on synthetic data.

The ensemble was selected based on its strong F1-score and recall
in the extended model comparison.

Feature importance reported for the Random Forest component
should not be interpreted as native ensemble-wide explainability.

## 8. Blockchain Records and Limitations — 1 minute

Navigate to Blockchain Records and About.

Explain:

- On-chain fraud record fingerprints
- Transaction-based audit trails
- Tamper-evident record verification
- Separation of database storage and blockchain verification

### Project Limitations

- Synthetic smart meter dataset
- Local blockchain test network
- Rule-based prediction explanations
- Experimental ML performance is not a guarantee of real-world accuracy
- Local execution depends on compatible software versions

## 9. Questions and Answers

### Why use an ensemble?

Combining predictions from multiple classifiers can improve fraud
detection performance compared with relying on a single model.

### Why use blockchain?

Blockchain provides a tamper-evident reference for verifying the
integrity of recorded fraud findings.

### Is the blockchain real?

The project uses a Solidity smart contract and a local
Ethereum-compatible Hardhat network, rather than a public mainnet.

### Why use PostgreSQL as well?

PostgreSQL supports efficient storage and querying of meter
readings, while blockchain stores fraud record fingerprints
for integrity verification.

### Does blockchain guarantee the prediction is correct?

No. Blockchain verifies record integrity, not the correctness of
the machine learning classification.

## 10. Current Execution Validation

During repository reorganization:

- Solidity compilation succeeded using solc 0.8.24.
- Smart contract tests were blocked by Windows Application Control.
- The original trained ensemble artifact was preserved.
- XGBoost serialization compatibility remains unresolved.
- Dependency security advisories require further review.
- Complete end-to-end execution has not been revalidated.

The steps above describe the intended demonstration workflow,
not a claim that every step has passed the latest runtime checks.

This project is a research and demonstration prototype.
