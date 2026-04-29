import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import { Toaster } from 'sonner';
import './globals.css';

const inter = Inter({ subsets: ['latin'] });

import { ClientBackground } from '@/components/ClientBackground';

export const metadata: Metadata = {
  title: 'Aether — Build with AI',
  description: 'Describe it. We build it.',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark" suppressHydrationWarning>
      <body className={`${inter.className} relative overflow-x-hidden`} suppressHydrationWarning>
        <ClientBackground />
        
        {/* Modern Background Effects */}
        <div className="fixed inset-0 -z-10 pointer-events-none overflow-hidden mix-blend-screen">
          <div className="absolute top-[-10%] left-[-10%] w-[40%] h-[40%] rounded-full bg-indigo-500/10 blur-[120px]" />
          <div className="absolute bottom-[-10%] right-[-10%] w-[40%] h-[40%] rounded-full bg-violet-500/10 blur-[120px]" />
          <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-full h-full bg-[radial-gradient(#ffffff03_1px,transparent_1px)] [background-size:32px_32px]" />
        </div>
        
        {children}
        <Toaster theme="dark" position="top-center" closeButton />
      </body>
    </html>
  );
}
