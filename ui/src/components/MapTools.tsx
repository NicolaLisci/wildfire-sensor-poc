import { useEffect, type ReactNode } from "react";
import { useI18n } from "../i18n.tsx";
import { windToVector } from "../wind";

export type Sheet = "layers" | "wind" | null;

interface Props {
  fullscreen: boolean;
  onFullscreen: () => void;
  sheet: Sheet;
  onSheet: (s: Sheet) => void;
  showWind: boolean;
  windDir: number;
  windSpeed: number;
  windRandom: boolean;
  layers: ReactNode;
  wind: ReactNode;
}

/** Phone map controls: one column of round buttons and one bottom sheet at a time. */
export function MapTools(p: Props) {
  const { t, n } = useI18n();
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && p.onSheet(null);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [p]);
  const [vx, vy] = windToVector(p.windDir, 15, 7.5); // fixed length: the badge shows the speed
  return (
    <>
      <div className="map-tools">
        <button type="button" className="tool" onClick={p.onFullscreen} aria-label={p.fullscreen ? t("Exit full screen") : t("Full-screen map")} aria-pressed={p.fullscreen}>
          <svg viewBox="0 0 24 24" aria-hidden="true">
            {p.fullscreen ? <path d="M9 3v6H3M15 3v6h6M9 21v-6H3M15 21v-6h6" /> : <path d="M3 9V3h6M21 9V3h-6M3 15v6h6M21 15v6h-6" />}
          </svg>
        </button>
        <button type="button" className={`tool${p.sheet === "layers" ? " on" : ""}`} onClick={() => p.onSheet(p.sheet === "layers" ? null : "layers")} aria-label={t("Map layers")} aria-expanded={p.sheet === "layers"}>
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 2 8l10 5 10-5-10-5ZM2 13l10 5 10-5M2 17.5l10 5 10-5" /></svg>
        </button>
        {p.showWind && (
          <button type="button" className={`tool wind-tool${p.sheet === "wind" ? " on" : ""}`} onClick={() => p.onSheet(p.sheet === "wind" ? null : "wind")} aria-label={t("Wind")} aria-expanded={p.sheet === "wind"}>
            <svg viewBox="-12 -12 24 24" aria-hidden="true">
              {p.windRandom ? <text x="0" y="4" textAnchor="middle" className="tool-q">?</text> : <><line x1={-vx} y1={-vy} x2={vx} y2={vy} /><circle cx={vx} cy={vy} r="2.4" className="tool-head" /></>}
            </svg>
            <span className="tool-label">{p.windRandom ? "–" : n(p.windSpeed, 0)}</span>
          </button>
        )}
      </div>
      {p.sheet && (
        <section className="map-sheet" role="dialog" aria-label={p.sheet === "layers" ? t("Map layers") : t("Wind")}>
          <div className="sheet-head">
            <h2>{p.sheet === "layers" ? t("Map layers") : t("Wind")}</h2>
            <button type="button" className="icon-btn" onClick={() => p.onSheet(null)} aria-label={t("Close")}>×</button>
          </div>
          <div className="sheet-body">{p.sheet === "layers" ? p.layers : p.wind}</div>
        </section>
      )}
    </>
  );
}
