import axios from 'axios';

// API URL must be set via REACT_APP_API_URL environment variable
// For production, set this to your production API URL
// For development, it defaults to localhost:8000 but should be explicitly set
const API_BASE_URL = process.env.REACT_APP_API_URL || 
  (process.env.NODE_ENV === 'development' 
    ? 'http://localhost:8000/api/v1' 
    : (() => {
        console.error('REACT_APP_API_URL environment variable is not set! This is required for production.');
        return '/api/v1'; // Fallback to relative URL in production
      })());

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Prompts
export const promptsAPI = {
  list: () => api.get('/prompts'),
  get: (id) => api.get(`/prompts/${id}`),
  create: (data) => api.post('/prompts', data),
  listVersions: (id) => api.get(`/prompts/${id}/versions`),
  getVersion: (id, version) => api.get(`/prompts/${id}/versions/${version}`),
  createVersion: (id, data) => api.post(`/prompts/${id}/versions`, data),
  promoteVersion: (id, version, reason) => api.post(`/prompts/${id}/versions/${version}/promote`, { reason }),
  getDiff: (id, v1, v2) => api.get(`/prompts/${id}/diff/${v1}/${v2}`),
};

// Evaluations
export const evaluationsAPI = {
  createDataset: (data) => api.post('/evaluations/datasets', data),
  getDataset: (id) => api.get(`/evaluations/datasets/${id}`),
  runEvaluation: (data) => api.post('/evaluations', data),
  getEvaluation: (id) => api.get(`/evaluations/${id}`),
  getBreakdown: (id) => api.get(`/evaluations/${id}/breakdown`),
  getPromptEvaluations: (promptId) => api.get(`/evaluations/prompts/${promptId}`),
};

// Improvements
export const improvementsAPI = {
  runCycle: (data) => api.post('/improvements/cycles', data),
  getCycle: (id) => api.get(`/improvements/cycles/${id}`),
  listCycles: (promptId) => api.get('/improvements/cycles', { params: { prompt_id: promptId } }),
};

// Inference
export const inferenceAPI = {
  generate: (data) => api.post('/inference', data),
};

// Transparency
export const transparencyAPI = {
  getChangelog: (id) => api.get(`/transparency/prompts/${id}/changelog`),
  getMetricsDelta: (id, v1, v2) => api.get(`/transparency/prompts/${id}/metrics/delta`, { params: { version1: v1, version2: v2 } }),
  getExplanation: (id, version) => api.get(`/transparency/prompts/${id}/explanation/${version}`),
  getRegressions: (id) => api.get(`/transparency/prompts/${id}/regressions`),
};

export default api;

