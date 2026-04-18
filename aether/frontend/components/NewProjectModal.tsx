'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { X } from 'lucide-react';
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
      className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center p-4"
      onClick={onClose}
    >
      <form
        onSubmit={submit}
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-md bg-[color:var(--surface)] border border-[color:var(--border)] rounded-xl p-6 space-y-5"
      >
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-[color:var(--text)]">
            New project
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close"
            className="p-1 rounded hover:bg-[color:var(--surface-2)]"
            style={{ transitionProperty: 'background-color', transitionDuration: '150ms' }}
          >
            <X className="w-5 h-5 text-[color:var(--text-muted)]" />
          </button>
        </div>

        <div className="space-y-2">
          <label className="text-sm text-[color:var(--text-muted)]">Name</label>
          <input
            data-testid="new-project-name-input"
            value={name}
            onChange={(e) => setName(e.target.value)}
            maxLength={60}
            required
            autoFocus
            className="w-full h-10 px-3 rounded-md bg-[color:var(--bg)] border border-[color:var(--border)] text-[color:var(--text)] outline-none focus:border-[color:var(--accent)]"
            style={{ transitionProperty: 'border-color', transitionDuration: '150ms' }}
          />
        </div>

        <div className="space-y-2">
          <label className="text-sm text-[color:var(--text-muted)]">
            Description
          </label>
          <textarea
            data-testid="new-project-description-input"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            maxLength={280}
            rows={3}
            className="w-full px-3 py-2 rounded-md bg-[color:var(--bg)] border border-[color:var(--border)] text-[color:var(--text)] outline-none focus:border-[color:var(--accent)] resize-none"
            style={{ transitionProperty: 'border-color', transitionDuration: '150ms' }}
          />
        </div>

        <button
          data-testid="new-project-submit"
          type="submit"
          disabled={!name.trim() || submitting}
          className="w-full h-10 rounded-md bg-[color:var(--accent)] text-black font-medium disabled:opacity-50"
          style={{ transitionProperty: 'opacity', transitionDuration: '150ms' }}
        >
          {submitting ? 'Creating...' : 'Create project'}
        </button>
      </form>
    </div>
  );
}
