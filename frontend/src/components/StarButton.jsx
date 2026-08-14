import { Star } from 'lucide-react';
import { useWatchlist } from '@/context/WatchlistContext';
import { WATCHLIST } from '@/constants/testIds/watchlistFlow';

export default function StarButton({ symbol, size = 14, stopClick = true }) {
  const { isWatched, toggle } = useWatchlist();
  const active = isWatched(symbol);
  return (
    <button
      data-testid={WATCHLIST.starBtn(symbol)}
      onClick={(e) => { if (stopClick) e.stopPropagation(); toggle(symbol); }}
      title={active ? 'Remove from watchlist' : 'Add to watchlist'}
      className={`inline-flex items-center justify-center w-6 h-6 rounded-sm transition-colors duration-150 ${active ? 'text-amber-400 hover:text-amber-300' : 'text-zinc-700 hover:text-zinc-400'}`}
    >
      <Star className={`w-[${size}px] h-[${size}px]`} width={size} height={size} fill={active ? 'currentColor' : 'none'} />
    </button>
  );
}
