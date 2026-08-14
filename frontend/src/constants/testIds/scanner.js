// data-testids for the A+ scanner UI
export const SCANNER = {
  refreshBtn: 'scanner-refresh-btn',
  searchInput: 'scanner-search-input',
  verdictFilter: 'scanner-verdict-filter',
  sectorFilter: 'scanner-sector-filter',
  settingsBtn: 'scanner-settings-btn',
  table: 'scanner-table',
  row: (sym) => `scanner-row-${sym}`,
  progress: 'scanner-progress',
  lastUpdated: 'scanner-last-updated',
  disclaimer: 'scanner-disclaimer',
  colCall: 'scanner-col-call',
  colPut: 'scanner-col-put',
};

export const DETAIL = {
  sheet: 'ticker-detail-sheet',
  closeBtn: 'ticker-detail-close',
  symbol: 'ticker-detail-symbol',
  price: 'ticker-detail-price',
  scoreCall: 'ticker-detail-score-call',
  scorePut: 'ticker-detail-score-put',
  breakdownTable: 'ticker-detail-breakdown',
  fundamentals: 'ticker-detail-fundamentals',
  sentiment: 'ticker-detail-sentiment',
  chartPrice: 'ticker-detail-chart-price',
  chartMacd: 'ticker-detail-chart-macd',
  chartRsi: 'ticker-detail-chart-rsi',
};

export const SETTINGS = {
  dialog: 'settings-dialog',
  saveBtn: 'settings-save-btn',
  resetBtn: 'settings-reset-btn',
  totalBadge: 'settings-total-badge',
  weight: (k) => `settings-weight-${k}`,
};
