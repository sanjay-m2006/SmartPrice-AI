// Axios client for the Flask backend. In dev, Vite proxies /api -> :5000.
import axios from "axios";

const api = axios.create({ baseURL: "/api", timeout: 20000 });

export const getHealth = () => api.get("/health");
export const getDashboard = () => api.get("/dashboard");
export const getPhones = (params) => api.get("/phones", { params });
export const getPhone = (id) => api.get(`/phones/${id}`);
export const getLatestPhones = (limit = 8) => api.get("/phones/latest", { params: { limit } });
export const searchPhones = (q) => api.get("/phones/search", { params: { q } });
export const predictPrice = (payload) => api.post("/predict", payload);
export const getPredictions = (limit = 50) => api.get("/predictions", { params: { limit } });
export const getExplanation = (id) => api.get(`/ml/explain/${id}`);
export const getMetrics = () => api.get("/ml/metrics");
export const postRecommend = (prefs) => api.post("/recommend", prefs);
export const getRecommendCategories = () => api.get("/recommend/categories");
export const postCompare = (variant_ids) => api.post("/compare", { variant_ids });
export const getVariantPrices = (id) => api.get(`/prices/${id}`);
export const getPriceHistory = (id) => api.get(`/prices/history/${id}`);
export const getSyncStatus = () => api.get("/sync/status");
export const askAssistant = (question, sessionId) => api.post("/assistant", { question, session_id: sessionId });

export default api;
