import { create } from 'zustand';
import type { AgentMessage, Project, ProjectStatus } from './types';

interface WorkspaceState {
  currentProject: Project | null;
  files: Record<string, string>;
  activeFile: string | null;
  logs: AgentMessage[];
  status: ProjectStatus;
  previewUrl: string | null;
  isBuilding: boolean;
  phase: string | null;
  progress: number;
  logDrawerOpen: boolean;

  setCurrentProject: (p: Project) => void;
  setActiveFile: (path: string | null) => void;
  applyMessage: (m: AgentMessage) => void;
  startBuilding: () => void;
  setLogDrawerOpen: (open: boolean) => void;
  reset: () => void;
}

const initial = {
  currentProject: null,
  files: {},
  activeFile: null,
  logs: [],
  status: 'idle' as ProjectStatus,
  previewUrl: null,
  isBuilding: false,
  phase: null,
  progress: 0,
  logDrawerOpen: false,
};

export const useWorkspace = create<WorkspaceState>((set) => ({
  ...initial,

  setCurrentProject: (p) =>
    set({
      currentProject: p,
      files: p.source_files ?? {},
      activeFile: p.source_files ? Object.keys(p.source_files)[0] ?? null : null,
      status: p.status,
      previewUrl: p.preview_url ?? null,
    }),

  setActiveFile: (path) => set({ activeFile: path }),

  applyMessage: (m) =>
    set((s) => {
      const logs = [...s.logs, m];
      if (m.type === 'code' && typeof m.content === 'object' && m.content !== null) {
        const c = m.content as { path?: string; code?: string };
        if (typeof c.path === 'string' && typeof c.code === 'string') {
          const files = { ...s.files, [c.path]: c.code };
          // Real-time Code Stream: Focus the editor on the file being written
          return { logs, files, activeFile: c.path };
        }
      }
      if (m.type === 'status' && typeof m.content === 'object' && m.content !== null) {
        const c = m.content as {
          phase?: string;
          progress?: number;
          preview_url?: string;
        };
        const patch: Partial<WorkspaceState> = { logs };
        if (typeof c.phase === 'string') patch.phase = c.phase;
        if (typeof c.progress === 'number') patch.progress = c.progress;
        if (c.phase === 'ready' && typeof c.preview_url === 'string') {
          patch.previewUrl = c.preview_url;
          patch.status = 'success';
          patch.isBuilding = false;
        }
        return patch as WorkspaceState;
      }
      if (m.type === 'error') {
        return { logs, status: 'error', isBuilding: false };
      }
      return { logs };
    }),

  startBuilding: () =>
    set({
      status: 'building',
      isBuilding: true,
      logs: [],
      files: {},
      activeFile: null,
      previewUrl: null,
      phase: null,
      progress: 0,
    }),

  setLogDrawerOpen: (open) => set({ logDrawerOpen: open }),

  reset: () => set({ ...initial }),
}));
