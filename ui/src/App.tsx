import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { CircleMarker, Polygon, Tooltip } from "react-leaflet";
import { api, runJob, type Climatology, type FeasibilityResult, type MCResponse } from "./api";
import { detectionColor, detectionRamp, radioColor, rgba, riskColor, smokeColor } from "./colors";
import { Compare } from "./components/Compare";
import { GridOverlay } from "./components/GridOverlay";
import { HistoricalValidation } from "./components/HistoricalValidation";
import { LocationSearch } from "./components/LocationSearch";
import { MapView, type Basemap } from "./components/MapView";
import { NodePage } from "./components/NodePage";
import { DesignPanel } from "./components/DesignPanel";
import { makeStudy, parseStudy, studyFileName } from "./study";
import { ParametersPanel, RunButton } from "./components/ParametersPanel";
import { ScrollPanel } from "./components/ScrollPanel";
import { ProgressButton } from "./components/ProgressButton";
import { CAUSE_COLOR, CAUSE_LABEL, ResultsDrawer, ResultsSummary } from "./components/ResultsPanel";
import type { FailureCause } from "./api";
import { Sensitivity } from "./components/Sensitivity";
import { SingleScenario } from "./components/SingleScenario";
import { WindDial } from "./components/WindDial";
import { Wizard } from "./components/Wizard";
import { toLatLon, type LatLon } from "./geo";
import { useI18n, type Lang } from "./i18n.tsx";
import { DEFAULT_PARAMS, isSibiri, toConfig, type Params } from "./params";
import { dismissWizard, shouldShowWizard } from "./wizard";
import { MapTools, type Sheet } from "./components/MapTools";
import { PHONE, useMedia } from "./useMedia";
import type { JobProgress } from "./api";

type Tab = "mc" | "single" | "sensitivity" | "compare" | "historical" | "node";
type Layers = { heatmap: boolean; gaps: boolean; ignitions: boolean; risk: boolean; radio: boolean; failures: boolean; relief: boolean; vegetation: boolean; fires: boolean };
const MORE: Tab[] = ["single", "sensitivity", "compare", "historical", "node"];

interface TerrainGrid { xs: number[]; ys: number[]; values: number[][]; provenance: string }
interface FireLayer { fires: { date: string; year: number; area_ha: number; commune: string; rings: [number, number][][] }[]; summary: { count: number; total_ha: number; years: number[] } }
const VEG_RGB: Record<number, [number, number, number]> = { 10: [34, 102, 51], 20: [140, 160, 60], 30: [214, 200, 110], 40: [240, 150, 200], 50: [200, 40, 40], 60: [180, 180, 180], 80: [60, 120, 210] };
const VEG_LABEL: Record<number, string> = { 10: "Tree cover", 20: "Shrubland (macchia)", 30: "Grassland", 40: "Cropland", 50: "Built-up", 60: "Bare ground", 80: "Water" };
const vegColor = (v: number): [number, number, number, number] => { const c = VEG_RGB[Math.round(v)]; return c ? [c[0], c[1], c[2], 200] : [0, 0, 0, 0]; };
const reliefColor = (g: TerrainGrid) => {
  const flat = g.values.flat();
  const lo = Math.min(...flat), hi = Math.max(...flat);
  return (v: number): [number, number, number, number] => { const k = (v - lo) / Math.max(hi - lo, 1); const c = Math.round(235 - 170 * k); return [c, c - 5, c - 20, 170]; };
};
const CAUSE_RGB: [number, number, number, number][] = [[59, 74, 140, 190], [217, 154, 30, 190], [138, 79, 179, 190]];
const causeColor = (v: number) => CAUSE_RGB[Math.round(v)] ?? [0, 0, 0, 0];

export function App() {
  const { t, lang, setLang } = useI18n();
  const [menuOpen, setMenuOpen] = useState(false);
  const MORE_HINT: Record<Tab, string> = { mc: "", single: "Watch one fire: smoke, readings, alert", sensitivity: "Which assumptions matter most, what to measure next", compare: "Put two or more networks side by side", historical: "Compare this network with official Sardegna CFVA fire history", node: "The sensor node: 3D model, parts, cost" };
  const TAB_LABEL: Record<Tab, string> = { mc: t("Design"), single: t("Single fire"), sensitivity: t("Sensitivity"), compare: t("Compare"), historical: t("Historical validation"), node: t("Sensor node") };
  const [tab, setTab] = useState<Tab>("mc");
  const [params, setParams] = useState<Params>(DEFAULT_PARAMS);
  const center: LatLon = [params.centerLat, params.centerLon];
  const FRAME = useMemo(() => ({ lat0: params.centerLat, lon0: params.centerLon }), [params.centerLat, params.centerLon]);
  const [nodes, setNodes] = useState<LatLon[]>([]);
  const [gateway, setGateway] = useState<LatLon>(center);
  const [run, setRun] = useState<MCResponse | null>(null);
  const [showResults, setShowResults] = useState(false);
  const [stale, setStale] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [layers, setLayers] = useState<Layers>({ heatmap: true, gaps: false, ignitions: false, risk: false, radio: false, failures: false, relief: false, vegetation: false, fires: false });
  const [risk, setRisk] = useState<Awaited<ReturnType<typeof api.risk>> | null>(null);
  const [radio, setRadio] = useState<Awaited<ReturnType<typeof api.radio>> | null>(null);
  const [trace, setTrace] = useState<MCResponse["trace"]>(null);
  const [ignition, setIgnition] = useState<LatLon | null>(toLatLon(FRAME, -350, 0));
  const [singleOverlay, setSingleOverlay] = useState<React.ReactNode>(null);
  const [nodeStates, setNodeStates] = useState<("idle" | "rising" | "alert")[] | undefined>(undefined);
  const [selectedNode, setSelectedNode] = useState<number | null>(null);
  const [analyses, setAnalyses] = useState<Record<string, unknown>>({});
  const [goal, setGoal] = useState({ target: "10", required: "85", budget: "3000" });
  const [goalError, setGoalError] = useState<string | null>(null);
  const [feasibility, setFeasibility] = useState<FeasibilityResult | null>(null);
  const [designShare, setDesignShare] = useState<number | null>(null);
  const designNetwork = async () => {
    const tm = Number(goal.target.replace(",", ".")), rq = Number(goal.required.replace(",", ".")) / 100, bg = Number(goal.budget.replace(",", "."));
    if (!(tm > 0)) return setGoalError(t("Target: enter minutes greater than 0"));
    if (!(rq > 0 && rq < 1)) return setGoalError(t("Required share: enter a percentage between 1 and 99"));
    if (!(bg >= 0)) return setGoalError(t("Budget: enter an amount in euro"));
    setGoalError(null); setError(null); setBusy("design"); setDesignShare(0);
    const cfg = toConfig({ ...params, target: tm });
    setParams((q) => ({ ...q, target: tm }));
    try {
      const r = await runJob<FeasibilityResult>("/api/jobs/feasibility", { config: cfg, gateway, target_minutes: tm, required: rq, budget_eur: bg, node_type: params.nodeType }, (x) => setDesignShare(x)).promise;
      setFeasibility(r);
      setAnalyses((a) => ({ ...a, feasibility: r }));
      if (r.network.nodes.length) setNodes(r.network.nodes);
      if (r.run_id) {
        const rec = await (await fetch(`/api/runs/${r.run_id}`)).json();
        setRun({ run_id: r.run_id, results: rec.results, notice: rec.notice });
      }
      setStale(false);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(null); setDesignShare(null);
    }
  };
  const [studyMsg, setStudyMsg] = useState<string | null>(null);
  const exportStudy = async () => {
    const d = await api.defaults().catch(() => null);
    const s = makeStudy({ model_version: d?.model_version ?? null, name: params.placeName, notes: "", params, nodes, gateway, last_run: run, analyses });
    const url = URL.createObjectURL(new Blob([JSON.stringify(s, null, 2)], { type: "application/json" }));
    const a = document.createElement("a");
    a.href = url; a.download = studyFileName(s); a.click();
    URL.revokeObjectURL(url);
  };
  const importStudy = async (file: File) => {
    try {
      const s = parseStudy(await file.text());
      setParams(s.params); setNodes(s.nodes); setGateway(s.gateway); setRun(s.last_run); setAnalyses(s.analyses); setStale(false);
      setStudyMsg(t("Study loaded: {n}", { n: s.name }));
    } catch (e) {
      setStudyMsg(t("Could not load the study: {e}", { e: (e as Error).message }));
    }
  };
  const [viewCenter, setViewCenter] = useState<LatLon | null>(null);
  const [basemap, setBasemap] = useState<Basemap>(() => { try { return (localStorage.getItem("basemap") as Basemap) || "street"; } catch { return "street"; } });
  const pickBasemap = (b: Basemap) => { setBasemap(b); try { localStorage.setItem("basemap", b); } catch { /* ignore */ } };
  const store = (() => { try { return window.localStorage; } catch { return null; } })();
  const [wizard, setWizard] = useState(() => shouldShowWizard(store));

  const config = useMemo(() => toConfig(params), [params]);
  useEffect(() => {
    api.climatology(params.centerLat, params.centerLon).then(({ climatology: c, can_fetch }) => {
      setClimate(c); setCanFetchClimate(can_fetch);
      if (c && !windTouched.current) setParams((q) => (q.windMode === "fixed" ? { ...q, windMode: "era5" } : q));
      if (!c && !can_fetch) setParams((q) => (q.windMode === "era5" ? { ...q, windMode: "random" } : q));
    }).catch(() => setClimate(null));
  }, [params.centerLat, params.centerLon]);
  const phone = useMedia(PHONE);
  const [mapFull, setMapFull] = useState(false);
  const [sheet, setSheet] = useState<Sheet>(null);
  const [overlayEl, setOverlayEl] = useState<HTMLDivElement | null>(null);
  const [job, setJob] = useState<{ id: string; progress: JobProgress | null; started: number } | null>(null);
  const [optimizerOn, setOptimizerOn] = useState(true);
  const [climate, setClimate] = useState<Climatology | null>(null);
  const [canFetchClimate, setCanFetchClimate] = useState(false);
  const [climateJob, setClimateJob] = useState<{ elapsed: number } | null>(null);
  const [climateError, setClimateError] = useState<string | null>(null);
  const fetchClimate = async () => {
    setClimateJob({ elapsed: 0 }); setClimateError(null);
    try {
      const job = runJob<Climatology>("/api/jobs/climatology", { lat: params.centerLat, lon: params.centerLon }, (_s, p) => setClimateJob({ elapsed: (p as { elapsed_s?: number }).elapsed_s ?? 0 }));
      setClimate(await job.promise);
    } catch (e) {
      setClimateError((e as Error).message);
      setParams((q) => (q.windMode === "era5" ? { ...q, windMode: "random" } : q));
    } finally {
      setClimateJob(null);
    }
  };
  useEffect(() => { if (!phone) { setMapFull(false); setSheet(null); } }, [phone]);
  const touch = () => setStale(true);
  const windTouched = useRef(false);
  const changeParams = (p: Partial<Params>) => {
    if (p.windMode !== undefined || p.windDir !== undefined || p.windSpeed !== undefined) windTouched.current = true;
    setParams((q) => ({ ...q, ...p }));
    touch();
    if (p.windMode === "era5" && !climate && canFetchClimate && !climateJob) fetchClimate();
  };

  const place = useCallback(async (cfg = config, gw = gateway) => {
    setBusy("place");
    setError(null);
    try {
      if (cfg.placement?.strategy === "optimized") {
        // long run: background job, nodes appear on the map as they are added
        const frame = { lat0: cfg.area.center_lat, lon0: cfg.area.center_lon };
        const { job_id } = await api.startPlacementJob(cfg, gw);
        const started = Date.now();
        setJob({ id: job_id, progress: null, started });
        for (;;) {
          await new Promise((r) => setTimeout(r, 400));
          const j = await api.job<{ nodes: LatLon[]; trace: MCResponse["trace"] }>(job_id);
          setJob({ id: job_id, progress: j.progress, started });
          if (j.progress?.nodes) setNodes(j.progress.nodes.map(([x, y]) => toLatLon(frame, x, y)));
          if (j.status === "done" && j.result) { setNodes(j.result.nodes); setTrace(j.result.trace ?? null); break; }
          if (j.status === "error") throw new Error(j.error ?? "optimizer failed");
          if (j.status === "cancelled") break;
        }
      } else {
        const r = await api.placement(cfg, gw);
        setNodes(r.nodes);
        setTrace(r.trace ?? null);
      }
      touch();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setJob(null);
      setBusy(null);
    }
  }, [config, gateway]);

  useEffect(() => { place(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const [maxScenarios, setMaxScenarios] = useState(100_000);
  useEffect(() => {
    api.defaults().then((d) => {
      if (d?.limits?.max_scenarios) setMaxScenarios(d.limits.max_scenarios);
      if (d?.limits?.optimizer === false) { setOptimizerOn(false); setParams((q) => (q.placement === "optimized" ? { ...q, placement: "hex" } : q)); }
    }).catch(() => undefined);
  }, []);

  const moveStudyArea = (lat: number, lon: number, name: string) => {
    const next = { ...params, centerLat: lat, centerLon: lon, placeName: name };
    const gw: LatLon = [lat, lon];
    setParams(next);
    setGateway(gw);
    setIgnition(toLatLon({ lat0: lat, lon0: lon }, -350, 0));
    setRun(null);
    setShowResults(false);
    setRisk(null);
    setRadio(null);
    setSingleOverlay(null);
    setNodeStates(undefined);
    place(toConfig(next), gw);
  };

  const [runShare, setRunShare] = useState<number | null>(null);
  const runMC = async () => {
    setBusy("run");
    setError(null);
    setRunShare(0);
    try {
      const job = runJob<MCResponse>("/api/jobs/montecarlo", { config, nodes, gateway }, (share) => setRunShare(share));
      setRun(await job.promise);
      setFeasibility(null);
      setStale(false);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(null);
      setRunShare(null);
    }
  };

  useEffect(() => {
    if (layers.risk) api.risk(config).then(setRisk).catch((e) => setError(e.message));
  }, [layers.risk, params.radius, params.centerLat, params.centerLon]); // eslint-disable-line react-hooks/exhaustive-deps
  const [terrain, setTerrain] = useState<{ relief?: TerrainGrid; vegetation?: TerrainGrid; fires?: FireLayer }>({});
  useEffect(() => { setTerrain({}); }, [params.centerLat, params.centerLon]);
  useEffect(() => {
    (["relief", "vegetation", "fires"] as const).forEach((k) => {
      if (layers[k] && !terrain[k]) api.territory(config, k).then((d) => setTerrain((s) => ({ ...s, [k]: d }))).catch((e) => setError(e.message));
    });
  }, [layers.relief, layers.vegetation, layers.fires, params.centerLat, params.centerLon]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (layers.radio) api.radio(config, gateway).then(setRadio).catch((e) => setError(e.message));
  }, [layers.radio, params.radius, gateway]); // eslint-disable-line react-hooks/exhaustive-deps

  const onMapClick = (ll: LatLon) => {
    if (tab === "single") { setIgnition(ll); return; }
    setNodes((n) => [...n, ll]);
    touch();
  };

  const hm = run?.results.heatmap;
  // dominant failure cause per cell, encoded 0..2 (share of failures >= 0.5 of the cell's missing mass)
  const failureGrid = useMemo(() => {
    const fm = run?.results.failure_map;
    if (!fm) return null;
    const cs = fm.causes;
    const values = fm.share[cs[0]].map((row, j) => row.map((_, i) => {
      const v = cs.map((c) => fm.share[c][j][i] ?? NaN);
      const tot = v.reduce((a, b) => a + (Number.isFinite(b) ? b : 0), 0);
      if (!Number.isFinite(v[0]) || tot < 0.05) return null;
      return v.indexOf(Math.max(...v));
    }));
    return { xs: fm.xs, ys: fm.ys, values };
  }, [run]);
  const ignitionPoints = useMemo(() => {
    if (!run || !layers.ignitions) return undefined;
    const ig = run.results.ignitions;
    return ig.x.map((x, i) => {
      const [lat, lon] = toLatLon(FRAME, x, ig.y[i]);
      const tm = ig.t_min[i];
      return { lat, lon, detected: tm !== null && tm <= run.results.metrics.target_minutes };
    });
  }, [run, layers.ignitions, FRAME]);

  const basemapSwitch = (
    <div className="basemap-switch" role="radiogroup" aria-label={t("Base map")}>
      {(["street", "satellite", "topo"] as Basemap[]).map((b) => (
        <button key={b} role="radio" aria-checked={basemap === b} className={basemap === b ? "on" : ""} onClick={() => pickBasemap(b)}>
          <span className={`swatch swatch-${b}`} aria-hidden="true" />
          {t({ street: "Street map", satellite: "Satellite", topo: "Topographic" }[b])}
        </button>
      ))}
    </div>
  );
  const mcLayers = (
    <>
      <fieldset className="layer-toggles">
        <legend>{t("Map layers")}</legend>
        {([["heatmap", t("Detection heatmap")], ["failures", t("Why fires are missed")], ["gaps", t("Coverage gaps")], ["ignitions", t("Simulated ignitions")], ["risk", t("Ignition risk (OSM)")], ["radio", t("Weak radio coverage")], ["fires", t("Past fires (EFFIS)")], ["vegetation", t("Vegetation (WorldCover)")], ["relief", t("Relief (DEM)")]] as [keyof Layers, string][]).map(([k, l]) => (
          <label key={k}><input type="checkbox" checked={layers[k]} onChange={(e) => setLayers((s) => ({ ...s, [k]: e.target.checked }))} /> {l}</label>
        ))}
      </fieldset>
      <div className="legend-notes">
        {layers.heatmap && hm && (
          <div className="ramp">
            <span>{t("P(detected within {m} min) by ignition cell", { m: params.target })}</span>
            <div className="ramp-bar" style={{ background: `linear-gradient(90deg, ${detectionRamp(6).map(rgba).join(",")})` }} />
            <div className="ramp-ticks"><span>0%</span><span>50%</span><span>100%</span></div>
          </div>
        )}
        {layers.failures && run?.results.failure_map && (
          <p className="legend-note cause-legend">{(["no_detection", "late", "radio"] as FailureCause[]).map((c) => <span key={c}><i className="dot-key" style={{ background: CAUSE_COLOR[c] }} /> {t(CAUSE_LABEL[c])}</span>)}</p>
        )}
        {layers.ignitions && run && <p className="legend-note"><i className="dot-key dark" /> {t("detected within target")} <i className="dot-key red" /> {t("missed")}</p>}
        {layers.fires && terrain.fires && <p className="legend-note">{t("{n} burnt areas since {y}, {h} ha in total, within 25 km (EFFIS maps fires of about 30 ha and more)", { n: terrain.fires.summary.count, y: terrain.fires.summary.years[0] ?? "–", h: Math.round(terrain.fires.summary.total_ha) })}</p>}
        {layers.vegetation && terrain.vegetation && <p className="legend-note veg-legend">{Object.entries(VEG_RGB).map(([k, c]) => <span key={k}><i className="dot-key" style={{ background: `rgb(${c.join(",")})` }} /> {t(VEG_LABEL[+k])}</span>)}</p>}
        {layers.relief && terrain.relief && <p className="legend-note">{t("Elevation {a}–{b} m (darker = higher)", { a: Math.round(Math.min(...terrain.relief.values.flat())), b: Math.round(Math.max(...terrain.relief.values.flat())) })}</p>}
        {layers.risk && risk && <p className="legend-note">{t("Risk source:")} {risk.provenance}</p>}
        {layers.radio && radio && <p className="legend-note">{t("Blue shading = lower delivery probability to the gateway")}</p>}
      </div>
    </>
  );
  const smokeLegend = (
    <>
      <strong>{t("Smoke at ground level (PM2.5)")}</strong>
      <div className="ramp-bar" style={{ background: `linear-gradient(90deg, ${[5, 50, 500, 5000].map((c) => rgba(smokeColor(c * 1.01))).join(",")})` }} />
      <div className="ramp-ticks"><span>5</span><span>50</span><span>500</span><span>5000 µg/m³</span></div>
      <p className="legend-note">{t("Parametric plume at the time shown by the slider. The shaded square is the computed area.")}</p>
    </>
  );
  const windDial = (inline: boolean) => (
    <WindDial inline={inline} localClimate={params.windMode === "era5"} dirFrom={params.windDir} speed={params.windSpeed} random={tab === "mc" && params.windMode !== "fixed"} onChange={(d, s) => changeParams({ windDir: d, windSpeed: s, windMode: "fixed" })} />
  );

  return (
    <div className={`app${mapFull ? " map-full" : ""}`}>
      <header>
        <div className="brand">
          <h1>{t("Wildfire network simulator")}</h1>
          <p>{t("{place}. Parametric model V1, simulated under declared assumptions, not a prediction.", { place: params.placeName })}</p>
        </div>
        <nav className="views" aria-label={t("Views")}>
          {tab === "mc" ? (
            <div className="more">
              <button type="button" className="more-btn" aria-haspopup="menu" aria-expanded={menuOpen} onClick={() => setMenuOpen((o) => !o)}>{t("Explore further")} ▾</button>
              {menuOpen && (
                <ul className="more-menu" role="menu">
                  {MORE.map((k) => (
                    <li key={k} role="none"><button type="button" role="menuitem" onClick={() => { setTab(k); setMenuOpen(false); setNodeStates(undefined); setSingleOverlay(null); }}>
                      <strong>{TAB_LABEL[k]}</strong><span>{t(MORE_HINT[k])}</span>
                    </button></li>
                  ))}
                </ul>
              )}
            </div>
          ) : (
            <div className="back">
              <button type="button" className="back-btn" onClick={() => { setTab("mc"); setNodeStates(undefined); setSingleOverlay(null); }}>← {t("Back to the design")}</button>
              <span className="view-title">{TAB_LABEL[tab]}</span>
            </div>
          )}
        </nav>
        <div className="header-tools">
          <button className="guide" onClick={() => setWizard(true)} aria-label={t("Open the guide")}>{t("Guide")}</button>
          <div className="lang" role="group" aria-label={t("Language")}>
            {(["it", "en"] as Lang[]).map((l) => (
              <button key={l} className={lang === l ? "on" : ""} aria-pressed={lang === l} onClick={() => setLang(l)}>{l.toUpperCase()}</button>
            ))}
          </div>
        </div>
      </header>

      {tab === "node" ? <main className="page"><NodePage /></main> : <main>
        <div className="map-wrap">
          <MapView
            basemap={basemap}
            hideZoom={phone}
            touch={phone}
            nodeMenu={tab !== "single"}
            refitKey={mapFull}
            center={center}
            radius={params.radius}
            nodes={nodes}
            nodeStates={tab === "single" ? nodeStates : undefined}
            selectedNode={tab === "single" ? selectedNode : null}
            gateway={gateway}
            ignition={tab === "single" ? ignition : null}
            ignitionPoints={tab === "mc" ? ignitionPoints : undefined}
            clickMode={tab === "single" ? "ignition" : "add"}
            onMapClick={onMapClick}
            onMoveNode={(i, ll) => { setNodes((n) => n.map((q, k) => (k === i ? ll : q))); touch(); }}
            onRemoveNode={(i) => { setNodes((n) => n.filter((_, k) => k !== i)); touch(); }}
            onSelectNode={setSelectedNode}
            onMoveGateway={(ll) => { setGateway(ll); touch(); }}
            onViewCenter={setViewCenter}
          >
            {tab === "mc" && layers.risk && risk && <GridOverlay frame={FRAME} xs={risk.xs} ys={risk.ys} values={risk.values} color={riskColor} />}
            {tab === "mc" && layers.radio && radio && <GridOverlay frame={FRAME} xs={radio.xs} ys={radio.ys} values={radio.pdr} color={radioColor} />}
            {tab === "mc" && layers.relief && terrain.relief && <GridOverlay frame={FRAME} xs={terrain.relief.xs} ys={terrain.relief.ys} values={terrain.relief.values} color={reliefColor(terrain.relief)} opacity={0.75} />}
            {tab === "mc" && layers.vegetation && terrain.vegetation && <GridOverlay frame={FRAME} xs={terrain.vegetation.xs} ys={terrain.vegetation.ys} values={terrain.vegetation.values} color={vegColor} opacity={0.7} />}
            {tab === "mc" && layers.fires && terrain.fires?.fires.map((f, i) => f.rings.map((ring, j) => (
              <Polygon key={`${i}-${j}`} positions={ring.map(([lon, lat]) => [lat, lon] as [number, number])} pathOptions={{ color: "#c4321f", weight: 1.5, fillOpacity: 0.25 }}>
                <Tooltip>{t("Burnt {d}: {a} ha, {c}", { d: f.date, a: f.area_ha, c: f.commune })}</Tooltip>
              </Polygon>
            )))}
            {tab === "mc" && layers.heatmap && hm && <GridOverlay frame={FRAME} xs={hm.xs} ys={hm.ys} values={hm.p} color={detectionColor} opacity={0.85} />}
            {tab === "mc" && layers.failures && failureGrid && <GridOverlay frame={FRAME} xs={failureGrid.xs} ys={failureGrid.ys} values={failureGrid.values} color={causeColor} opacity={0.8} />}
            {tab === "mc" && layers.gaps && run?.results.coverage_gaps.map(([x, y], i) => (
              <CircleMarker key={i} center={toLatLon(FRAME, x, y)} radius={4} pathOptions={{ color: "#C4321F", weight: 1.5, fill: false }}>
                <Tooltip>{t("Coverage gap: below 50% detection within target")}</Tooltip>
              </CircleMarker>
            ))}
            {tab === "single" && singleOverlay}
          </MapView>

          {phone ? (showResults ? null : <MapTools
              fullscreen={mapFull}
              onFullscreen={() => { setMapFull((f) => !f); setSheet(null); }}
              sheet={sheet}
              onSheet={setSheet}
              showWind={tab === "mc" || tab === "single"}
              windDir={params.windDir}
              windSpeed={params.windSpeed}
              windRandom={tab === "mc" && params.windMode !== "fixed"}
              layers={<div className="sheet-layers">{basemapSwitch}{tab === "mc" ? mcLayers : tab === "single" && singleOverlay ? smokeLegend : null}</div>}
              wind={windDial(true)}
            />
          ) : (
            <>
              {basemapSwitch}
              {(tab === "mc" || tab === "single") && windDial(false)}
              {tab === "mc" && <div className="map-legend">{mcLayers}</div>}
              {tab === "single" && singleOverlay && <div className="map-legend smoke-legend">{smokeLegend}</div>}
            </>
          )}

          {tab === "mc" && (run || error || busy === "run") && !showResults && (
            <ResultsSummary run={run} error={error} running={busy === "run"} share={runShare} stale={stale} onOpen={() => setShowResults(true)} />
          )}
          {tab === "mc" && run && showResults && <ResultsDrawer run={run} stale={stale} onClose={() => setShowResults(false)} />}
          {mapFull && (
            <div className="map-full-actions">
              {tab === "mc" && <RunButton busy={busy ?? (params.windMode === "era5" && !climate ? "climate" : null)} nodeCount={nodes.length} share={runShare} label={t("Evaluate the network on the map")} />}
              <div ref={setOverlayEl} className="map-full-slot" />
            </div>
          )}
        </div>

        <aside>
          <ScrollPanel actions={tab === "mc" ? (
            <div className="actions-pair">
              {optimizerOn && (
                <ProgressButton type="button" onClick={designNetwork} share={designShare} busy={busy === "design"} disabled={!!busy || (params.windMode === "era5" && !climate)}>
                  {busy === "design" ? `${t("Designing the network…")} ${Math.round((designShare ?? 0) * 100)}%` : t("Design the network")}
                </ProgressButton>
              )}
              <RunButton busy={busy ?? (params.windMode === "era5" && !climate ? "climate" : null)} nodeCount={nodes.length} share={runShare} label={t("Evaluate the network on the map")} secondary={optimizerOn} />
            </div>
          ) : undefined}>
          {tab === "mc" && (
            <>
              {phone && <p className="notice-mobile">{t("Parametric model V1, simulated under declared assumptions, not a prediction.")}</p>}
              <DesignPanel
                params={params}
                onParams={changeParams}
                location={<>
                  <LocationSearch placeName={params.placeName} viewCenter={viewCenter} onPick={moveStudyArea} />
                  {!isSibiri(params) && <p className="hint caution">{t("Weather, fuel, emission and cost defaults are Mediterranean assumptions. Adjust them for this region.")}</p>}
                </>}
                goal={goal}
                onGoal={(g) => { setGoal((q) => ({ ...q, ...g })); touch(); }}
                feasibility={feasibility}
                run={run}
                stale={stale}
                goalError={goalError}
                optimizerEnabled={optimizerOn}
                onDetails={() => setShowResults(true)}
                advanced={<>
                  <ParametersPanel compact touch={phone} params={params} onChange={changeParams} onPlace={() => place()} onRun={runMC} busy={busy} nodeCount={nodes.length} maxScenarios={maxScenarios} optimizerEnabled={optimizerOn} job={job} onCancelJob={() => job && api.cancelJob(job.id)} climatology={climate} canFetchClimate={canFetchClimate} climateJob={climateJob} climateError={climateError} />
                  {trace && trace.length > 0 && (
                    <p className="hint optimizer">
                      {t("Optimizer: {n} sensors reach {p} within {m} min on validation fires.", { n: trace[trace.length - 1].n, p: `${(trace[trace.length - 1].p_validation * 100).toFixed(1)}%`, m: params.target })}
                    </p>
                  )}
                  <fieldset className="study">
                    <legend>{t("Study")}</legend>
                    <div className="study-buttons">
                      <button type="button" className="secondary" onClick={exportStudy}>{t("Export study")}</button>
                      <label className="secondary file-btn">
                        {t("Import study")}
                        <input type="file" accept=".json,application/json" onChange={(e) => { const f = e.target.files?.[0]; if (f) importStudy(f); e.target.value = ""; }} />
                      </label>
                    </div>
                    <p className="hint">{studyMsg ?? t("Saves parameters, sensors, gateway, last results and analyses in one file you can reopen later.")}</p>
                  </fieldset>
                </>}
              />
            </>
          )}
          {tab === "single" && (
            <SingleScenario params={params} config={config} nodes={nodes} gateway={gateway} ignition={ignition} selectedNode={selectedNode} onParams={changeParams} onOverlay={setSingleOverlay} onNodeStates={setNodeStates} onSelectNode={setSelectedNode} playerTarget={mapFull ? overlayEl : null} />
          )}
          {tab === "sensitivity" && <Sensitivity params={params} config={config} nodes={nodes} gateway={gateway} onResult={(k, r) => setAnalyses((a) => ({ ...a, [k]: r }))} />}
          {tab === "compare" && <Compare params={params} config={config} nodes={nodes} gateway={gateway} />}
          {tab === "historical" && <HistoricalValidation config={config} nodes={nodes} gateway={gateway} />}
          {tab !== "mc" && error && <p className="error">{error}</p>}
          </ScrollPanel>
        </aside>
      </main>}

      {wizard && <Wizard onClose={(forever) => { dismissWizard(store, forever); setWizard(false); }} />}
    </div>
  );
}
