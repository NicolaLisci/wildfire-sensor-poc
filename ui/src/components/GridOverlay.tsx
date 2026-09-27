import { useMemo } from "react";
import { ImageOverlay } from "react-leaflet";
import { gridBounds, type Frame } from "../geo";

type RGBA = [number, number, number, number];

interface Props {
  frame: Frame;
  xs: number[];
  ys: number[];
  values: (number | null)[][];
  color: (v: number) => RGBA;
  opacity?: number;
}

/** Paints a metre grid (rows = ys from south to north) as a Leaflet image overlay. */
export function GridOverlay({ frame, xs, ys, values, color, opacity = 1 }: Props) {
  const url = useMemo(() => {
    const w = xs.length, h = ys.length;
    const c = document.createElement("canvas");
    c.width = w;
    c.height = h;
    const ctx = c.getContext("2d")!;
    const img = ctx.createImageData(w, h);
    for (let j = 0; j < h; j++) {
      const row = values[j];
      for (let i = 0; i < w; i++) {
        const v = row?.[i];
        if (v === null || v === undefined || Number.isNaN(v)) continue;
        const [r, g, b, a] = color(v);
        const k = ((h - 1 - j) * w + i) * 4; // canvas rows run north -> south
        img.data[k] = r;
        img.data[k + 1] = g;
        img.data[k + 2] = b;
        img.data[k + 3] = a;
      }
    }
    ctx.putImageData(img, 0, 0);
    return c.toDataURL();
  }, [xs, ys, values, color]);
  return <ImageOverlay url={url} bounds={gridBounds(frame, xs, ys)} opacity={opacity} className="pixelated" />;
}
