'use client';

import { useEffect, useRef } from 'react';
import { Bug, ChevronDown, ChevronUp, Code2, Compass, Terminal } from 'lucide-react';
import { useWorkspace } from '@/lib/workspace-store';
import type { Agent, AgentMessage } from '@/lib/types';

const AGENT_CFG: Record<Agent, { color: string; Icon: typeof Compass }> = {
  architect: { color: '#a78bfa', Icon: Compass },
  developer: { color: '#60a5fa', Icon: Code2 },
  debugger: { color: '#fbbf24', Icon: Bug },
  system: { color: 'var(--text-muted)', Icon: Terminal },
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
      className="flex items-start gap-2 py-1 px-3 text-xs"
    >
      <Icon className="w-3.5 h-3.5 shrink-0 mt-0.5" style={{ color }} />
      <span className="uppercase tracking-wider text-[10px] shrink-0" style={{ color }}>
        {message.agent}
      </span>
      <span className="text-[color:var(--text-muted)] shrink-0">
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
      className="shrink-0 border-t border-[color:var(--border)] bg-[color:var(--surface)]"
      style={{ height: open ? '40vh' : '40px', transition: 'height 200ms ease' }}
    >
      <div className="h-10 flex items-center justify-between px-3 border-b border-[color:var(--border)]">
        <button
          data-testid="agent-log-toggle"
          onClick={() => setOpen(!open)}
          className="flex items-center gap-2 text-xs text-[color:var(--text-muted)] hover:text-[color:var(--text)]"
          style={{ transitionProperty: 'color', transitionDuration: '150ms' }}
        >
          {open ? <ChevronDown className="w-4 h-4" /> : <ChevronUp className="w-4 h-4" />}
          Agent log{logs.length ? ` (${logs.length})` : ''}
        </button>
        <div className="flex items-center gap-3">
          {phase ? (
            <span className="text-xs text-[color:var(--text-muted)]">{phase}</span>
          ) : null}
          <div className="w-32 h-1 rounded-full bg-[color:var(--bg)] overflow-hidden">
            <div
              className="h-full bg-[color:var(--accent)]"
              style={{
                width: `${Math.round(progress * 100)}%`,
                transitionProperty: 'width',
                transitionDuration: '200ms',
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
