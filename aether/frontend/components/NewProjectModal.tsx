'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { Sparkles, X } from 'lucide-react';
import { api } from '@/lib/api';
import { useStore } from '@/lib/store';
import type { Project } from '@/lib/types';

export function NewProjectModal({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  const router = useRouter();
  const upsertProject = useStore((s) => s.upsertProject);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [submitting, setSubmitting] = useState(false);

  if (!open) return null;

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = name.trim();
    if (!trimmed || submitting) return;
    setSubmitting(true);
    try {
      const project = await api<Project>('/api/projects', {
        method: 'POST',
        body: JSON.stringify({
          name: trimmed,
          description: description.trim() || null,
        }),
      });
      upsertProject(project);
      onClose();
      setName('');
      setDescription('');
      router.push(`/project/${project.id}`);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4 animate-in fade-in duration-200"
      onClick={onClose}
    >
      <form
        onSubmit={submit}
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-lg bg-[#0a0a0a] border border-white/[0.08] rounded-2xl shadow-2xl overflow-hidden animate-in zoom-in-95 duration-200"
      >
        <div className="p-8 space-y-8">
          <div className="flex items-center justify-between">
            <div className="space-y-1">
              <h2 className="text-xl font-semibold text-white tracking-tight">
                Create new project
              </h2>
              <p className="text-zinc-500 text-sm">
                Describe the application you want to build.
              </p>
            </div>
            <button
              type="button"
              onClick={onClose}
              className="p-2 rounded-xl hover:bg-white/[0.05] text-zinc-500 hover:text-zinc-300 transition-colors"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          <div className="space-y-6">
            <div className="space-y-2">
              <label className="text-xs font-semibold text-zinc-400 uppercase tracking-wider">
                Project Name
              </label>
              <input
                value={name}
                onChange={(e) => setName(e.target.value)}
                maxLength={60}
                required
                autoFocus
                placeholder="My Awesome App"
                className="w-full h-12 px-4 rounded-xl bg-white/[0.03] border border-white/[0.08] text-white outline-none focus:border-white/20 focus:bg-white/[0.05] transition-all"
              />
            </div>

            <div className="space-y-2">
              <label className="text-xs font-semibold text-zinc-400 uppercase tracking-wider">
                What are we building?
              </label>
              <textarea
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                maxLength={280}
                rows={4}
                placeholder="A collaborative task manager with real-time updates..."
                className="w-full px-4 py-3 rounded-xl bg-white/[0.03] border border-white/[0.08] text-white outline-none focus:border-white/20 focus:bg-white/[0.05] transition-all resize-none"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={!name.trim() || submitting}
            className="w-full h-12 rounded-xl bg-white text-black font-semibold flex items-center justify-center gap-2 hover:bg-zinc-200 disabled:opacity-50 disabled:cursor-not-allowed transition-all active:scale-[0.98]"
          >
            {submitting ? (
              <div className="w-5 h-5 border-2 border-black/20 border-t-black rounded-full animate-spin" />
            ) : (
              <>
                <Sparkles className="w-4 h-4" />
                <span>Initialize Project</span>
              </>
            )}
          </button>
        </div>
      </form>
    </div>
  );
}
