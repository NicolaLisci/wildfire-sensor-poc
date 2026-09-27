import { useRef } from "react";
import { useI18n } from "../i18n.tsx";
import { compass } from "../params";
import { MAX_WIND, pointerToWind, windToVector } from "../wind";

const SIZE = 132;
const R = 50;
const C = SIZE / 2;

interface Props {
  dirFrom: number;
  speed: number;
  random: boolean;
  onChange: (dirFrom: number, speed: number) => void;
}

/** Drag the arrow to set where the wind blows and how strong it is. */
export function WindDial({ dirFrom, speed, random, onChange, inline = false, localClimate = false }: Props & { inline?: boolean; localClimate?: boolean }) {
  const { t, n } = useI18n();
  const svg = useRef<SVGSVGElement>(null);
  const dragging = useRef(false);

  const update = (e: React.PointerEvent) => {
    const r = svg.current!.getBoundingClientRect();
    const scale = SIZE / r.width;
    const w = pointerToWind((e.clientX - r.left) * scale - C, (e.clientY - r.top) * scale - C, R);
    onChange(w.dirFrom, w.speed);
  };
  const onKey = (e: React.KeyboardEvent) => {
    const map: Record<string, [number, number]> = { ArrowLeft: [-5, 0], ArrowRight: [5, 0], ArrowUp: [0, 0.5], ArrowDown: [0, -0.5] };
    const d = map[e.key];
    if (!d) return;
    e.preventDefault();
    onChange((dirFrom + d[0] + 360) % 360, Math.min(MAX_WIND, Math.max(0, speed + d[1])));
  };

  const [vx, vy] = windToVector(dirFrom, speed, R);
  const ang = (Math.atan2(vy, vx) * 180) / Math.PI;
  return (
    <div className={`wind-dial${random ? " is-random" : ""}${inline ? " inline" : ""}`}>
      <svg
        ref={svg}
        viewBox={`0 0 ${SIZE} ${SIZE}`}
        width={SIZE}
        height={SIZE}
        role="slider"
        tabIndex={0}
        aria-label={t("Wind: drag the arrow. Arrow keys change direction and speed.")}
        aria-valuetext={`${t("From")} ${dirFrom}° ${t(compass(dirFrom))}, ${n(speed, 1)} m/s`}
        onPointerDown={(e) => { dragging.current = true; (e.target as Element).setPointerCapture?.(e.pointerId); update(e); }}
        onPointerMove={(e) => dragging.current && update(e)}
        onPointerUp={() => { dragging.current = false; }}
        onKeyDown={onKey}
      >
        <circle cx={C} cy={C} r={R} className="dial-ring" />
        <circle cx={C} cy={C} r={R / 2} className="dial-ring inner" />
        {["N", "E", "S", "W"].map((k, i) => {
          const a = (i * Math.PI) / 2;
          return <text key={k} x={C + Math.sin(a) * (R + 9)} y={C - Math.cos(a) * (R + 9) + 4} className="dial-label" textAnchor="middle">{t(k)}</text>;
        })}
        {speed > 0 && (
          <g transform={`translate(${C} ${C}) rotate(${ang})`}>
            <line x1={0} y1={0} x2={Math.hypot(vx, vy) - 6} y2={0} className="dial-arrow" />
            <path d={`M${Math.hypot(vx, vy)} 0 l-10 -6 l0 12 z`} className="dial-head" />
          </g>
        )}
        <circle cx={C} cy={C} r={3} className="dial-hub" />
      </svg>
      <p className="dial-readout">
        {random ? t(localClimate ? "Local climate" : "Random each fire") : <>{t("From")} {t(compass(dirFrom))} {dirFrom}°, {n(speed, 1)} m/s</>}
      </p>
    </div>
  );
}
