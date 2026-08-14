import { Button } from '@/components/ui/button';
import { TrendingUp, ShieldCheck, BarChart3 } from 'lucide-react';
import { AUTH } from '@/constants/testIds/authFlow';

export default function Login() {
  // REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
  const handleLogin = () => {
    const redirectUrl = window.location.origin + '/scanner';
    window.location.href = `https://auth.emergentagent.com/?redirect=${encodeURIComponent(redirectUrl)}`;
  };

  return (
    <div data-testid={AUTH.loginPage} className="min-h-screen bg-zinc-950 text-zinc-100 flex items-center justify-center p-6 relative overflow-hidden">
      {/* subtle noise / grid */}
      <div className="absolute inset-0 opacity-[0.06] pointer-events-none"
           style={{ backgroundImage: 'radial-gradient(#10b981 1px, transparent 1px)', backgroundSize: '32px 32px' }} />

      <div className="relative z-10 max-w-md w-full">
        <div className="flex items-center gap-3 mb-8">
          <div className="w-2 h-8 bg-emerald-500 rounded-sm" />
          <div>
            <h1 className="text-3xl font-black tracking-tighter">A+ SCANNER</h1>
            <div className="text-[10px] text-zinc-500 uppercase tracking-widest font-mono">
              S&amp;P 500 · Call/Put heuristic
            </div>
          </div>
        </div>

        <div className="rounded-lg border border-zinc-800 bg-zinc-950/60 backdrop-blur-xl p-6">
          <h2 className="text-xl font-bold mb-1">Sign in to continue</h2>
          <p className="text-sm text-zinc-500 mb-6">
            One click. No password. Uses your Google account via Emergent Auth.
          </p>

          <Button
            data-testid={AUTH.loginBtn}
            onClick={handleLogin}
            className="w-full bg-emerald-600 hover:bg-emerald-500 text-white font-mono uppercase tracking-wider h-11"
          >
            <svg viewBox="0 0 48 48" className="w-4 h-4 mr-2" aria-hidden>
              <path fill="#FFC107" d="M43.6 20.5H42V20H24v8h11.3c-1.6 4.7-6 8-11.3 8-6.6 0-12-5.4-12-12s5.4-12 12-12c3 0 5.8 1.1 7.9 3l5.7-5.7C33.9 6.1 29.2 4 24 4 12.9 4 4 12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.2-.1-2.4-.4-3.5z"/>
              <path fill="#FF3D00" d="M6.3 14.7l6.6 4.8C14.6 15.1 18.9 12 24 12c3 0 5.8 1.1 7.9 3l5.7-5.7C33.9 6.1 29.2 4 24 4 16.3 4 9.6 8.3 6.3 14.7z"/>
              <path fill="#4CAF50" d="M24 44c5.1 0 9.7-2 13.1-5.2l-6.1-5c-2 1.4-4.4 2.2-7 2.2-5.3 0-9.7-3.3-11.3-8l-6.5 5C9.5 39.6 16.2 44 24 44z"/>
              <path fill="#1976D2" d="M43.6 20.5H42V20H24v8h11.3c-.8 2.3-2.3 4.3-4.2 5.7l6.1 5C40.9 36.7 44 30.9 44 24c0-1.2-.1-2.4-.4-3.5z"/>
            </svg>
            Continue with Google
          </Button>

          <div className="mt-6 space-y-2 text-xs text-zinc-500">
            <FeatureRow icon={<BarChart3 className="w-3.5 h-3.5" />} text="Weighted 0–100 A+ Call/Put scores across ~500 tickers" />
            <FeatureRow icon={<TrendingUp className="w-3.5 h-3.5" />} text="Candlestick + EMA/MACD/RSI charts and score breakdown" />
            <FeatureRow icon={<ShieldCheck className="w-3.5 h-3.5" />} text="Heuristic screener — not financial advice" />
          </div>
        </div>

        <p className="text-[10px] text-zinc-600 mt-6 text-center leading-relaxed">
          By continuing you agree this tool is for research &amp; education only.
        </p>
      </div>
    </div>
  );
}

function FeatureRow({ icon, text }) {
  return (
    <div className="flex items-start gap-2">
      <span className="text-emerald-500 mt-0.5">{icon}</span>
      <span>{text}</span>
    </div>
  );
}
