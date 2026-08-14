import axios from 'axios';

const BACKEND = process.env.REACT_APP_BACKEND_URL;
export const API = `${BACKEND}/api`;

export const api = axios.create({ baseURL: API, timeout: 60000, withCredentials: true });

export const getScanResults = () => api.get('/scan/results').then((r) => r.data);
export const getScanStatus = () => api.get('/scan/status').then((r) => r.data);
export const startScan = () => api.post('/scan/run').then((r) => r.data);
export const getWeights = () => api.get('/weights').then((r) => r.data);
export const putWeights = (weights) => api.put('/weights', { weights }).then((r) => r.data);
export const getTicker = (sym) => api.get(`/ticker/${sym}`).then((r) => r.data);
export const getSentiment = (sym) => api.get(`/sentiment/${sym}`).then((r) => r.data);
export const getUniverse = () => api.get('/universe').then((r) => r.data);

// Auth
export const exchangeSession = (session_id) => api.post('/auth/session', { session_id }).then((r) => r.data);
export const getMe = () => api.get('/auth/me').then((r) => r.data);
export const logout = () => api.post('/auth/logout').then((r) => r.data);
