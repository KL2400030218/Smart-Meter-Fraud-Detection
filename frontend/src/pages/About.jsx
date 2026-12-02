export default function About() {
  return (
    <div style={{ maxWidth: 780 }}>
      <div className="page-header">
        <div>
          <h1 className="page-title">About GridWatch</h1>
          <p className="page-subtitle">Machine Learning-Assisted Fraud Detection in Smart Metering Using Blockchain-Based Smart Contracts</p>
        </div>
      </div>

      <Section title="Problem">
        Electricity consumption data from smart meters can contain unusual patterns
        associated with potential fraud or electricity theft. Manual review of this
        data does not scale across a large meter network.
      </Section>

      <Section title="Proposed Solution">
        GridWatch scores incoming meter readings with a trained machine learning
        model, converts the result into a risk score and plain-language
        explanation, and fingerprints high-stakes fraud predictions on a local
        blockchain so that the underlying database record can later be checked
        for tampering — without storing raw consumer data on-chain.
      </Section>

      <Section title="Objectives">
        <ul>
          <li>Detect anomalous smart-meter behavior using real trained models, not rules alone</li>
          <li>Make every prediction explainable in plain language</li>
          <li>Provide tamper-evident storage of fraud findings via a smart contract</li>
          <li>Demonstrate the full pipeline live: analyze → record → verify → detect tampering</li>
        </ul>
      </Section>

      <Section title="Technology Stack">
        <div className="stat-grid" style={{ gridTemplateColumns: "repeat(3, 1fr)" }}>
          <StackItem label="Frontend" value="React, Vite, Recharts" />
          <StackItem label="Backend" value="FastAPI, SQLAlchemy" />
          <StackItem label="ML" value="Scikit-learn, Pandas" />
          <StackItem label="Database" value="PostgreSQL" />
          <StackItem label="Blockchain" value="Solidity, Hardhat, Web3.py" />
          <StackItem label="Hashing" value="SHA-256" />
        </div>
      </Section>

      <Section title="Architecture">
        <pre className="mono" style={{ fontSize: 11.5, color: "var(--text-muted)", background: "var(--bg-grid)", padding: 16, borderRadius: 8, overflowX: "auto", lineHeight: 1.6 }}>
{`Smart Meter Data
      │
      ▼
Data Cleaning (range checks, dedup, per-meter fill)
      │
      ▼
Feature Engineering (rolling stats, deviations)
      │
      ▼
Multiple ML Models (LR, DT, RF, SVM, XGBoost, LightGBM, MLP, Proposed)
      │
      ▼
Fraud Probability ──────► PostgreSQL
      │
      ▼
Risk Calibration (risk score + LOW/MEDIUM/HIGH level)
      │
      ▼
Explainability (rule-based factors)
      │
      ▼
Adaptive Blockchain Decision (risk + model uncertainty)
      │
      ▼
Hash Generation (SHA-256 of canonical record)
      │
      ▼
Smart Contract (Solidity, on local Hardhat chain)
      │
      ▼
Verification (DB hash vs on-chain hash) ──────► React Dashboard`}
        </pre>
      </Section>

      <Section title="Advantages">
        <ul>
          <li>Model selection based on 5-fold cross-validated F1-score across 8 candidate models (Logistic Regression, Decision Tree, Random Forest, SVM, XGBoost, LightGBM, Neural Network, and a proposed soft-voting ensemble), not assumption</li>
          <li>Blockchain layer only stores a hash + minimal metadata — no consumer PII on-chain</li>
          <li>Graceful degradation: ML/database features keep working even if the blockchain node is down</li>
        </ul>
      </Section>

      <Section title="Limitations">
        <ul>
          <li>The dataset is synthetic, generated from parameterized behavior models — it does not represent every real-world fraud pattern</li>
          <li>ML predictions are probabilistic; false positives and false negatives are possible (see the ML Model page for measured rates)</li>
          <li>Blockchain integrity verification proves the database record has not changed since recording — it does not prove the underlying ML prediction was correct</li>
          <li>This prototype does not communicate with physical smart meters</li>
          <li>The local Hardhat network is used for academic demonstration; production deployment would need a real network, stronger security, and scalability work</li>
        </ul>
      </Section>

      <Section title="Future Scope">
        <ul>
          <li>Real IoT smart-meter integration and real-time streaming</li>
          <li>Deep learning and federated learning approaches</li>
          <li>Cloud deployment with role-based access control</li>
          <li>Mobile application with real-time alerts</li>
          <li>Scalable Layer-2 blockchain infrastructure</li>
        </ul>
      </Section>
    </div>
  );
}

function Section({ title, children }) {
  return (
    <div className="panel panel-pad mb-16">
      <h3 style={{ fontSize: 15, marginBottom: 12 }}>{title}</h3>
      <div style={{ fontSize: 13.5, color: "var(--text-muted)", lineHeight: 1.7 }}>{children}</div>
    </div>
  );
}

function StackItem({ label, value }) {
  return (
    <div className="stat-card">
      <div className="stat-label">{label}</div>
      <div style={{ fontSize: 13, fontFamily: "var(--font-mono)", color: "var(--text)" }}>{value}</div>
    </div>
  );
}
