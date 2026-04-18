'use client';

import dynamic from 'next/dynamic';
import { useWorkspace } from '@/lib/workspace-store';
import { monacoLanguage } from '@/lib/monaco-lang';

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
    <div data-testid="monaco-pane" className="h-full w-full bg-[#1e1e1e]">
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
          }}
        />
      ) : (
        <div className="h-full w-full flex items-center justify-center text-xs text-[color:var(--text-muted)]">
          Select a file to edit.
        </div>
      )}
    </div>
  );
}
