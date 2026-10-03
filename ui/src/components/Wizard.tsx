import { useEffect, useRef, useState } from "react";
import { useI18n } from "../i18n.tsx";
import { nextStep, prevStep } from "../wizard";

interface Step {
  title: string;
  body: string[];
  art: "network" | "map" | "assumptions" | "results" | "tabs";
}

const STEPS: Step[] = [
  {
    title: "What this simulator does",
    body: [
      "It helps you size a network of low-cost smoke sensors around Sibiri: how many, where, and how fast they would raise an alert.",
      "It simulates thousands of possible fires, moves the smoke with the wind, and checks which sensors would notice it and when.",
      "The models are simple and declared. Use the numbers to compare layouts, not as a forecast of real performance.",
    ],
    art: "network",
  },
  {
    title: "The map is your network",
    body: [
      "Each numbered circle is a sensor node. Click the map to add one, drag it to move it, right-click to remove it.",
      "The antenna is the LoRa gateway that receives the alerts. Drag it too: radio reliability depends on the distance.",
      "The dashed circle is the study area. Change its radius and the placement strategy in the panel on the right.",
    ],
    art: "map",
  },
  {
    title: "Set the wind and the assumptions",
    body: [
      "Wind can be fixed, to study one situation, or random for each fire, to see the average behaviour.",
      "Drag the arrow of the wind rose on the map to set direction and speed directly.",
      "Sensor thresholds, gain and the share of smoke that reaches the ground are assumptions, not measurements.",
      "Every value is saved with its source, so you always know what was measured, taken from literature or assumed.",
    ],
    art: "assumptions",
  },
  {
    title: "Three steps: where, goal, result",
    body: [
      "Choose the place and the radius, then say what the network must achieve: alert within how many minutes, in what share of fires, for what budget.",
      "Press Optimize positions: the tool replaces the current sensor positions with an automatically optimized layout, then checks it on independent simulated fires.",
      "Already have a layout you want to keep? Use Evaluate layout instead: it measures the current positions without moving them. Every run is saved with configuration, seed, model version and data sources.",
    ],
    art: "results",
  },
  {
    title: "Explore further when you need it",
    body: [
      "Single fire: click where a fire starts and press Play to watch the smoke, the readings and the alert.",
      "Sensitivity: vary one assumption and see how much it changes the result. Start from the ones we know least.",
      "Compare: save two or more networks and put nodes, cost, coverage and latency side by side.",
    ],
    art: "tabs",
  },
];

function Art({ kind }: { kind: Step["art"] }) {
  // Small schematic drawings; decorative, hidden from assistive tech.
  const node = (x: number, y: number, s: "idle" | "alert" = "idle", k = 0) => (
    <circle key={`${x}-${y}-${k}`} cx={x} cy={y} r={7} className={`w-node ${s}`} />
  );
  return (
    <svg viewBox="0 0 240 120" className="wizard-art" aria-hidden="true">
      {kind === "network" && (
        <>
          <path d="M40 70 C 90 60, 140 50, 215 55 L 215 80 C 140 90, 90 85, 40 70 Z" className="w-plume" />
          <text x="26" y="78" className="w-fire">🔥</text>
          {[[80, 30], [130, 30], [180, 30], [105, 72], [155, 70], [205, 70], [80, 105], [130, 105], [180, 105]].map(([x, y], i) => node(x, y, (i === 4 || i === 5) ? "alert" : "idle", i))}
        </>
      )}
      {kind === "map" && (
        <>
          <circle cx="120" cy="60" r="52" className="w-area" />
          {[[95, 35], [145, 35], [80, 70], [120, 60], [160, 70], [105, 95], [140, 95]].map(([x, y], i) => node(x, y, "idle", i))}
          <path d="M120 60 L120 44" className="w-gw" />
          <circle cx="120" cy="41" r="3" className="w-gw-dot" />
          <path d="M195 30 l14 0 m-7 -7 l0 14" className="w-plus" />
        </>
      )}
      {kind === "assumptions" && (
        <>
          {[0, 1, 2].map((i) => (
            <g key={i}>
              <line x1="30" x2="210" y1={30 + i * 32} y2={30 + i * 32} className="w-track" />
              <circle cx={[150, 80, 120][i]} cy={30 + i * 32} r="7" className="w-knob" />
            </g>
          ))}
          <path d="M20 108 l10 -8 l10 8" className="w-wind" />
        </>
      )}
      {kind === "results" && (
        <>
          <line x1="30" x2="220" y1="100" y2="100" className="w-track" />
          <path d="M30 100 H55 V88 H75 V70 H95 V52 H115 V40 H135 V30 H220" className="w-curve" />
          <line x1="95" x2="95" y1="20" y2="100" className="w-target" />
        </>
      )}
      {kind === "tabs" && (
        <>
          {[0, 1, 2].map((i) => <rect key={i} x={20 + i * 72} y="22" width="64" height="76" rx="6" className={i === 0 ? "w-card on" : "w-card"} />)}
          <text x="44" y="68" className="w-fire">🔥</text>
          <path d="M108 80 L124 60 L140 70 L156 44" className="w-curve" />
          <path d="M176 50 h36 M176 64 h28 M176 78 h32" className="w-lines" />
        </>
      )}
    </svg>
  );
}

export function Wizard({ onClose }: { onClose: (forever: boolean) => void }) {
  const { t } = useI18n();
  const [i, setI] = useState(0);
  const [forever, setForever] = useState(true);
  const ref = useRef<HTMLDivElement>(null);
  const primary = useRef<HTMLButtonElement>(null);
  const step = STEPS[i];
  const last = nextStep(i, STEPS.length) === null;

  useEffect(() => { primary.current?.focus(); }, [i]);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose(forever);
      if (e.key === "ArrowRight") setI((x) => nextStep(x, STEPS.length) ?? x);
      if (e.key === "ArrowLeft") setI((x) => prevStep(x));
      if (e.key === "Tab" && ref.current) {
        const f = ref.current.querySelectorAll<HTMLElement>("button, input");
        const first = f[0], end = f[f.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); end.focus(); }
        else if (!e.shiftKey && document.activeElement === end) { e.preventDefault(); first.focus(); }
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [forever, onClose]);

  return (
    <div className="wizard-backdrop" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(forever); }}>
      <div className="wizard" role="dialog" aria-modal="true" aria-labelledby="wizard-title" ref={ref}>
        <Art kind={step.art} />
        <p className="wizard-count">{t("Step {i} of {n}", { i: i + 1, n: STEPS.length })}</p>
        <h2 id="wizard-title">{t(step.title)}</h2>
        {step.body.map((b) => <p key={b}>{t(b)}</p>)}
        <div className="wizard-dots" aria-hidden="true">
          {STEPS.map((_, k) => <span key={k} className={k === i ? "on" : ""} />)}
        </div>
        <div className="wizard-actions">
          <label className="wizard-forever"><input type="checkbox" checked={forever} onChange={(e) => setForever(e.target.checked)} /> {t("Don't show this again")}</label>
          <div className="wizard-buttons">
            {!last && <button className="link" onClick={() => onClose(forever)}>{t("Skip")}</button>}
            {i > 0 && <button className="secondary" onClick={() => setI(prevStep(i))}>{t("Back")}</button>}
            <button ref={primary} className="primary" onClick={() => (last ? onClose(forever) : setI(nextStep(i, STEPS.length)!))}>
              {last ? t("Start") : t("Next")}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

export const WIZARD_STRINGS = STEPS.flatMap((s) => [s.title, ...s.body]);
