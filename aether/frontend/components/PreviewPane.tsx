'use client';

import { AlertCircle, ExternalLink, Loader2, Sparkles } from 'lucide-react';
import { useWorkspace } from '@/lib/workspace-store';

export function PreviewPane() {
  const previewUrl = useWorkspace((s) => s.previewUrl);
  const status = useWorkspace((s) => s.status);
  const logs = useWorkspace((s) => s.logs);

  const lastError = [...logs].reverse().find((l) => l.type === 'error');
  const errorMsg =
    lastError && typeof lastError.content === 'object' && lastError.content !== null
      ? (lastError.content as { message?: string }).message ?? 'build failed'
      : typeof lastError?.content === 'string'
        ? lastError.content
        : 'build failed';

  return (
    <div data-testid="preview-pane" className="h-full w-full relative bg-black/40 flex flex-col">
      {/* Browser-like Header */}
      <div className="h-10 w-full bg-black/60 border-b border-white/[0.04] flex items-center px-4 shrink-0 backdrop-blur-md">
        <div className="flex gap-1.5 shrink-0">
          <div className="w-3 h-3 rounded-full bg-rose-500/80 border border-rose-500/50" />
          <div className="w-3 h-3 rounded-full bg-amber-500/80 border border-amber-500/50" />
          <div className="w-3 h-3 rounded-full bg-emerald-500/80 border border-emerald-500/50" />
        </div>
        
        <div className="flex-1 flex justify-center px-4">
          <div className="w-full max-w-sm h-6 rounded-md bg-white/[0.04] border border-white/[0.04] flex items-center px-3 gap-2 truncate">
            <span className="text-[10px] text-zinc-500 truncate">
              {previewUrl || 'about:blank'}
            </span>
          </div>
        </div>

        <div className="shrink-0 flex items-center justify-end w-12">
          {previewUrl && (
            <a
              href={previewUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="text-zinc-500 hover:text-white transition-colors"
              aria-label="Open in new tab"
            >
              <ExternalLink className="w-4 h-4" />
            </a>
          )}
        </div>
      </div>

      <div className="flex-1 relative bg-white">
        {status === 'error' ? (
          <div
            data-testid="preview-error-card"
            className="absolute inset-0 flex items-center justify-center p-6 bg-[#050505]"
          >
            <div className="max-w-md w-full rounded-2xl border border-rose-500/20 bg-rose-500/5 p-6 space-y-4 backdrop-blur-xl shadow-2xl">
              <div className="flex items-center gap-3 text-rose-400">
                <AlertCircle className="w-6 h-6" />
                <h3 className="text-lg font-semibold tracking-tight">Build failed</h3>
              </div>
              <p className="text-sm text-zinc-400 whitespace-pre-wrap break-words leading-relaxed font-mono bg-black/40 p-4 rounded-xl border border-white/[0.04]">
                {errorMsg}
              </p>
            </div>
          </div>
        ) : previewUrl ? (
          <iframe
            src={previewUrl}
            title="Preview"
            sandbox="allow-scripts allow-same-origin allow-forms"
            className="w-full h-full border-0"
          />
        ) : (
          <div className="absolute inset-0 flex items-center justify-center bg-[#050505]">
            <div className="flex flex-col items-center gap-4">
              {status === 'building' ? (
                <>
                  <div className="relative w-12 h-12 flex items-center justify-center">
                    <div className="absolute inset-0 rounded-full border-2 border-indigo-500/20" />
                    <div className="absolute inset-0 rounded-full border-2 border-indigo-500 border-t-transparent animate-spin" />
                    <Loader2 className="w-5 h-5 text-indigo-400 animate-pulse" />
                  </div>
                  <span className="text-zinc-400 font-medium tracking-wide">Synthesizing preview...</span>
                </>
              ) : (
                <>
                  <div className="w-12 h-12 rounded-full bg-white/[0.02] border border-white/[0.04] flex items-center justify-center">
                    <Sparkles className="w-5 h-5 text-zinc-600" />
                  </div>
                  <span className="text-zinc-500 font-medium">Ready to build</span>
                </>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
