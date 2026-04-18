'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { ArrowLeft } from 'lucide-react';
import { StatusBadge } from './StatusBadge';
import { GithubSyncButton } from './GithubSyncButton';
import { useWorkspace } from '@/lib/workspace-store';
import { api } from '@/lib/api';
import type { Project } from '@/lib/types';

export function WorkspaceHeader({ project }: { project: Project }) {
  const router = useRouter();
  const status = useWorkspace((s) => s.status);
  const [name, setName] = useState(project.name);
  const [savedName, setSavedName] = useState(project.name);

  useEffect(() => {
    setName(project.name);
    setSavedName(project.name);
  }, [project.name]);

  const commit = async () => {
    const trimmed = name.trim();
    if (!trimmed || trimmed === savedName) {
      setName(savedName);
      return;
    }
    try {
      const updated = await api<Project>(`/api/projects/${project.id}`, {
        method: 'PATCH',
        body: JSON.stringify({ name: trimmed }),
      });
      setSavedName(updated.name);
    } catch {
      setName(savedName);
    }
  };

  return (
    <header className="h-14 border-b border-[color:var(--border)] flex items-center justify-between px-4 shrink-0">
      <button
        data-testid="back-to-dashboard"
        onClick={() => router.push('/dashboard')}
        className="p-2 rounded-md hover:bg-[color:var(--surface)]"
        aria-label="Back to dashboard"
        style={{ transitionProperty: 'background-color', transitionDuration: '150ms' }}
      >
        <ArrowLeft className="w-4 h-4 text-[color:var(--text-muted)]" />
      </button>

      <input
        data-testid="project-name-input"
        value={name}
        onChange={(e) => setName(e.target.value)}
        onBlur={commit}
        onKeyDown={(e) => {
          if (e.key === 'Enter') (e.currentTarget as HTMLInputElement).blur();
          if (e.key === 'Escape') {
            setName(savedName);
            (e.currentTarget as HTMLInputElement).blur();
          }
        }}
        className="bg-transparent outline-none font-medium text-[color:var(--text)] text-center max-w-xs"
      />

      <div className="flex items-center gap-3">
        <StatusBadge status={status} />
        <GithubSyncButton
          projectId={project.id}
          hasToken={false}
          repoUrl={project.git_repo_url}
        />
      </div>
    </header>
  );
}
