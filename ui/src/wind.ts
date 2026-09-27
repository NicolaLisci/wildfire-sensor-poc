// Wind dial geometry. Screen axes: x to the right (east), y downwards (south).
// The arrow is drawn toward where the wind blows; dirFrom is meteorological (where it comes FROM).
export const MAX_WIND = 15;

export function pointerToWind(dx: number, dy: number, radius: number): { dirFrom: number; speed: number } {
  const len = Math.min(Math.hypot(dx, dy), radius);
  const bearingTo = (Math.atan2(dx, -dy) * 180) / Math.PI; // 0 = north, clockwise
  const dirFrom = (((Math.round((bearingTo + 180) / 5) * 5) % 360) + 360) % 360;
  const speed = Math.round(((len / radius) * MAX_WIND) * 2) / 2;
  return { dirFrom, speed };
}

export function windToVector(dirFrom: number, speed: number, radius: number): [number, number] {
  const to = ((dirFrom + 180) * Math.PI) / 180;
  const len = (Math.min(speed, MAX_WIND) / MAX_WIND) * radius;
  return [Math.sin(to) * len, -Math.cos(to) * len];
}
