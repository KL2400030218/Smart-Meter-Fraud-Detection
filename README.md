# GridWatch — Smart Meter Fraud Detection & Blockchain Verification

An academic full-stack prototype combining machine learning, FastAPI, PostgreSQL, React and Ethereum-compatible smart contracts to identify suspicious smart-meter readings and verify the integrity of recorded fraud predictions.

## Highlights

| Experimental metric | Result |
|---|---:|
| Proposed ensemble accuracy | 99.92% |
| Proposed ensemble F1-score | 99.65% |
| Proposed ensemble recall | 99.57% |
| Evaluation protocol | 5-fold stratified cross-validation |
| Evaluation samples / engineered features | 28,800 / 11 |
| Completed meter scalability experiment | 10,000 meters / 1.68 million input readings |
| Local blockchain burst throughput | 47.45 transactions/s |
| Smart contract tests | 10 passing (reported project demonstration) |

These are recorded experimental results on synthetic data and a local Hardhat development network, not production performance guarantees. The extended comparison identifies the soft-voting ensemble as the best candidate by F1-score; the application prioritizes the proposed RF + XGBoost + LightGBM soft-voting ensemble (v2.0.0-proposed-ensemble), with Random Forest as a fallback when the production model artifact is absent.

## Features

- Smart-meter management and historical reading analysis.
- Data cleaning, rolling feature engineering and fraud probability estimation.
- Risk scoring, LOW/MEDIUM/HIGH classifications and rule-based explanations.
- Comparison of eight machine-learning models.
- Adaptive blockchain-recording recommendation using risk and predictive uncertainty.
- PostgreSQL persistence of predictions and transaction metadata.
- Solidity smart contract integration and SHA-256 record-integrity verification.
- React dashboard, fraud analysis, blockchain records and verification interfaces.

## Architecture

```mermaid
flowchart TD
    A[Smart meter readings] --> B[Data cleaning and feature engineering]
    B --> C[ML prediction]
    C --> D[Risk score and explanation]
    D --> E[FastAPI]
    E --> F[(PostgreSQL)]
    D --> G[Adaptive recording recommendation]
    G -. advisory .-> H[Record selected prediction via API]
    F --> H
    H --> I[Canonical SHA-256 hash]
    I --> J[Solidity registry on local Hardhat]
    J --> F
    F --> K[Compare database and on-chain hashes]
    J --> K
    E <--> L[React dashboard]
    K --> E
```

The ML module recommends whether a prediction should be recorded; the actual blockchain transaction is triggered separately through the backend API. Raw readings remain off-chain. The contract stores selected fraud metadata and a hash, enabling integrity checks rather than proving the underlying fraud prediction is correct.

## Technology stack

| Layer | Technology |
|---|---|
| Frontend | React, Vite, React Router, Recharts, Axios |
| Backend | Python, FastAPI, SQLAlchemy, Pydantic |
| Database | PostgreSQL |
| Machine learning | Scikit-learn, XGBoost, LightGBM, Joblib |
| Data processing | Pandas, NumPy |
| Blockchain | Solidity, Hardhat, Web3.py |
| Integrity | SHA-256 |

## Machine learning evaluation

The extended comparison evaluates eight candidate models using stratified 5-fold cross-validation. The proposed ensemble averages the predicted probabilities of Random Forest, XGBoost and LightGBM.

| Model | F1-score | Recall | Mean inference latency (ms) |
|---|---:|---:|---:|
| Logistic Regression | 0.5599 | 0.6759 | 0.845 |
| Decision Tree | 0.9440 | 0.9727 | 0.949 |
| Random Forest | 0.9929 | 0.9885 | 15.455 |
| SVM (RBF) | 0.9903 | 0.9876 | 0.821 |
| XGBoost | 0.9957 | 0.9945 | 1.296 |
| LightGBM | 0.9957 | 0.9948 | 1.076 |
| Neural Network (MLP) | 0.9945 | 0.9911 | 0.903 |
| **Proposed soft-voting ensemble** | **0.9965** | **0.9957** | 17.852 |

The ensemble improves F1-score and recall in this experiment at the cost of increased inference latency. See [model comparison](docs/architecture/model_comparison.md), [evaluation JSON](ml/models/model_comparison_v2.json) and [mathematical formulation](docs/architecture/mathematical_formulation.md).

### Held-out test evaluation

The proposed ensemble was additionally evaluated using a stratified
75:25 train-test split.

| Metric | Result |
|---|---:|
| Training samples | 21,600 |
| Test samples | 7,200 |
| Accuracy | 99.88% |
| Precision | 99.31% |
| Recall | 99.66% |
| F1-score | 99.48% |
| ROC-AUC | 99.99% |

These results are from the recorded synthetic dataset experiments.
Cross-validation and held-out test results represent separate
evaluation protocols.

Source: [Production model metrics](ml/models/metrics.json).

### Data leakage audit (grouped & chronological splits)

A non-destructive audit ([ml/evaluate_leakage.py](ml/evaluate_leakage.py), [docs/architecture/ml_leakage_audit.md](docs/architecture/ml_leakage_audit.md)) evaluated the same ensemble without overlapping rolling/daily features across splits:

| Evaluation protocol | Accuracy | Precision | Recall | F1-score | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Row-level 5-fold `StratifiedKFold` (leaky baseline) | 0.9992 | 0.9974 | 0.9957 | 0.9965 | 0.9999 |
| Meter-grouped 5-fold `StratifiedGroupKFold` (unseen meters) | 0.9456 | 0.9767 | 0.5501 | 0.6932 | 0.8970 |
| Chronological 75/25 split per meter | 0.9225 | 0.9373 | 0.7697 | 0.8453 | 0.9864 |

Row-level splits overestimate generalization because adjacent hours of the same meter share overlapping rolling windows and identical calendar-day totals. Real-world deployment requires validation on actual utility meter data.


## Repository structure

```text
Smart-Meter-Fraud-Detection/
├── backend/
│   ├── app/                  # API, ORM, routes and services
│   ├── .env.example
│   └── requirements.txt
├── blockchain/
│   ├── contracts/FraudDetectionRegistry.sol
│   ├── scripts/             # Compile, deploy and benchmark
│   ├── test/
│   ├── hardhat.config.js
│   ├── package.json
│   └── package-lock.json
├── database/schema.sql
├── docs/architecture/       # Technical evaluation documentation
├── frontend/
│   ├── src/
│   ├── index.html
│   ├── vite.config.js
│   ├── package.json
│   └── package-lock.json
├── ml/
│   ├── data/
│   ├── models/
│   ├── generate_dataset.py
│   ├── preprocess.py
│   ├── train.py
│   ├── train_v2.py
│   ├── predict.py
│   ├── promote_production_model.py
│   └── scalability_test.py
├── .gitignore
├── QUICKSTART.md
├── DEMO_SCRIPT.md
└── README.md
```

## Local setup (Windows Command Prompt)

Prerequisites: Python 3.12 recommended, Node.js 22 LTS (recommended for the declared Hardhat 2.x dependency), npm, PostgreSQL 14+ and Git. PostgreSQL command-line tools must be available on PATH or invoked using their installation paths. Use a Python version compatible with the pinned packages and saved ML artifacts.

### 1. Clone

```cmd
git clone https://github.com/KL2400030218/Smart-Meter-Fraud-Detection.git
cd Smart-Meter-Fraud-Detection
```

### 2. Initialize the database

Start the PostgreSQL service. From the project root, create a fresh demo database and apply the schema (adjust the PostgreSQL username if needed):

```cmd
createdb -U postgres smart_meter_fraud
psql -U postgres -d smart_meter_fraud -f database/schema.sql
```

### 3. Start the local blockchain

In a separate terminal opened at the project root:

```cmd
cd blockchain
npm ci
npx hardhat node
```

Keep the node running at `http://127.0.0.1:8545`.

### 4. Deploy the contract

In another terminal opened at the project root:

```cmd
cd blockchain
npx hardhat compile
npx hardhat run scripts/deploy.js --network localhost
```

The deployment script generates `blockchain/deployment.json` with the address, ABI and network ID. Redeploy after restarting the local chain. Existing database blockchain records from a previous chain session may no longer correspond to the new chain.

### 5. Configure and start FastAPI

In another terminal opened at the project root:

```cmd
cd backend
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env
```

Copy the template only on first setup. Edit `backend/.env` to match your local database credentials. Never publish this file. The requirements.txt file includes the dependencies required by the ensemble model. The original XGBoost and LightGBM training versions have not yet been recovered, so compatibility with the saved model artifact requires further validation.

| Environment variable | Purpose |
|---|---|
| `DATABASE_URL` | Local PostgreSQL connection |
| `BLOCKCHAIN_RPC_URL` | Local Hardhat RPC endpoint |
| `BLOCKCHAIN_DEPLOYMENT_PATH` | `../blockchain/deployment.json` |
| `ML_MODEL_DIR` | `../ml/models` |
| `RISK_LOW_MAX` | Default 30 |
| `RISK_MEDIUM_MAX` | Default 70 |

Seed the demo database once, then start the API:

```cmd
python -m app.utils.seed_demo
uvicorn app.main:app --reload
```

- API: <http://127.0.0.1:8000>
- Swagger UI: <http://127.0.0.1:8000/docs>
- Health check: <http://127.0.0.1:8000/health>

### 6. Start the React frontend

In another terminal opened at the project root:

```cmd
cd frontend
npm ci
npm run dev
```

Open <http://127.0.0.1:5173>. The demo guide describes 40 seeded meters (M1001–M1040).

## Testing and benchmarking

Run smart contract tests from `blockchain/`:

```cmd
npx hardhat test
```

Build the frontend from `frontend/` with `npm run build`.

Benchmark sources and recorded outputs:

- [Scalability script](ml/scalability_test.py) and [results](ml/models/scalability_results.json).
- [Blockchain throughput script](blockchain/scripts/blockchain_throughput_test.py) and [results](ml/models/blockchain_throughput_results.json).
- [Blockchain performance notes](docs/architecture/blockchain_performance.md).
- [Scalability notes](docs/architecture/scalability_results.md).

The 100,000-meter experiment timed out; the separate one-million-reading synthetic workload completed. The local blockchain burst test recorded 100 transactions in 2.107 seconds.

## Security and limitations

- Synthetic datasets do not establish real-world fraud-detection accuracy. Predictions are screening signals, not proof of electricity theft.
- The local Hardhat network is a development environment, not a production blockchain; throughput and latency do not generalize to public networks.
- Hash verification checks consistency of the hashed record fields against an on-chain reference, not the truth of the original prediction.
- Blockchain recording is API-triggered; the adaptive decision is a recommendation rather than an automatic transaction guarantee.
- Production deployment requires stronger access controls, secure key management, independent validation and model monitoring.
- Keep real credentials, private keys and environment files out of version control. Load serialized ML artifacts only from trusted sources.

## Documentation

- [Quickstart](QUICKSTART.md) — local setup and troubleshooting.
- [Demo walkthrough](DEMO_SCRIPT.md) — demonstration sequence; confirm the served model and displayed metrics against the current application.


## Docker Compose quickstart

Run PostgreSQL, FastAPI, and the React frontend together with Docker:

```bash
docker compose up --build
```

- Frontend: <http://localhost:3000>
- Backend API: <http://localhost:8000> (`/health`, `/ready`, `/docs`)
- Local Hardhat is intentionally excluded from `docker-compose.yml` for production safety; when no blockchain RPC node is reachable, the backend and UI run in **graceful degradation mode** (`/api/blockchain/status`).

## Public demonstration deployment (free tier)

Recommended zero-cost architecture:
- **Frontend:** Vercel or Cloudflare Pages (build `frontend/`, set `VITE_API_BASE_URL` to your hosted backend URL).
- **Backend:** Render Web Service (free Docker tier, 512 MB RAM) or Hugging Face Spaces (Docker, 16 GB RAM). Note: Render free tier spins down after 15 minutes of inactivity (30–60s cold start) and `production_model.joblib` + scikit-learn/XGBoost/LightGBM typically use ~300–450 MB RSS, so Hugging Face Spaces or Koyeb provides more memory headroom.
- **PostgreSQL:** Neon or Supabase free tier (`database/schema.sql` + `database/migrations/001_blockchain_record_identity.sql`, then `python -m app.utils.seed_demo`).
- **Blockchain:** Do **not** expose a local Hardhat node or development private keys publicly. Leave `BLOCKCHAIN_RPC_URL` pointed at an offline/unconfigured endpoint for graceful degradation mode, or deploy `FraudDetectionRegistry.sol` to Ethereum **Sepolia** testnet using a dedicated testnet-only account and keep `POST /api/blockchain/record/{fraud_id}` protected behind `X-API-Key`.

Required backend environment variables in production:
- `ENVIRONMENT=production`
- `API_KEY=<strong-random-secret>` (protects admin routes and blockchain writes; never embedded in frontend)
- `PUBLIC_DEMO_MODE=true` (enables rate-limited `POST /api/predict` for portfolio visitors)
- `ENABLE_DEV_TAMPER=false`
- `CORS_ORIGINS=["https://your-frontend-domain"]`

## Project status & verified checks

- **Backend & ML `pytest` suite (`backend/tests/`):** 10 passing (isolated in-memory SQLite DB).
- **Smart contract tests (`blockchain/test/`):** 12 passing (`npx hardhat test`, including `onlyAuthorized` write access control).
- **Frontend production build:** `npm run build` succeeds (`frontend/dist/`).
- **Dependency audit:** `frontend` (`npm audit --omit=dev`) reports 0 vulnerabilities; `blockchain` reports 4 transitive advisories in build-time `solc` dependencies (`tmp`, `semver`, `follow-redirects`).
- **Limitations:** Synthetic dataset only; no real-world utility validation; local Hardhat state is ephemeral unless paired with a persistent testnet.
