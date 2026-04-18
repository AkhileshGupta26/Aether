import { AlertCircle, Check, Circle, Loader2 } from 'lucide-react';
import type { ProjectStatus } from '@/lib/types';

const cfg: Record<
  ProjectStatus,
  { label: string; color: string; Icon: typeof Circle; animate?: string }
> = {
  idle: {
    label: 'idle',
    color: 'text-[color:var(--text-muted)]',
    Icon: Circle,
  },
  building: {
    label: 'building',
    color: 'text-[color:var(--accent)]',
    Icon: Loader2,
    animate: 'animate-spin',
  },
  success: {
    label: 'success',
    color: 'text-[color:var(--accent)]',
    Icon: Check,
  },
  error: {
    label: 'error',
    color: 'text-rose-400',
    Icon: AlertCircle,
  },
};

export function StatusBadge({ status }: { status: ProjectStatus }) {
  const { label, color, Icon, animate } = cfg[status];
  return (
    <span
      data-testid="status-badge"
      className={`inline-flex items-center gap-1.5 text-xs font-medium whitespace-nowrap ${color}`}
    >
      <Icon className={`w-3.5 h-3.5 ${animate ?? ''}`} />
      {label}
    </span>
  );
}
