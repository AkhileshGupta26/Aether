import { AlertCircle, Check, Circle, Loader2 } from 'lucide-react';
import type { ProjectStatus } from '@/lib/types';

const cfg: Record<
  ProjectStatus,
  { label: string; bg: string; text: string; dot: string; Icon: typeof Circle; animate?: string }
> = {
  idle: {
    label: 'Idle',
    bg: 'bg-zinc-900',
    text: 'text-zinc-400',
    dot: 'bg-zinc-600',
    Icon: Circle,
  },
  building: {
    label: 'Building',
    bg: 'bg-white/[0.03]',
    text: 'text-white',
    dot: 'bg-white',
    Icon: Loader2,
    animate: 'animate-spin',
  },
  success: {
    label: 'Ready',
    bg: 'bg-emerald-500/10',
    text: 'text-emerald-400',
    dot: 'bg-emerald-500',
    Icon: Check,
  },
  error: {
    label: 'Error',
    bg: 'bg-rose-500/10',
    text: 'text-rose-400',
    dot: 'bg-rose-500',
    Icon: AlertCircle,
  },
};

export function StatusBadge({ status }: { status: ProjectStatus }) {
  const { label, bg, text, dot, Icon, animate } = cfg[status];
  return (
    <div
      className={`inline-flex items-center gap-2 px-2.5 py-1 rounded-full border border-white/[0.04] ${bg} ${text} text-[10px] font-bold uppercase tracking-wider transition-colors`}
    >
      {status === 'building' ? (
        <Icon className={`w-3 h-3 ${animate ?? ''}`} />
      ) : (
        <div className={`w-1.5 h-1.5 rounded-full ${dot} shadow-[0_0_8px_rgba(255,255,255,0.2)]`} />
      )}
      {label}
    </div>
  );
}
