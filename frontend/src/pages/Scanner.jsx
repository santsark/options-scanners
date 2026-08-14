import { useEffect, useMemo, useRef, useState } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select';
import { toast } from 'sonner';
import { ArrowUpDown, RefreshCw, Settings, Search, TrendingUp, TrendingDown, Check, X } from 'lucide-react';
import {
  getScanResults, getScanStatus, startScan, getUniverse,
} from '@/lib/api';
import { SCANNER } from '@/constants/testIds/scanner';
import { VerdictPill } from '@/components/VerdictPill';
import SettingsDialog from '@/components/SettingsDialog';
import TickerDetailSheet from '@/components/TickerDetailSheet';
import DisclaimerBanner from '@/components/DisclaimerBanner';
import UserMenu from '@/components/UserMenu';
import StarButton from '@/components/StarButton';
import AlertsDialog from '@/components/AlertsDialog';
import { useWatchlist } from '@/context/WatchlistContext';
import { WATCHLIST, SCHED } from '@/constants/testIds/watchlistFlow';
import { getSchedulerStatus } from '@/lib/api';
import { Bell, Star as StarIcon } from 'lucide-react';

const NUM_FMT = new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 });
const fmt = (v, d = 2) => (v == null || Number.isNaN(v) ? '—' : Number(v).toFixed(d));

const COLS = [
  { key: 'star', label: '', align: 'center', w: 'w-6' },
  { key: 'symbol', label: 'Ticker', align: 'left', w: 'w-20' },
  { key: 'price', label: 'Price', align: 'right', w: 'w-20', num: true },
  { key: 'call_score', label: 'Call', align: 'right', w: 'w-16', num: true, testid: SCANNER.colCall },
  { key: 'put_score', label: 'Put', align: 'right', w: 'w-16', num: true, testid: SCANNER.colPut },
  { key: 'verdict', label: 'Verdict', align: 'left', w: 'w-24' },
  { key: 'rsi', label: 'RSI', align: 'right', w: 'w-14', num: true },
  { key: 'volratio', label: 'Vol×', align: 'right', w: 'w-14', num: true },
  { key: 'above_ema20', label: 'EMA20', align: 'center', w: 'w-14', bool: true },
  { key: 'above_ema50', label: 'EMA50', align: 'center', w: 'w-14', bool: true },
  { key: 'macd_bull', label: 'MACD', align: 'center', w: 'w-14', bool: true },
  { key: 'breakout', label: 'B/O', align: 'center', w: 'w-12', bool: true },
  { key: 'atr_rising', label: 'ATR↑', align: 'center', w: 'w-14', bool: true },
  { key: 'pcr', label: 'PCR', align: 'right', w: 'w-14', num: true },
  { key: 'iv_rank', label: 'IVR', align: 'right', w: 'w-14', num: true },
  { key: 'sector', label: 'Sector', align: 'left', w: 'w-40' },
];

export default function Scanner() {
  const [rows, setRows] = useState([]);
  const [updatedAt, setUpdatedAt] = useState(null);
  const [scanStatus, setScanStatus] = useState({ status: 'idle', processed: 0, total: 0 });
  const [search, setSearch] = useState('');
  const [verdictFilter, setVerdictFilter] = useState('all');
  const [sectorFilter, setSectorFilter] = useState('all');
  const [sectors, setSectors] = useState([]);
  const [sort, setSort] = useState({ key: 'call_score', dir: 'desc' });
  const [selected, setSelected] = useState(null);
  const [detailOpen, setDetailOpen] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [alertsOpen, setAlertsOpen] = useState(false);
  const [watchOnly, setWatchOnly] = useState(false);
  const [nextRun, setNextRun] = useState(null);
  const { isWatched } = useWatchlist();
  const pollRef = useRef(null);

  const loadResults = async () => {
    const d = await getScanResults();
    setRows(d.results || []);
    setUpdatedAt(d.updated_at);
  };

  useEffect(() => {
    loadResults();
    getUniverse().then((u) => setSectors(u.sectors || [])).catch(() => {});
    getScanStatus().then(setScanStatus);
    getSchedulerStatus().then((s) => setNextRun(s.next_run)).catch(() => {});
  }, []);

  // Poll during scan
  useEffect(() => {
    if (scanStatus.status !== 'running') {
      if (pollRef.current) { clearInterval(pollRef.current); pollRef.current = null; }
      return;
    }
    pollRef.current = setInterval(async () => {
      const s = await getScanStatus();
      setScanStatus(s);
      if (s.status === 'done') { await loadResults(); toast.success('Scan complete'); }
      if (s.status === 'error') toast.error(`Scan error: ${s.error}`);
    }, 1500);
    return () => { if (pollRef.current) clearInterval(pollRef.current); };
  }, [scanStatus.status]);

  const refresh = async () => {
    try {
      const r = await startScan();
      if (r.started) {
        setScanStatus({ ...r.state, status: 'running' });
        toast.info('Scan started — this takes 1–3 minutes for 500 tickers');
      } else {
        toast.warning('Scan already running');
      }
    } catch (e) { toast.error('Failed to start scan'); }
  };

  const filtered = useMemo(() => {
    let out = rows;
    if (watchOnly) out = out.filter((r) => isWatched(r.symbol));
    if (search) {
      const q = search.toUpperCase();
      out = out.filter((r) => r.symbol.includes(q) || (r.name || '').toUpperCase().includes(q));
    }
    if (verdictFilter !== 'all') out = out.filter((r) => r.verdict === verdictFilter);
    if (sectorFilter !== 'all') out = out.filter((r) => r.sector === sectorFilter);
    const { key, dir } = sort;
    const mul = dir === 'asc' ? 1 : -1;
    out = [...out].sort((a, b) => {
      if (key === 'star') {
        return ((isWatched(a.symbol) ? 1 : 0) - (isWatched(b.symbol) ? 1 : 0)) * mul;
      }
      const av = a[key]; const bv = b[key];
      if (av == null && bv == null) return 0;
      if (av == null) return 1;
      if (bv == null) return -1;
      if (typeof av === 'string') return av.localeCompare(bv) * mul;
      if (typeof av === 'boolean') return ((av ? 1 : 0) - (bv ? 1 : 0)) * mul;
      return (av - bv) * mul;
    });
    return out;
  }, [rows, search, verdictFilter, sectorFilter, sort, watchOnly, isWatched]);

  const toggleSort = (k) => {
    setSort((s) => (s.key === k ? { key: k, dir: s.dir === 'asc' ? 'desc' : 'asc' } : { key: k, dir: 'desc' }));
  };

  const openDetail = (sym) => { setSelected(sym); setDetailOpen(true); };

  const progressPct = scanStatus.total ? Math.round((scanStatus.processed / scanStatus.total) * 100) : 0;
  const scanning = scanStatus.status === 'running';

  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-100 pb-16">
      {/* Sticky header */}
      <header className="sticky top-0 z-40 border-b border-zinc-800 bg-black/70 backdrop-blur-xl">
        <div className="px-4 sm:px-6 py-3 flex flex-col gap-3">
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <div className="w-2 h-6 bg-emerald-500 rounded-sm" />
              <div>
                <h1 className="text-xl sm:text-2xl font-black tracking-tighter">A+ SCANNER</h1>
                <div className="text-[10px] text-zinc-500 uppercase tracking-widest font-mono">S&amp;P 500 · Call/Put heuristic</div>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <span data-testid={SCANNER.lastUpdated} className="text-[10px] text-zinc-500 font-mono hidden sm:inline">
                {updatedAt ? `Updated ${new Date(updatedAt).toLocaleString()}` : 'No scan yet'}
              </span>
              {nextRun && (
                <span data-testid={SCHED.nextRun} className="text-[10px] text-zinc-600 font-mono hidden md:inline" title="Next auto-scan (UTC)">
                  · next {new Date(nextRun).toLocaleString([], { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })}
                </span>
              )}
              <Button
                data-testid={WATCHLIST.alertsBtn}
                variant="outline" size="sm"
                onClick={() => setAlertsOpen(true)}
                className="border-zinc-800 text-zinc-300 hover:bg-zinc-900 hover:text-zinc-100"
                title="Email alerts"
              >
                <Bell className="w-4 h-4" />
              </Button>
              <Button
                data-testid={SCANNER.settingsBtn}
                variant="outline" size="sm"
                onClick={() => setSettingsOpen(true)}
                className="border-zinc-800 text-zinc-300 hover:bg-zinc-900 hover:text-zinc-100"
              >
                <Settings className="w-4 h-4" />
              </Button>
              <Button
                data-testid={SCANNER.refreshBtn}
                onClick={refresh} disabled={scanning}
                size="sm"
                className="bg-emerald-600 hover:bg-emerald-500 text-white font-mono uppercase tracking-wider"
              >
                <RefreshCw className={`w-4 h-4 mr-1.5 ${scanning ? 'animate-spin' : ''}`} />
                {scanning ? 'Scanning…' : (rows.length ? 'Refresh' : 'Run Scan')}
              </Button>
              <UserMenu />
            </div>
          </div>

          {scanning && (
            <div data-testid={SCANNER.progress} className="space-y-1">
              <Progress value={progressPct} className="h-1 bg-zinc-900 [&>div]:bg-emerald-500" />
              <div className="text-[10px] text-zinc-500 font-mono flex justify-between">
                <span>{scanStatus.processed}/{scanStatus.total} · {scanStatus.current_symbol}</span>
                <span>{progressPct}%</span>
              </div>
            </div>
          )}

          {/* Filters */}
          <div className="flex flex-col sm:flex-row gap-2">
            <button
              data-testid={WATCHLIST.onlyToggle}
              onClick={() => setWatchOnly((v) => !v)}
              className={`h-9 px-3 rounded-md border text-xs font-mono uppercase tracking-wider inline-flex items-center gap-1.5 transition-colors duration-150 ${watchOnly ? 'border-amber-500/40 bg-amber-500/10 text-amber-400' : 'border-zinc-800 bg-zinc-900 text-zinc-400 hover:text-zinc-200'}`}
            >
              <StarIcon className="w-3.5 h-3.5" fill={watchOnly ? 'currentColor' : 'none'} />
              Watchlist
            </button>
            <div className="relative flex-1">
              <Search className="w-3.5 h-3.5 absolute left-2.5 top-2.5 text-zinc-600" />
              <Input
                data-testid={SCANNER.searchInput}
                placeholder="Search ticker or name…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="pl-8 h-9 bg-zinc-900 border-zinc-800 text-zinc-100 placeholder:text-zinc-600 font-mono text-xs"
              />
            </div>
            <Select value={verdictFilter} onValueChange={setVerdictFilter}>
              <SelectTrigger data-testid={SCANNER.verdictFilter} className="w-full sm:w-40 h-9 bg-zinc-900 border-zinc-800 text-zinc-100 text-xs font-mono">
                <SelectValue />
              </SelectTrigger>
              <SelectContent className="bg-zinc-950 border-zinc-800 text-zinc-100">
                <SelectItem value="all">All verdicts</SelectItem>
                <SelectItem value="A+ CALL">A+ CALL</SelectItem>
                <SelectItem value="A+ PUT">A+ PUT</SelectItem>
                <SelectItem value="watch">Watch</SelectItem>
                <SelectItem value="—">None</SelectItem>
              </SelectContent>
            </Select>
            <Select value={sectorFilter} onValueChange={setSectorFilter}>
              <SelectTrigger data-testid={SCANNER.sectorFilter} className="w-full sm:w-56 h-9 bg-zinc-900 border-zinc-800 text-zinc-100 text-xs font-mono">
                <SelectValue />
              </SelectTrigger>
              <SelectContent className="bg-zinc-950 border-zinc-800 text-zinc-100 max-h-72">
                <SelectItem value="all">All sectors</SelectItem>
                {sectors.map((s) => <SelectItem key={s} value={s}>{s}</SelectItem>)}
              </SelectContent>
            </Select>
          </div>
        </div>
      </header>

      {/* Stats strip */}
      <div className="px-4 sm:px-6 py-3 grid grid-cols-2 sm:grid-cols-4 gap-3 border-b border-zinc-900">
        <StatBox label="Universe" value={rows.length} />
        <StatBox label="A+ Calls" value={rows.filter((r) => r.verdict === 'A+ CALL').length} accent="emerald" icon={<TrendingUp className="w-3.5 h-3.5" />} />
        <StatBox label="A+ Puts" value={rows.filter((r) => r.verdict === 'A+ PUT').length} accent="amber" icon={<TrendingDown className="w-3.5 h-3.5" />} />
        <StatBox label="Watch" value={rows.filter((r) => r.verdict === 'watch').length} />
      </div>

      {/* Table */}
      <div className="px-4 sm:px-6 py-4">
        {rows.length === 0 && !scanning && (
          <div className="border border-dashed border-zinc-800 rounded-md p-12 text-center">
            <div className="text-zinc-400 text-sm mb-1">No scan data yet</div>
            <div className="text-zinc-600 text-xs">Click &quot;Run Scan&quot; to compute A+ scores for all S&amp;P 500 tickers.</div>
          </div>
        )}
        {rows.length > 0 && (
          <div className="rounded-md border border-zinc-800 overflow-hidden">
            <div className="overflow-x-auto">
              <table data-testid={SCANNER.table} className="min-w-full text-xs">
                <thead className="bg-zinc-900/60 text-zinc-500 uppercase tracking-wider text-[10px] font-mono sticky top-0">
                  <tr>
                    {COLS.map((c) => (
                      <th
                        key={c.key}
                        data-testid={c.testid}
                        onClick={() => toggleSort(c.key)}
                        className={`px-2 py-2 cursor-pointer select-none hover:text-zinc-300 whitespace-nowrap ${c.align === 'right' ? 'text-right' : c.align === 'center' ? 'text-center' : 'text-left'}`}
                      >
                        <span className="inline-flex items-center gap-1">
                          {c.label}
                          {sort.key === c.key ? (
                            <span className="text-emerald-500">{sort.dir === 'desc' ? '↓' : '↑'}</span>
                          ) : (
                            <ArrowUpDown className="w-3 h-3 opacity-30" />
                          )}
                        </span>
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {filtered.map((r) => {
                    const rowTint = r.verdict === 'A+ CALL' ? 'hover:bg-emerald-950/30' : r.verdict === 'A+ PUT' ? 'hover:bg-amber-950/30' : 'hover:bg-zinc-900/60';
                    return (
                      <tr
                        key={r.symbol}
                        data-testid={SCANNER.row(r.symbol)}
                        onClick={() => openDetail(r.symbol)}
                        className={`border-t border-zinc-900 cursor-pointer transition-colors duration-150 ${rowTint}`}
                      >
                        <td className="px-1 py-1.5 text-center"><StarButton symbol={r.symbol} /></td>
                        <td className="px-2 py-1.5 font-bold font-mono text-zinc-100">{r.symbol}</td>
                        <td className="px-2 py-1.5 text-right font-mono text-zinc-300">{fmt(r.price)}</td>
                        <td className="px-2 py-1.5 text-right font-mono font-bold text-emerald-400">{fmt(r.call_score, 1)}</td>
                        <td className="px-2 py-1.5 text-right font-mono font-bold text-amber-400">{fmt(r.put_score, 1)}</td>
                        <td className="px-2 py-1.5"><VerdictPill verdict={r.verdict} /></td>
                        <td className={`px-2 py-1.5 text-right font-mono ${r.rsi > 70 ? 'text-amber-400' : r.rsi < 30 ? 'text-red-400' : 'text-zinc-300'}`}>{fmt(r.rsi, 1)}</td>
                        <td className={`px-2 py-1.5 text-right font-mono ${r.volratio > 1.5 ? 'text-emerald-400' : 'text-zinc-400'}`}>{fmt(r.volratio, 2)}×</td>
                        <BoolCell v={r.above_ema20} />
                        <BoolCell v={r.above_ema50} />
                        <BoolCell v={r.macd_bull} />
                        <BoolCell v={r.breakout} />
                        <BoolCell v={r.atr_rising} />
                        <td className="px-2 py-1.5 text-right font-mono text-zinc-500">{r.pcr != null ? fmt(r.pcr) : '—'}</td>
                        <td className="px-2 py-1.5 text-right font-mono text-zinc-500">{r.iv_rank != null ? `${(r.iv_rank * 100).toFixed(0)}%` : 'n/a'}</td>
                        <td className="px-2 py-1.5 text-zinc-400 truncate max-w-[10rem]">{r.sector}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            <div className="border-t border-zinc-900 px-3 py-1.5 text-[10px] text-zinc-600 font-mono flex justify-between">
              <span>{filtered.length}/{rows.length} rows</span>
              <span>Click a row for full detail · Options (OI, IVR, PCR) load lazily on open</span>
            </div>
          </div>
        )}
      </div>

      <SettingsDialog open={settingsOpen} onOpenChange={setSettingsOpen} />
      <AlertsDialog open={alertsOpen} onOpenChange={setAlertsOpen} />
      <TickerDetailSheet symbol={selected} open={detailOpen} onOpenChange={setDetailOpen} />
      <DisclaimerBanner />
    </div>
  );
}

function BoolCell({ v }) {
  if (v == null) return <td className="px-2 py-1.5 text-center text-zinc-700">—</td>;
  return (
    <td className="px-2 py-1.5 text-center">
      {v ? <Check className="w-3.5 h-3.5 text-emerald-500 inline" /> : <X className="w-3.5 h-3.5 text-zinc-700 inline" />}
    </td>
  );
}

function StatBox({ label, value, accent, icon }) {
  const cls = accent === 'emerald' ? 'text-emerald-400' : accent === 'amber' ? 'text-amber-400' : 'text-zinc-100';
  return (
    <div className="rounded-md border border-zinc-800 bg-zinc-950 px-3 py-2 flex items-center justify-between">
      <div>
        <div className="text-[10px] uppercase tracking-widest text-zinc-500 font-mono">{label}</div>
        <div className={`text-2xl font-black font-mono ${cls}`}>{value}</div>
      </div>
      {icon && <div className={cls}>{icon}</div>}
    </div>
  );
}
