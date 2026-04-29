'use client';

import { useRef, useState } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { Points, PointMaterial } from '@react-three/drei';
import * as random from 'maath/random/dist/maath-random.esm';

function StarField(props: any) {
  const ref = useRef<any>(null);
  
  // Reduce point count for performance
  const [sphere] = useState(() => random.inSphere(new Float32Array(2000 * 3), { radius: 1.5 }) as Float32Array);

  useFrame((state, delta) => {
    if (ref.current) {
      ref.current.rotation.x -= delta / 15;
      ref.current.rotation.y -= delta / 25;
    }
  });

  return (
    <group rotation={[0, 0, Math.PI / 4]}>
      <Points ref={ref} positions={sphere} stride={3} frustumCulled={false} {...props}>
        <PointMaterial
          transparent
          color="#8b5cf6"
          size={0.004}
          sizeAttenuation={true}
          depthWrite={false}
        />
      </Points>
    </group>
  );
}

export function Background3D() {
  return (
    <div className="fixed inset-0 z-0 pointer-events-none opacity-50 mix-blend-screen">
      <Canvas 
        camera={{ position: [0, 0, 1] }}
        gl={{ antialias: false, powerPreference: 'low-power' }}
        dpr={[1, 1]} // Lock to 1x DPR to avoid high-res rendering overhead
      >
        <StarField />
      </Canvas>
    </div>
  );
}
