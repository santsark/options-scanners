import { useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { exchangeSession } from '@/lib/api';
import { useAuth } from '@/context/AuthContext';
import { AUTH } from '@/constants/testIds/authFlow';

export default function AuthCallback() {
  const navigate = useNavigate();
  const { refresh } = useAuth();
  const done = useRef(false);

  useEffect(() => {
    if (done.current) return;
    done.current = true;
    const hash = window.location.hash || '';
    const m = hash.match(/session_id=([^&]+)/);
    const sessionId = m ? decodeURIComponent(m[1]) : null;
    if (!sessionId) {
      navigate('/login', { replace: true });
      return;
    }
    (async () => {
      try {
        await exchangeSession(sessionId);
        await refresh();
        // Clear the hash and go to app
        window.history.replaceState({}, '', '/scanner');
        navigate('/scanner', { replace: true });
      } catch (e) {
        navigate('/login?error=session', { replace: true });
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div data-testid={AUTH.authCallback} className="min-h-screen bg-zinc-950 flex items-center justify-center">
      <div className="text-center">
        <div className="inline-block w-8 h-8 border-2 border-zinc-800 border-t-emerald-500 rounded-full animate-spin" />
        <div className="mt-4 text-xs uppercase tracking-widest text-zinc-500 font-mono">Signing you in…</div>
      </div>
    </div>
  );
}
