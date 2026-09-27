import L from "leaflet";
import { Circle, CircleMarker, MapContainer, Marker, Popup, TileLayer, Tooltip, ZoomControl, useMap, useMapEvents } from "react-leaflet";
import { useEffect } from "react";
import type { ReactNode } from "react";
import type { LatLon } from "../geo";
import { useI18n } from "../i18n.tsx";

export type NodeState = "idle" | "rising" | "alert";
export type Basemap = "street" | "satellite" | "topo";

export const BASEMAPS: Record<Basemap, { url: string; attribution: string; maxZoom: number }> = {
  street: { url: "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' },
  satellite: { url: "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", maxZoom: 19, attribution: "Imagery &copy; Esri, Maxar, Earthstar Geographics, and the GIS User Community" },
  topo: { url: "https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png", maxZoom: 17, attribution: 'Map data &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors, SRTM. Style &copy; <a href="https://opentopomap.org">OpenTopoMap</a> (CC-BY-SA)' },
};

const nodeIcon = (state: NodeState, label: string, selected: boolean, title: string) =>
  L.divIcon({
    className: "",
    html: `<div class="node node-${state}${selected ? " node-selected" : ""}" title="${title}"><span>${label}</span></div>`,
    iconSize: [22, 22],
    iconAnchor: [11, 11],
  });

const gatewayIcon = L.divIcon({
  className: "",
  html: `<div class="gateway"><svg viewBox="0 0 24 24" width="26" height="26"><path d="M12 22 L12 10" stroke="currentColor" stroke-width="2.4"/><circle cx="12" cy="8" r="2.6" fill="currentColor"/><path d="M6.5 3.5a8 8 0 0 0 0 9M17.5 3.5a8 8 0 0 1 0 9" fill="none" stroke="currentColor" stroke-width="2"/></svg></div>`,
  iconSize: [26, 26],
  iconAnchor: [13, 22],
});

const fireIcon = L.divIcon({ className: "", html: `<div class="fire">🔥</div>`, iconSize: [28, 28], iconAnchor: [14, 20] });

interface Props {
  basemap: Basemap;
  hideZoom?: boolean;
  touch?: boolean;
  nodeMenu?: boolean;
  refitKey?: unknown;
  center: LatLon;
  radius: number;
  onViewCenter?: (ll: LatLon) => void;
  nodes: LatLon[];
  nodeStates?: NodeState[];
  selectedNode?: number | null;
  gateway: LatLon;
  ignition?: LatLon | null;
  ignitionPoints?: { lat: number; lon: number; detected: boolean }[];
  clickMode: "add" | "ignition" | "none";
  onMapClick: (ll: LatLon) => void;
  onMoveNode: (i: number, ll: LatLon) => void;
  onRemoveNode: (i: number) => void;
  onSelectNode?: (i: number) => void;
  onMoveGateway: (ll: LatLon) => void;
  children?: ReactNode;
}

function ClickHandler({ onClick, onViewCenter }: { onClick: (ll: LatLon) => void; onViewCenter?: (ll: LatLon) => void }) {
  useMapEvents({
    click: (e) => onClick([e.latlng.lat, e.latlng.lng]),
    moveend: (e) => { const c = e.target.getCenter(); onViewCenter?.([c.lat, c.lng]); },
  });
  return null;
}

/** Tells Leaflet to re-measure when its container is resized (e.g. full screen). */
function ResizeWatch() {
  const map = useMap();
  useEffect(() => {
    const ro = new ResizeObserver(() => map.invalidateSize());
    ro.observe(map.getContainer());
    return () => ro.disconnect();
  }, [map]);
  return null;
}

/** Keeps the whole study circle in view when the centre or the radius changes. */
function FitArea({ center, radius, refitKey }: { center: LatLon; radius: number; refitKey?: unknown }) {
  const map = useMap();
  useEffect(() => {
    map.invalidateSize();
    map.fitBounds(L.latLng(center[0], center[1]).toBounds(radius * 2.2), { animate: true });
  }, [map, center[0], center[1], radius, refitKey]); // eslint-disable-line react-hooks/exhaustive-deps
  return null;
}

export function MapView(p: Props) {
  const { t } = useI18n();
  return (
    <MapContainer center={p.center} zoom={15} className={`map map-click-${p.clickMode}`} preferCanvas zoomControl={false}>
      {!p.hideZoom && <ZoomControl position="topright" />}
      <TileLayer key={p.basemap} {...BASEMAPS[p.basemap]} />
      <FitArea center={p.center} radius={p.radius} refitKey={p.refitKey} />
      <ResizeWatch />
      {/* halo + dashed stroke: readable on light maps and on satellite imagery */}
      <Circle key={`halo-${p.basemap}`} center={p.center} radius={p.radius} pathOptions={{ color: p.basemap === "satellite" ? "#000000" : "#ffffff", opacity: p.basemap === "satellite" ? 0.55 : 0.9, weight: 5, fill: false }} interactive={false} />
      <Circle key={`ring-${p.basemap}`} center={p.center} radius={p.radius} pathOptions={{ color: p.basemap === "satellite" ? "#ffffff" : "#1D2A22", weight: 2, dashArray: "8 6", fill: false }} interactive={false} />
      {p.children}
      {p.ignitionPoints?.map((q, i) => (
        <CircleMarker key={i} center={[q.lat, q.lon]} radius={2} pathOptions={{ stroke: false, fillOpacity: 0.75, fillColor: q.detected ? "#1D2A22" : "#C4321F" }} interactive={false} />
      ))}
      <ClickHandler onClick={(ll) => p.clickMode !== "none" && p.onMapClick(ll)} onViewCenter={p.onViewCenter} />
      {p.nodes.map((ll, i) => (
        <Marker
          key={`n${i}`}
          position={ll}
          draggable
          icon={nodeIcon(p.nodeStates?.[i] ?? "idle", String(i + 1), p.selectedNode === i, t("sensor {i}", { i: i + 1 }))}
          eventHandlers={{
            dragend: (e) => {
              const q = (e.target as L.Marker).getLatLng();
              p.onMoveNode(i, [q.lat, q.lng]);
            },
            contextmenu: () => p.onRemoveNode(i),
            click: () => p.onSelectNode?.(i),
          }}
        >
          {!p.touch && <Tooltip direction="top" offset={[0, -10]}>{t(p.nodeMenu ? "Sensor {i}: drag to move, click for options, right-click to remove" : "Sensor {i}: drag to move", { i: i + 1 })}</Tooltip>}
          {p.nodeMenu && (
            <Popup offset={[0, -8]} closeButton={false}>
              <div className="node-menu">
                <strong>{t("Sensor {i}", { i: i + 1 })}</strong>
                <span className="hint">{t(p.touch ? "Drag the sensor to move it." : "Drag the sensor to move it.")}</span>
                <button type="button" className="danger" onClick={(e) => { e.stopPropagation(); p.onRemoveNode(i); }}>{t("Remove sensor")}</button>
              </div>
            </Popup>
          )}
        </Marker>
      ))}
      <Marker
        position={p.gateway}
        draggable
        icon={gatewayIcon}
        eventHandlers={{ dragend: (e) => { const q = (e.target as L.Marker).getLatLng(); p.onMoveGateway([q.lat, q.lng]); } }}
      >
        <Tooltip direction="top" offset={[0, -18]}>{t("LoRa gateway: drag to move")}</Tooltip>
      </Marker>
      {p.ignition && <Marker position={p.ignition} icon={fireIcon} interactive={false} />}
    </MapContainer>
  );
}
