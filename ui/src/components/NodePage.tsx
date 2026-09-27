import { lazy, Suspense, useEffect, useState } from "react";
import { webglAvailable } from "./node3d-support";

const Node3D = lazy(() => import("./Node3D").then((m) => ({ default: m.Node3D })));
import { useI18n } from "../i18n.tsx";

type Prov = "literature" | "assumed" | "measured";
interface Param { value: number; provenance: Prov; source: string }

interface Part {
  n: number;
  name: string;
  role: string;
  specs: string;
  specProv: Prov;
  specSource: string;
  costKey?: string;
}

// Specs are datasheet facts (literature) or declared design choices (assumed). No measured values yet.
const PARTS: Part[] = [
  { n: 1, name: "Solar panel with charger", role: "Recharges the battery during the day.", specs: "Small panel, size to be defined by the energy budget", specProv: "assumed", specSource: "design choice", costKey: "solar_eur" },
  { n: 2, name: "LoRa antenna, 868 MHz", role: "Sends alerts and heartbeats to the gateway.", specs: "Vertical whip on top, clear of metal", specProv: "assumed", specSource: "design choice" },
  { n: 3, name: "ESP32-S3 module", role: "Reads the sensors, runs the alert logic, manages sleep.", specs: "Dual-core Xtensa LX7 up to 240 MHz, Wi-Fi and Bluetooth LE", specProv: "literature", specSource: "Espressif ESP32-S3 datasheet", costKey: "mcu_eur" },
  { n: 4, name: "SX1262 LoRa module", role: "Long-range radio link to the gateway.", specs: "Sub-GHz LoRa, up to +22 dBm; EU868 limit 14 dBm e.r.p.", specProv: "literature", specSource: "Semtech SX1261/2 datasheet; ETSI EN 300 220", costKey: "lora_eur" },
  { n: 5, name: "Main PCB", role: "Carries MCU, radio, power path and connectors.", specs: "Custom board only after the sensor choice is validated", specProv: "assumed", specSource: "project principle (README)", costKey: "pcb_eur" },
  { n: 6, name: "Li-ion battery", role: "Keeps the node running at night and on cloudy days.", specs: "Single cell, capacity from the energy budget", specProv: "assumed", specSource: "design choice", costKey: "battery_eur" },
  { n: 7, name: "IP65 enclosure", role: "Protects the electronics from rain and dust.", specs: "Sealed box with cable glands and a breathable vent membrane", specProv: "assumed", specSource: "design choice", costKey: "enclosure_eur" },
  { n: 8, name: "Plantower PMS5003", role: "Counts smoke particles (PM1, PM2.5, PM10).", specs: "Laser scattering with fan; 50 × 38 × 21 mm; active ≤ 100 mA, standby ≤ 200 µA; response ≤ 10 s", specProv: "literature", specSource: "Plantower PMS5003 datasheet", costKey: "pm_sensor_eur" },
  { n: 9, name: "Bosch BME688", role: "Gas signal as a complementary VOC proxy, plus temperature, humidity and pressure.", specs: "3.0 × 3.0 × 0.93 mm; does not identify smoke by itself", specProv: "literature", specSource: "Bosch Sensortec BME688 datasheet", costKey: "voc_sensor_eur" },
  { n: 10, name: "Louvered sensor shield", role: "Lets air reach the sensors while blocking sun and rain.", specs: "Stacked louvers below the box, sensor inlets facing down", specProv: "assumed", specSource: "design choice" },
  { n: 11, name: "Pole bracket", role: "Mounts the node on a pole or tree.", specs: "U-bolt clamp", specProv: "assumed", specSource: "design choice" },
];

const NOTES = [
  ["Sensors live outside the sealed box.", "A sealed IP65 box would block smoke. The PMS5003 and BME688 sit in a louvered shield under the enclosure, where air moves freely and the sun does not heat them."],
  ["Inlets face down.", "Pointing the PMS5003 inlet and outlet downwards keeps rain and falling debris out of the optical chamber."],
  ["Keep the gas sensor away from heat.", "The BME688 sits apart from the PMS5003 exhaust and the electronics, which warm the air and would bias temperature and humidity."],
  ["Antenna on top, solar on top.", "The whip antenna stands vertical above the box for the best line of sight; the panel tilts towards the sun without shading it."],
  ["The fan sets the energy budget.", "The PMS5003 draws up to 100 mA while running and about 200 µA in standby, so sampling duty cycle drives battery and panel size."],
  ["Validate before a custom PCB.", "V0 uses modules on a carrier board; a custom PCB comes only after field tests confirm the sensor choice."],
];

function Exploded({ t }: { t: (k: string) => string }) {
  // Oblique projection: depth goes up and to the right.
  const box = (x: number, y: number, w: number, h: number, d: number, cls: string, key: string) => {
    const dx = d * 0.55, dy = d * 0.35;
    return (
      <g key={key} className={cls}>
        <polygon points={`${x},${y} ${x + w},${y} ${x + w + dx},${y - dy} ${x + dx},${y - dy}`} className="face-top" />
        <polygon points={`${x + w},${y} ${x + w + dx},${y - dy} ${x + w + dx},${y - dy + h} ${x + w},${y + h}`} className="face-side" />
        <rect x={x} y={y} width={w} height={h} className="face-front" />
      </g>
    );
  };
  const callout = (n: number, x: number, y: number, tx: number) => (
    <g key={`c${n}`} className="callout">
      <line x1={tx + 12} y1={y} x2={x} y2={y} />
      <circle cx={tx} cy={y} r={11} />
      <text x={tx} y={y + 4} textAnchor="middle">{n}</text>
    </g>
  );
  return (
    <svg viewBox="0 0 520 800" className="exploded" role="img" aria-label={t("Exploded view of the sensor node")}>
      <line x1="262" y1="20" x2="262" y2="780" className="axis" />
      {/* 1 solar panel */}
      <g className="part solar">
        <polygon points="170,70 330,70 380,40 220,40" className="face-top" />
        {[0, 1, 2, 3].map((i) => <line key={i} x1={190 + i * 40} y1="70" x2={240 + i * 40} y2="40" className="cells" />)}
        <line x1="195" y1="55" x2="355" y2="55" className="cells" />
        <polygon points="170,70 330,70 330,76 170,76" className="face-front" />
      </g>
      {/* 2 antenna + lid */}
      <g className="part antenna"><line x1="330" y1="95" x2="330" y2="150" /><circle cx="330" cy="93" r="3" /></g>
      {box(190, 160, 130, 14, 60, "part lid", "lid")}
      {/* 3,4,5 PCB with modules */}
      {box(200, 235, 110, 5, 50, "part pcb", "pcb")}
      {box(212, 222, 40, 8, 26, "part chip", "esp")}
      {box(266, 224, 30, 6, 22, "part chip radio", "sx")}
      {/* 6 battery */}
      <g className="part battery">
        <rect x="215" y="300" width="90" height="26" rx="4" className="face-front" />
        <ellipse cx="305" cy="313" rx="6" ry="13" className="face-side" />
        <rect x="310" y="308" width="5" height="10" className="face-side" />
      </g>
      {/* 7 enclosure body */}
      {box(190, 395, 130, 80, 60, "part body", "body")}
      <circle cx="205" cy="460" r="4" className="vent" />
      <rect x="250" y="475" width="14" height="10" className="gland" />
      {/* 10 shield with 8 PMS5003 and 9 BME688 inside */}
      {[0, 1, 2, 3, 4].map((i) => <ellipse key={i} cx="262" cy={560 + i * 22} rx="92" ry="16" className="louver" />)}
      {box(222, 585, 60, 34, 28, "part pms", "pms")}
      <polygon points="232,619 272,619 272,625 232,625" className="inlet" />
      {box(296, 600, 16, 3, 10, "part bme", "bme")}
      {/* 11 bracket */}
      <g className="part bracket">
        <rect x="248" y="690" width="28" height="90" className="pole" />
        <path d="M236 712 h52 v10 h-52 z M236 748 h52 v10 h-52 z" className="clamp" />
      </g>
      {callout(1, 170, 70, 40)}
      {callout(2, 330, 120, 40)}
      {callout(3, 212, 222, 40)}
      {callout(4, 266, 226, 480)}
      {callout(5, 200, 245, 40)}
      {callout(6, 215, 313, 40)}
      {callout(7, 190, 430, 40)}
      {callout(8, 222, 600, 40)}
      {callout(9, 304, 600, 480)}
      {callout(10, 354, 560, 480)}
      {callout(11, 248, 735, 40)}
    </svg>
  );
}

export function NodePage() {
  const { t, eur } = useI18n();
  const [cost, setCost] = useState<Record<string, Param> | null>(null);
  const [selected, setSelected] = useState<number | null>(null);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setSelected(null);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);
  useEffect(() => {
    fetch("/api/config/default").then((r) => r.json()).then((d) => setCost(d.config.cost)).catch(() => setCost(null));
  }, []);
  const priced = PARTS.filter((p) => p.costKey && cost?.[p.costKey]);
  const hw = priced.reduce((s, p) => s + cost![p.costKey!].value, 0);
  const max = Math.max(1, ...priced.map((p) => cost![p.costKey!].value));
  const provLabel = (p: Prov) => ({ literature: t("datasheet"), assumed: t("assumption"), measured: t("measured") })[p];
  const sel = PARTS.find((p) => p.n === selected) ?? null;
  const card = sel && (
    <aside className="part-card" role="dialog" aria-label={t(sel.name)}>
      <div className="part-card-head">
        <span className="part-num">{sel.n}</span>
        <h4>{t(sel.name)}</h4>
        <button className="icon-btn" onClick={() => setSelected(null)} aria-label={t("Close")}>×</button>
      </div>
      <p>{t(sel.role)}</p>
      <dl>
        <div><dt>{t("Key facts")}</dt><dd>{t(sel.specs)}</dd></div>
        <div><dt>{t("Source")}</dt><dd><span className={`prov prov-${sel.specProv}`}>{provLabel(sel.specProv)}</span> {t(sel.specSource)}</dd></div>
        <div><dt>{t("Price")}</dt><dd>{sel.costKey && cost?.[sel.costKey] ? <>{eur(cost[sel.costKey].value)} <span className="prov prov-assumed">{provLabel(cost[sel.costKey].provenance)}</span></> : t("included")}</dd></div>
      </dl>
      <div className="part-card-nav">
        <button className="link" onClick={() => setSelected(sel.n === 1 ? PARTS.length : sel.n - 1)}>{t("Previous part")}</button>
        <button className="link" onClick={() => setSelected(sel.n === PARTS.length ? 1 : sel.n + 1)}>{t("Next part")}</button>
      </div>
    </aside>
  );

  return (
    <div className="node-page">
      <section className="node-hero">
        <div>
          <h2>{t("The sensor node")}</h2>
          <p>{t("One low-cost ground node: particle and gas sensors in a ventilated shield, a LoRa radio to the gateway, solar power. This is PoC v0, before field validation.")}</p>
        </div>
      </section>
      <div className="node-grid">
        <figure className="node-figure">
          {webglAvailable() ? (
            <Suspense fallback={<div className="node3d loading">{t("Loading 3D model…")}</div>}>
              <Node3D labels={Object.fromEntries(PARTS.map((p) => [p.n, t(p.name)]))} selected={selected} onSelect={setSelected} card={card} />
            </Suspense>
          ) : (
            <Exploded t={t} />
          )}
          <figcaption>{t("PMS5003, BME688, ESP32-S3 module and 18650 cell are to scale from their datasheets. Enclosure, panel, shield and bracket sizes are design assumptions. Numbers match the component list.")}</figcaption>
        </figure>
        <div className="node-side">
          <h3>{t("Design choices")}</h3>
          <dl className="notes">
            {NOTES.map(([h, b]) => (
              <div key={h}><dt>{t(h)}</dt><dd>{t(b)}</dd></div>
            ))}
          </dl>
          <h3>{t("Where the money goes")}</h3>
          {cost ? (
            <>
              <ul className="bom-bars" aria-label={t("Hardware cost per component")}>
                {[...priced].sort((a, b) => cost[b.costKey!].value - cost[a.costKey!].value).map((p) => (
                  <li key={p.n}>
                    <span className="bar-label">{t(p.name)}</span>
                    <span className="bar-track"><span className="bar" style={{ width: `${(cost[p.costKey!].value / max) * 100}%` }} /></span>
                    <span className="bar-value">{eur(cost[p.costKey!].value)}</span>
                  </li>
                ))}
              </ul>
              <p className="bom-total">{t("Hardware per node: {v}. Installation: {i}. Gateway: {g}, once per network.", { v: eur(hw), i: eur(cost.installation_eur.value), g: eur(cost.gateway_eur.value) })}</p>
              <p className="hint">{t("All prices are indicative assumptions, not quotes. Change them in the cost section of the configuration; real quotes will replace them with their source.")}</p>
            </>
          ) : (
            <p className="hint">{t("Prices unavailable: the simulator API is not reachable.")}</p>
          )}
        </div>
      </div>
      <h3>{t("Components")}</h3>
      <div className="table-wrap">
        <table className="data parts">
          <thead>
            <tr><th>#</th><th>{t("Component")}</th><th>{t("Role")}</th><th>{t("Key facts")}</th><th>{t("Source")}</th><th>{t("Price")}</th></tr>
          </thead>
          <tbody>
            {PARTS.map((p) => (
              <tr key={p.n} className={selected === p.n ? "row-selected" : ""} onClick={() => { setSelected(p.n); document.querySelector(".node-figure")?.scrollIntoView({ behavior: "smooth", block: "center" }); }} tabIndex={0} onKeyDown={(e) => e.key === "Enter" && setSelected(p.n)}>
                <td>{p.n}</td>
                <td><strong>{t(p.name)}</strong></td>
                <td>{t(p.role)}</td>
                <td>{t(p.specs)}</td>
                <td><span className={`prov prov-${p.specProv}`}>{provLabel(p.specProv)}</span> {t(p.specSource)}</td>
                <td>{p.costKey && cost?.[p.costKey] ? <>{eur(cost[p.costKey].value)} <span className="prov prov-assumed">{provLabel(cost[p.costKey].provenance)}</span></> : t("included")}</td>
              </tr>
            ))}
          </tbody>
          {cost && <tfoot><tr><td /><td colSpan={4}>{t("Hardware per node")}</td><td><strong>{eur(hw)}</strong></td></tr></tfoot>}
        </table>
      </div>
      <p className="hint">{t("Nothing on this page is measured yet: the node has not been built or tested outdoors.")}</p>
    </div>
  );
}

export const NODE_STRINGS = [
  ...PARTS.flatMap((p) => [p.name, p.role, p.specs, p.specSource]),
  ...NOTES.flat(),
];
