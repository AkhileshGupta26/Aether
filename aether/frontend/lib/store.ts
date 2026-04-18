import { create } from 'zustand';
import type { Project } from './types';

interface State {
  projects: Project[];
  setProjects: (p: Project[]) => void;
  upsertProject: (p: Project) => void;
  removeProject: (id: string) => void;
}

export const useStore = create<State>((set) => ({
  projects: [],
  setProjects: (projects) => set({ projects }),
  upsertProject: (p) =>
    set((s) => ({
      projects: [p, ...s.projects.filter((x) => x.id !== p.id)],
    })),
  removeProject: (id) =>
    set((s) => ({ projects: s.projects.filter((p) => p.id !== id) })),
}));
