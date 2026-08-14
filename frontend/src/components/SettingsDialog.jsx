import { useState, useEffect } from 'react';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogFooter } from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { toast } from 'sonner';
import { getWeights, putWeights } from '@/lib/api';
import { SETTINGS } from '@/constants/testIds/scanner';

const LABELS = {
  volume: 'Volume', rsi: 'RSI', ema20: 'EMA20', ema50: 'EMA50', macd: 'MACD',
  breakout: 'Breakout', atr: 'ATR', oi: 'Open Interest', iv_rank: 'IV Rank',
  pcr: 'Put/Call Ratio', rr: 'Risk/Reward',
};

export default function SettingsDialog({ open, onOpenChange, onSaved }) {
  const [weights, setW] = useState(null);
  const [defaults, setDefaults] = useState(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (open) getWeights().then((d) => { setW(d.weights); setDefaults(d.defaults); });
  }, [open]);

  if (!weights) return null;
  const total = Object.values(weights).reduce((a, b) => a + Number(b || 0), 0);
  const isValid = Math.abs(total - 100) < 0.01;

  const save = async () => {
    if (!isValid) { toast.error(`Weights must total 100 (currently ${total})`); return; }
    setSaving(true);
    try {
      await putWeights(weights);
      toast.success('Weights updated. Re-run scan to apply.');
      onSaved?.();
      onOpenChange(false);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to save');
    } finally { setSaving(false); }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent data-testid={SETTINGS.dialog} className="max-w-lg bg-zinc-950 border-zinc-800">
        <DialogHeader>
          <DialogTitle className="font-mono uppercase tracking-wider text-zinc-100">Component Weights</DialogTitle>
          <DialogDescription className="text-xs text-zinc-500">Must total exactly 100. Re-run scan to apply.</DialogDescription>
        </DialogHeader>
        <div className="grid grid-cols-2 gap-3 py-2">
          {Object.keys(LABELS).map((k) => (
            <div key={k} className="flex items-center justify-between gap-2">
              <label className="text-xs text-zinc-400 flex-1">{LABELS[k]}</label>
              <Input
                data-testid={SETTINGS.weight(k)}
                type="number"
                min="0" max="50" step="1"
                value={weights[k]}
                onChange={(e) => setW({ ...weights, [k]: Number(e.target.value) })}
                className="w-20 h-8 text-xs font-mono bg-zinc-900 border-zinc-800 text-zinc-100"
              />
            </div>
          ))}
        </div>
        <DialogFooter className="flex items-center justify-between sm:justify-between gap-2">
          <Badge
            data-testid={SETTINGS.totalBadge}
            className={`font-mono ${isValid ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30' : 'bg-red-500/10 text-red-400 border-red-500/30'}`}
          >
            TOTAL {total}/100
          </Badge>
          <div className="flex gap-2">
            <Button
              data-testid={SETTINGS.resetBtn}
              variant="outline"
              className="border-zinc-800 text-zinc-300 hover:bg-zinc-800"
              onClick={() => setW({ ...defaults })}
            >Reset</Button>
            <Button
              data-testid={SETTINGS.saveBtn}
              disabled={!isValid || saving}
              onClick={save}
              className="bg-emerald-600 hover:bg-emerald-500 text-white"
            >{saving ? 'Saving…' : 'Save'}</Button>
          </div>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
