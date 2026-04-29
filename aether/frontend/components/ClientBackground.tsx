'use client';

import dynamic from 'next/dynamic';

const Background3D = dynamic(() => import('./Background3D').then(m => m.Background3D), {
  ssr: false,
});

export function ClientBackground() {
  return <Background3D />;
}
