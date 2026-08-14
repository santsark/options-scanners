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

// Watchlist + alerts
export const getWatchlist = () => api.get('/watchlist').then((r) => r.data);
export const addWatch = (symbol) => api.post('/watchlist', { symbol }).then((r) => r.data);
export const removeWatch = (symbol) => api.delete(`/watchlist/${symbol}`).then((r) => r.data);
export const getAlertPrefs = () => api.get('/watchlist/alerts').then((r) => r.data);
export const putAlertPrefs = (prefs) => api.put('/watchlist/alerts', prefs).then((r) => r.data);

// Backtest
export const getBacktest = (symbol, threshold = 70, lookback = '2y') =>
  api.get(`/backtest/${symbol}`, { params: { threshold, lookback } }).then((r) => r.data);

// Scheduler
export const getSchedulerStatus = () => api.get('/scheduler/status').then((r) => r.data);
