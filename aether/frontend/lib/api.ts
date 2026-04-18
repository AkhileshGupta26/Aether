import { createClient } from './supabase/client';

export async function api<T = unknown>(
  path: string,
  init?: RequestInit,
): Promise<T> {
  const supabase = createClient();
  const {
    data: { session },
  } = await supabase.auth.getSession();

  const headers = new Headers(init?.headers);
  if (session?.access_token) {
    headers.set('Authorization', `Bearer ${session.access_token}`);
  }
  if (init?.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const base = process.env.NEXT_PUBLIC_BACKEND_HTTP!;
  const res = await fetch(`${base}${path}`, { ...init, headers });

  if (res.status === 401) {
    await supabase.auth.signOut();
    if (typeof window !== 'undefined') window.location.href = '/';
    throw new Error('unauthorized');
  }
  if (!res.ok) {
    const body = await res.text().catch(() => '');
    throw new Error(`${res.status} ${body}`);
  }
  if (res.status === 204) return null as T;
  return (await res.json()) as T;
}
