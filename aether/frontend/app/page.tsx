'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { Sparkles } from 'lucide-react';
import { createClient } from '@/lib/supabase/client';

export default function Home() {
  const router = useRouter();
  const supabase = createClient();

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => {
      if (data.session) router.replace('/dashboard');
    });
  }, [router, supabase]);

  const signIn = async (provider: 'google' | 'github') => {
    // Mock login replacing OAuth
    const { error } = await supabase.auth.signInWithPassword({
      email: 'test@aether.local',
      password: 'Password123!',
    });
    if (error) {
      alert("Mock login failed: " + error.message);
    } else {
      router.replace('/dashboard');
    }
  };

  return (
    <main className="min-h-screen flex items-center justify-center px-6">
      <div className="max-w-md w-full space-y-12">
        <div className="space-y-4">
          <Sparkles className="w-14 h-14 text-[color:var(--accent)]" />
          <h1 className="text-5xl font-semibold tracking-tight text-[color:var(--text)]">
            Aether
          </h1>
          <p className="text-lg text-[color:var(--text-muted)]">
            Describe it. We build it.
          </p>
        </div>
        <div className="space-y-3">
          <button
            data-testid="sign-in-google-button"
            onClick={() => signIn('google')}
            className="w-full h-11 rounded-lg bg-[color:var(--surface)] border border-[color:var(--border)] text-[color:var(--text)] hover:bg-[color:var(--surface-2)] font-medium"
            style={{ transitionProperty: 'background-color, border-color', transitionDuration: '150ms' }}
          >
            Continue with Google
          </button>
          <button
            data-testid="sign-in-github-button"
            onClick={() => signIn('github')}
            className="w-full h-11 rounded-lg bg-[color:var(--surface)] border border-[color:var(--border)] text-[color:var(--text)] hover:bg-[color:var(--surface-2)] font-medium"
            style={{ transitionProperty: 'background-color, border-color', transitionDuration: '150ms' }}
          >
            Continue with GitHub
          </button>
        </div>
      </div>
    </main>
  );
}
