'use client';

import { motion, AnimatePresence } from 'framer-motion';
import { Sparkles, Loader2, Code2, Compass, Bug, CheckCircle2, Terminal } from 'lucide-react';
import { useWorkspace } from '@/lib/workspace-store';
import { useEffect, useState } from 'react';

const AGENT_DATA = {
  architect: { label: 'Architecting', icon: Compass, color: '#a78bfa', desc: 'Designing system topology...' },
  planning: { label: 'Planning', icon: Compass, color: '#f472b6', desc: 'Crafting implementation roadmap...' },
  planner: { label: 'Planning', icon: Compass, color: '#f472b6', desc: 'Crafting implementation roadmap...' },
  developer: { label: 'Developing', icon: Code2, color: '#60a5fa', desc: 'Synthesizing source code...' },
  reviewing: { label: 'Reviewing', icon: CheckCircle2, color: '#34d399', desc: 'Polishing for production...' },
  reviewer: { label: 'Reviewing', icon: CheckCircle2, color: '#34d399', desc: 'Polishing for production...' },
  sandbox_create: { label: 'Sandbox', icon: Loader2, color: '#94a3b8', desc: 'Provisioning secure environment...' },
  install: { label: 'Installing', icon: Terminal, color: '#94a3b8', desc: 'Resolving dependencies...' },
  build: { label: 'Building', icon: Loader2, color: '#60a5fa', desc: 'Compiling application...' },
  debugger: { label: 'Debugging', icon: Bug, color: '#fbbf24', desc: 'Fixing build inconsistencies...' },
  system: { label: 'System', icon: Loader2, color: '#94a3b8', desc: 'Coordinating pipeline...' },
};

export function BuildingOverlay() {
  const isBuilding = useWorkspace((s) => s.isBuilding);
  const phase = useWorkspace((s) => s.phase);
  const progress = useWorkspace((s) => s.progress);
  const logs = useWorkspace((s) => s.logs);
  
  const [timeLeft, setTimeLeft] = useState<number | null>(null);

  // Heuristic for expected time
  useEffect(() => {
    if (!isBuilding) {
      setTimeLeft(null);
      return;
    }
    // Simple heuristic: architecture is fast, dev is slow, build is medium
    // Total approx 2-3 mins
    const remaining = (1 - progress) * 120; // 120s base
    setTimeLeft(Math.max(10, Math.round(remaining)));
  }, [isBuilding, progress]);

  if (!isBuilding) return null;

  const currentAgent = (phase?.toLowerCase() as keyof typeof AGENT_DATA) || 'system';
  const cfg = AGENT_DATA[currentAgent] || AGENT_DATA.system;

  return (
    <AnimatePresence>
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        className="fixed inset-0 z-[100] flex items-center justify-center bg-[#050505]/80 backdrop-blur-xl"
      >
        {/* Particle Magic */}
        <div className="absolute inset-0 overflow-hidden pointer-events-none">
          {[...Array(20)].map((_, i) => (
            <motion.div
              key={i}
              initial={{ 
                x: Math.random() * 100 + '%', 
                y: Math.random() * 100 + '%',
                scale: 0,
                opacity: 0 
              }}
              animate={{ 
                y: [null, '-20%'],
                scale: [0, 1, 0],
                opacity: [0, 0.5, 0]
              }}
              transition={{ 
                duration: 2 + Math.random() * 3,
                repeat: Infinity,
                delay: Math.random() * 5
              }}
              className="absolute w-1 h-1 rounded-full bg-indigo-500/30 blur-[2px]"
            />
          ))}
        </div>

        <div className="relative w-full max-w-md p-8 flex flex-col items-center text-center">
          {/* Animated Ring */}
          <div className="relative w-32 h-32 mb-8">
            <svg className="w-full h-full rotate-[-90deg]">
              <circle
                cx="64"
                cy="64"
                r="60"
                fill="none"
                stroke="white"
                strokeWidth="2"
                className="opacity-[0.03]"
              />
              <motion.circle
                cx="64"
                cy="64"
                r="60"
                fill="none"
                stroke={cfg.color}
                strokeWidth="2"
                strokeDasharray="377"
                initial={{ strokeDashoffset: 377 }}
                animate={{ strokeDashoffset: 377 - (377 * (progress || 0)) }}
                transition={{ duration: 0.5, ease: 'easeOut' }}
              />
            </svg>
            <div className="absolute inset-0 flex items-center justify-center">
              <cfg.icon className="w-8 h-8" style={{ color: cfg.color }} />
            </div>
          </div>

          <motion.div
            key={phase}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="space-y-2 mb-8"
          >
            <h2 className="text-2xl font-semibold tracking-tight text-white flex items-center justify-center gap-2">
              <Sparkles className="w-5 h-5 text-amber-400" />
              {cfg.label}
            </h2>
            <p className="text-zinc-400 text-sm">{cfg.desc}</p>
          </motion.div>

          <div className="w-full bg-white/[0.03] border border-white/[0.05] rounded-2xl p-4 space-y-4">
            <div className="flex justify-between text-[10px] uppercase tracking-widest font-semibold">
              <span className="text-zinc-500">Progress</span>
              <span className="text-white">{Math.round(progress * 100)}%</span>
            </div>
            <div className="h-1.5 w-full bg-white/[0.03] rounded-full overflow-hidden">
              <motion.div 
                className="h-full bg-white"
                animate={{ width: `${progress * 100}%` }}
              />
            </div>
            <div className="flex justify-between items-center pt-2">
              <span className="text-[10px] text-zinc-500 uppercase tracking-widest font-semibold">
                Est. Time
              </span>
              <span className="text-xs font-mono text-white/80">
                {timeLeft ? `~${Math.floor(timeLeft / 60)}m ${timeLeft % 60}s` : 'Calculating...'}
              </span>
            </div>
          </div>

          <div className="mt-8 text-[10px] text-zinc-600 font-mono italic">
            {logs.length > 0 && logs[logs.length - 1].type === 'log' ? (
               `> ${logs[logs.length - 1].content}`
            ) : (
              'Initializing agent swarm...'
            )}
          </div>
        </div>
      </motion.div>
    </AnimatePresence>
  );
}
