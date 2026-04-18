'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { LogOut, Sparkles } from 'lucide-react';
import { createClient } from '@/lib/supabase/client';
import { api } from '@/lib/api';
import { useStore } from '@/lib/store';
import { ProjectCard } from '@/components/ProjectCard';
import { NewProjectModal } from '@/components/NewProjectModal';
import type { Project } from '@/lib/types';

export default function Dashboard() {
  const router = useRouter();
  const supabase = createClient();
  const projects = useStore((s) => s.projects);
  const setProjects = useStore((s) => s.setProjects);
  const [user, setUser] = useState<{
    email?: string | null;
    display_name?: string | null;
    avatar_url?: string | null;
  } | null>(null);
  const [modalOpen, setModalOpen] = useState(false);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const { data: { session } } = await supabase.auth.getSession();
      if (!session) {
        router.replace('/');
        return;
      }
      if (cancelled) return;
      setUser({
        email: session.user.email,
        display_name: (session.user.user_metadata?.name as string) ?? null,
        avatar_url: (session.user.user_metadata?.avatar_url as string) ?? null,
      });
      try {
        const list = await api<Project[]>('/api/projects');
        if (!cancelled) setProjects(list);
      } catch {
        // handled by api() on 401
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [router, supabase, setProjects]);

  const signOut = async () => {
    await supabase.auth.signOut();
    router.replace('/');
  };

  return (
    <div className="min-h-screen">
      <header className="h-14 border-b border-[color:var(--border)] flex items-center justify-between px-6">
        <div className="font-mono font-semibold text-[color:var(--text)]">aether</div>
        <div className="flex items-center gap-3">
          {user?.avatar_url ? (
            <img src={user.avatar_url} alt="" className="w-7 h-7 rounded-full" />
          ) : null}
          <span className="text-sm text-[color:var(--text-muted)]">
            {user?.display_name || user?.email || ''}
          </span>
          <button
            data-testid="sign-out-button"
            onClick={signOut}
            aria-label="Sign out"
            className="p-2 rounded-md hover:bg-[color:var(--surface)]"
            style={{ transitionProperty: 'background-color', transitionDuration: '150ms' }}
          >
            <LogOut className="w-4 h-4 text-[color:var(--text-muted)]" />
          </button>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-6 py-10">
        <div className="flex items-center justify-between mb-8">
          <h1 className="text-2xl font-semibold text-[color:var(--text)]">
            Your projects
          </h1>
          <button
            data-testid="new-project-button"
            onClick={() => setModalOpen(true)}
            className="h-10 px-4 rounded-lg bg-[color:var(--accent)] text-black text-sm font-medium flex items-center gap-2 hover:opacity-90"
            style={{ transitionProperty: 'opacity', transitionDuration: '150ms' }}
          >
            <Sparkles className="w-4 h-4" />
            New project
          </button>
        </div>

        {projects.length === 0 ? (
          <div className="text-center py-24 space-y-4">
            <Sparkles className="w-16 h-16 mx-auto text-[color:var(--accent)]" />
            <h2 className="text-xl text-[color:var(--text)]">
              Describe your first app
            </h2>
            <p className="text-[color:var(--text-muted)]">
              Click New project to get started.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {projects.map((p) => (
              <ProjectCard key={p.id} project={p} />
            ))}
          </div>
        )}
      </main>

      <NewProjectModal open={modalOpen} onClose={() => setModalOpen(false)} />
    </div>
  );
}
