'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { ArrowLeft } from 'lucide-react';
import { StatusBadge } from './StatusBadge';
import { GithubSyncButton } from './GithubSyncButton';
import { useWorkspace } from '@/lib/workspace-store';
import { api } from '@/lib/api';
import type { Project } from '@/lib/types';

export function WorkspaceHeader({ 
  project, 
  hasGithubToken 
}: { 
  project: Project;
  hasGithubToken: boolean;
}) {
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
    <header className="h-16 border-b border-white/[0.04] bg-black/60 backdrop-blur-xl flex items-center justify-between px-6 shrink-0 z-50">
      <div className="flex items-center gap-4">
        <button
          onClick={() => router.push('/dashboard')}
          className="p-2 rounded-xl hover:bg-white/[0.05] text-zinc-500 hover:text-zinc-300 transition-all active:scale-95"
          aria-label="Back to dashboard"
        >
          <ArrowLeft className="w-4 h-4" />
        </button>
        <div className="w-px h-4 bg-white/10" />
        <input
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
          className="bg-transparent outline-none font-medium text-white text-sm focus:text-white transition-colors min-w-[200px]"
          placeholder="Untitled Project"
        />
      </div>

      <div className="flex items-center gap-4">
        <StatusBadge status={status} />
        <div className="w-px h-4 bg-white/10" />
        <GithubSyncButton
          projectId={project.id}
          hasToken={hasGithubToken}
          repoUrl={project.git_repo_url}
        />
      </div>
    </header>
  );
}
