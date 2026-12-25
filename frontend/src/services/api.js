import axios from "axios";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

const client = axios.create({ baseURL: API_BASE, timeout: 15000 });

// Optional runtime operator key stored only in browser sessionStorage (never embedded in source).
client.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const key = window.sessionStorage.getItem("gridwatch_api_key");
    if (key) {
      config.headers["X-API-Key"] = key;
    }
  }
  return config;
});

function unwrap(promise) {
  return promise
    .then((res) => res.data)
    .catch((err) => {
      const detail = err?.response?.data?.detail;
      const message = typeof detail === "string" ? detail : (detail ? JSON.stringify(detail) : err.message);
      throw new Error(message);
    });
}

export const api = {
  // Meters
  listMeters: () => unwrap(client.get("/api/meters")),
  getMeter: (meterId) => unwrap(client.get(`/api/meters/${meterId}`)),
  createMeter: (payload) => unwrap(client.post("/api/meters", payload)),

  // Readings
  getReadings: (meterId, limit = 100) => unwrap(client.get(`/api/readings/${meterId}`, { params: { limit } })),
  createReading: (payload) => unwrap(client.post("/api/readings", payload)),

  // ML
  predict: (payload) => unwrap(client.post("/api/predict", payload)),
  getModelMetrics: () => unwrap(client.get("/api/model/metrics")),
  getModelFeatures: () => unwrap(client.get("/api/model/features")),

  // Fraud records
  listFraudRecords: (params = {}) => unwrap(client.get("/api/fraud-records", { params })),
  getHighRisk: () => unwrap(client.get("/api/fraud-records/high-risk")),
  getFraudRecord: (id) => unwrap(client.get(`/api/fraud-records/${id}`)),
  devTamper: (id, payload) => unwrap(client.patch(`/api/fraud-records/${id}/dev-tamper`, payload)),

  // Blockchain
  getBlockchainStatus: () => unwrap(client.get("/api/blockchain/status")),
  listBlockchainRecords: () => unwrap(client.get("/api/blockchain/records")),
  recordOnBlockchain: (fraudId) => unwrap(client.post(`/api/blockchain/record/${fraudId}`)),
  getBlockchainRecord: (id) => unwrap(client.get(`/api/blockchain/record/${id}`)),
  verifyRecord: (fraudId) => unwrap(client.get(`/api/blockchain/verify/${fraudId}`)),

  // Dashboard
  getDashboardStats: () => unwrap(client.get("/api/dashboard/statistics")),
};

export { API_BASE };
