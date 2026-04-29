import { NextResponse } from 'next/server';
import { createServerClient } from '@supabase/ssr';
import { cookies } from 'next/headers';

export async function GET(request: Request) {
  const { searchParams, origin } = new URL(request.url);
  const code = searchParams.get('code');
  const token_hash = searchParams.get('token_hash');
  const type = searchParams.get('type');
  const errorParam = searchParams.get('error');
  const errorDesc = searchParams.get('error_description');
  const next = searchParams.get('next') ?? '/dashboard';

  // Log every callback hit so we can see what Supabase is sending
  console.log('[auth/callback] URL:', request.url);
  console.log('[auth/callback] code:', code ? `${code.slice(0, 10)}...` : null);
  console.log('[auth/callback] token_hash:', token_hash ? 'present' : null);
  console.log('[auth/callback] error:', errorParam, errorDesc);

  // If Supabase itself returned an error (e.g. redirect URL not whitelisted)
  if (errorParam) {
    console.error('[auth/callback] Supabase error:', errorParam, errorDesc);
    return NextResponse.redirect(`${origin}/?error=${encodeURIComponent(errorDesc ?? errorParam)}`);
  }

  const cookieStore = await cookies();

  // ── OAuth code exchange (GitHub / Google) ──────────────────────────
  if (code) {
    const response = NextResponse.redirect(`${origin}${next}`);

    const supabase = createServerClient(
      process.env.NEXT_PUBLIC_SUPABASE_URL!,
      process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
      {
        cookies: {
          getAll() {
            return cookieStore.getAll();
          },
          setAll(cookiesToSet) {
            cookiesToSet.forEach(({ name, value, options }) => {
              response.cookies.set(name, value, options);
            });
          },
        },
      },
    );

    const { data, error } = await supabase.auth.exchangeCodeForSession(code);
    console.log('[auth/callback] exchangeCodeForSession → user:', data?.user?.id ?? null, 'error:', error?.message ?? null);

    if (!error && data.user) {
      console.log('[auth/callback] ✅ Success, redirecting to', next);
      return response;
    }
    console.error('[auth/callback] ❌ Exchange failed:', error?.message);
    return NextResponse.redirect(`${origin}/?error=${encodeURIComponent(error?.message ?? 'exchange_failed')}`);
  }

  // ── Email magic link / OTP ─────────────────────────────────────────
  if (token_hash && type) {
    const response = NextResponse.redirect(`${origin}${next}`);

    const supabase = createServerClient(
      process.env.NEXT_PUBLIC_SUPABASE_URL!,
      process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
      {
        cookies: {
          getAll() {
            return cookieStore.getAll();
          },
          setAll(cookiesToSet) {
            cookiesToSet.forEach(({ name, value, options }) => {
              response.cookies.set(name, value, options);
            });
          },
        },
      },
    );

    const { error } = await supabase.auth.verifyOtp({
      token_hash,
      type: type as 'email' | 'magiclink' | 'recovery' | 'invite' | 'signup',
    });
    console.log('[auth/callback] verifyOtp error:', error?.message ?? null);

    if (!error) {
      return response;
    }
    return NextResponse.redirect(`${origin}/?error=${encodeURIComponent(error.message)}`);
  }

  console.warn('[auth/callback] No code or token_hash — bad callback');
  return NextResponse.redirect(`${origin}/?error=missing_params`);
}
