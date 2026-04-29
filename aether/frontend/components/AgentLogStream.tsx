'use client';

import { useEffect, useRef } from 'react';
import { Bug, CheckCircle2, ChevronDown, ChevronUp, Code2, Compass, Terminal } from 'lucide-react';
import { useWorkspace } from '@/lib/workspace-store';
import type { Agent, AgentMessage } from '@/lib/types';

const AGENT_CFG: Record<Agent, { color: string; Icon: typeof Compass }> = {
  architect: { color: 'text-violet-400', Icon: Compass },
  planner: { color: 'text-pink-400', Icon: Compass },
  developer: { color: 'text-blue-400', Icon: Code2 },
  reviewer: { color: 'text-emerald-400', Icon: CheckCircle2 },
  debugger: { color: 'text-amber-400', Icon: Bug },
  system: { color: 'text-zinc-500', Icon: Terminal },
};

function formatTs(ts: string): string {
  try {
    const d = new Date(ts);
    return d.toLocaleTimeString('en-US', { hour12: false });
  } catch {
    return '';
  }
}

function LogItem({ message, index }: { message: AgentMessage; index: number }) {
  const { color, Icon } = AGENT_CFG[message.agent];

  const body = (() => {
    if (message.type === 'code' && typeof message.content === 'object' && message.content !== null) {
      const c = message.content as { path?: string };
      return (
        <span className="font-mono text-xs px-1.5 py-0.5 rounded bg-[color:var(--surface-2)] text-[color:var(--accent)]">
          {c.path ?? 'file'}
        </span>
      );
    }
    if (message.type === 'status' && typeof message.content === 'object' && message.content !== null) {
      const c = message.content as { phase?: string; progress?: number };
      return (
        <span className="text-xs text-[color:var(--text-muted)]">
          {c.phase} {typeof c.progress === 'number' ? `(${Math.round(c.progress * 100)}%)` : ''}
        </span>
      );
    }
    if (message.type === 'error') {
      const msg =
        typeof message.content === 'string'
          ? message.content
          : ((message.content as { message?: string })?.message ?? 'error');
      return <span className="text-rose-400 text-xs">{msg}</span>;
    }
    const text = typeof message.content === 'string' ? message.content : JSON.stringify(message.content);
    return (
      <span
        className={`text-xs ${
          message.type === 'thinking'
            ? 'italic text-[color:var(--text-muted)]'
            : 'text-[color:var(--text)]'
        }`}
      >
        {text}
      </span>
    );
  })();

  return (
    <div
      data-testid={`agent-log-item-${index}`}
      className="flex items-start gap-3 py-1.5 px-4 text-sm font-mono hover:bg-white/[0.02] transition-colors rounded-lg mx-2"
    >
      <Icon className={`w-4 h-4 shrink-0 mt-0.5 ${color}`} />
      <span className={`uppercase tracking-widest text-[10px] font-bold shrink-0 w-24 ${color}`}>
        {message.agent}
      </span>
      <span className="text-zinc-600 shrink-0 text-xs mt-0.5 w-16">
        {formatTs(message.timestamp)}
      </span>
      <div className="flex-1 min-w-0 break-words">{body}</div>
    </div>
  );
}

export function AgentLogStream() {
  const logs = useWorkspace((s) => s.logs);
  const phase = useWorkspace((s) => s.phase);
  const progress = useWorkspace((s) => s.progress);
  const open = useWorkspace((s) => s.logDrawerOpen);
  const setOpen = useWorkspace((s) => s.setLogDrawerOpen);
  const scrollRef = useRef<HTMLDivElement>(null);
  const pinnedRef = useRef(true);

  useEffect(() => {
    if (!scrollRef.current || !pinnedRef.current) return;
    scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
  }, [logs]);

  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'b') {
        e.preventDefault();
        setOpen(!open);
      }
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [open, setOpen]);

  return (
    <div
      data-testid="agent-log-stream"
      className="shrink-0 border-t border-white/[0.04] bg-black/80 backdrop-blur-2xl z-20 shadow-[0_-10px_40px_rgba(0,0,0,0.5)]"
      style={{ height: open ? '40vh' : '40px', transition: 'height 300ms cubic-bezier(0.16, 1, 0.3, 1)' }}
    >
      <div className="h-10 flex items-center justify-between px-4 border-b border-white/[0.02] bg-white/[0.01]">
        <button
          data-testid="agent-log-toggle"
          onClick={() => setOpen(!open)}
          className="flex items-center gap-2 text-xs font-semibold uppercase tracking-widest text-zinc-500 hover:text-white transition-colors"
        >
          {open ? <ChevronDown className="w-4 h-4" /> : <ChevronUp className="w-4 h-4" />}
          System Log {logs.length ? <span className="px-1.5 py-0.5 rounded-full bg-white/[0.05] text-white/70">{logs.length}</span> : ''}
        </button>
        <div className="flex items-center gap-4">
          {phase ? (
            <span className="text-xs font-medium text-indigo-400 uppercase tracking-widest animate-pulse">{phase}</span>
          ) : null}
          <div className="w-32 h-1.5 rounded-full bg-white/[0.04] overflow-hidden shadow-inner">
            <div
              className="h-full bg-indigo-500 shadow-[0_0_10px_rgba(99,102,241,0.5)]"
              style={{
                width: `${Math.round(progress * 100)}%`,
                transitionProperty: 'width',
                transitionDuration: '300ms',
              }}
            />
          </div>
        </div>
      </div>
      {open ? (
        <div
          ref={scrollRef}
          onScroll={(e) => {
            const el = e.currentTarget;
            pinnedRef.current = el.scrollHeight - el.scrollTop - el.clientHeight < 40;
          }}
          className="h-[calc(40vh-40px)] overflow-auto py-2"
        >
          {logs.map((m, i) => (
            <LogItem key={i} message={m} index={i} />
          ))}
        </div>
      ) : null}
    </div>
  );
}
