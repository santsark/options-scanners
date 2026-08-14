import {
  ComposedChart, LineChart, Bar, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, ReferenceLine,
} from 'recharts';

const AXIS = { stroke: '#3f3f46', tick: { fill: '#71717a', fontSize: 10, fontFamily: 'ui-monospace' } };
const tooltipStyle = {
  contentStyle: { background: '#09090b', border: '1px solid #27272a', fontSize: 11, fontFamily: 'ui-monospace' },
  labelStyle: { color: '#a1a1aa' },
  itemStyle: { color: '#e4e4e7' },
};

const CandleBody = (p) => {
  const bull = p.payload?.bull;
  return <rect x={p.x} y={p.y} width={p.width} height={Math.max(1, p.height)} fill={bull ? '#10b981' : '#ef4444'} />;
};

const MacdHistBar = (p) => (
  <rect x={p.x} y={p.y} width={p.width} height={Math.max(1, Math.abs(p.height))} fill={p.payload.hist >= 0 ? '#10b981' : '#ef4444'} />
);

export function PriceChart({ data }) {
  const rows = data.map((d) => ({
    date: d.date,
    high: d.high,
    low: d.low,
    open: d.open,
    close: d.close,
    ema20: d.ema20,
    ema50: d.ema50,
    volume: d.volume,
    body: [Math.min(d.open, d.close), Math.max(d.open, d.close)],
    range: [d.low, d.high],
    bull: d.close >= d.open,
  }));
  return (
    <ResponsiveContainer width="100%" height={260}>
      <ComposedChart data={rows} margin={{ top: 8, right: 8, left: 8, bottom: 0 }}>
        <XAxis dataKey="date" tick={AXIS.tick} stroke={AXIS.stroke} minTickGap={40} />
        <YAxis yAxisId="p" domain={['auto', 'auto']} tick={AXIS.tick} stroke={AXIS.stroke} width={50} tickFormatter={(v) => v.toFixed(0)} />
        <Tooltip {...tooltipStyle} formatter={(v, name) => [Number(v).toFixed(2), name]} />
        <Bar yAxisId="p" dataKey="range" fill="#52525b" barSize={1} isAnimationActive={false} />
        <Bar yAxisId="p" dataKey="body" barSize={4} isAnimationActive={false} shape={CandleBody} />
        <Line yAxisId="p" type="monotone" dataKey="ema20" stroke="#3b82f6" dot={false} strokeWidth={1.2} isAnimationActive={false} />
        <Line yAxisId="p" type="monotone" dataKey="ema50" stroke="#f59e0b" dot={false} strokeWidth={1.2} isAnimationActive={false} />
      </ComposedChart>
    </ResponsiveContainer>
  );
}

export function VolumeChart({ data }) {
  return (
    <ResponsiveContainer width="100%" height={70}>
      <ComposedChart data={data} margin={{ top: 2, right: 8, left: 8, bottom: 0 }}>
        <XAxis dataKey="date" hide />
        <YAxis tick={AXIS.tick} stroke={AXIS.stroke} width={50} tickFormatter={(v) => (v > 1e6 ? `${(v/1e6).toFixed(0)}M` : v)} />
        <Tooltip {...tooltipStyle} formatter={(v) => Number(v).toLocaleString()} />
        <Bar dataKey="volume" fill="#3f3f46" isAnimationActive={false} />
      </ComposedChart>
    </ResponsiveContainer>
  );
}

export function MacdChart({ data }) {
  const rows = data.map((d) => ({ ...d, hist: (d.macd ?? 0) - (d.macd_signal ?? 0) }));
  return (
    <ResponsiveContainer width="100%" height={110}>
      <ComposedChart data={rows} margin={{ top: 6, right: 8, left: 8, bottom: 0 }}>
        <XAxis dataKey="date" tick={AXIS.tick} stroke={AXIS.stroke} minTickGap={40} />
        <YAxis tick={AXIS.tick} stroke={AXIS.stroke} width={50} />
        <ReferenceLine y={0} stroke="#3f3f46" />
        <Tooltip {...tooltipStyle} formatter={(v) => Number(v).toFixed(3)} />
        <Bar dataKey="hist" isAnimationActive={false} shape={MacdHistBar} />
        <Line type="monotone" dataKey="macd" stroke="#3b82f6" dot={false} strokeWidth={1.2} isAnimationActive={false} />
        <Line type="monotone" dataKey="macd_signal" stroke="#f59e0b" dot={false} strokeWidth={1.2} isAnimationActive={false} />
      </ComposedChart>
    </ResponsiveContainer>
  );
}

export function RsiChart({ data }) {
  return (
    <ResponsiveContainer width="100%" height={100}>
      <LineChart data={data} margin={{ top: 6, right: 8, left: 8, bottom: 0 }}>
        <XAxis dataKey="date" tick={AXIS.tick} stroke={AXIS.stroke} minTickGap={40} />
        <YAxis domain={[0, 100]} ticks={[30, 50, 70]} tick={AXIS.tick} stroke={AXIS.stroke} width={50} />
        <ReferenceLine y={70} stroke="#f59e0b" strokeDasharray="3 3" />
        <ReferenceLine y={30} stroke="#10b981" strokeDasharray="3 3" />
        <Tooltip {...tooltipStyle} formatter={(v) => Number(v).toFixed(1)} />
        <Line type="monotone" dataKey="rsi" stroke="#a855f7" dot={false} strokeWidth={1.4} isAnimationActive={false} />
      </LineChart>
    </ResponsiveContainer>
  );
}
