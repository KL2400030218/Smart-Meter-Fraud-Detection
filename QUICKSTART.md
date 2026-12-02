
# Quickstart — GridWatch

Guide to running the Smart Meter Fraud Detection and Blockchain
Verification System locally.

## 1. Prerequisites

- Python 3.12 recommended
- Node.js and npm compatible with Hardhat 2
- PostgreSQL 14+
- Git

Verify the installations:

```cmd
python --version
node --version
npm --version
psql --version
git --version
```

Run the following setup commands from the project root unless
otherwise specified.

## 2. Database Setup

Ensure the PostgreSQL service is running.

```cmd
createdb smart_meter_fraud
psql -d smart_meter_fraud -f database/schema.sql
```

This is a one-time setup for a new database.

## 3. Blockchain Network

Open a separate terminal in the project root.

```cmd
cd blockchain
npm ci
npm run node
```

Keep this terminal running.

Local blockchain RPC:

http://127.0.0.1:8545

## 4. Smart Contract Deployment

Open another terminal in the project root.

```cmd
cd blockchain
npm run deploy
```

This generates blockchain/deployment.json containing the contract
address, ABI and network information.

Redeploy the contract whenever the local blockchain is restarted.

To run the smart contract tests:

```cmd
npm test
```

## 5. FastAPI Backend

Open another terminal in the project root.

```cmd
cd backend
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env
```

Create the virtual environment and copy the environment template
only during initial setup. Do not overwrite an existing .env file.

Configure DATABASE_URL and other required settings in .env
according to your local environment.

Seed the demonstration data:

```cmd
python -m app.utils.seed_demo
```

Start the backend:

```cmd
python -m uvicorn app.main:app --reload
```

API documentation:

http://127.0.0.1:8000/docs

Health endpoint:

http://127.0.0.1:8000/health

Keep the backend terminal running.

## 6. React Frontend

Open another terminal in the project root.

```cmd
cd frontend
npm ci
npm run dev
```

Open the application:

http://127.0.0.1:5173

## 7. Recommended Startup Order

1. PostgreSQL
2. Hardhat local blockchain
3. Smart contract deployment
4. FastAPI backend
5. React frontend

## 8. Machine Learning Model

The prediction module prioritizes the saved soft-voting ensemble:

- Random Forest
- XGBoost
- LightGBM

Model artifact:

ml/models/production_model.joblib

Model version:

v2.0.0-proposed-ensemble

Random Forest is retained as a fallback when the production
model file is absent.

To test standalone prediction from the project root using the
configured Python environment:

```cmd
python ml\predict.py
```

## 9. Troubleshooting

| Problem | Recommended action |
|---|---|
| Database connection error | Verify PostgreSQL and DATABASE_URL |
| Blockchain unavailable | Start Hardhat and redeploy the contract |
| Missing Python library | Check the active virtual environment |
| Missing Node.js dependency | Run npm ci in the relevant module |
| No historical baseline | Use a seeded demo meter |
| Frontend API connection error | Verify the backend URL and CORS configuration |

## 10. Current Validation Status and Limitations

- Solidity contract compilation has been verified with solc 0.8.24.
- The saved ensemble requires compatible ML library versions.
- The original XGBoost serialization environment has not been recovered.
- Local smart contract tests are currently blocked by Windows
  Application Control on the tested machine.
- The npm dependency audit reports unresolved vulnerabilities.
- Full end-to-end execution has not been revalidated.
- The dataset is synthetic and the blockchain is a local test network.

This project is a research and demonstration prototype, not a
production-ready utility fraud detection system.

Do not disable operating-system security protections to run the project.

## 11. Security Practices

- Never commit actual .env files or credentials.
- Never publish real blockchain private keys.
- Use local test accounts only for demonstration.
- Review dependency security advisories before deployment.
- Load serialized ML artifacts only from trusted sources.
- Keep generated dependencies and build artifacts out of Git.
