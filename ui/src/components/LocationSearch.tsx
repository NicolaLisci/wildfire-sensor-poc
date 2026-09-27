import { useState } from "react";
import { api, type Place } from "../api";
import { useI18n } from "../i18n.tsx";
import type { LatLon } from "../geo";

interface Props {
  placeName: string;
  viewCenter: LatLon | null;
  onPick: (lat: number, lon: number, name: string) => void;
}

export function LocationSearch({ placeName, viewCenter, onPick }: Props) {
  const { t, lang, n } = useI18n();
  const [q, setQ] = useState("");
  const [hits, setHits] = useState<Place[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const search = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!q.trim()) return;
    setBusy(true);
    setError(null);
    try {
      setHits(await api.geocode(q, lang));
    } catch (err) {
      setError(t("Place search failed: {e}", { e: (err as Error).message }));
    } finally {
      setBusy(false);
    }
  };

  return (
    <fieldset className="location">
      <legend>{t("Location")}</legend>
      <p className="place-name">{placeName}</p>
      <form className="search-row" onSubmit={search} role="search">
        <input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("Search a place, e.g. Arbus or Mount Tamalpais")} aria-label={t("Search a place")} />
        <button type="submit" className="secondary" disabled={busy}>{busy ? "…" : t("Search")}</button>
      </form>
      {error && <p className="error">{error}</p>}
      {hits && hits.length === 0 && <p className="hint">{t("No places found. Try a nearby town or a longer name.")}</p>}
      {hits && hits.length > 0 && (
        <ul className="hits">
          {hits.map((h) => (
            <li key={`${h.lat},${h.lon}`}>
              <button type="button" onClick={() => { onPick(h.lat, h.lon, h.name.split(",").slice(0, 3).join(",")); setHits(null); setQ(""); }}>{h.name}</button>
            </li>
          ))}
        </ul>
      )}
      <button
        type="button"
        className="link"
        disabled={!viewCenter}
        onClick={() => viewCenter && onPick(viewCenter[0], viewCenter[1], `${n(viewCenter[0], 4)}, ${n(viewCenter[1], 4)}`)}
      >
        {t("Use the map centre as study centre")}
      </button>
      <p className="hint">{t("Search results © OpenStreetMap contributors (Nominatim).")}</p>
    </fieldset>
  );
}
