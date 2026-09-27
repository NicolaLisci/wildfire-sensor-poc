// High-fidelity 3D exploded view of the sensor node.
// Units: 1 world unit = 100 mm. Datasheet-sized parts are to scale:
// PMS5003 50x38x21 mm, ESP32-S3-WROOM-1 18x25.5x3.1 mm, BME688 3x3x0.93 mm, 18650 cell 18x65 mm.
// Enclosure, solar panel, shield and bracket sizes are design assumptions.
import { ContactShadows, Html, OrbitControls, RoundedBox } from "@react-three/drei";
import { Canvas, useFrame } from "@react-three/fiber";
import { useMemo, useRef, useState, type ReactNode } from "react";
import * as THREE from "three";
import { useI18n } from "../i18n.tsx";

const mm = (v: number) => v / 100;

interface PartProps {
  n: number;
  label: string;
  selected: number | null;
  onSelect: (n: number) => void;
  base: [number, number, number];
  offset: [number, number, number];
  explode: number;
  hovered: number | null;
  setHovered: (n: number | null) => void;
  labelAt?: [number, number, number];
  children: ReactNode;
}

function Part({ n, label, base, offset, explode, hovered, setHovered, selected, onSelect, labelAt = [0, 0, 0], children }: PartProps) {
  const g = useRef<THREE.Group>(null);
  const target = useMemo(() => new THREE.Vector3(), []);
  useFrame((_, dt) => {
    if (!g.current) return;
    target.set(base[0] + offset[0] * explode, base[1] + offset[1] * explode, base[2] + offset[2] * explode);
    g.current.position.lerp(target, 1 - Math.exp(-dt * 8));
  });
  const active = hovered === n || selected === n;
  return (
    <group
      ref={g}
      position={base}
      onPointerOver={(e) => { e.stopPropagation(); setHovered(n); document.body.style.cursor = "pointer"; }}
      onPointerOut={() => { setHovered(null); document.body.style.cursor = ""; }}
      onClick={(e) => { e.stopPropagation(); onSelect(n); }}
    >
      {children}
      <Html position={labelAt} center zIndexRange={[10, 0]}>
        <button
          type="button"
          className={`badge3d${active ? " on" : ""}${selected === n ? " selected" : ""}`}
          onClick={() => onSelect(n)}
          onMouseEnter={() => setHovered(n)}
          onMouseLeave={() => setHovered(null)}
          aria-label={label}
          aria-pressed={selected === n}
        >
          <span>{n}</span>
          {hovered === n && selected !== n && <em>{label}</em>}
        </button>
      </Html>
    </group>
  );
}

function useCellTexture() {
  return useMemo(() => {
    const c = document.createElement("canvas");
    c.width = 440;
    c.height = 280;
    const x = c.getContext("2d")!;
    x.fillStyle = "#0d1b2e";
    x.fillRect(0, 0, 440, 280);
    const cols = 6, rows = 4, pad = 10, gap = 6;
    const w = (440 - pad * 2 - gap * (cols - 1)) / cols, h = (280 - pad * 2 - gap * (rows - 1)) / rows;
    for (let i = 0; i < cols; i++) for (let j = 0; j < rows; j++) {
      const px = pad + i * (w + gap), py = pad + j * (h + gap);
      const grd = x.createLinearGradient(px, py, px + w, py + h);
      grd.addColorStop(0, "#1f3f73");
      grd.addColorStop(1, "#16305a");
      x.fillStyle = grd;
      x.fillRect(px, py, w, h);
      x.strokeStyle = "rgba(190,205,230,0.55)";
      x.lineWidth = 1;
      for (let k = 1; k < 4; k++) { x.beginPath(); x.moveTo(px + (w * k) / 4, py); x.lineTo(px + (w * k) / 4, py + h); x.stroke(); }
      x.beginPath(); x.moveTo(px, py + h / 2); x.lineTo(px + w, py + h / 2); x.stroke();
    }
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 4;
    return t;
  }, []);
}

const M = {
  shell: { color: "#e6e9e4", roughness: 0.55, metalness: 0 },
  lid: { color: "#dfe3dd", roughness: 0.5, metalness: 0 },
  pcb: { color: "#1f6f5c", roughness: 0.6, metalness: 0.05 },
  shield: { color: "#c8ccd0", roughness: 0.3, metalness: 0.9 },
  dark: { color: "#23272b", roughness: 0.6, metalness: 0.2 },
  gold: { color: "#c9a14a", roughness: 0.35, metalness: 0.9 },
  steel: { color: "#9aa1a6", roughness: 0.35, metalness: 0.85 },
  louver: { color: "#f4f5f2", roughness: 0.65, metalness: 0 },
  wood: { color: "#8a6f52", roughness: 0.9, metalness: 0 },
  cell: { color: "#2b6fd6", roughness: 0.45, metalness: 0.2 },
};

function Model({ explode, xray, hovered, setHovered, labels, selected, onSelect }: { explode: number; xray: boolean; hovered: number | null; setHovered: (n: number | null) => void; labels: Record<number, string>; selected: number | null; onSelect: (n: number) => void }) {
  const cells = useCellTexture();
  const glow = (n: number) => (hovered === n || selected === n ? { emissive: new THREE.Color("#2f5fd0"), emissiveIntensity: selected === n ? 0.5 : 0.3 } : {});
  const common = { explode, hovered, setHovered, selected, onSelect };
  const shellOpacity = xray ? 0.22 : 1;
  return (
    <group position={[0, 0.2, 0]}>
      {/* 11 pole + bracket */}
      <Part n={11} label={labels[11]} base={[0, 0, -0.62]} offset={[0, 0, -0.9]} labelAt={[0.32, 0.6, 0.1]} {...common}>
        <mesh castShadow receiveShadow position={[0, -0.6, -0.3]}>
          <cylinderGeometry args={[0.24, 0.24, 5.2, 40]} />
          <meshStandardMaterial {...M.wood} />
        </mesh>
        <mesh castShadow position={[0, 0, 0.02]}>
          <boxGeometry args={[0.55, 1.0, 0.03]} />
          <meshStandardMaterial {...M.steel} {...glow(11)} />
        </mesh>
        {[0.3, -0.3].map((y) => (
          <mesh key={y} castShadow position={[0, y, -0.3]} rotation={[Math.PI / 2, 0, 0]}>
            <torusGeometry args={[0.27, 0.018, 12, 48, Math.PI]} />
            <meshStandardMaterial {...M.steel} {...glow(11)} />
          </mesh>
        ))}
      </Part>

      {/* 7 enclosure body */}
      <Part n={7} label={labels[7]} base={[0, 0, 0]} offset={[0, 0, 0]} labelAt={[-0.7, 0.2, 0.32]} {...common}>
        <RoundedBox args={[1.2, 0.8, 0.6]} radius={0.04} smoothness={4} castShadow receiveShadow>
          <meshStandardMaterial {...M.shell} {...glow(7)} transparent={xray} opacity={shellOpacity} depthWrite={!xray} />
        </RoundedBox>
        {/* cable gland and vent membrane on the bottom face */}
        <mesh position={[-0.35, -0.44, 0.05]} castShadow>
          <cylinderGeometry args={[0.05, 0.06, 0.09, 24]} />
          <meshStandardMaterial {...M.dark} />
        </mesh>
        <mesh position={[0.35, -0.41, 0.05]}>
          <cylinderGeometry args={[0.05, 0.05, 0.03, 24]} />
          <meshStandardMaterial color="#1f6f5c" roughness={0.8} />
        </mesh>
      </Part>

      {/* 6 battery 18650 in its holder */}
      <Part n={6} label={labels[6]} base={[0, -0.18, 0.02]} offset={[0, 0, 1.1]} labelAt={[0.42, 0.08, 0.1]} {...common}>
        <mesh castShadow rotation={[0, 0, Math.PI / 2]}>
          <cylinderGeometry args={[mm(9), mm(9), mm(65), 40]} />
          <meshStandardMaterial color="#1c5fa8" roughness={0.35} metalness={0.3} {...glow(6)} />
        </mesh>
        <mesh position={[mm(33), 0, 0]} rotation={[0, 0, Math.PI / 2]}>
          <cylinderGeometry args={[mm(4), mm(4), mm(1.5), 24]} />
          <meshStandardMaterial {...M.steel} />
        </mesh>
        <mesh position={[0, -mm(10), 0]} castShadow>
          <boxGeometry args={[mm(77), mm(4), mm(21)]} />
          <meshStandardMaterial {...M.dark} />
        </mesh>
      </Part>

      {/* 5 main PCB with 3 ESP32-S3 and 4 SX1262 */}
      <Part n={5} label={labels[5]} base={[0, 0.14, 0]} offset={[0, 0.75, 0]} labelAt={[-0.55, 0.03, 0.2]} {...common}>
        <mesh castShadow receiveShadow>
          <boxGeometry args={[1.0, mm(1.6), 0.5]} />
          <meshStandardMaterial {...M.pcb} {...glow(5)} />
        </mesh>
        {/* connectors */}
        <mesh position={[0.43, mm(4), 0.18]}><boxGeometry args={[mm(9), mm(3.2), mm(7.5)]} /><meshStandardMaterial {...M.steel} /></mesh>
        {[-0.1, 0.0, 0.1].map((z) => <mesh key={z} position={[0.38, mm(3.5), z]}><boxGeometry args={[mm(6), mm(6), mm(8)]} /><meshStandardMaterial color="#f2f2ee" roughness={0.6} /></mesh>)}
        <mesh position={[-0.05, mm(2), -0.16]}><boxGeometry args={[mm(10), mm(3), mm(10)]} /><meshStandardMaterial {...M.dark} /></mesh>
      </Part>
      <Part n={3} label={labels[3]} base={[-0.22, 0.14 + mm(2.4), 0.02]} offset={[0, 1.0, 0]} labelAt={[0, 0.07, 0]} {...common}>
        <mesh castShadow><boxGeometry args={[mm(18), mm(0.8), mm(25.5)]} /><meshStandardMaterial color="#1b1f23" roughness={0.6} {...glow(3)} /></mesh>
        <mesh position={[0, mm(1.5), mm(2.5)]} castShadow><boxGeometry args={[mm(15.8), mm(2.3), mm(17.6)]} /><meshStandardMaterial {...M.shield} {...glow(3)} /></mesh>
        <mesh position={[0, mm(0.6), -mm(10)]}><boxGeometry args={[mm(14), mm(0.2), mm(4)]} /><meshStandardMaterial {...M.gold} /></mesh>
      </Part>
      <Part n={4} label={labels[4]} base={[0.12, 0.14 + mm(2), 0.03]} offset={[0, 1.0, 0]} labelAt={[0, 0.07, 0]} {...common}>
        <mesh castShadow><boxGeometry args={[mm(16), mm(1), mm(16)]} /><meshStandardMaterial color="#0f3d63" roughness={0.6} {...glow(4)} /></mesh>
        <mesh position={[0, mm(1.3), 0]} castShadow><boxGeometry args={[mm(12), mm(1.6), mm(12)]} /><meshStandardMaterial {...M.shield} {...glow(4)} /></mesh>
        <mesh position={[mm(9), mm(1), mm(6)]}><cylinderGeometry args={[mm(1.3), mm(1.3), mm(1.2), 16]} /><meshStandardMaterial {...M.gold} /></mesh>
      </Part>

      {/* lid */}
      <Part n={7} label={labels[7]} base={[0, 0.46, 0]} offset={[0, 1.35, 0]} labelAt={[-0.7, 0.05, 0.32]} {...common}>
        <RoundedBox args={[1.22, 0.12, 0.62]} radius={0.04} smoothness={4} castShadow>
          <meshStandardMaterial {...M.lid} {...glow(7)} transparent={xray} opacity={shellOpacity} depthWrite={!xray} />
        </RoundedBox>
      </Part>

      {/* 2 antenna on SMA bulkhead */}
      <Part n={2} label={labels[2]} base={[0.44, 0.52, 0.12]} offset={[0, 1.55, 0]} labelAt={[0.12, 0.8, 0]} {...common}>
        <mesh position={[0, 0.03, 0]}><cylinderGeometry args={[mm(4), mm(4.5), mm(8), 20]} /><meshStandardMaterial {...M.gold} /></mesh>
        <mesh position={[0, 0.62, 0]} castShadow><cylinderGeometry args={[mm(4.5), mm(6), 1.1, 20]} /><meshStandardMaterial color="#1c1f22" roughness={0.5} {...glow(2)} /></mesh>
      </Part>

      {/* 1 solar panel on a tilted mast */}
      <Part n={1} label={labels[1]} base={[-0.1, 0.9, -0.05]} offset={[0, 2.1, 0]} labelAt={[-0.62, 0.12, 0]} {...common}>
        <mesh position={[0, -0.17, -0.1]}><cylinderGeometry args={[mm(1.2), mm(1.2), 0.34, 12]} /><meshStandardMaterial {...M.steel} /></mesh>
        <group rotation={[-0.45, 0, 0]}>
          <mesh castShadow>
            <boxGeometry args={[1.1, mm(3), 0.7]} />
            <meshStandardMaterial color="#b8bec4" roughness={0.3} metalness={0.8} {...glow(1)} />
          </mesh>
          <mesh position={[0, mm(1.6), 0]} rotation={[-Math.PI / 2, 0, 0]}>
            <planeGeometry args={[1.06, 0.66]} />
            <meshStandardMaterial map={cells} roughness={0.25} metalness={0.4} {...glow(1)} />
          </mesh>
        </group>
      </Part>

      {/* 10 louvered radiation shield */}
      <Part n={10} label={labels[10]} base={[0, -0.62, 0.02]} offset={[0, -1.05, 0]} labelAt={[0.62, -0.1, 0.2]} {...common}>
        {Array.from({ length: 7 }, (_, i) => (
          <mesh key={i} position={[0, -i * 0.075 * (1 + explode * 0.6), 0]} castShadow receiveShadow>
            <cylinderGeometry args={[0.46, 0.52, 0.025, 48, 1, true]} />
            <meshStandardMaterial {...M.louver} {...glow(10)} side={THREE.DoubleSide} transparent={xray} opacity={xray ? 0.35 : 1} depthWrite={!xray} />
          </mesh>
        ))}
        <mesh position={[0, 0.02, 0]}><cylinderGeometry args={[0.46, 0.46, 0.02, 48]} /><meshStandardMaterial {...M.louver} {...glow(10)} /></mesh>
        {[0, 1, 2].map((k) => {
          const a = (k / 3) * Math.PI * 2;
          return <mesh key={k} position={[Math.cos(a) * 0.43, -0.23 * (1 + explode * 0.6), Math.sin(a) * 0.43]}><cylinderGeometry args={[mm(0.8), mm(0.8), 0.5 * (1 + explode * 0.6), 8]} /><meshStandardMaterial {...M.steel} /></mesh>;
        })}
      </Part>

      {/* 8 PMS5003 inside the shield, inlets facing down */}
      <Part n={8} label={labels[8]} base={[-0.06, -0.86, 0.02]} offset={[0, -1.6, 0]} labelAt={[-0.36, 0.05, 0.1]} {...common}>
        <mesh castShadow><boxGeometry args={[mm(50), mm(21), mm(38)]} /><meshStandardMaterial color="#d7dade" roughness={0.35} metalness={0.7} {...glow(8)} /></mesh>
        <mesh position={[-mm(12), -mm(10.6), 0]}><boxGeometry args={[mm(18), mm(0.4), mm(20)]} /><meshStandardMaterial color="#111417" roughness={0.9} /></mesh>
        <mesh position={[mm(13), -mm(10.6), 0]}><boxGeometry args={[mm(12), mm(0.4), mm(26)]} /><meshStandardMaterial color="#111417" roughness={0.9} /></mesh>
        <mesh position={[mm(26), -mm(4), 0]}><boxGeometry args={[mm(2), mm(4), mm(12)]} /><meshStandardMaterial color="#f2f2ee" /></mesh>
      </Part>

      {/* 9 BME688 on a small breakout, away from the PMS5003 exhaust */}
      <Part n={9} label={labels[9]} base={[0.3, -0.8, 0.05]} offset={[0.35, -1.6, 0]} labelAt={[0.14, 0.05, 0]} {...common}>
        <mesh castShadow><boxGeometry args={[mm(15), mm(1.6), mm(15)]} /><meshStandardMaterial {...M.pcb} {...glow(9)} /></mesh>
        <mesh position={[0, mm(1.3), 0]}><boxGeometry args={[mm(3), mm(0.93), mm(3)]} /><meshStandardMaterial {...M.shield} {...glow(9)} /></mesh>
        <mesh position={[-mm(6), mm(1.2), 0]}><boxGeometry args={[mm(2), mm(1), mm(8)]} /><meshStandardMaterial {...M.gold} /></mesh>
      </Part>
    </group>
  );
}

export function Node3D({ labels, selected, onSelect, card }: { labels: Record<number, string>; selected: number | null; onSelect: (n: number | null) => void; card: ReactNode }) {
  const { t } = useI18n();
  const [explode, setExplode] = useState(0.85);
  const [xray, setXray] = useState(false);
  const [hovered, setHovered] = useState<number | null>(null);
  const reduced = typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  return (
    <div className="node3d">
      <Canvas shadows dpr={[1, 1.75]} camera={{ position: [4.2, 2.2, 5.2], fov: 32 }} onPointerMissed={() => setHovered(null)}>
        <color attach="background" args={["#eef1ec"]} />
        <hemisphereLight args={["#ffffff", "#b9c2b6", 0.9]} />
        <directionalLight position={[4, 7, 5]} intensity={1.6} castShadow shadow-mapSize={[1024, 1024]} shadow-camera-left={-4} shadow-camera-right={4} shadow-camera-top={5} shadow-camera-bottom={-5} />
        <directionalLight position={[-5, 2, -3]} intensity={0.5} />
        <Model explode={explode} xray={xray} hovered={hovered} setHovered={setHovered} labels={labels} selected={selected} onSelect={(n) => onSelect(n === selected ? null : n)} />
        <ContactShadows position={[0, -3.1, 0]} opacity={0.35} scale={9} blur={2.4} far={4} />
        <OrbitControls enablePan={false} minDistance={3} maxDistance={11} target={[0, -0.2, 0]} autoRotate={!reduced && hovered === null && selected === null} autoRotateSpeed={0.5} />
      </Canvas>
      <div className="node3d-controls">
        <label>
          <span>{t("Assembled")}</span>
          <input type="range" min={0} max={1} step={0.01} value={explode} onChange={(e) => setExplode(Number(e.target.value))} aria-label={t("Explode the node")} />
          <span>{t("Exploded")}</span>
        </label>
        <label className="xray"><input type="checkbox" checked={xray} onChange={(e) => setXray(e.target.checked)} /> {t("See through the enclosure")}</label>
      </div>
      <p className="node3d-hint">{t("Drag to rotate, scroll to zoom. Click a number or a part for its details.")}</p>
      {card}
    </div>
  );
}

