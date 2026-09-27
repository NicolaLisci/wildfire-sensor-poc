import { useEffect, useMemo, useRef, useState } from "react";
import { api, type Partial as Cfg, type SingleResponse } from "../api";
import { smokeColor } from "../colors";
import type { LatLon } from "../geo";
import { CENTER, compass, type Params } from "../params";
import { GridOverlay } from "./GridOverlay";
import { LineChart } from "./LineChart";
import type { NodeState } from "./MapView";

const FRAME = { lat0: CENTER[0], lon0: CENTER[1] };

interface Props {
  params: Params;
  config: Cfg;
  nodes: LatLon[];
  gateway: LatLon;
  ignition: LatLon | null;
  selectedNode: number | null;
  onParams: (p: Partial<Params>) => void;
  onOverlay: (n: React.ReactNode) => void;
  onNodeStates: (s: NodeState[] | undefined) => void;
  onSelectNode: (i: number | null) => void;
}

export function SingleScenario({ params: p, config, nodes, gateway, ignition, selectedNode, onParams, onOverlay, onNodeStates, onSelectNode }: Props) {
  const [sim, setSim] = useState<SingleResponse | null>(null);
  const [frame, setFrame] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const timer = useRef<number | null>(null);

  const simulate = async () => {
    if (!ignition) return;
    setBusy(true);
    setError(null);
    try {
      const cfg = { ...config, weather: { ...config.weather, model: "fixed" } };
      const r = await api.single(cfg, nodes, gateway, ignition);
      setSim(r);
      setFrame(0);
      setPlaying(true);
      const first = r.alerts.filter((a) => a.alert_t !== null).sort((a, b) => a.alert_t! - b.alert_t!)[0];
      onSelectNode(first ? first.node : 0);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    if (!playing || !sim) return;
    timer.current = window.setInterval(() => {
      setFrame((f) => {
        if (f >= sim.frames.length - 1) { setPlaying(false); return f; }
        return f + 1;
      });
    }, 160);
    return () => { if (timer.current) window.clearInterval(timer.current); };
  }, [playing, sim]);

  useEffect(() => { setSim(null); onNodeStates(undefined); onOverlay(null); }, [ignition, nodes.length]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => () => { onOverlay(null); onNodeStates(undefined); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const t = sim ? sim.frames[frame].t : 0;
  const k = sim ? Math.max(0, sim.t.findIndex((x) => x >= t - 1e-6)) : 0;

  useEffect(() => {
    if (!sim) return;
    const f = sim.frames[frame];
    onOverlay(<GridOverlay frame={FRAME} xs={sim.grid.xs} ys={sim.grid.ys} values={f.conc} color={smokeColor} />);
    onNodeStates(sim.readings.map((rd, i) => {
      const a = sim.alerts[i].alert_t;
      if (a !== null && a <= t) return "alert";
      return rd.score[k] >= 0.5 * sim.threshold ? "rising" : "idle";
    }));
  }, [sim, frame]); // eslint-disable-line react-hooks/exhaustive-deps

  const sel = sim && selectedNode !== null && selectedNode < sim.readings.length ? selectedNode : null;
  const scorePts = useMemo(() => (sim && sel !== null ? sim.t.map((x, i) => ({ x: x / 60, y: sim.readings[sel].score[i] })) : []), [sim, sel]);
  const alerted = sim ? sim.alerts.filter((a) => a.alert_t !== null && a.alert_t <= t) : [];
  const areaHa = sim?.fire_area_m2 ? sim.fire_area_m2[k] / 10000 : null;

  return (
    <div className="single">
      <p className="hint">Click the map to move the fire. Sensors come from the Monte Carlo tab; drag them here too.</p>
      <fieldset>
        <legend>Wind for this fire</legend>
        <label>
          <span>From <output>{p.windDir}° {compass(p.windDir)}</output></span>
          <input type="range" min={0} max={359} step={5} value={p.windDir} onChange={(e) => onParams({ windDir: Number(e.target.value) })} />
        </label>
        <label>
          <span>Speed <output>{p.windSpeed} m/s</output></span>
          <input type="range" min={0} max={15} step={0.5} value={p.windSpeed} onChange={(e) => onParams({ windSpeed: Number(e.target.value) })} />
        </label>
      </fieldset>
      <button className="primary" onClick={simulate} disabled={busy || !ignition || nodes.length === 0}>{busy ? "Simulating…" : "Simulate this fire"}</button>
      {error && <p className="error">{error}</p>}
      {sim && (
        <>
          <div className="player">
            <button className="secondary" onClick={() => { if (frame >= sim.frames.length - 1) setFrame(0); setPlaying(!playing); }} aria-label={playing ? "Pause" : "Play"}>
              {playing ? "Pause" : "Play"}
            </button>
            <input type="range" min={0} max={sim.frames.length - 1} value={frame} onChange={(e) => { setPlaying(false); setFrame(Number(e.target.value)); }} aria-label="Time since ignition" />
            <output className="clock">{(t / 60).toFixed(1)} min</output>
          </div>
          <div className="status-line">
            <span>Fire {areaHa !== null ? `${areaHa < 0.1 ? areaHa.toFixed(3) : areaHa.toFixed(2)} ha` : ""}</span>
            {alerted.length > 0 ? (
              <span className="alert-badge">Alert · sensor {alerted[0].node + 1} at {(alerted.sort((a, b) => a.alert_t! - b.alert_t!)[0].alert_t! / 60).toFixed(1)} min</span>
            ) : sim.alert_time_s === null ? (
              <span className="muted">No sensor alerts within 60 min</span>
            ) : (
              <span className="muted">First alert at {(sim.alert_time_s / 60).toFixed(1)} min</span>
            )}
          </div>
          {sel !== null && (
            <div className="readings">
              <LineChart
                title={`Sensor ${sel + 1}: anomaly score over time`}
                points={scorePts}
                xLabel="minutes"
                yLabel="score"
                yMax={Math.max(2, sim.threshold * 2)}
                yFormat={(y) => y.toFixed(1)}
                xFormat={(x) => `${x}`}
                hline={{ y: sim.threshold, label: "alert threshold" }}
                marker={{ x: t / 60, label: "now" }}
                height={150}
              />
              <dl className="readout">
                <div><dt>Smoke at sensor</dt><dd>{sim.readings[sel].conc[k].toFixed(0)} µg/m³</dd></div>
                {sim.readings[sel].pm25 && <div><dt>PM2.5 reading</dt><dd>{sim.readings[sel].pm25![k].toFixed(0)} µg/m³</dd></div>}
                {sim.readings[sel].voc && <div><dt>VOC proxy</dt><dd>{sim.readings[sel].voc![k].toFixed(0)}</dd></div>}
                <div><dt>Delivery to gateway</dt><dd>{(sim.alerts[sel].pdr * 100).toFixed(1)}%</dd></div>
              </dl>
              <p className="hint">Click a sensor on the map to see its readings. Grey idle, amber rising, red alert.</p>
            </div>
          )}
        </>
      )}
    </div>
  );
}
