'use client';

import { useCallback, useEffect, useMemo, useRef } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { Panel, PanelGroup, PanelResizeHandle } from 'react-resizable-panels';
import { toast } from 'sonner';

import { WorkspaceHeader } from '@/components/WorkspaceHeader';
import { IntentBar } from '@/components/IntentBar';
import { FileTree } from '@/components/FileTree';
import { MonacoPane } from '@/components/MonacoPane';
import { PreviewPane } from '@/components/PreviewPane';
import { AgentLogStream } from '@/components/AgentLogStream';

import { AetherWebSocket } from '@/lib/websocket';
import { api } from '@/lib/api';
import { createClient } from '@/lib/supabase/client';
import { useWorkspace } from '@/lib/workspace-store';
import type { AgentLog, Project } from '@/lib/types';

export default function WorkspacePage() {
  const params = useParams<{ id: string }>();
  const projectId = params.id;
  const router = useRouter();

  const setCurrentProject = useWorkspace((s) => s.setCurrentProject);
  const applyMessage = useWorkspace((s) => s.applyMessage);
  const startBuilding = useWorkspace((s) => s.startBuilding);
  const reset = useWorkspace((s) => s.reset);
  const currentProject = useWorkspace((s) => s.currentProject);

  const wsRef = useRef<AetherWebSocket | null>(null);

  useEffect(() => {
    let cancelled = false;

    (async () => {
      const supabase = createClient();
      const {
        data: { session },
      } = await supabase.auth.getSession();
      if (!session) {
        router.replace('/');
        return;
      }

      let project: (Project & { logs: AgentLog[] }) | null = null;
      try {
        project = await api<Project & { logs: AgentLog[] }>(
          `/api/projects/${projectId}`,
        );
      } catch (e) {
        toast.error(e instanceof Error ? e.message : 'failed to load project');
        router.replace('/dashboard');
        return;
      }
      if (cancelled || !project) return;

      setCurrentProject(project);
      // replay last 50 logs in chronological order
      [...project.logs].reverse().forEach((l) =>
        applyMessage({
          agent: l.agent,
          type: l.type,
          content: l.content,
          timestamp: l.created_at,
        }),
      );

      const ws = new AetherWebSocket();
      wsRef.current = ws;
      const unsubMsg = ws.onMessage((m) => applyMessage(m));
      const unsubErr = ws.onError((err) => {
        if (err === 'unauthorized') {
          toast.error('Unauthorized — please sign in again.');
          router.replace('/');
          return;
        }
        toast.error(err);
      });
      try {
        await ws.connect(projectId, session.access_token);
      } catch {
        // error listener handled UX above
      }

      return () => {
        unsubMsg();
        unsubErr();
      };
    })();

    return () => {
      cancelled = true;
      wsRef.current?.disconnect();
      wsRef.current = null;
      reset();
    };
  }, [projectId, router, setCurrentProject, applyMessage, reset]);

  const handleBuild = useCallback(
    (prompt: string) => {
      if (!wsRef.current) return;
      const sessionId =
        typeof crypto !== 'undefined' && 'randomUUID' in crypto
          ? crypto.randomUUID()
          : `${Date.now()}`;
      startBuilding();
      wsRef.current.build(prompt, sessionId);
    },
    [startBuilding],
  );

  const project = useMemo(() => currentProject, [currentProject]);

  if (!project) {
    return (
      <div className="min-h-screen flex items-center justify-center text-[color:var(--text-muted)] text-sm">
        Loading workspace...
      </div>
    );
  }

  return (
    <div className="h-screen flex flex-col">
      <WorkspaceHeader project={project} />
      <IntentBar onSubmit={handleBuild} />
      <div className="flex-1 min-h-0">
        <PanelGroup direction="horizontal">
          <Panel defaultSize={40} minSize={20}>
            <div className="h-full flex">
              <div className="w-64 shrink-0">
                <FileTree />
              </div>
              <div className="flex-1 min-w-0">
                <MonacoPane />
              </div>
            </div>
          </Panel>
          <PanelResizeHandle className="w-px bg-[color:var(--border)] hover:bg-[color:var(--accent-2)]" />
          <Panel defaultSize={60} minSize={30}>
            <PreviewPane />
          </Panel>
        </PanelGroup>
      </div>
      <AgentLogStream />
    </div>
  );
}
