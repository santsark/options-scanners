import { useEffect, useState } from 'react';
import { getBacktest } from '@/lib/api';
import { BACKTEST } from '@/constants/testIds/watchlistFlow';

const fmt = (v) => (v == null ? '—' : (v >= 0 ? '+' : '') + v.toFixed(2) + '%');

function StatCol({ h, s }) {
  if (!s) return <td colSpan={5} className="text-center text-zinc-600 py-3 text-[10px]">no data</td>;
  const pos = s.mean_pct >= 0;
  return (
    <>
      <td className="px-2 py-2 text-right font-mono text-zinc-500">{s.n}</td>
      <td className={`px-2 py-2 text-right font-mono ${pos ? 'text-emerald-400' : 'text-red-400'}`}>{fmt(s.mean_pct)}</td>
      <td className="px-2 py-2 text-right font-mono text-zinc-300">{fmt(s.median_pct)}</td>
      <td className={`px-2 py-2 text-right font-mono ${s.win_rate >= 55 ? 'text-emerald-400' : s.win_rate <= 45 ? 'text-red-400' : 'text-zinc-300'}`}>{s.win_rate.toFixed(0)}%</td>
      <td className="px-2 py-2 text-right font-mono text-zinc-500 text-[10px]">{fmt(s.worst_pct)} / {fmt(s.best_pct)}</td>
    </>
  );
}

export default function BacktestPanel({ symbol }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState(null);

  useEffect(() => {
    if (!symbol) return;
    setLoading(true); setErr(null); setData(null);
    getBacktest(symbol)
      .then(setData)
      .catch((e) => setErr(e.response?.data?.detail || String(e)))
      .finally(() => setLoading(false));
  }, [symbol]);

  return (
    <section data-testid={BACKTEST.section} className="rounded-md border border-zinc-800 bg-zinc-950 p-3">
      <div className="flex items-center justify-between mb-2">
        <h3 className="text-sm font-bold uppercase tracking-wider text-zinc-300">Heuristic Backtest</h3>
        <span className="text-[10px] text-zinc-500 font-mono">2y · threshold 70</span>
      </div>
      {loading && <div className="text-xs text-zinc-500">Computing walk-forward scores…</div>}
      {err && <div className="text-xs text-red-400">Error: {err}</div>}
      {data && !data.available && (
        <div className="text-xs text-zinc-500">Not enough history for backtest ({data.reason}).</div>
      )}
      {data && data.available && (
        <>
          <div className="grid grid-cols-3 gap-3 mb-3 text-[11px]">
            <div className="rounded-sm border border-zinc-800 px-2 py-1.5">
              <div className="text-[10px] uppercase tracking-widest text-zinc-500 font-mono">Bars Scored</div>
              <div className="text-lg font-black font-mono text-zinc-200">{data.bars_scored}</div>
            </div>
            <div className="rounded-sm border border-emerald-500/30 bg-emerald-950/10 px-2 py-1.5">
              <div className="text-[10px] uppercase tracking-widest text-emerald-500 font-mono">A+ Call Days</div>
              <div data-testid={BACKTEST.callN} className="text-lg font-black font-mono text-emerald-400">{data.call.n}</div>
            </div>
            <div className="rounded-sm border border-amber-500/30 bg-amber-950/10 px-2 py-1.5">
              <div className="text-[10px] uppercase tracking-widest text-amber-500 font-mono">A+ Put Days</div>
              <div data-testid={BACKTEST.putN} className="text-lg font-black font-mono text-amber-400">{data.put.n}</div>
            </div>
          </div>

          {(data.call.n > 0 || data.put.n > 0) ? (
            <div data-testid={BACKTEST.table} className="overflow-hidden rounded-md border border-zinc-800">
              <table className="w-full text-xs font-mono">
                <thead className="bg-zinc-900/60 text-zinc-500 uppercase tracking-wider text-[10px]">
                  <tr>
                    <th className="text-left px-2 py-2">Signal · Horizon</th>
                    <th className="text-right px-2 py-2">N</th>
                    <th className="text-right px-2 py-2">Mean</th>
                    <th className="text-right px-2 py-2">Median</th>
                    <th className="text-right px-2 py-2">Win%</th>
                    <th className="text-right px-2 py-2">Worst / Best</th>
                  </tr>
                </thead>
                <tbody>
                  {[5, 10, 20].map((h) => (
                    <tr key={`c-${h}`} className="border-t border-zinc-900">
                      <td className="px-2 py-2"><span className="text-emerald-400">A+ CALL</span> · {h}d fwd</td>
                      <StatCol h={h} s={data.call[`h${h}`]} />
                    </tr>
                  ))}
                  {[5, 10, 20].map((h) => (
                    <tr key={`p-${h}`} className="border-t border-zinc-900">
                      <td className="px-2 py-2"><span className="text-amber-400">A+ PUT</span> · {h}d fwd</td>
                      <StatCol h={h} s={data.put[`h${h}`]} />
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="text-xs text-zinc-500">No A+ signals in the lookback window.</div>
          )}
          <div className="mt-2 text-[10px] text-zinc-600 leading-relaxed">{data.note}</div>
        </>
      )}
    </section>
  );
}
