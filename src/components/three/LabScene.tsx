import { OrbitControls } from "@react-three/drei";
import { useFrame } from "@react-three/fiber";
import { useMemo, useRef } from "react";
import * as THREE from "three";

function GlassMaterial() {
  return (
    <meshPhysicalMaterial
      color="#cfe8f5"
      transparent
      opacity={0.28}
      roughness={0.08}
      metalness={0}
      side={THREE.DoubleSide}
      depthWrite={false}
    />
  );
}

function Droplets({ color, active }: { color: string; active: boolean }) {
  const group = useRef<THREE.Group | null>(null);
  useFrame((state) => {
    if (!group.current) return;
    group.current.visible = active;
    if (!active) return;
    const time = state.clock.elapsedTime;
    group.current.children.forEach((child, index) => {
      const cycle = ((time * 1.5 + index * 0.33) % 1 + 1) % 1;
      child.position.y = 1.18 - cycle * 0.72;
      const s = 0.75 + cycle * 0.25;
      child.scale.set(s, s * 1.35, s);
    });
  });
  return (
    <group ref={group} position={[0, 0, 0.15]}>
      {[0, 1, 2].map((index) => (
        <mesh key={index} position={[0, 1.1, 0]}>
          <sphereGeometry args={[0.045, 16, 16]} />
          <meshStandardMaterial color={color} transparent opacity={0.9} roughness={0.25} />
        </mesh>
      ))}
    </group>
  );
}

function StirBar({ spinning }: { spinning: boolean }) {
  const ref = useRef<THREE.Mesh | null>(null);
  useFrame((_, delta) => {
    if (ref.current && spinning) ref.current.rotation.y += delta * 7;
  });
  return (
    <mesh ref={ref} position={[0, 0.23, 0.15]} rotation={[0, 0.5, Math.PI / 2]}>
      <capsuleGeometry args={[0.045, 0.34, 4, 12]} />
      <meshStandardMaterial color="#e2e8f0" roughness={0.35} />
    </mesh>
  );
}

export function LabScene({
  liquidColor,
  fillFraction,
  buretteFraction,
  stirrerOn,
  dispensing,
}: {
  liquidColor: string;
  fillFraction: number;
  buretteFraction: number;
  stirrerOn: boolean;
  dispensing: boolean;
}) {
  const fill = Math.max(0.05, Math.min(1, fillFraction));
  const buretteFill = Math.max(0.02, Math.min(1, buretteFraction));
  const flaskLiquidHeight = 0.78 * fill;
  const flaskTopRadius = 0.3 + fill * 0.44;
  const buretteLiquidHeight = 1.55 * buretteFill;
  const scaleMarks = useMemo(() => Array.from({ length: 11 }, (_, i) => i), []);

  return (
    <>
      <ambientLight intensity={0.8} />
      <directionalLight position={[4, 6, 5]} intensity={1.6} />
      <directionalLight position={[-5, 3, -3]} intensity={0.55} />
      <pointLight position={[0, 3.5, 2.5]} intensity={10} />
      <OrbitControls makeDefault enablePan={false} minDistance={3.2} maxDistance={10} target={[0, 1.35, 0]} />

      <mesh position={[0, -0.13, 0]} receiveShadow>
        <boxGeometry args={[7.2, 0.22, 3.4]} />
        <meshStandardMaterial color="#334155" roughness={0.85} />
      </mesh>
      <mesh position={[0, -0.01, 0]}>
        <boxGeometry args={[7.3, 0.04, 3.5]} />
        <meshStandardMaterial color="#475569" roughness={0.7} />
      </mesh>

      <mesh position={[-1.55, 0.05, -0.45]}>
        <boxGeometry args={[1.15, 0.1, 0.75]} />
        <meshStandardMaterial color="#64748b" metalness={0.65} roughness={0.35} />
      </mesh>
      <mesh position={[-1.55, 1.55, -0.45]}>
        <cylinderGeometry args={[0.035, 0.035, 3.1, 12]} />
        <meshStandardMaterial color="#94a3b8" metalness={0.8} roughness={0.25} />
      </mesh>
      <mesh position={[-0.78, 2.72, -0.18]} rotation={[0, 0.35, Math.PI / 2]}>
        <cylinderGeometry args={[0.03, 0.03, 1.75, 12]} />
        <meshStandardMaterial color="#94a3b8" metalness={0.8} roughness={0.25} />
      </mesh>
      <mesh position={[0, 2.72, 0.15]}>
        <torusGeometry args={[0.16, 0.028, 10, 24]} />
        <meshStandardMaterial color="#94a3b8" metalness={0.7} roughness={0.3} />
      </mesh>

      <group position={[0, 0, 0.15]}>
        <mesh position={[0, 2.18, 0]}>
          <cylinderGeometry args={[0.13, 0.13, 1.72, 28, 1, true]} />
          <GlassMaterial />
        </mesh>
        <mesh position={[0, 1.38 + buretteLiquidHeight / 2, 0]}>
          <cylinderGeometry args={[0.105, 0.105, Math.max(0.04, buretteLiquidHeight), 24]} />
          <meshStandardMaterial color="#38bdf8" transparent opacity={0.78} roughness={0.2} />
        </mesh>
        <mesh position={[0, 3.08, 0]}>
          <cylinderGeometry args={[0.17, 0.17, 0.18, 24]} />
          <meshStandardMaterial color="#0f766e" roughness={0.45} />
        </mesh>
        {scaleMarks.map((i) => (
          <mesh key={i} position={[0.125, 2.86 - i * 0.14, 0]}>
            <boxGeometry args={[i % 5 === 0 ? 0.1 : 0.06, 0.014, 0.012]} />
            <meshBasicMaterial color="#e2e8f0" />
          </mesh>
        ))}
        <mesh position={[0, 1.2, 0]} rotation={[Math.PI, 0, 0]}>
          <coneGeometry args={[0.12, 0.3, 28, 1, true]} />
          <GlassMaterial />
        </mesh>
        <mesh position={[0, 1.38, 0]}>
          <cylinderGeometry args={[0.05, 0.05, 0.12, 16]} />
          <meshStandardMaterial color="#0f766e" roughness={0.4} />
        </mesh>
      </group>

      <Droplets color={liquidColor} active={dispensing} />

      <mesh position={[0, 0.09, 0.15]}>
        <boxGeometry args={[1.75, 0.18, 1.4]} />
        <meshStandardMaterial color="#1e293b" roughness={0.55} metalness={0.2} />
      </mesh>
      <mesh position={[0, 0.19, 0.15]}>
        <cylinderGeometry args={[0.54, 0.54, 0.03, 36]} />
        <meshStandardMaterial color="#0f172a" roughness={0.4} />
      </mesh>
      <StirBar spinning={stirrerOn} />

      <group position={[0, 0.2, 0.15]}>
        <mesh position={[0, 0.52, 0]}>
          <cylinderGeometry args={[0.24, 0.88, 1.04, 44, 1, true]} />
          <GlassMaterial />
        </mesh>
        <mesh position={[0, 1.1, 0]}>
          <cylinderGeometry args={[0.24, 0.24, 0.16, 32, 1, true]} />
          <GlassMaterial />
        </mesh>
        <mesh position={[0, 0.04 + flaskLiquidHeight / 2, 0]}>
          <cylinderGeometry args={[flaskTopRadius, 0.8, flaskLiquidHeight, 44]} />
          <meshStandardMaterial color={liquidColor} transparent opacity={0.84} roughness={0.18} />
        </mesh>
      </group>

      <group position={[2.05, 0, 0.4]}>
        <mesh position={[0, 0.58, 0]}>
          <cylinderGeometry args={[0.62, 0.56, 1.16, 44, 1, true]} />
          <GlassMaterial />
        </mesh>
        <mesh position={[0, 0.05 + flaskLiquidHeight / 2, 0]}>
          <cylinderGeometry args={[0.53, 0.49, Math.max(0.05, flaskLiquidHeight * 0.9), 44]} />
          <meshStandardMaterial color={liquidColor} transparent opacity={0.7} roughness={0.2} />
        </mesh>
        <mesh position={[0, 1.16, 0]} rotation={[Math.PI / 2, 0, 0]}>
          <torusGeometry args={[0.62, 0.018, 10, 48]} />
          <meshBasicMaterial color="#cbd5e1" transparent opacity={0.7} />
        </mesh>
      </group>

      <group position={[-2.25, 0, 0.85]}>
        <mesh position={[0, 0.42, 0]}>
          <cylinderGeometry args={[0.3, 0.36, 0.84, 32, 1, true]} />
          <GlassMaterial />
        </mesh>
        <mesh position={[0, 0.2, 0]}>
          <cylinderGeometry args={[0.28, 0.33, 0.38, 32]} />
          <meshStandardMaterial color="#f59e0b" transparent opacity={0.82} roughness={0.25} />
        </mesh>
      </group>
    </>
  );
}
