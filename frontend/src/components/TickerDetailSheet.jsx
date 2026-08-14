import { useEffect, useState } from 'react';
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import { VerdictPill } from '@/components/VerdictPill';
import ScoreBreakdown from '@/components/ScoreBreakdown';
import { PriceChart, VolumeChart, MacdChart, RsiChart } from '@/components/Charts';
import BacktestPanel from '@/components/BacktestPanel';
import StarButton from '@/components/StarButton';
import { getTicker, getSentiment } from '@/lib/api';
import { DETAIL } from '@/constants/testIds/scanner';

const fmt = (v, d = 2) => (v == null || Number.isNaN(v) ? '—' : Number(v).toFixed(d));
const fmtBig = (v) => {
  if (v == null) return '—';
  if (v >= 1e12) return `${(v / 1e12).toFixed(2)}T`;
  if (v >= 1e9) return `${(v / 1e9).toFixed(2)}B`;
  if (v >= 1e6) return `${(v / 1e6).toFixed(2)}M`;
  return v.toLocaleString();
};

function KV({ k, v, mono = true }) {
  return (
    <div className="flex justify-between py-1 border-b border-zinc-900 last:border-0">
      <span className="text-[11px] text-zinc-500 uppercase tracking-wider">{k}</span>
      <span className={`text-xs text-zinc-200 ${mono ? 'font-mono' : ''}`}>{v}</span>
    </div>
  );
}

export default function TickerDetailSheet({ symbol, open, onOpenChange }) {
  const [data, setData] = useState(null);
  const [sentiment, setSentiment] = useState(null);
  const [err, setErr] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!open || !symbol) return;
    setData(null); setSentiment(null); setErr(null); setLoading(true);
    getTicker(symbol)
      .then((d) => setData(d))
      .catch((e) => setErr(e.response?.data?.detail || String(e)))
      .finally(() => setLoading(false));
    getSentiment(symbol).then(setSentiment).catch(() => setSentiment({ available: false }));
  }, [symbol, open]);

  const ind = data?.indicators;
  const score = data?.score;
  const f = data?.fundamentals;

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent
        data-testid={DETAIL.sheet}
        side="right"
        className="w-full sm:max-w-[900px] overflow-y-auto bg-zinc-950 border-l border-zinc-800 text-zinc-100"
      >
        <SheetHeader className="border-b border-zinc-800 pb-3">
          <SheetTitle className="flex items-baseline gap-3">
            <StarButton symbol={symbol} stopClick={false} />
            <span data-testid={DETAIL.symbol} className="text-2xl font-black tracking-tight">{symbol}</span>
            {f?.long_name && <span className="text-sm text-zinc-500 font-normal">{f.long_name}</span>}
            {score && <VerdictPill verdict={score.verdict} />}
          </SheetTitle>
          <SheetDescription className="sr-only">Ticker detail with charts, score breakdown, backtest, fundamentals and sentiment.</SheetDescription>
        </SheetHeader>

        {loading && (
          <div className="space-y-3 py-4">
            <Skeleton className="h-64 w-full bg-zinc-900" />
            <Skeleton className="h-24 w-full bg-zinc-900" />
          </div>
        )}
        {err && <div className="text-sm text-red-400 py-4">Error: {err}</div>}

        {data && (
          <div className="space-y-6 py-4">
            {/* Header stats */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              <StatCard label="Price" value={`$${fmt(ind.price)}`} testid={DETAIL.price} />
              <StatCard label="Call Score" value={fmt(score.call_score, 1)} accent="emerald" testid={DETAIL.scoreCall} />
              <StatCard label="Put Score" value={fmt(score.put_score, 1)} accent="amber" testid={DETAIL.scorePut} />
              <StatCard label="RSI(14)" value={fmt(ind.rsi, 1)} />
            </div>

            {/* Charts */}
            <div data-testid={DETAIL.chartPrice} className="rounded-md border border-zinc-800 bg-zinc-950 p-2">
              <div className="flex items-center gap-3 px-2 py-1 text-[10px] font-mono uppercase tracking-wider text-zinc-500">
                <span>1Y DAILY</span>
                <span className="inline-flex items-center gap-1"><span className="w-2 h-0.5 bg-blue-500" /> EMA20</span>
                <span className="inline-flex items-center gap-1"><span className="w-2 h-0.5 bg-amber-500" /> EMA50</span>
              </div>
              <PriceChart data={data.candles} />
              <VolumeChart data={data.candles} />
            </div>
            <div data-testid={DETAIL.chartMacd} className="rounded-md border border-zinc-800 bg-zinc-950 p-2">
              <div className="px-2 py-1 text-[10px] font-mono uppercase tracking-wider text-zinc-500">MACD (12,26,9)</div>
              <MacdChart data={data.candles} />
            </div>
            <div data-testid={DETAIL.chartRsi} className="rounded-md border border-zinc-800 bg-zinc-950 p-2">
              <div className="px-2 py-1 text-[10px] font-mono uppercase tracking-wider text-zinc-500">RSI (14)</div>
              <RsiChart data={data.candles} />
            </div>

            {/* Score breakdown */}
            <section>
              <h3 className="text-sm font-bold uppercase tracking-wider text-zinc-300 mb-2">Score Breakdown</h3>
              <ScoreBreakdown score={score} weights={data.weights} />
            </section>

            {/* Backtest */}
            <BacktestPanel symbol={symbol} />

            {/* Fundamentals + Sentiment */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <section data-testid={DETAIL.fundamentals} className="rounded-md border border-zinc-800 bg-zinc-950 p-3">
                <h3 className="text-sm font-bold uppercase tracking-wider text-zinc-300 mb-2">Fundamentals</h3>
                <KV k="Market Cap" v={fmtBig(f.market_cap)} />
                <KV k="Sector" v={f.sector || '—'} />
                <KV k="Industry" v={f.industry || '—'} />
                <KV k="P/E (TTM)" v={fmt(f.trailing_pe)} />
                <KV k="Fwd P/E" v={fmt(f.forward_pe)} />
                <KV k="EPS" v={fmt(f.eps)} />
                <KV k="Div Yield" v={f.dividend_yield ? `${(f.dividend_yield * 100).toFixed(2)}%` : '—'} />
                <KV k="Beta" v={fmt(f.beta)} />
                <KV k="Profit Margin" v={f.profit_margin ? `${(f.profit_margin * 100).toFixed(2)}%` : '—'} />
                <KV k="52W Range" v={`${fmt(f.fifty_two_low)} – ${fmt(f.fifty_two_high)}`} />
                <KV k="Range Position" v={f.range_pos_pct != null ? `${f.range_pos_pct}%` : '—'} />
              </section>

              <section data-testid={DETAIL.sentiment} className="rounded-md border border-zinc-800 bg-zinc-950 p-3">
                <h3 className="text-sm font-bold uppercase tracking-wider text-zinc-300 mb-2">StockTwits Sentiment</h3>
                {!sentiment && <div className="text-xs text-zinc-500">Loading…</div>}
                {sentiment && !sentiment.available && (
                  <div className="text-xs text-zinc-500">Sentiment unavailable{sentiment.reason ? ` (${sentiment.reason})` : ''}.</div>
                )}
                {sentiment && sentiment.available && (
                  <>
                    <div className="flex items-baseline gap-3 mb-2">
                      <span className="text-3xl font-black text-emerald-400 font-mono">
                        {sentiment.pct_bullish != null ? `${sentiment.pct_bullish}%` : '—'}
                      </span>
                      <span className="text-xs text-zinc-500 uppercase tracking-wider">bullish</span>
                    </div>
                    <div className="text-[11px] text-zinc-500 font-mono">
                      {sentiment.bullish} bull · {sentiment.bearish} bear · {sentiment.total_msgs} msgs
                    </div>
                    <div className="mt-3 h-1.5 flex rounded-sm overflow-hidden bg-zinc-900">
                      <div className="bg-emerald-500" style={{ width: `${sentiment.pct_bullish || 0}%` }} />
                      <div className="bg-amber-500" style={{ width: `${100 - (sentiment.pct_bullish || 0)}%` }} />
                    </div>
                    <div className="mt-3 space-y-2 max-h-56 overflow-y-auto pr-1">
                      {(sentiment.messages || []).map((m, i) => (
                        <div key={i} className="text-[11px] border border-zinc-900 rounded-sm p-2">
                          <div className="flex items-center gap-2 mb-1">
                            <span className="text-zinc-500 font-mono">@{m.user || 'user'}</span>
                            {m.sentiment && (
                              <Badge className={m.sentiment === 'Bullish' ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30' : 'bg-amber-500/10 text-amber-400 border-amber-500/30'}>
                                {m.sentiment}
                              </Badge>
                            )}
                          </div>
                          <div className="text-zinc-300 leading-snug">{m.body}</div>
                        </div>
                      ))}
                    </div>
                  </>
                )}
              </section>
            </div>

            {/* Options metrics */}
            <section className="rounded-md border border-zinc-800 bg-zinc-950 p-3">
              <h3 className="text-sm font-bold uppercase tracking-wider text-zinc-300 mb-2">Options Snapshot (±10% of spot, ~35d expiry)</h3>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs font-mono">
                <KV k="Expiry" v={ind.expiry || '—'} />
                <KV k="ATM IV" v={ind.atm_iv != null ? `${(ind.atm_iv * 100).toFixed(1)}%` : '—'} />
                <KV k="IV Rank" v={ind.iv_rank != null ? `${(ind.iv_rank * 100).toFixed(0)}%` : 'n/a'} />
                <KV k="PCR" v={fmt(ind.pcr)} />
                <KV k="Call OI" v={fmtBig(ind.call_oi)} />
                <KV k="Put OI" v={fmtBig(ind.put_oi)} />
                <KV k="Support" v={fmt(ind.support)} />
                <KV k="Resistance" v={fmt(ind.resistance)} />
              </div>
            </section>
          </div>
        )}
      </SheetContent>
    </Sheet>
  );
}

function StatCard({ label, value, accent, testid }) {
  const accents = {
    emerald: 'text-emerald-400',
    amber: 'text-amber-400',
  };
  const cls = accents[accent] || 'text-zinc-100';
  return (
    <div data-testid={testid} className="rounded-md border border-zinc-800 bg-zinc-950 px-3 py-2">
      <div className="text-[10px] uppercase tracking-wider text-zinc-500">{label}</div>
      <div className={`text-xl font-black font-mono ${cls}`}>{value}</div>
    </div>
  );
}
