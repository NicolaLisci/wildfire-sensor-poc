import { useState } from "react";
import { runJob } from "../api";
import type { LatLon, } from "../geo";
import type { Partial } from "../api";
import { useI18n } from "../i18n.tsx";

export interface HistoricalResult {
  metric: "representative_point_proxy_coverage";
  events: number;
  covered: number;
  coverage_share: number;
  detection_radius_m: number;
  nodes: number;
  median_nearest_node_m: number | null;
  p90_nearest_node_m: number | null;
  by_year: { year: number; events: number; covered: number; coverage_share: number }[];
  warning: string;
  source: { source_id: string; years: [number, number] };
}

export function HistoricalValidation({ config, nodes, gateway }: { config: Partial; nodes: LatLon[]; gateway: LatLon }) {
  const { t } = useI18n();
  const [start, setStart] = useState(2005);
  const [end, setEnd] = useState(2025);
  const [radius, setRadius] = useState(100);
  const [result, setResult] = useState<HistoricalResult | null>(null);
  const [share, setShare] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  const run = async () => {
    setError(null); setShare(0);
    try {
      const job = runJob<HistoricalResult>("/api/jobs/historical", {
        config, nodes, gateway, start_year: start, end_year: end, detection_radius_m: radius,
      }, (x) => setShare(x));
      setResult(await job.promise);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setShare(null);
    }
  };

  return <section className="analysis-panel">
    <h2>{t("Historical validation")}</h2>
    <p className="hint">{t("Compare the current network with official Sardegna CFVA burned-area perimeters (2005–2025). This is a spatial proxy, not proof that a sensor would have detected a fire.")}</p>
    <div className="param-grid">
      <label>{t("From year")}<input type="number" min={2005} max={2025} value={start} onChange={(e) => setStart(+e.target.value)} /></label>
      <label>{t("To year")}<input type="number" min={2005} max={2025} value={end} onChange={(e) => setEnd(+e.target.value)} /></label>
      <label>{t("Proxy radius (m)")}<input type="number" min={10} max={5000} step={10} value={radius} onChange={(e) => setRadius(+e.target.value)} /></label>
    </div>
    <button type="button" className="primary" disabled={share !== null || !nodes.length} onClick={run}>
      {share !== null ? t("Loading official fire history… {p}%", { p: Math.round(share * 100) }) : t("Validate against history")}
    </button>
    {!nodes.length && <p className="hint caution">{t("Place at least one sensor first.")}</p>}
    {error && <p className="error">{error}</p>}
    {result && <>
      <div className="metric-grid">
        <div><strong>{(result.coverage_share * 100).toFixed(1)}%</strong><span>{t("historical proxy coverage")}</span></div>
        <div><strong>{result.covered}/{result.events}</strong><span>{t("representative points within radius")}</span></div>
        <div><strong>{result.median_nearest_node_m == null ? "–" : Math.round(result.median_nearest_node_m) + " m"}</strong><span>{t("median distance to nearest node")}</span></div>
      </div>
      <div className="historical-years">
        {result.by_year.map((r) => <div key={r.year} className="historical-row">
          <span>{r.year}</span><progress max={1} value={r.coverage_share} /><span>{r.events ? Math.round(r.coverage_share * 100) : 0}% ({r.covered}/{r.events})</span>
        </div>)}
      </div>
      <p className="hint caution">{t("Important: each event is represented by the centre of its burned-area polygon bounding box. It is not the ignition point and the dataset does not provide detection latency.")}</p>
      <p className="hint">{result.source.source_id} · {result.source.years[0]}–{result.source.years[1]}</p>
    </>}
  </section>;
}
