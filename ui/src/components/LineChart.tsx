import { useState } from "react";

export interface Point {
  x: number;
  y: number;
}

interface Props {
  points: Point[];
  xLabel: string;
  yLabel: string;
  xFormat?: (x: number) => string;
  yFormat?: (y: number) => string;
  marker?: { x: number; label: string } | null;
  hline?: { y: number; label: string } | null;
  showDots?: boolean;
  height?: number;
  title: string;
  step?: boolean;
  yMax?: number;
  yTicks?: number[];
}

const W = 520;
const PAD = { l: 44, r: 14, t: 12, b: 30 };

/** Single-series line (one hue, no legend) with crosshair tooltip; y in [0,1]. */
export function LineChart({ points, xLabel, yLabel, xFormat = String, yFormat = (y) => `${Math.round(y * 100)}%`, marker, hline, showDots, height = 180, title, step, yMax = 1, yTicks }: Props) {
  const [hover, setHover] = useState<number | null>(null);
  if (!points.length) return null;
  const H = height;
  const x0 = Math.min(...points.map((p) => p.x));
  const x1 = Math.max(...points.map((p) => p.x));
  const sx = (x: number) => PAD.l + ((x - x0) / Math.max(x1 - x0, 1e-9)) * (W - PAD.l - PAD.r);
  const sy = (y: number) => PAD.t + (1 - Math.min(y, yMax) / yMax) * (H - PAD.t - PAD.b);
  const d = points
    .map((p, i) => {
      if (i === 0) return `M${sx(p.x)},${sy(p.y)}`;
      return step ? `H${sx(p.x)}V${sy(p.y)}` : `L${sx(p.x)},${sy(p.y)}`;
    })
    .join("");
  const xticks = niceTicks(x0, x1, 6);
  const onMove = (e: React.MouseEvent<SVGRectElement>) => {
    const r = (e.target as SVGRectElement).getBoundingClientRect();
    const px = ((e.clientX - r.left) / r.width) * (W - PAD.l - PAD.r) + PAD.l;
    let best = 0;
    points.forEach((p, i) => { if (Math.abs(sx(p.x) - px) < Math.abs(sx(points[best].x) - px)) best = i; });
    setHover(best);
  };
  const hp = hover !== null ? points[hover] : null;
  return (
    <figure className="chart">
      <figcaption>{title}</figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${title}; y axis: ${yLabel}`}>
        {(yTicks ?? [0, 0.25, 0.5, 0.75, 1].map((f) => f * yMax)).map((g) => (
          <g key={g}>
            <line x1={PAD.l} x2={W - PAD.r} y1={sy(g)} y2={sy(g)} className="grid" />
            <text x={PAD.l - 6} y={sy(g) + 4} className="tick" textAnchor="end">{yFormat(g)}</text>
          </g>
        ))}
        {xticks.map((t) => (
          <text key={t} x={sx(t)} y={H - PAD.b + 16} className="tick" textAnchor="middle">{xFormat(t)}</text>
        ))}
        <text x={W - PAD.r} y={H - 2} className="axis-label" textAnchor="end">{xLabel}</text>
        {marker && marker.x >= x0 && marker.x <= x1 && (
          <g>
            <line x1={sx(marker.x)} x2={sx(marker.x)} y1={PAD.t} y2={H - PAD.b} className="marker-line" />
            <text x={sx(marker.x) + 4} y={PAD.t + 10} className="marker-label">{marker.label}</text>
          </g>
        )}
        {hline && (
          <g>
            <line x1={PAD.l} x2={W - PAD.r} y1={sy(hline.y)} y2={sy(hline.y)} className="marker-line" />
            <text x={W - PAD.r} y={sy(hline.y) - 4} className="marker-label" textAnchor="end">{hline.label}</text>
          </g>
        )}
        <path d={d} className="series" />
        {showDots && points.map((p, i) => <circle key={i} cx={sx(p.x)} cy={sy(p.y)} r={4} className="dot" />)}
        {hp && (
          <g pointerEvents="none">
            <line x1={sx(hp.x)} x2={sx(hp.x)} y1={PAD.t} y2={H - PAD.b} className="crosshair" />
            <circle cx={sx(hp.x)} cy={sy(hp.y)} r={5} className="dot dot-hover" />
          </g>
        )}
        <rect x={PAD.l} y={PAD.t} width={W - PAD.l - PAD.r} height={H - PAD.t - PAD.b} fill="transparent" onMouseMove={onMove} onMouseLeave={() => setHover(null)} />
      </svg>
      {hp && (
        <div className="tooltip" style={{ left: `${(sx(hp.x) / W) * 100}%` }}>
          <strong>{yFormat(hp.y)}</strong> · {xFormat(hp.x)} {xLabel}
        </div>
      )}
    </figure>
  );
}

function niceTicks(a: number, b: number, n: number): number[] {
  const span = b - a || 1;
  const raw = span / n;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].map((m) => m * mag).find((s) => span / s <= n) ?? mag * 10;
  const out = [];
  for (let v = Math.ceil(a / step) * step; v <= b + 1e-9; v += step) out.push(+v.toFixed(6));
  return out;
}
