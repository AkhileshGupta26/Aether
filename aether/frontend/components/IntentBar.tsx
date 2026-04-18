'use client';

import { useCallback, useEffect, useRef } from 'react';
import { Loader2, Sparkles } from 'lucide-react';
import { useWorkspace } from '@/lib/workspace-store';

export function IntentBar({
  onSubmit,
}: {
  onSubmit: (prompt: string) => void;
}) {
  const isBuilding = useWorkspace((s) => s.isBuilding);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const submit = useCallback(() => {
    const v = textareaRef.current?.value.trim();
    if (!v || isBuilding) return;
    onSubmit(v);
  }, [isBuilding, onSubmit]);

  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') {
        if (document.activeElement === textareaRef.current) {
          e.preventDefault();
          submit();
        }
      }
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [submit]);

  return (
    <div className="w-full max-w-3xl mx-auto px-6 py-6 shrink-0">
      <div className="intent-glow relative rounded-xl border border-[color:var(--border)] bg-[color:var(--surface)] p-4 space-y-3">
        <textarea
          ref={textareaRef}
          data-testid="intent-bar-textarea"
          placeholder="Describe what you want to build..."
          rows={3}
          disabled={isBuilding}
          className="w-full bg-transparent text-[color:var(--text)] placeholder:text-[color:var(--text-muted)] outline-none resize-none disabled:opacity-50"
        />
        <div className="flex items-center justify-between">
          <span className="text-xs text-[color:var(--text-muted)]">
            Cmd/Ctrl + Enter to build
          </span>
          <button
            data-testid="build-with-aether-button"
            onClick={submit}
            disabled={isBuilding}
            className="h-9 px-4 rounded-md bg-[color:var(--accent)] text-black text-sm font-medium flex items-center gap-2 disabled:opacity-50"
            style={{ transitionProperty: 'opacity', transitionDuration: '150ms' }}
          >
            {isBuilding ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Sparkles className="w-4 h-4" />
            )}
            Build with Aether
          </button>
        </div>
      </div>
      <style jsx>{`
        .intent-glow {
          transition-property: border-color, box-shadow;
          transition-duration: 300ms;
        }
        .intent-glow:focus-within {
          border-color: var(--accent);
          box-shadow: 0 0 0 1px var(--accent), 0 0 24px rgba(110, 231, 183, 0.35);
        }
      `}</style>
    </div>
  );
}
