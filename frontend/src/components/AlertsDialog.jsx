import { useState, useEffect } from 'react';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogFooter } from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Switch } from '@/components/ui/switch';
import { toast } from 'sonner';
import { getAlertPrefs, putAlertPrefs } from '@/lib/api';
import { WATCHLIST } from '@/constants/testIds/watchlistFlow';

export default function AlertsDialog({ open, onOpenChange }) {
  const [prefs, setPrefs] = useState(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (open) getAlertPrefs().then(setPrefs);
  }, [open]);

  if (!prefs) return null;

  const save = async () => {
    setSaving(true);
    try {
      await putAlertPrefs(prefs);
      toast.success('Alert preferences saved');
      onOpenChange(false);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to save');
    } finally { setSaving(false); }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent data-testid={WATCHLIST.alertsDialog} className="max-w-md bg-zinc-950 border-zinc-800">
        <DialogHeader>
          <DialogTitle className="font-mono uppercase tracking-wider text-zinc-100">Email Alerts</DialogTitle>
          <DialogDescription className="text-xs text-zinc-500 leading-relaxed">
            Get an email when any watchlist ticker crosses the A+ threshold. Sent after each scan (manual or nightly at 14:00 UTC).
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-4 py-2">
          <div className="flex items-center justify-between">
            <div>
              <div className="text-sm text-zinc-200">Enable alerts</div>
              <div className="text-[11px] text-zinc-500">Only fires on NEW A+ transitions</div>
            </div>
            <Switch
              data-testid={WATCHLIST.alertsEnable}
              checked={prefs.enabled}
              onCheckedChange={(v) => setPrefs({ ...prefs, enabled: v })}
              className="data-[state=checked]:bg-emerald-600"
            />
          </div>
          <div>
            <label className="text-xs text-zinc-400 mb-1 block">Email</label>
            <Input
              data-testid={WATCHLIST.alertsEmail}
              type="email"
              value={prefs.email || ''}
              onChange={(e) => setPrefs({ ...prefs, email: e.target.value })}
              className="bg-zinc-900 border-zinc-800 text-zinc-100 font-mono text-sm h-9"
            />
          </div>
          <div>
            <label className="text-xs text-zinc-400 mb-1 block">Score threshold</label>
            <Input
              data-testid={WATCHLIST.alertsThreshold}
              type="number" min="0" max="100" step="1"
              value={prefs.threshold}
              onChange={(e) => setPrefs({ ...prefs, threshold: Number(e.target.value) })}
              className="bg-zinc-900 border-zinc-800 text-zinc-100 font-mono text-sm h-9"
            />
            <div className="text-[11px] text-zinc-500 mt-1">Trigger when Call or Put score ≥ this (default 70)</div>
          </div>
        </div>
        <DialogFooter>
          <Button
            data-testid={WATCHLIST.alertsSave}
            onClick={save} disabled={saving || !prefs.email}
            className="bg-emerald-600 hover:bg-emerald-500 text-white"
          >{saving ? 'Saving…' : 'Save'}</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
