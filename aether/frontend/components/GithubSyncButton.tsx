'use client';

import { useState } from 'react';
import { Github, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { createClient } from '@/lib/supabase/client';
import { api } from '@/lib/api';

// GitHub OAuth scopes required: repo workflow
//   - repo     full control of repos (read + write files, create repos)
//   - workflow write .github/workflows/* (needed so Aether can push CI configs
//              with the generated apps)
const GITHUB_SCOPES = 'repo workflow';

export function GithubSyncButton({
  projectId,
  hasToken,
  repoUrl,
}: {
  projectId: string;
  hasToken: boolean;
  repoUrl?: string | null;
}) {
  const [loading, setLoading] = useState(false);

  const connect = async () => {
    const supabase = createClient();
    await supabase.auth.signInWithOAuth({
      provider: 'github',
      options: {
        scopes: GITHUB_SCOPES,
        redirectTo: `${window.location.origin}/auth/callback?next=/project/${projectId}`,
      },
    });
  };

  const push = async () => {
    setLoading(true);
    try {
      const res = await api<{ repo_url: string; commit_sha: string }>(
        `/api/github/push/${projectId}`,
        { method: 'POST' },
      );
      toast.success(`Pushed to ${res.repo_url}`);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'push failed');
    } finally {
      setLoading(false);
    }
  };

  const label = hasToken ? (repoUrl ? 'Push to GitHub' : 'Push to GitHub') : 'Connect GitHub';

  return (
    <button
      data-testid="github-sync-button"
      onClick={hasToken ? push : connect}
      disabled={loading}
      className="h-9 px-3 rounded-lg border border-[color:var(--border)] bg-[color:var(--surface)] hover:bg-[color:var(--surface-2)] flex items-center gap-2 text-sm text-[color:var(--text)] disabled:opacity-50"
      style={{ transitionProperty: 'background-color, opacity', transitionDuration: '150ms' }}
    >
      {loading ? (
        <Loader2 className="w-4 h-4 animate-spin" />
      ) : (
        <Github className="w-4 h-4" />
      )}
      {label}
    </button>
  );
}
