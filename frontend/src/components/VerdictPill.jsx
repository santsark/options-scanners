export function VerdictPill({ verdict }) {
  const styles = {
    'A+ CALL': 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30',
    'A+ PUT': 'bg-amber-500/10 text-amber-400 border-amber-500/30',
    watch: 'bg-zinc-500/10 text-zinc-400 border-zinc-500/30',
    '—': 'bg-zinc-800/40 text-zinc-500 border-zinc-700/50',
  };
  const cls = styles[verdict] || styles['—'];
  return (
    <span className={`inline-flex items-center rounded-sm border px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider ${cls}`}>
      {verdict}
    </span>
  );
}
