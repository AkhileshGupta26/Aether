'use client';

import { AlertCircle, ExternalLink, Loader2 } from 'lucide-react';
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
    <div data-testid="preview-pane" className="h-full w-full relative bg-[color:var(--bg)]">
      {status === 'error' ? (
        <div
          data-testid="preview-error-card"
          className="h-full w-full flex items-center justify-center p-6"
        >
          <div className="max-w-md w-full rounded-xl border border-rose-500/30 bg-rose-500/5 p-5 space-y-3">
            <div className="flex items-center gap-2 text-rose-400">
              <AlertCircle className="w-5 h-5" />
              <h3 className="font-semibold">Build failed</h3>
            </div>
            <p className="text-sm text-[color:var(--text-muted)] whitespace-pre-wrap break-words">
              {errorMsg}
            </p>
          </div>
        </div>
      ) : previewUrl ? (
        <>
          <iframe
            src={previewUrl}
            title="Preview"
            sandbox="allow-scripts allow-same-origin allow-forms"
            className="w-full h-full border-0 bg-white"
          />
          <a
            data-testid="preview-open-new-tab"
            href={previewUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="absolute top-3 right-3 p-2 rounded-md bg-[color:var(--surface)]/90 border border-[color:var(--border)] hover:bg-[color:var(--surface-2)] backdrop-blur-sm"
            aria-label="Open in new tab"
            style={{ transitionProperty: 'background-color', transitionDuration: '150ms' }}
          >
            <ExternalLink className="w-4 h-4 text-[color:var(--text)]" />
          </a>
        </>
      ) : (
        <div className="h-full w-full flex items-center justify-center">
          <div className="flex items-center gap-2 text-[color:var(--text-muted)] text-sm">
            {status === 'building' ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Building preview...
              </>
            ) : (
              <span>Preview will appear after build.</span>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
