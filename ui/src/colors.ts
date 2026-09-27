// Sequential single-hue ramp (eucalyptus) for P(detection < target): light = low, dark = high.
const LO: [number, number, number] = [236, 244, 240];
const HI: [number, number, number] = [14, 74, 60];

export function detectionColor(p: number): [number, number, number, number] {
  const t = Math.min(1, Math.max(0, p));
  return [0, 1, 2].map((k) => Math.round(LO[k] + t * (HI[k] - LO[k]))).concat(215) as [number, number, number, number];
}

export const detectionRamp = (steps = 6) => Array.from({ length: steps }, (_, i) => detectionColor(i / (steps - 1)));

export function riskColor(v: number): [number, number, number, number] {
  const t = Math.min(1, Math.max(0, v));
  return [150, 70, 20, Math.round(200 * t)];
}

export function radioColor(p: number): [number, number, number, number] {
  const t = Math.min(1, Math.max(0, p));
  return [40, 70, 160, Math.round(170 * (1 - t))];
}

// Smoke concentration µg/m³ on a log scale, transparent below ~5.
export function smokeColor(c: number): [number, number, number, number] {
  if (!(c > 5)) return [0, 0, 0, 0];
  const t = Math.min(1, Math.log10(c / 5) / 3); // 5 .. 5000
  return [107, 100, 128, Math.round(60 + 170 * t)];
}

export const rgba = (c: number[]) => `rgba(${c[0]},${c[1]},${c[2]},${(c[3] ?? 255) / 255})`;
