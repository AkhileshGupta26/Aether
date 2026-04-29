'use client';

import Link from 'next/link';
import { formatDistanceToNow } from 'date-fns';
import { StatusBadge } from './StatusBadge';
import type { Project } from '@/lib/types';
import { ChevronRight, Trash2, Loader2 } from 'lucide-react';
import { useStore } from '@/lib/store';
import { api } from '@/lib/api';
import { useState } from 'react';
import { toast } from 'sonner';

export function ProjectCard({ project }: { project: Project }) {
  const removeProject = useStore((s) => s.removeProject);
  const [isDeleting, setIsDeleting] = useState(false);
  const when = project.last_built_at ?? project.updated_at;

  const handleDelete = async (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    
    if (!confirm('Are you sure you want to delete this project? This action cannot be undone.')) {
      return;
    }

    setIsDeleting(true);
    try {
      await api(`/api/projects/${project.id}`, { method: 'DELETE' });
      removeProject(project.id);
      toast.success('Project deleted successfully');
    } catch (err) {
      console.error(err);
      toast.error('Failed to delete project');
    } finally {
      setIsDeleting(false);
    }
  };

  return (
    <Link
      href={`/project/${project.id}`}
      data-testid={`project-card-${project.id}`}
      className="group relative block p-6 rounded-[2rem] border border-white/[0.04] bg-white/[0.02] backdrop-blur-xl transition-all duration-500 hover:bg-white/[0.06] hover:border-white/[0.12] hover:-translate-y-1 active:scale-[0.98] overflow-hidden"
    >
      <div className="absolute inset-0 bg-gradient-to-br from-indigo-500/[0.05] via-transparent to-fuchsia-500/[0.05] opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
      <div className="absolute -inset-[1px] bg-gradient-to-br from-indigo-500/20 via-transparent to-fuchsia-500/20 rounded-[2rem] opacity-0 group-hover:opacity-100 transition-opacity duration-500 pointer-events-none" />
      
      <div className="relative z-10">
        <div className="flex items-center justify-between mb-4 gap-4">
          <h3 className="text-lg font-medium text-white/90 group-hover:text-white transition-colors truncate tracking-tight">
            {project.name}
          </h3>
          <div className="flex items-center gap-2">
            <StatusBadge status={project.status} />
            <button
              onClick={handleDelete}
              disabled={isDeleting}
              className="p-2 rounded-xl bg-rose-500/5 text-rose-500/40 hover:text-rose-400 hover:bg-rose-500/10 transition-all active:scale-90"
              title="Delete Project"
            >
              {isDeleting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Trash2 className="w-3.5 h-3.5" />}
            </button>
          </div>
        </div>
        
        {project.description ? (
          <p className="text-sm text-zinc-500 line-clamp-2 mb-6 min-h-[2.5rem]">
            {project.description}
          </p>
        ) : (
          <div className="mb-6 min-h-[2.5rem] italic text-zinc-600 text-sm">
            No description provided
          </div>
        )}
        
        <div className="flex items-center justify-between border-t border-white/[0.04] pt-4 mt-2">
          <span className="text-[11px] uppercase tracking-wider text-zinc-600 font-medium">
            {(() => {
              try {
                const date = new Date(when);
                if (isNaN(date.getTime())) return 'Just now';
                return formatDistanceToNow(date, { addSuffix: true });
              } catch {
                return 'Just now';
              }
            })()}
          </span>
          <ChevronRight className="w-4 h-4 text-zinc-700 group-hover:text-zinc-300 transform group-hover:translateX(2px) transition-all" />
        </div>
      </div>
    </Link>
  );
}
