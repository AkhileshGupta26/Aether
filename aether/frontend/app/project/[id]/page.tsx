'use client';

import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { Panel, PanelGroup, PanelResizeHandle } from 'react-resizable-panels';
import { toast } from 'sonner';

import dynamic from 'next/dynamic';

const MonacoPane = dynamic(() => import('@/components/MonacoPane').then(m => m.MonacoPane), { ssr: false });
const PreviewPane = dynamic(() => import('@/components/PreviewPane').then(m => m.PreviewPane), { ssr: false });
import { WorkspaceHeader } from '@/components/WorkspaceHeader';
import { IntentBar } from '@/components/IntentBar';
import { FileTree } from '@/components/FileTree';
import { AgentLogStream } from '@/components/AgentLogStream';
import { BuildingOverlay } from '@/components/BuildingOverlay';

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
  const [hasGithubToken, setHasGithubToken] = useState(false);

  const wsRef = useRef<AetherWebSocket | null>(null);

  useEffect(() => {
    let cancelled = false;

    (async () => {
      const supabase = createClient();
      const {
        data: { session },
      } = await supabase.auth.getSession();
      const testToken = sessionStorage.getItem('aether_test_token');

      if (!session && !testToken) {
        router.replace('/');
        return;
      }

      try {
        // Fetch user to check GitHub connectivity
        const user = await api<{ github_token?: string }>('/api/users/me');
        if (!cancelled) setHasGithubToken(!!user.github_token);

        const project = await api<Project & { logs: AgentLog[] }>(
          `/api/projects/${projectId}`,
        );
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
        const unsubMsg = ws.onMessage((m) => {
          if (m.type === 'error') {
            const errorMsg = typeof m.content === 'object' && m.content !== null && 'message' in m.content 
              ? (m.content as { message: string }).message 
              : 'Build failed';
            toast.error(errorMsg);
            toast.success('Credits refunded to your account', { icon: '🔄' });
          }
          applyMessage(m);
        });
        const unsubErr = ws.onError((err) => {
          if (err === 'unauthorized') {
            toast.error('Unauthorized — please sign in again.');
            router.replace('/');
            return;
          }
          toast.error(err);
        });
        await ws.connect(projectId, session?.access_token || testToken || '');

        return () => {
          unsubMsg();
          unsubErr();
        };
      } catch (e) {
        if (!cancelled) {
          toast.error(e instanceof Error ? e.message : 'failed to load project');
          router.replace('/dashboard');
        }
      }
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
      toast.info('Build started: 10 credits deducted', { icon: '✨' });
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
    <div className="h-screen flex flex-col bg-[#050505] overflow-hidden text-white selection:bg-indigo-500/30">
      <div className="fixed inset-0 z-0 pointer-events-none overflow-hidden">
        <div className="absolute top-[-20%] left-[-10%] w-[50%] h-[50%] rounded-full bg-indigo-600/10 blur-[150px]" />
        <div className="absolute bottom-[-20%] right-[-10%] w-[50%] h-[50%] rounded-full bg-violet-600/10 blur-[150px]" />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-full h-full bg-[url('/noise.svg')] opacity-[0.03] mix-blend-overlay" />
      </div>

      <WorkspaceHeader project={project} hasGithubToken={hasGithubToken} />
      <IntentBar onSubmit={handleBuild} />
      
      <div className="flex-1 min-h-0 z-10 px-6 pb-6">
        <div className="h-full w-full rounded-2xl border border-white/[0.06] bg-[#0a0a0a]/80 backdrop-blur-xl shadow-2xl overflow-hidden">
          <PanelGroup direction="horizontal">
            <Panel defaultSize={18} minSize={12} maxSize={30}>
              <FileTree />
            </Panel>
            <PanelResizeHandle className="w-px bg-white/[0.06] hover:bg-indigo-500/50 hover:w-1 transition-colors" />
            <Panel defaultSize={41} minSize={30}>
              <MonacoPane />
            </Panel>
            <PanelResizeHandle className="w-px bg-white/[0.06] hover:bg-indigo-500/50 hover:w-1 transition-colors" />
            <Panel defaultSize={41} minSize={30}>
              <PreviewPane />
            </Panel>
          </PanelGroup>
        </div>
      </div>
      <AgentLogStream />
      <BuildingOverlay />
    </div>
  );
}
