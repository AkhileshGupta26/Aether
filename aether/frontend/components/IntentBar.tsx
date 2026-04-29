'use client';

import { useCallback, useEffect, useRef } from 'react';
import { Loader2, Sparkles, Command } from 'lucide-react';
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
    <div className="w-full max-w-3xl mx-auto px-6 py-8 shrink-0">
      <div className="group relative rounded-2xl border border-white/[0.06] bg-white/[0.02] backdrop-blur-xl p-5 transition-all duration-300 focus-within:border-white/20 focus-within:bg-white/[0.04] shadow-2xl">
        <div className="absolute -inset-0.5 bg-gradient-to-r from-indigo-500/20 to-violet-500/20 rounded-2xl blur opacity-0 group-focus-within:opacity-100 transition-opacity pointer-events-none" />
        
        <div className="relative space-y-4">
          <textarea
            ref={textareaRef}
            placeholder="Describe what you want to build..."
            rows={1}
            disabled={isBuilding}
            className="w-full bg-transparent text-white placeholder:text-zinc-600 outline-none resize-none disabled:opacity-50 text-base leading-relaxed"
            onInput={(e) => {
              const target = e.target as HTMLTextAreaElement;
              target.style.height = 'auto';
              target.style.height = `${target.scrollHeight}px`;
            }}
          />
          
          <div className="flex items-center justify-between border-t border-white/[0.04] pt-4">
            <div className="flex items-center gap-2 text-[10px] uppercase tracking-widest text-zinc-600 font-bold">
              <Command className="w-3 h-3" />
              <span>Enter to Build</span>
            </div>
            
            <button
              onClick={submit}
              disabled={isBuilding}
              className="h-9 px-4 rounded-xl bg-white text-black text-sm font-bold flex items-center gap-2 hover:bg-zinc-200 disabled:opacity-50 transition-all active:scale-95 shadow-[0_0_20px_rgba(255,255,255,0.1)]"
            >
              {isBuilding ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Sparkles className="w-4 h-4" />
              )}
              <span>Build</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
