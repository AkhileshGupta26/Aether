export type ProjectStatus = 'idle' | 'building' | 'success' | 'error';
export type Agent = 'architect' | 'planner' | 'developer' | 'reviewer' | 'debugger' | 'system';
export type MsgType = 'thinking' | 'code' | 'log' | 'error' | 'status';

export interface Project {
  id: string;
  user_id: string;
  name: string;
  description?: string | null;
  status: ProjectStatus;
  last_prompt?: string | null;
  preview_url?: string | null;
  git_repo_url?: string | null;
  source_files?: Record<string, string> | null;
  created_at: string;
  updated_at: string;
  last_built_at?: string | null;
}

export interface AgentLog {
  id: number;
  project_id: string;
  session_id: string;
  agent: Agent;
  type: MsgType;
  content: unknown;
  created_at: string;
}

export interface AgentMessage {
  agent: Agent;
  type: MsgType;
  content: unknown;
  timestamp: string;
}
