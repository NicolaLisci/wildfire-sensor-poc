import { useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { api, type Partial as Cfg, type SingleResponse } from "../api";
import { smokeColor } from "../colors";
import type { LatLon } from "../geo";
import { compass, type Params } from "../params";
import { GridOverlay } from "./GridOverlay";
import { LineChart } from "./LineChart";
import type { NodeState } from "./MapView";
import { useI18n } from "../i18n.tsx";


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
  playerTarget?: HTMLElement | null;
}

export function SingleScenario({ params: p, config, nodes, gateway, ignition, selectedNode, onParams, onOverlay, onNodeStates, onSelectNode, playerTarget }: Props) {
  const FRAME = { lat0: p.centerLat, lon0: p.centerLon };
  const { t, n } = useI18n();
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

  const tNow = sim ? sim.frames[frame].t : 0;
  const k = sim ? Math.max(0, sim.t.findIndex((x) => x >= tNow - 1e-6)) : 0;

  useEffect(() => {
    if (!sim) return;
    const f = sim.frames[frame];
    onOverlay(<GridOverlay frame={FRAME} xs={sim.grid.xs} ys={sim.grid.ys} values={f.conc} color={smokeColor} />);
    onNodeStates(sim.readings.map((rd, i) => {
      const a = sim.alerts[i].alert_t;
      if (a !== null && a <= tNow) return "alert";
      return rd.score[k] >= 0.5 * sim.threshold ? "rising" : "idle";
    }));
  }, [sim, frame]); // eslint-disable-line react-hooks/exhaustive-deps

  const sel = sim && selectedNode !== null && selectedNode < sim.readings.length ? selectedNode : null;
  const scorePts = useMemo(() => (sim && sel !== null ? sim.t.map((x, i) => ({ x: x / 60, y: sim.readings[sel].score[i] })) : []), [sim, sel]);
  const alerted = sim ? sim.alerts.filter((a) => a.alert_t !== null && a.alert_t <= tNow) : [];
  const areaHa = sim?.fire_area_m2 ? sim.fire_area_m2[k] / 10000 : null;

  const firstAlert = sim ? [...alerted].sort((x, y) => x.alert_t! - y.alert_t!)[0] : undefined;
  const mini = sim && playerTarget ? createPortal(
    <div className="mini-player">
      <button className="secondary" onClick={() => { if (frame >= sim.frames.length - 1) setFrame(0); setPlaying(!playing); }}>{playing ? t("Pause") : t("Play")}</button>
      <input type="range" min={0} max={sim.frames.length - 1} value={frame} onChange={(e) => { setPlaying(false); setFrame(Number(e.target.value)); }} aria-label={t("Time since ignition")} />
      <output className="clock">{n(tNow / 60, 1)} min</output>
      {firstAlert && <span className="alert-dot" title={t("Alert: sensor {i} at {m} min", { i: firstAlert.node + 1, m: n(firstAlert.alert_t! / 60, 1) })}>{firstAlert.node + 1}</span>}
    </div>,
    playerTarget,
  ) : null;

  return (
    <div className="single">
      {mini}
      <p className="hint">{t("Click the map to move the fire. Sensors come from the Monte Carlo tab; you can drag them here too.")}</p>
      <fieldset>
        <legend>{t("Wind for this fire")}</legend>
        <label>
          <span>{t("From")} <output>{p.windDir}° {t(compass(p.windDir))}</output></span>
          <input type="range" min={0} max={359} step={5} value={p.windDir} onChange={(e) => onParams({ windDir: Number(e.target.value) })} />
        </label>
        <label>
          <span>{t("Speed")} <output>{n(p.windSpeed, 1)} m/s</output></span>
          <input type="range" min={0} max={15} step={0.5} value={p.windSpeed} onChange={(e) => onParams({ windSpeed: Number(e.target.value) })} />
        </label>
      </fieldset>
      <button className="primary" onClick={simulate} disabled={busy || !ignition || nodes.length === 0}>{busy ? t("Simulating…") : t("Simulate this fire")}</button>
      {error && <p className="error">{error}</p>}
      {sim && (
        <>
          <div className="player">
            <button className="secondary" onClick={() => { if (frame >= sim.frames.length - 1) setFrame(0); setPlaying(!playing); }} aria-label={playing ? t("Pause") : t("Play")}>
              {playing ? t("Pause") : t("Play")}
            </button>
            <input type="range" min={0} max={sim.frames.length - 1} value={frame} onChange={(e) => { setPlaying(false); setFrame(Number(e.target.value)); }} aria-label={t("Time since ignition")} />
            <output className="clock">{n(tNow / 60, 1)} min</output>
          </div>
          <div className="status-line">
            <span>{t("Fire")} {areaHa !== null ? `${n(areaHa, areaHa < 0.1 ? 3 : 2)} ha` : ""}</span>
            {alerted.length > 0 ? (
              <span className="alert-badge">{(() => { const a = [...alerted].sort((x, y) => x.alert_t! - y.alert_t!)[0]; return t("Alert: sensor {i} at {m} min", { i: a.node + 1, m: n(a.alert_t! / 60, 1) }); })()}</span>
            ) : sim.alert_time_s === null ? (
              <span className="muted">{t("No sensor alerts within 60 min")}</span>
            ) : (
              <span className="muted">{t("First alert at {m} min", { m: n(sim.alert_time_s / 60, 1) })}</span>
            )}
          </div>
          {sel !== null && (
            <div className="readings">
              <LineChart
                title={t("Sensor {i}: anomaly score over time", { i: sel + 1 })}
                points={scorePts}
                xLabel={t("minutes")}
                yLabel={t("score")}
                yMax={Math.max(2, sim.threshold * 2)}
                yFormat={(y) => n(y, 1)}
                xFormat={(x) => `${x}`}
                hline={{ y: sim.threshold, label: t("alert threshold") }}
                marker={{ x: tNow / 60, label: t("now") }}
                height={150}
              />
              <dl className="readout">
                <div><dt>{t("Smoke at sensor")}</dt><dd>{n(sim.readings[sel].conc[k])} µg/m³</dd></div>
                {sim.readings[sel].pm25 && <div><dt>{t("PM2.5 reading")}</dt><dd>{n(sim.readings[sel].pm25![k])} µg/m³</dd></div>}
                {sim.readings[sel].voc && <div><dt>{t("VOC proxy")}</dt><dd>{n(sim.readings[sel].voc![k])}</dd></div>}
                <div><dt>{t("Delivery to gateway")}</dt><dd>{n(sim.alerts[sel].pdr * 100, 1)}%</dd></div>
              </dl>
              <p className="hint">{t("Click a sensor on the map to see its readings. Grey idle, amber rising, red alert.")}</p>
            </div>
          )}
        </>
      )}
    </div>
  );
}
