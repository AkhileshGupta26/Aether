'use client';

import { useEffect, useRef, useState } from 'react';
import { useRouter } from 'next/navigation';
import { LogOut, Plus, Sparkles, Zap, CreditCard, ChevronDown, User, Settings, LayoutGrid } from 'lucide-react';
import { createClient } from '@/lib/supabase/client';
import { api } from '@/lib/api';
import { useStore } from '@/lib/store';
import { ProjectCard } from '@/components/ProjectCard';
import { NewProjectModal } from '@/components/NewProjectModal';
import type { Project } from '@/lib/types';
import { motion } from 'framer-motion';

export default function Dashboard() {
  const router = useRouter();
  const supabaseRef = useRef(createClient());
  const supabase = supabaseRef.current;
  const projects = useStore((s) => s.projects);
  const setProjects = useStore((s) => s.setProjects);
  const [user, setUser] = useState<{
    email?: string | null;
    display_name?: string | null;
    avatar_url?: string | null;
  } | null>(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [credits, setCredits] = useState(150);
  const [searchQuery, setSearchQuery] = useState('');

  const filteredProjects = projects.filter((p) =>
    p.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    p.description?.toLowerCase().includes(searchQuery.toLowerCase())
  );

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const { data: { user: authUser }, error } = await supabase.auth.getUser();
      const testToken = sessionStorage.getItem('aether_test_token');
      
      if (!authUser && !testToken) {
        router.replace('/');
        return;
      }
      if (cancelled) return;

      const profile = authUser ? {
        email: authUser.email,
        display_name: (authUser.user_metadata?.name as string) ?? null,
        avatar_url: (authUser.user_metadata?.avatar_url as string) ?? null,
      } : {
        email: 'test@example.com',
        display_name: 'Test User (Dev)',
        avatar_url: null,
      };
      setUser(profile);

      try {
        // Sync profile to DB
        await api('/api/users/sync', { method: 'POST', body: JSON.stringify(profile) });
        // Get real credits
        const userData = await api<{ credits: number }>('/api/users/me');
        if (!cancelled) setCredits(userData.credits);

        const list = await api<Project[]>('/api/projects');
        if (!cancelled) setProjects(list);
      } catch (e) {
        console.error('Failed to sync/fetch user data:', e);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [router, supabase, setProjects]);

  const signOut = async () => {
    try {
      sessionStorage.removeItem('aether_test_token');
      await supabase.auth.signOut();
    } catch (err) {
      console.error('Sign out error:', err);
    } finally {
      router.replace('/');
    }
  };

  return (
    <div className="min-h-screen bg-[#050505] text-white selection:bg-indigo-500/30">
      {/* Premium Background Elements */}
      <div className="fixed inset-0 z-0 pointer-events-none overflow-hidden">
        <div className="absolute top-[-20%] left-[-10%] w-[50%] h-[50%] rounded-full bg-indigo-600/10 blur-[150px]" />
        <div className="absolute bottom-[-20%] right-[-10%] w-[50%] h-[50%] rounded-full bg-violet-600/10 blur-[150px]" />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-full h-full bg-[url('/noise.svg')] opacity-[0.03] mix-blend-overlay" />
      </div>

      <header className="sticky top-0 z-40 w-full border-b border-white/[0.04] bg-[#050505]/70 backdrop-blur-2xl supports-[backdrop-filter]:bg-[#050505]/40">
        <div className="max-w-7xl mx-auto h-20 flex items-center justify-between px-6">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-xl bg-gradient-to-tr from-indigo-500 to-violet-500 flex items-center justify-center shadow-lg shadow-indigo-500/20">
              <Sparkles className="w-4 h-4 text-white" />
            </div>
            <span className="font-semibold text-xl tracking-tight text-transparent bg-clip-text bg-gradient-to-r from-white to-white/70">Aether</span>
          </div>
          
          <div className="flex items-center gap-6">
            {/* Credits Pill */}
            <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-full bg-white/[0.03] border border-white/[0.08] hover:bg-white/[0.05] transition-colors cursor-pointer group">
              <Zap className="w-4 h-4 text-amber-400 group-hover:scale-110 transition-transform" />
              <span className="text-sm font-medium text-amber-50">{credits} Credits</span>
              <div className="w-px h-4 bg-white/10 mx-1" />
              <button className="text-xs font-semibold text-indigo-400 hover:text-indigo-300 transition-colors uppercase tracking-wider">Buy</button>
            </div>

            <div className="w-px h-6 bg-white/[0.08]" />

            {/* User Profile Dropdown */}
            <div className="relative">
              <button 
                onClick={() => setProfileOpen(!profileOpen)}
                className="flex items-center gap-3 p-1.5 rounded-full hover:bg-white/[0.05] transition-colors border border-transparent hover:border-white/[0.05]"
              >
                {user?.avatar_url ? (
                  <img src={user.avatar_url} alt="" className="w-9 h-9 rounded-full object-cover border border-white/[0.08] shadow-sm" />
                ) : (
                  <div className="w-9 h-9 rounded-full bg-gradient-to-br from-zinc-800 to-zinc-900 border border-white/[0.08] flex items-center justify-center shadow-sm">
                    <User className="w-4 h-4 text-zinc-400" />
                  </div>
                )}
                <ChevronDown className={`w-4 h-4 text-zinc-500 transition-transform duration-200 hidden sm:block ${profileOpen ? 'rotate-180' : ''}`} />
              </button>

              {/* Dropdown Menu */}
              {profileOpen && (
                <div className="absolute right-0 mt-3 w-64 rounded-2xl bg-zinc-900/90 backdrop-blur-xl border border-white/[0.08] shadow-2xl overflow-hidden animate-in fade-in slide-in-from-top-2 origin-top-right z-50">
                  <div className="p-4 border-b border-white/[0.04] bg-white/[0.02]">
                    <p className="text-sm font-medium text-white truncate">{user?.display_name || 'User'}</p>
                    <p className="text-xs text-zinc-400 truncate mt-0.5">{user?.email}</p>
                  </div>
                  
                  <div className="p-2">
                    <div className="sm:hidden mb-2 p-3 rounded-xl bg-white/[0.02] border border-white/[0.04] flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <Zap className="w-4 h-4 text-amber-400" />
                        <span className="text-sm font-medium">{credits} Credits</span>
                      </div>
                      <button className="text-xs font-semibold text-indigo-400">BUY</button>
                    </div>

                    <button className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm text-zinc-300 hover:text-white hover:bg-white/[0.04] transition-colors">
                      <LayoutGrid className="w-4 h-4" />
                      Dashboard
                    </button>
                    <button className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm text-zinc-300 hover:text-white hover:bg-white/[0.04] transition-colors">
                      <CreditCard className="w-4 h-4" />
                      Billing & Credits
                    </button>
                    <button className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm text-zinc-300 hover:text-white hover:bg-white/[0.04] transition-colors">
                      <Settings className="w-4 h-4" />
                      Settings
                    </button>
                  </div>
                  
                  <div className="p-2 border-t border-white/[0.04]">
                    <button
                      onClick={signOut}
                      className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm text-rose-400 hover:text-rose-300 hover:bg-rose-400/10 transition-colors"
                    >
                      <LogOut className="w-4 h-4" />
                      Sign out
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </header>

      <main className="relative z-10 max-w-7xl mx-auto px-6 pt-16">
        <motion.div 
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="flex flex-col md:flex-row md:items-end justify-between mb-16 gap-6"
        >
          <div className="space-y-2">
            <h1 className="text-4xl md:text-5xl font-semibold tracking-tight text-transparent bg-clip-text bg-gradient-to-br from-white to-white/50">
              Your Workspace
            </h1>
            <p className="text-zinc-400 text-base md:text-lg max-w-xl">
              Design, build, and deploy AI-powered applications in seconds.
            </p>
          </div>
          
          <div className="flex flex-col sm:flex-row items-center gap-4">
            <div className="relative w-full sm:w-64 group">
              <div className="absolute inset-y-0 left-3 flex items-center pointer-events-none">
                <Sparkles className="w-4 h-4 text-zinc-500 group-focus-within:text-indigo-400 transition-colors" />
              </div>
              <input
                type="text"
                placeholder="Search projects..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full h-12 pl-10 pr-4 rounded-2xl bg-white/[0.03] border border-white/[0.06] text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/50 focus:bg-white/[0.05] transition-all"
              />
            </div>
            <button
              onClick={() => setModalOpen(true)}
              className="h-12 w-full sm:w-auto px-6 rounded-2xl bg-white text-black text-sm font-semibold flex items-center justify-center gap-2 hover:bg-zinc-200 transition-all active:scale-[0.98] shadow-[0_0_40px_rgba(255,255,255,0.15)]"
            >
              <Plus className="w-4 h-4" />
              Create Project
            </button>
          </div>
        </motion.div>

        {filteredProjects.length === 0 ? (
          <motion.div 
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: 0.2, duration: 0.5 }}
            className="relative overflow-hidden rounded-3xl border border-white/[0.04] bg-white/[0.01] p-12 md:p-32 text-center group"
          >
            <div className="absolute inset-0 bg-gradient-to-b from-white/[0.03] to-transparent pointer-events-none" />
            <div className="absolute inset-0 bg-[url('/noise.svg')] opacity-[0.02] mix-blend-overlay pointer-events-none" />
            
            <div className="relative z-10 max-w-md mx-auto space-y-8">
              <div className="w-20 h-20 mx-auto rounded-3xl bg-gradient-to-tr from-white/[0.05] to-white/[0.01] border border-white/[0.08] shadow-2xl flex items-center justify-center group-hover:scale-105 transition-transform duration-500">
                <Sparkles className="w-10 h-10 text-white/50 group-hover:text-white/80 transition-colors duration-500" />
              </div>
              <div className="space-y-3">
                <h2 className="text-2xl font-medium text-white tracking-tight">
                  {searchQuery ? 'No matching projects' : 'Start your journey'}
                </h2>
                <p className="text-zinc-400 text-base leading-relaxed">
                  {searchQuery 
                    ? `No projects found for "${searchQuery}". Try a different search term.`
                    : 'Describe your dream application in plain English. Aether will architect, write, and deploy it instantly.'}
                </p>
              </div>
              {!searchQuery && (
                <button
                  onClick={() => setModalOpen(true)}
                  className="inline-flex items-center gap-2 text-sm font-semibold text-indigo-400 hover:text-indigo-300 transition-colors"
                >
                  Launch your first app <Plus className="w-4 h-4" />
                </button>
              )}
            </div>
          </motion.div>
        ) : (
          <motion.div 
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.2, duration: 0.5 }}
            className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6"
          >
            {filteredProjects.map((p) => (
              <ProjectCard key={p.id} project={p} />
            ))}
          </motion.div>
        )}
      </main>

      <NewProjectModal open={modalOpen} onClose={() => setModalOpen(false)} />
      
      {/* Click outside to close dropdown */}
      {profileOpen && (
        <div 
          className="fixed inset-0 z-30"
          onClick={() => setProfileOpen(false)}
        />
      )}
    </div>
  );
}
