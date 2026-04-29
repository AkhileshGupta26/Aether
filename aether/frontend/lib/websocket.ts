import type { AgentMessage, Project, ProjectStatus } from './types';

type Listener<T> = (v: T) => void;

const BACKOFF_MS = [1000, 2000, 4000];

function resolveWebSocketBase(): string {
  // Always prefer explicit env configuration first
  const configured =
    process.env.NEXT_PUBLIC_BACKEND_WS ||
    process.env.NEXT_PUBLIC_BACKEND_HTTP ||
    process.env.NEXT_PUBLIC_API_URL;

  if (configured) {
    // Ensure it is a ws:// or wss:// URL
    return configured.replace(/^https?/, (p) => (p === 'https' ? 'wss' : 'ws')).replace(/\/$/, '');
  }

  if (typeof window !== 'undefined') {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const hostname = window.location.hostname;
    // Frontend always proxies through Next.js rewrites, but WebSocket cannot be
    // proxied by Next.js — we must connect directly to the backend port.
    // Default backend port is 8000 regardless of what port the frontend is on.
    return `${protocol}//${hostname}:8000`;
  }

  return 'ws://127.0.0.1:8000';
}

export class AetherWebSocket {
  private ws: WebSocket | null = null;
  private queued: string[] = [];
  private authed = false;
  private disposed = false;
  private retries = 0;
  private projectId = '';
  private token = '';

  private msgListeners = new Set<Listener<AgentMessage>>();
  private completeListeners = new Set<Listener<{ previewUrl: string; success: boolean }>>();
  private errorListeners = new Set<Listener<string>>();
  private statusListeners = new Set<Listener<ProjectStatus>>();

  connect(projectId: string, token: string): Promise<void> {
    this.projectId = projectId;
    this.token = token;
    this.disposed = false;
    return this._open();
  }

  private _open(): Promise<void> {
    return new Promise((resolve, reject) => {
      const base = resolveWebSocketBase();
      const ws = new WebSocket(`${base}/ws/build/${this.projectId}`);
      this.ws = ws;
      this.authed = false;

      ws.addEventListener('open', () => {
        ws.send(JSON.stringify({ type: 'auth', token: this.token }));
      });

      ws.addEventListener('message', (ev) => {
        let parsed: unknown;
        try {
          parsed = JSON.parse(ev.data as string);
        } catch {
          return;
        }
        if (!this.authed && this._isAuthOk(parsed)) {
          this.authed = true;
          this.retries = 0;
          this.queued.forEach((m) => ws.send(m));
          this.queued = [];
          resolve();
          return;
        }
        if (this._isAgentMessage(parsed)) {
          this.msgListeners.forEach((cb) => cb(parsed));
          this._handleTerminal(parsed);
        }
      });

      ws.addEventListener('close', (ev) => {
        this.ws = null;
        if (this.disposed) return;
        if (ev.code === 4401) {
          this.errorListeners.forEach((cb) => cb('unauthorized'));
          reject(new Error('unauthorized'));
          return;
        }
        if (ev.code === 4429) {
          this.errorListeners.forEach((cb) => cb('rate_limited'));
          return;
        }
        if (this.retries < BACKOFF_MS.length) {
          const delay = BACKOFF_MS[this.retries++];
          setTimeout(() => {
            if (!this.disposed) this._open().catch(() => void 0);
          }, delay);
        }
      });

      ws.addEventListener('error', () => {
        // 'close' handler will run next; let it decide retry policy.
      });
    });
  }

  build(prompt: string, sessionId: string): void {
    const payload = JSON.stringify({ type: 'build', prompt, session_id: sessionId });
    if (this.authed && this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(payload);
    } else {
      this.queued.push(payload);
    }
  }

  onMessage(cb: Listener<AgentMessage>): () => void {
    this.msgListeners.add(cb);
    return () => this.msgListeners.delete(cb);
  }

  onComplete(cb: Listener<{ previewUrl: string; success: boolean }>): () => void {
    this.completeListeners.add(cb);
    return () => this.completeListeners.delete(cb);
  }

  onError(cb: Listener<string>): () => void {
    this.errorListeners.add(cb);
    return () => this.errorListeners.delete(cb);
  }

  onStatus(cb: Listener<ProjectStatus>): () => void {
    this.statusListeners.add(cb);
    return () => this.statusListeners.delete(cb);
  }

  disconnect(): void {
    this.disposed = true;
    this.ws?.close(1000, 'client_disconnect');
    this.ws = null;
  }

  private _isAuthOk(v: unknown): boolean {
    return (
      typeof v === 'object' &&
      v !== null &&
      (v as { type?: unknown }).type === 'auth_ok'
    );
  }

  private _isAgentMessage(v: unknown): v is AgentMessage {
    if (typeof v !== 'object' || v === null) return false;
    const o = v as Record<string, unknown>;
    return (
      typeof o.agent === 'string' &&
      typeof o.type === 'string' &&
      'content' in o
    );
  }

  private _handleTerminal(m: AgentMessage): void {
    if (m.type === 'status' && typeof m.content === 'object' && m.content !== null) {
      const c = m.content as { phase?: string; preview_url?: string; success?: boolean };
      if (c.phase === 'ready' && typeof c.preview_url === 'string') {
        this.completeListeners.forEach((cb) =>
          cb({ previewUrl: c.preview_url as string, success: !!c.success }),
        );
      }
    }
    if (m.type === 'error') {
      const c = m.content as { message?: string } | string;
      const msg = typeof c === 'string' ? c : c?.message ?? 'build error';
      this.errorListeners.forEach((cb) => cb(msg));
    }
  }
}

export type { Project };
