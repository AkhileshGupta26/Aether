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
  const testToken = typeof window !== 'undefined' ? sessionStorage.getItem('aether_test_token') : null;
  const token = session?.access_token || testToken;

  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  if (init?.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  // We use relative paths here so that Next.js rewrites proxy the request to the backend.
  // This bypasses any browser CORS issues.
  console.log('api request:', path);
  const res = await fetch(path, { ...init, headers });

  if (res.status === 401) {
    await supabase.auth.signOut();
    if (typeof window !== 'undefined' && window.location.pathname !== '/') {
      window.location.href = '/';
    }
    throw new Error('unauthorized');
  }
  if (!res.ok) {
    const body = await res.text().catch(() => '');
    throw new Error(`${res.status} ${body}`);
  }
  if (res.status === 204) return null as T;
  return (await res.json()) as T;
}
