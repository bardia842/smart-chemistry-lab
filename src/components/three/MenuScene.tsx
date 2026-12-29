import { Float, OrbitControls, Sparkles } from "@react-three/drei";
import { useFrame, type ThreeEvent } from "@react-three/fiber";
import { useMemo, useRef } from "react";
import { Quaternion, Vector3 } from "three";
import type { Group, Mesh } from "three";
import type { PageKey } from "../../types";

export interface MenuNodeInfo {
  page: PageKey;
  color: string;
  position: [number, number, number];
  radius: number;
}

export const MENU_NODES: MenuNodeInfo[] = [
  { page: "lab", color: "#0d9488", position: [0, 0, 0], radius: 0.85 },
  { page: "molecule", color: "#2563eb", position: [-2.7, 0.8, -0.5], radius: 0.52 },
  { page: "pubchem", color: "#7c3aed", position: [2.7, 0.8, -0.5], radius: 0.52 },
  { page: "assistant", color: "#f59e0b", position: [-2.7, -1.1, 0.4], radius: 0.52 },
  { page: "history", color: "#dc2626", position: [2.7, -1.1, 0.4], radius: 0.52 },
  { page: "reports", color: "#0891b2", position: [0, -1.7, -0.3], radius: 0.48 },
];

function Bond({ from, to }: { from: [number, number, number]; to: [number, number, number] }) {
  const { mid, length, quaternion } = useMemo(() => {
    const start = new Vector3(from[0], from[1], from[2]);
    const end = new Vector3(to[0], to[1], to[2]);
    const mid = start.clone().add(end).multiplyScalar(0.5);
    const direction = end.clone().sub(start);
    const len = direction.length() || 1;
    direction.normalize();
    const quat = new Quaternion().setFromUnitVectors(new Vector3(0, 1, 0), direction);
    return { mid, length: len, quaternion: quat };
  }, [from, to]);
  return (
    <mesh position={mid} quaternion={quaternion}>
      <cylinderGeometry args={[0.06, 0.06, length, 12]} />
      <meshStandardMaterial color="#94a3b8" roughness={0.35} metalness={0.35} />
    </mesh>
  );
}

function MenuBall({
  node,
  onNavigate,
  active,
  onHover,
}: {
  node: MenuNodeInfo;
  onNavigate: (page: PageKey) => void;
  active: boolean;
  onHover: (page: PageKey | null) => void;
}) {
  const mesh = useRef<Mesh | null>(null);
  useFrame((state) => {
    if (!mesh.current) return;
    const target = active ? 1.22 : 1;
    const current = mesh.current.scale.x;
    mesh.current.scale.setScalar(current + (target - current) * 0.16);
    mesh.current.rotation.y = state.clock.elapsedTime * 0.35;
  });
  const handleClick = (event: ThreeEvent<MouseEvent>): void => {
    event.stopPropagation();
    onNavigate(node.page);
  };
  return (
    <mesh
      ref={mesh}
      position={node.position}
      onClick={handleClick}
      onPointerOver={(event) => {
        event.stopPropagation();
        onHover(node.page);
        document.body.style.cursor = "pointer";
      }}
      onPointerOut={() => {
        onHover(null);
        document.body.style.cursor = "auto";
      }}
    >
      <sphereGeometry args={[node.radius, 48, 48]} />
      <meshStandardMaterial
        color={node.color}
        roughness={0.22}
        metalness={0.15}
        emissive={node.color}
        emissiveIntensity={active ? 0.4 : 0.08}
      />
    </mesh>
  );
}

export function MenuScene({
  onNavigate,
  hovered,
  onHover,
}: {
  onNavigate: (page: PageKey) => void;
  hovered: PageKey | null;
  onHover: (page: PageKey | null) => void;
}) {
  const group = useRef<Group | null>(null);
  useFrame((state) => {
    if (!group.current) return;
    group.current.rotation.x = Math.sin(state.clock.elapsedTime * 0.25) * 0.06;
  });
  return (
    <>
      <OrbitControls
        makeDefault
        autoRotate={!hovered}
        autoRotateSpeed={0.7}
        enableZoom={false}
        enablePan={false}
        minPolarAngle={Math.PI / 3.2}
        maxPolarAngle={Math.PI / 1.8}
      />
      <Sparkles count={70} scale={[11, 7, 5]} position={[0, 0, -1]} size={2.4} speed={0.35} color="#34d399" opacity={0.65} />
      <group position={[0, 0.15, -3.6]}>
        <mesh>
          <sphereGeometry args={[3.35, 48, 48]} />
          <meshStandardMaterial color="#062e23" roughness={0.95} metalness={0} />
        </mesh>
        <mesh>
          <sphereGeometry args={[3.4, 28, 28]} />
          <meshBasicMaterial color="#34d399" wireframe transparent opacity={0.09} />
        </mesh>
        <mesh rotation={[Math.PI / 2.35, 0, 0.3]} position={[0, 0, 0.25]}>
          <torusGeometry args={[4.05, 0.014, 8, 140]} />
          <meshBasicMaterial color="#2dd4bf" transparent opacity={0.4} />
        </mesh>
        <mesh rotation={[Math.PI / 1.8, 0.4, -0.2]}>
          <torusGeometry args={[4.45, 0.01, 8, 140]} />
          <meshBasicMaterial color="#34d399" transparent opacity={0.2} />
        </mesh>
      </group>
      <group ref={group}>
        <Float speed={1.4} rotationIntensity={0.12} floatIntensity={0.35}>
          {MENU_NODES.map((node) =>
            node.page === "lab" ? null : <Bond key={`bond-${node.page}`} from={MENU_NODES[0].position} to={node.position} />,
          )}
          {MENU_NODES.map((node) => (
            <MenuBall key={node.page} node={node} onNavigate={onNavigate} active={hovered === node.page} onHover={onHover} />
          ))}
          <mesh position={[0, 0, 0]}>
            <sphereGeometry args={[0.18, 24, 24]} />
            <meshStandardMaterial color="#ffffff" roughness={0.25} metalness={0.1} />
          </mesh>
        </Float>
      </group>
    </>
  );
}
