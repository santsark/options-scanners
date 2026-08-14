import { DETAIL } from '@/constants/testIds/scanner';

const LABELS = {
  volume: 'Volume', rsi: 'RSI', ema20: 'EMA20', ema50: 'EMA50', macd: 'MACD',
  breakout: 'Breakout', atr: 'ATR', oi: 'OI', iv_rank: 'IV Rank',
  pcr: 'PCR', rr: 'R/R',
};

export default function ScoreBreakdown({ score, weights }) {
  const keys = Object.keys(LABELS);
  const bar = (v, w) => {
    const pct = w > 0 ? Math.min(100, (v / w) * 100) : 0;
    return pct;
  };
  return (
    <div data-testid={DETAIL.breakdownTable} className="overflow-hidden rounded-md border border-zinc-800">
      <table className="w-full text-xs font-mono">
        <thead className="bg-zinc-900/60 text-zinc-500 uppercase tracking-wider text-[10px]">
          <tr>
            <th className="text-left px-3 py-2">Component</th>
            <th className="text-right px-3 py-2">W</th>
            <th className="text-right px-3 py-2 text-emerald-500">Call</th>
            <th className="text-right px-3 py-2 text-amber-500">Put</th>
          </tr>
        </thead>
        <tbody>
          {keys.map((k) => (
            <tr key={k} className="border-t border-zinc-900">
              <td className="px-3 py-2 text-zinc-300">{LABELS[k]}</td>
              <td className="px-3 py-2 text-right text-zinc-500">{weights[k]}</td>
              <td className="px-3 py-2 text-right">
                <div className="flex items-center justify-end gap-2">
                  <span className="text-emerald-400 w-8">{score.call_components[k].toFixed(1)}</span>
                  <div className="w-10 h-1 bg-zinc-900 rounded-sm overflow-hidden">
                    <div className="h-full bg-emerald-500/70" style={{ width: `${bar(score.call_components[k], weights[k])}%` }} />
                  </div>
                </div>
              </td>
              <td className="px-3 py-2 text-right">
                <div className="flex items-center justify-end gap-2">
                  <span className="text-amber-400 w-8">{score.put_components[k].toFixed(1)}</span>
                  <div className="w-10 h-1 bg-zinc-900 rounded-sm overflow-hidden">
                    <div className="h-full bg-amber-500/70" style={{ width: `${bar(score.put_components[k], weights[k])}%` }} />
                  </div>
                </div>
              </td>
            </tr>
          ))}
          <tr className="border-t border-zinc-800 bg-zinc-900/40 font-bold">
            <td className="px-3 py-2 text-zinc-100">TOTAL</td>
            <td className="px-3 py-2 text-right text-zinc-400">100</td>
            <td className="px-3 py-2 text-right text-emerald-400">{score.call_score.toFixed(1)}</td>
            <td className="px-3 py-2 text-right text-amber-400">{score.put_score.toFixed(1)}</td>
          </tr>
        </tbody>
      </table>
    </div>
  );
}
