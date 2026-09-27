# Real territory data (Copernicus and companions) — Design

Date: 2026-09-27 · Status: requested by Nicola ("integra tutti questi dati")
Builds on: `2026-09-27-decision-support-design.md` (backlog D items).

## Sources (all verified on 2026-09-27)

| ID | Source | Access | Resolution | Use |
|---|---|---|---|---|
| ERA5-LAND-TS | C3S ERA5-Land hourly point series | CDS API, Nicola's token (offline prep) | ~9 km, hourly | weather model `era5` (done), extended to latest date |
| EFFIS-BA | EFFIS burnt areas `ms:modis.ba.poly` | public WFS, GeoJSON by bbox | fires ≳ 30 ha | map layer; fire-history term of the risk layer |
| COP-DEM-30 | Copernicus DEM GLO-30 | public COG on AWS | 30 m | terrain-aware radio, slope effect on spread, relief layer |
| ESA-WC-2021 | ESA WorldCover 10 m v200 (2021) | public COG on AWS | 10 m | fuel classes: spread factor, non-burnable cells, vegetation layer |
| CAMS-EAC4 | CAMS global reanalysis EAC4 PM2.5 | ADS API, same token after accepting ADS policies | 0.75°, 3-hourly | PM2.5 background and a background-only false-alert indicator |

CORINE (CLMS) is not used: Europe-only and ordered through EU Login;
WorldCover is global like the rest of the app. Declared in data-sources.

## Behaviour

- **Data sources in every run**: `results.data_sources` lists the datasets
  used with period, fetch date and grid point, so runs remain interpretable
  when a dataset is refreshed.
- **Territory layers** (`simulation/core/site.py`): elevation (30 m) and
  land cover (resampled to 20 m) on the local frame, fetched on demand with
  a disk cache (`simulation/data/cache/`, git-ignored); Sibiri is bundled.
  Rasters spanning several tiles are sampled tile by tile.
- **Fuel model** `fire.fuel_model: uniform | landcover`. With landcover:
  ignitions only on burnable classes; ROS multiplied by a class factor
  (assumed: grassland 1.6, shrubland 1.2, tree cover 0.6, cropland 1.0,
  herbaceous wetland 0.8; built-up, bare, water, snow, moss not burnable).
- **Slope effect** `fire.slope_effect: true|false`: ROS × exp(3.533·tan(θ)^1.2)
  with θ the local slope at the ignition (Forestry Canada 1992 FBP system,
  literature); capped at 5×. The circular spread model is kept, so this is
  a declared simplification (faster growth, not upslope shape).
- **Terrain radio** `radio.model: terrain_lora`: log-distance loss plus a
  single dominant knife-edge diffraction loss J(ν) (ITU-R P.526 approximation
  J = 6.9 + 20·log10(√((ν−0.1)²+1) + ν − 0.1) for ν > −0.78) from a 64-point
  terrain profile; antenna heights node 2 m, gateway 6 m (assumed); 4/3
  Earth radius. Keeps `SimpleLoRaLink` as is.
- **Fire history in risk**: burnt-area polygons add a kernel term
  (weight 0.5, scale 2 km, assumed) to the OSM risk raster when available.
- **CAMS background**: `sensors.pms.background_source: assumed | cams`;
  with cams the PM background is the fire-season daytime median of EAC4
  PM2.5 (literature) and results report the share of season hours whose
  background alone exceeds background + alert threshold.
- **Risks** update: flat-terrain radio disappears with terrain_lora;
  "sensor not calibrated" stays (CAMS is not a sensor calibration).
- **UI**: "Territory data" fieldset with the toggles above and their
  sources; map layers for past fires (EFFIS), vegetation and relief.

## Out of scope

Fire spread shape on slopes (needs a real spread model), CAMS at 0.1°
(Europe reanalysis files are whole-domain, too large on demand), EFFIS
fire danger indices (not offered as vector data).

## Testing

Unit: tile names, multi-tile sampling on a synthetic raster, slope factor,
knife-edge loss values and monotonicity, radio drops behind a synthetic
ridge, burnable-only ignitions, ROS factors reach the emission, EFFIS
parsing, CAMS statistics on a fixture, data_sources in run records.
Integration with bundled Sibiri files. e2e: toggles and layers.
