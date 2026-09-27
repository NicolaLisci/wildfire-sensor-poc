import { useCallback, useEffect, useMemo, useState } from "react";
import { CircleMarker, Tooltip } from "react-leaflet";
import { api, type MCResponse } from "./api";
import { detectionColor, radioColor, riskColor, detectionRamp, rgba } from "./colors";
import { GridOverlay } from "./components/GridOverlay";
import { MapView } from "./components/MapView";
import { ParametersPanel } from "./components/ParametersPanel";
import { ResultsPanel } from "./components/ResultsPanel";
import { SingleScenario } from "./components/SingleScenario";
import { Sensitivity } from "./components/Sensitivity";
import { Compare } from "./components/Compare";
import { Wizard } from "./components/Wizard";
import { WindDial } from "./components/WindDial";
import { dismissWizard, shouldShowWizard } from "./wizard";
import { toLatLon, type LatLon } from "./geo";
import { CENTER, DEFAULT_PARAMS, toConfig, type Params } from "./params";
import { useI18n, type Lang } from "./i18n.tsx";

type Tab = "mc" | "single" | "sensitivity" | "compare";
type Layers = { heatmap: boolean; gaps: boolean; ignitions: boolean; risk: boolean; radio: boolean };
const FRAME = { lat0: CENTER[0], lon0: CENTER[1] };
const TABS: Tab[] = ["mc", "single", "sensitivity", "compare"];

export function App() {
  const { t, lang, setLang } = useI18n();
  const TAB_LABEL: Record<Tab, string> = { mc: t("Monte Carlo"), single: t("Single fire"), sensitivity: t("Sensitivity"), compare: t("Compare") };
  const [tab, setTab] = useState<Tab>("mc");
  const [params, setParams] = useState<Params>(DEFAULT_PARAMS);
  const [nodes, setNodes] = useState<LatLon[]>([]);
  const [gateway, setGateway] = useState<LatLon>(CENTER);
  const [run, setRun] = useState<MCResponse | null>(null);
  const [stale, setStale] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [layers, setLayers] = useState<Layers>({ heatmap: true, gaps: false, ignitions: false, risk: false, radio: false });
  const [risk, setRisk] = useState<Awaited<ReturnType<typeof api.risk>> | null>(null);
  const [radio, setRadio] = useState<Awaited<ReturnType<typeof api.radio>> | null>(null);
  const [trace, setTrace] = useState<MCResponse["trace"]>(null);
  const [ignition, setIgnition] = useState<LatLon | null>([CENTER[0], CENTER[1] - 0.004]);
  const [singleOverlay, setSingleOverlay] = useState<React.ReactNode>(null);
  const [nodeStates, setNodeStates] = useState<("idle" | "rising" | "alert")[] | undefined>(undefined);
  const [selectedNode, setSelectedNode] = useState<number | null>(null);
  const store = (() => { try { return window.localStorage; } catch { return null; } })();
  const [wizard, setWizard] = useState(() => shouldShowWizard(store));

  const config = useMemo(() => toConfig(params), [params]);

  const touch = () => setStale(true);
  const changeParams = (p: Partial<Params>) => { setParams((q) => ({ ...q, ...p })); touch(); };

  const place = useCallback(async (cfg = config) => {
    setBusy("place");
    setError(null);
    try {
      const r = await api.placement(cfg, gateway);
      setNodes(r.nodes);
      setTrace(r.trace ?? null);
      touch();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(null);
    }
  }, [config, gateway]);

  useEffect(() => { place(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const runMC = async () => {
    setBusy("run");
    setError(null);
    try {
      setRun(await api.montecarlo(config, nodes, gateway));
      setStale(false);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(null);
    }
  };

  useEffect(() => {
    if (layers.risk) api.risk(config).then(setRisk).catch((e) => setError(e.message));
  }, [layers.risk, params.radius]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (layers.radio) api.radio(config, gateway).then(setRadio).catch((e) => setError(e.message));
  }, [layers.radio, params.radius, gateway]); // eslint-disable-line react-hooks/exhaustive-deps

  const onMapClick = (ll: LatLon) => {
    if (tab === "single") { setIgnition(ll); return; }
    setNodes((n) => [...n, ll]);
    touch();
  };

  const hm = run?.results.heatmap;
  const ignitionPoints = useMemo(() => {
    if (!run || !layers.ignitions) return undefined;
    const ig = run.results.ignitions;
    return ig.x.map((x, i) => {
      const [lat, lon] = toLatLon(FRAME, x, ig.y[i]);
      const t = ig.t_min[i];
      return { lat, lon, detected: t !== null && t <= run.results.metrics.target_minutes };
    });
  }, [run, layers.ignitions]);

  return (
    <div className="app">
      <header>
        <div className="brand">
          <h1>{t("Wildfire network simulator")}</h1>
          <p>{t("Sibiri, Sardinia. Parametric model V1, simulated under declared assumptions, not a prediction.")}</p>
        </div>
        <nav className="tabs" role="tablist">
          {TABS.map((k) => (
            <button key={k} role="tab" aria-selected={tab === k} className={tab === k ? "on" : ""} onClick={() => { setTab(k); setNodeStates(undefined); setSingleOverlay(null); }}>
              {TAB_LABEL[k]}
            </button>
          ))}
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

      <main>
        <div className="map-wrap">
          <MapView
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
          >
            {tab === "mc" && layers.risk && risk && <GridOverlay frame={FRAME} xs={risk.xs} ys={risk.ys} values={risk.values} color={riskColor} />}
            {tab === "mc" && layers.radio && radio && <GridOverlay frame={FRAME} xs={radio.xs} ys={radio.ys} values={radio.pdr} color={radioColor} />}
            {tab === "mc" && layers.heatmap && hm && <GridOverlay frame={FRAME} xs={hm.xs} ys={hm.ys} values={hm.p} color={detectionColor} opacity={0.85} />}
            {tab === "mc" && layers.gaps && run?.results.coverage_gaps.map(([x, y], i) => {
              const ll = toLatLon(FRAME, x, y);
              return <CircleMarker key={i} center={ll} radius={4} pathOptions={{ color: "#C4321F", weight: 1.5, fill: false }}><Tooltip>{t("Coverage gap: below 50% detection within target")}</Tooltip></CircleMarker>;
            })}
            {tab === "single" && singleOverlay}
          </MapView>
          {(tab === "mc" || tab === "single") && (
            <WindDial
              dirFrom={params.windDir}
              speed={params.windSpeed}
              random={tab === "mc" && params.windMode === "random"}
              onChange={(d, s) => changeParams({ windDir: d, windSpeed: s, windMode: "fixed" })}
            />
          )}
          {tab === "mc" && (
            <div className="map-legend">
              <fieldset className="layer-toggles">
                <legend>{t("Map layers")}</legend>
                {([["heatmap", t("Detection heatmap")], ["gaps", t("Coverage gaps")], ["ignitions", t("Simulated ignitions")], ["risk", t("Ignition risk (OSM)")], ["radio", t("Weak radio coverage")]] as [keyof Layers, string][]).map(([k, l]) => (
                  <label key={k}><input type="checkbox" checked={layers[k]} onChange={(e) => setLayers((s) => ({ ...s, [k]: e.target.checked }))} /> {l}</label>
                ))}
              </fieldset>
              {layers.heatmap && hm && (
                <div className="ramp">
                  <span>{t("P(detected within {m} min) by ignition cell", { m: params.target })}</span>
                  <div className="ramp-bar" style={{ background: `linear-gradient(90deg, ${detectionRamp(6).map(rgba).join(",")})` }} />
                  <div className="ramp-ticks"><span>0%</span><span>50%</span><span>100%</span></div>
                </div>
              )}
              {layers.ignitions && run && <p className="legend-note"><i className="dot-key dark" /> {t("detected within target")} <i className="dot-key red" /> {t("missed")}</p>}
              {layers.risk && risk && <p className="legend-note">{t("Risk source:")} {risk.provenance}</p>}
              {layers.radio && radio && <p className="legend-note">{t("Blue shading = lower delivery probability to the gateway")}</p>}
            </div>
          )}
        </div>

        <aside>
          {tab === "mc" && (
            <>
              <ParametersPanel params={params} onChange={changeParams} onPlace={() => place()} onRun={runMC} busy={busy} nodeCount={nodes.length} />
              {trace && trace.length > 0 && (
                <p className="hint optimizer">
                  {t("Optimizer: {n} sensors reach {p} within {m} min on validation fires.", { n: trace[trace.length - 1].n, p: `${(trace[trace.length - 1].p_validation * 100).toFixed(1)}%`, m: params.target })}
                </p>
              )}
            </>
          )}
          {tab === "single" && (
            <SingleScenario
              params={params}
              config={config}
              nodes={nodes}
              gateway={gateway}
              ignition={ignition}
              selectedNode={selectedNode}
              onParams={changeParams}
              onOverlay={setSingleOverlay}
              onNodeStates={setNodeStates}
              onSelectNode={setSelectedNode}
            />
          )}
          {tab === "sensitivity" && <Sensitivity params={params} config={config} nodes={nodes} gateway={gateway} />}
          {tab === "compare" && <Compare params={params} config={config} nodes={nodes} gateway={gateway} />}
        </aside>
      </main>

      {tab === "mc" && (
        <footer>
          {stale && run && <p className="stale">{t("Inputs changed since this run. Run again to update the numbers.")}</p>}
          <ResultsPanel run={run} error={error} />
        </footer>
      )}
      {tab !== "mc" && error && <footer><p className="error">{error}</p></footer>}
      {wizard && <Wizard onClose={(forever) => { dismissWizard(store, forever); setWizard(false); }} />}
    </div>
  );
}
