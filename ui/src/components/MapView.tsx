import L from "leaflet";
import { Circle, CircleMarker, MapContainer, Marker, TileLayer, Tooltip, useMapEvents } from "react-leaflet";
import type { ReactNode } from "react";
import type { LatLon } from "../geo";
import { CENTER } from "../params";

export type NodeState = "idle" | "rising" | "alert";

const nodeIcon = (state: NodeState, label: string, selected: boolean) =>
  L.divIcon({
    className: "",
    html: `<div class="node node-${state}${selected ? " node-selected" : ""}" title="Sensor ${label}"><span>${label}</span></div>`,
    iconSize: [22, 22],
    iconAnchor: [11, 11],
  });

const gatewayIcon = L.divIcon({
  className: "",
  html: `<div class="gateway" title="LoRa gateway"><svg viewBox="0 0 24 24" width="26" height="26"><path d="M12 22 L12 10" stroke="currentColor" stroke-width="2.4"/><circle cx="12" cy="8" r="2.6" fill="currentColor"/><path d="M6.5 3.5a8 8 0 0 0 0 9M17.5 3.5a8 8 0 0 1 0 9" fill="none" stroke="currentColor" stroke-width="2"/></svg></div>`,
  iconSize: [26, 26],
  iconAnchor: [13, 22],
});

const fireIcon = L.divIcon({ className: "", html: `<div class="fire" title="Ignition">🔥</div>`, iconSize: [28, 28], iconAnchor: [14, 20] });

interface Props {
  radius: number;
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

function ClickHandler({ onClick }: { onClick: (ll: LatLon) => void }) {
  useMapEvents({ click: (e) => onClick([e.latlng.lat, e.latlng.lng]) });
  return null;
}

export function MapView(p: Props) {
  return (
    <MapContainer center={CENTER} zoom={15} className={`map map-click-${p.clickMode}`} preferCanvas>
      <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" maxZoom={19} />
      <Circle center={CENTER} radius={p.radius} pathOptions={{ color: "#1D2A22", weight: 1.5, dashArray: "6 5", fill: false }} interactive={false} />
      {p.children}
      {p.ignitionPoints?.map((q, i) => (
        <CircleMarker key={i} center={[q.lat, q.lon]} radius={2} pathOptions={{ stroke: false, fillOpacity: 0.75, fillColor: q.detected ? "#1D2A22" : "#C4321F" }} interactive={false} />
      ))}
      <ClickHandler onClick={(ll) => p.clickMode !== "none" && p.onMapClick(ll)} />
      {p.nodes.map((ll, i) => (
        <Marker
          key={`n${i}`}
          position={ll}
          draggable
          icon={nodeIcon(p.nodeStates?.[i] ?? "idle", String(i + 1), p.selectedNode === i)}
          eventHandlers={{
            dragend: (e) => {
              const q = (e.target as L.Marker).getLatLng();
              p.onMoveNode(i, [q.lat, q.lng]);
            },
            contextmenu: () => p.onRemoveNode(i),
            click: () => p.onSelectNode?.(i),
          }}
        >
          <Tooltip direction="top" offset={[0, -10]}>Sensor {i + 1} · drag to move · right-click to remove</Tooltip>
        </Marker>
      ))}
      <Marker
        position={p.gateway}
        draggable
        icon={gatewayIcon}
        eventHandlers={{ dragend: (e) => { const q = (e.target as L.Marker).getLatLng(); p.onMoveGateway([q.lat, q.lng]); } }}
      >
        <Tooltip direction="top" offset={[0, -18]}>LoRa gateway · drag to move</Tooltip>
      </Marker>
      {p.ignition && <Marker position={p.ignition} icon={fireIcon} interactive={false} />}
    </MapContainer>
  );
}
