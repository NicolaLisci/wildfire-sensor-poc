// Mirror of simulation/geo.py: equirectangular local frame in metres.
export const M_PER_DEG_LAT = 111_320.0;
export type LatLon = [number, number];

export interface Frame {
  lat0: number;
  lon0: number;
}

const mPerDegLon = (f: Frame) => M_PER_DEG_LAT * Math.cos((f.lat0 * Math.PI) / 180);

export function toXY(f: Frame, lat: number, lon: number): [number, number] {
  return [(lon - f.lon0) * mPerDegLon(f), (lat - f.lat0) * M_PER_DEG_LAT];
}

export function toLatLon(f: Frame, x: number, y: number): LatLon {
  return [f.lat0 + y / M_PER_DEG_LAT, f.lon0 + x / mPerDegLon(f)];
}

/** Lat/lon bounds of a raster whose cell centres are xs / ys (metres). */
export function gridBounds(f: Frame, xs: number[], ys: number[]): [LatLon, LatLon] {
  const cx = xs.length > 1 ? xs[1] - xs[0] : 1;
  const cy = ys.length > 1 ? ys[1] - ys[0] : 1;
  const sw = toLatLon(f, xs[0] - cx / 2, ys[0] - cy / 2);
  const ne = toLatLon(f, xs[xs.length - 1] + cx / 2, ys[ys.length - 1] + cy / 2);
  return [sw, ne];
}
