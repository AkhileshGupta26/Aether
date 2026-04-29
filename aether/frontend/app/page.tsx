'use client';

import { useState, useEffect } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { Github, Sparkles, Mail, ArrowRight, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { createClient } from '@/lib/supabase/client';
import type { SupabaseClient } from '@supabase/supabase-js';
import { motion } from 'framer-motion';

import { Suspense } from 'react';

function SearchParamsHandler() {
  const searchParams = useSearchParams();
  
  useEffect(() => {
    const error = searchParams.get('error');
    if (error) {
      toast.error(`Auth error: ${decodeURIComponent(error)}`);
    }
  }, [searchParams]);

  return null;
}

function HomeContent() {
  const router = useRouter();
  const [mounted, setMounted] = useState(false);
  const [supabase, setSupabase] = useState<SupabaseClient | null>(null);
  const [email, setEmail] = useState('');
  const [emailSent, setEmailSent] = useState(false);
  const [loading, setLoading] = useState(false);
  const [tab, setTab] = useState<'oauth' | 'email'>('email');

  useEffect(() => {
    try {
      const client = createClient();
      setSupabase(client);
      setMounted(true);

      // Check existing session
      client.auth.getSession().then(({ data, error: sessionError }) => {
        if (sessionError) {
          console.error('Auth session error:', sessionError);
          return;
        }
        if (data.session) router.replace('/dashboard');
      }).catch(err => {
        console.error('Auth promise rejected:', err);
      });

      // Listen for auth state changes
      const { data: { subscription } } = client.auth.onAuthStateChange((event, session) => {
        console.log('[page] auth state change:', event, session?.user?.id);
        if ((event === 'SIGNED_IN' || event === 'TOKEN_REFRESHED') && session) {
          router.replace('/dashboard');
        }
      });

      return () => subscription.unsubscribe();
    } catch (err) {
      console.error('Supabase client creation failed:', err);
      setMounted(true);
    }
  }, [router]);

  const signInWithOAuth = async (provider: 'google' | 'github') => {
    if (!supabase) return;
    try {
      const { error } = await supabase.auth.signInWithOAuth({
        provider,
        options: {
          redirectTo: `${window.location.origin}/auth/callback`,
        },
      });
      if (error) {
        toast.error(`Login failed: ${error.message}. Try email login instead.`);
      }
    } catch (err) {
      console.error('Sign in crash:', err);
      toast.error('OAuth sign in failed. Please use email login below.');
    }
  };

  const signInWithEmail = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!supabase || !email.trim() || loading) return;
    setLoading(true);
    try {
      const { error } = await supabase.auth.signInWithOtp({
        email: email.trim(),
        options: {
          emailRedirectTo: `${window.location.origin}/auth/callback`,
        },
      });
      if (error) {
        toast.error(`Failed to send magic link: ${error.message}`);
      } else {
        setEmailSent(true);
        toast.success('Magic link sent! Check your email inbox.');
      }
    } catch (err) {
      console.error('Email sign in crash:', err);
      toast.error('An unexpected error occurred. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  if (!mounted) return (
    <div className="min-h-screen flex items-center justify-center bg-[#0a0a0f]">
      <div className="animate-pulse text-accent">Initializing...</div>
    </div>
  );

  return (
    <main className="relative min-h-screen flex items-center justify-center px-6 overflow-hidden bg-[#050505] selection:bg-indigo-500/30">
      {/* Premium Background Elements */}
      <div className="fixed inset-0 z-0 pointer-events-none">
        <div className="absolute top-[-20%] left-[-10%] w-[50%] h-[50%] rounded-full bg-indigo-600/10 blur-[150px] animate-pulse" />
        <div className="absolute bottom-[-20%] right-[-10%] w-[50%] h-[50%] rounded-full bg-violet-600/10 blur-[150px] animate-pulse" style={{ animationDelay: '2s' }} />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[80%] h-[80%] bg-[url('/noise.svg')] opacity-[0.04] mix-blend-overlay" />
      </div>

      <motion.div 
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.8, ease: [0.16, 1, 0.3, 1] }}
        className="relative z-10 max-w-[420px] w-full space-y-8 p-10 rounded-[2rem] bg-zinc-950/40 backdrop-blur-3xl border border-white/[0.05] shadow-2xl"
      >
        {/* Logo */}
        <div className="space-y-4 text-center">
          <motion.div 
            initial={{ scale: 0.8, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ delay: 0.2, duration: 0.5, type: 'spring' }}
            className="w-16 h-16 mx-auto rounded-2xl bg-gradient-to-tr from-indigo-500 to-violet-500 flex items-center justify-center shadow-[0_0_40px_rgba(99,102,241,0.3)]"
          >
            <Sparkles className="w-8 h-8 text-white" />
          </motion.div>
          <h1 className="text-4xl font-semibold tracking-tight text-transparent bg-clip-text bg-gradient-to-br from-white to-white/60">
            Aether
          </h1>
          <p className="text-zinc-400 text-lg">
            Describe it. We build it.
          </p>
        </div>

        <div className="flex gap-1 p-1.5 rounded-xl bg-black/40 border border-white/[0.04] backdrop-blur-md">
          <button
            onClick={() => setTab('email')}
            className={`flex-1 h-10 rounded-lg text-sm font-semibold transition-all duration-200 ${
              tab === 'email'
                ? 'bg-white/10 text-white shadow-sm'
                : 'text-zinc-500 hover:text-zinc-300'
            }`}
          >
            Email
          </button>
          <button
            onClick={() => setTab('oauth')}
            className={`flex-1 h-10 rounded-lg text-sm font-semibold transition-all duration-200 ${
              tab === 'oauth'
                ? 'bg-white/10 text-white shadow-sm'
                : 'text-zinc-500 hover:text-zinc-300'
            }`}
          >
            GitHub
          </button>
        </div>

        {tab === 'email' && (
          <div className="space-y-5 animate-in fade-in slide-in-from-bottom-2 duration-300">
            {emailSent ? (
              <div className="p-6 rounded-2xl bg-white/[0.02] border border-white/[0.05] text-center space-y-3">
                <div className="w-12 h-12 mx-auto rounded-full bg-indigo-500/10 flex items-center justify-center">
                  <Mail className="w-6 h-6 text-indigo-400" />
                </div>
                <p className="text-white font-medium">Check your inbox</p>
                <p className="text-zinc-400 text-sm leading-relaxed">
                  We sent a magic link to <span className="text-indigo-400 font-medium">{email}</span>.
                </p>
                <button
                  onClick={() => { setEmailSent(false); setEmail(''); }}
                  className="text-zinc-500 text-xs hover:text-white mt-4 transition-colors"
                >
                  Use a different email
                </button>
              </div>
            ) : (
              <form onSubmit={signInWithEmail} className="space-y-4">
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  required
                  autoFocus
                  className="w-full h-12 px-5 rounded-xl bg-black/40 border border-white/[0.08] text-white placeholder:text-zinc-600 outline-none focus:border-indigo-500/50 focus:bg-white/[0.02] transition-all duration-200"
                />
                <button
                  type="submit"
                  disabled={!email.trim() || loading}
                  className="w-full h-12 rounded-xl bg-white text-black font-semibold flex items-center justify-center gap-2 hover:bg-zinc-200 disabled:opacity-50 transition-all duration-200 shadow-[0_0_20px_rgba(255,255,255,0.1)] hover:shadow-[0_0_30px_rgba(255,255,255,0.2)]"
                >
                  {loading ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <>
                      Continue with Email
                      <ArrowRight className="w-4 h-4" />
                    </>
                  )}
                </button>
              </form>
            )}
          </div>
        )}

        {tab === 'oauth' && (
          <div className="space-y-4 animate-in fade-in slide-in-from-bottom-2 duration-300">
            <button
              data-testid="sign-in-github-button"
              onClick={() => signInWithOAuth('github')}
              className="w-full h-12 rounded-xl bg-[#24292F] hover:bg-[#2f363d] text-white font-medium transition-all duration-200 flex items-center justify-center gap-3 shadow-lg shadow-black/20"
            >
              <Github className="w-5 h-5" />
              Continue with GitHub
            </button>
          </div>
        )}

        {process.env.NEXT_PUBLIC_ENVIRONMENT === 'test' && (
          <div className="pt-4 border-t border-white/[0.04]">
            <button
              onClick={() => {
                // Store test token for api.ts and websocket.ts to pick up
                sessionStorage.setItem('aether_test_token', 'test-token');
                router.replace('/dashboard');
              }}
              className="w-full h-10 rounded-xl bg-indigo-500/10 text-indigo-400 text-xs font-bold uppercase tracking-widest hover:bg-indigo-500/20 transition-all border border-indigo-500/20"
            >
              🚀 Dev Bypass
            </button>
          </div>
        )}

        <p className="text-xs text-zinc-500 text-center pt-2">
          By continuing, you agree to our Terms of Service.
        </p>
      </motion.div>
    </main>
  );
}

export default function Home() {
  return (
    <Suspense fallback={
      <div className="min-h-screen flex items-center justify-center bg-[#0a0a0f]">
        <div className="animate-pulse text-accent">Loading...</div>
      </div>
    }>
      <SearchParamsHandler />
      <HomeContent />
    </Suspense>
  );
}
