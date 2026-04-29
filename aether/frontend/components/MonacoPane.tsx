'use client';

import dynamic from 'next/dynamic';
import { loader } from '@monaco-editor/react';
import { useWorkspace } from '@/lib/workspace-store';
import { monacoLanguage } from '@/lib/monaco-lang';

// Configure loader to use a stable version from CDN
loader.config({ paths: { vs: 'https://cdn.jsdelivr.net/npm/monaco-editor@0.43.0/min/vs' } });

const MonacoEditor = dynamic(() => import('@monaco-editor/react'), {
  ssr: false,
  loading: () => (
    <div className="h-full w-full flex items-center justify-center text-xs text-[color:var(--text-muted)]">
      Loading editor...
    </div>
  ),
});

export function MonacoPane() {
  const activeFile = useWorkspace((s) => s.activeFile);
  const files = useWorkspace((s) => s.files);
  const isBuilding = useWorkspace((s) => s.isBuilding);

  const value = activeFile ? files[activeFile] ?? '' : '';
  const language = activeFile ? monacoLanguage(activeFile) : 'plaintext';

  return (
    <div data-testid="monaco-pane" className="h-full w-full bg-[#1e1e1e] flex flex-col">
      {/* IDE Tab Header */}
      <div className="h-10 w-full bg-[#181818] border-b border-white/[0.04] flex items-end shrink-0 px-2 overflow-hidden">
        {activeFile ? (
          <div className="h-8 px-4 bg-[#1e1e1e] border-t border-x border-white/[0.04] rounded-t-lg flex items-center justify-center min-w-[120px] max-w-[200px] truncate shadow-[0_-4px_10px_rgba(0,0,0,0.2)]">
            <span className="text-xs text-zinc-300 font-medium truncate">{activeFile.split('/').pop()}</span>
          </div>
        ) : (
          <div className="h-8 flex items-center px-4">
            <span className="text-xs text-zinc-600 font-medium tracking-wide">EDITOR</span>
          </div>
        )}
      </div>

      <div className="flex-1 relative pt-2">
        {activeFile ? (
          <MonacoEditor
            height="100%"
            language={language}
            value={value}
            theme="vs-dark"
            path={activeFile}
            options={{
              readOnly: isBuilding,
              fontSize: 13,
              minimap: { enabled: false },
              scrollBeyondLastLine: false,
              wordWrap: 'on',
              automaticLayout: true,
              padding: { top: 8 },
            }}
          />
        ) : (
          <div className="absolute inset-0 flex flex-col items-center justify-center space-y-3 opacity-40">
            <div className="w-12 h-12 rounded-xl bg-white/[0.05] border border-white/[0.1] flex items-center justify-center">
              <svg className="w-6 h-6 text-zinc-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4" />
              </svg>
            </div>
            <p className="text-sm font-medium text-zinc-400">Select a file to view code</p>
          </div>
        )}
      </div>
    </div>
  );
}
