import { test as base, type Page } from '@playwright/test';
import { createClient } from '@supabase/supabase-js';

type Fixtures = {
  authedPage: Page;
};

/**
 * Seeds auth via Supabase admin API: creates a disposable user, injects
 * session tokens into localStorage before page load, cleans up after.
 *
 * Required env (tests/.env.e2e — DO NOT COMMIT):
 *   E2E_BASE_URL=http://127.0.0.1:3000
 *   NEXT_PUBLIC_SUPABASE_URL=...
 *   SUPABASE_SERVICE_ROLE_KEY=...
 */
export const test = base.extend<Fixtures>({
  authedPage: async ({ page }, use) => {
    const url = process.env.NEXT_PUBLIC_SUPABASE_URL!;
    const srv = process.env.SUPABASE_SERVICE_ROLE_KEY!;
    const admin = createClient(url, srv, { auth: { persistSession: false } });

    const email = `e2e+${Date.now()}@aether.test`;
    const password = 'Aether-E2E-' + Math.random().toString(36).slice(2);

    const { data: created, error: cErr } = await admin.auth.admin.createUser({
      email,
      password,
      email_confirm: true,
    });
    if (cErr || !created.user) throw cErr ?? new Error('user create failed');

    const { data: sess, error: sErr } = await admin.auth.signInWithPassword({
      email,
      password,
    });
    if (sErr || !sess.session) throw sErr ?? new Error('sign-in failed');

    await page.addInitScript(
      ([access, refresh, userId]) => {
        const key =
          Object.keys(localStorage).find((k) => k.startsWith('sb-')) ?? 'sb-auth-token';
        localStorage.setItem(
          key,
          JSON.stringify({
            access_token: access,
            refresh_token: refresh,
            user: { id: userId },
            expires_at: Math.floor(Date.now() / 1000) + 3600,
          }),
        );
      },
      [sess.session.access_token, sess.session.refresh_token, created.user.id],
    );

    await use(page);

    await admin.auth.admin.deleteUser(created.user.id);
  },
});

export { expect } from '@playwright/test';
