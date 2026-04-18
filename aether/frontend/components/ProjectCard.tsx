'use client';

import Link from 'next/link';
import { formatDistanceToNow } from 'date-fns';
import { StatusBadge } from './StatusBadge';
import type { Project } from '@/lib/types';

export function ProjectCard({ project }: { project: Project }) {
  const when = project.last_built_at ?? project.updated_at;
  return (
    <Link
      href={`/project/${project.id}`}
      data-testid={`project-card-${project.id}`}
      className="block p-5 rounded-xl border border-[color:var(--border)] bg-[color:var(--surface)] hover:bg-[color:var(--surface-2)] hover:border-white/10"
      style={{
        transitionProperty: 'background-color, border-color',
        transitionDuration: '150ms',
      }}
    >
      <div className="flex items-start justify-between mb-3 gap-3">
        <h3 className="font-semibold text-[color:var(--text)] truncate">
          {project.name}
        </h3>
        <StatusBadge status={project.status} />
      </div>
      <p className="text-xs text-[color:var(--text-muted)] mb-3">
        {formatDistanceToNow(new Date(when), { addSuffix: true })}
      </p>
      {project.description ? (
        <p className="text-sm text-[color:var(--text-muted)] line-clamp-2">
          {project.description}
        </p>
      ) : null}
    </Link>
  );
}
