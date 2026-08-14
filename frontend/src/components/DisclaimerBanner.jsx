import { SCANNER } from '@/constants/testIds/scanner';

export default function DisclaimerBanner() {
  return (
    <div
      data-testid={SCANNER.disclaimer}
      className="fixed bottom-0 left-0 right-0 z-50 border-t border-yellow-900/40 bg-yellow-950/40 backdrop-blur-xl px-4 py-2 text-[10px] sm:text-xs text-yellow-500/80 uppercase tracking-widest text-center leading-relaxed"
    >
      Heuristic score — ranks how many technical/options conditions align.
      NOT a validated predictor or buy/sell signal. Research & education only. Not financial advice.
    </div>
  );
}
