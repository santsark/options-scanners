import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { addWatch, getWatchlist, removeWatch } from '@/lib/api';
import { useAuth } from '@/context/AuthContext';

const WatchlistContext = createContext({ symbols: new Set(), toggle: () => {}, isWatched: () => false, refresh: () => {} });

export function WatchlistProvider({ children }) {
  const { user } = useAuth();
  const [symbols, setSymbols] = useState(new Set());

  const refresh = useCallback(async () => {
    if (!user) { setSymbols(new Set()); return; }
    try {
      const d = await getWatchlist();
      setSymbols(new Set(d.symbols || []));
    } catch { /* ignore */ }
  }, [user]);

  useEffect(() => { refresh(); }, [refresh]);

  const toggle = useCallback(async (sym) => {
    const s = sym.toUpperCase();
    let wasWatched = false;
    setSymbols((prev) => {
      wasWatched = prev.has(s);
      const next = new Set(prev);
      if (wasWatched) next.delete(s); else next.add(s);
      return next;
    });
    try {
      if (wasWatched) await removeWatch(s);
      else await addWatch(s);
    } catch { refresh(); }
  }, [refresh]);

  const isWatched = useCallback((s) => symbols.has(String(s).toUpperCase()), [symbols]);

  return (
    <WatchlistContext.Provider value={{ symbols, toggle, isWatched, refresh }}>
      {children}
    </WatchlistContext.Provider>
  );
}

export const useWatchlist = () => useContext(WatchlistContext);
