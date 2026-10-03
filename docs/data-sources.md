# Data sources

Central registry of external sources used by this repository. Prefer primary institutional sources. Every derived dataset should reference a source ID from this file.

Last verified: 2026-10-03.

## Regional primary sources

### RAS-AIB-2026-HUB — Regione Sardegna, Piano AIB 2026-2028
**Publisher:** Regione Autonoma della Sardegna / Corpo Forestale e di Vigilanza Ambientale  
**URL:** https://www.sardegnaambiente.it/index.php?c=4577&httphst=www.sardegnaambiente.it&s=450124&t=1&v=2&xsl=612  
**Use:** canonical index for the current regional wildfire plan and all attachments.  
**Coverage:** plan 2026-2028, revision 2026.  
**Notes:** links official statistical analysis, burned-area/ignition layers, risk study, municipal planning indices, lookout network and cartography.

### RAS-AIB-2026-A5 — Allegato 5, Analisi statistica sugli incendi boschivi
**Publisher:** Regione Autonoma della Sardegna / CFVA  
**Direct PDF:** https://www.sardegnaambiente.it/documenti/19_1100_20260616080536.pdf  
**Use:** primary statistical source for recent regional analysis.  
**Coverage:** detailed 2025 campaign plus Fire Cloud series 2014-2025.  
**Contains:** event counts, forest/pasture/other burned area, territorial CFVA breakdown, size classes, aerial intervention, major fires, seasonality/causes in the report.  
**Important methodology note:** Fire Cloud counts all recorded ignitions, including <0.1 ha events. This is not directly comparable to older tables restricted to fires >=0.1 ha.

### RAS-AIB-2026-A6 — Allegato 6, Superfici percorse dal fuoco e insorgenze
**Publisher:** Regione Autonoma della Sardegna / CFVA  
**Direct PDF:** https://www.sardegnaambiente.it/documenti/19_1100_20260616080616.pdf  
**Use:** spatial / burned-area and ignition information.  
**Coverage:** current plan revision.  
**Notes:** candidate source for geospatial extraction.

### RAS-AIB-2026-A7 — Allegato 7, Studio del pericolo e del rischio incendio boschivo
**Publisher:** Regione Autonoma della Sardegna / CFVA  
**Direct PDF:** https://www.sardegnaambiente.it/documenti/19_1100_20260616081326.pdf  
**Use:** hazard/risk methodology and spatial prioritisation.  
**Coverage:** current plan revision.

### RAS-AIB-2024-HUB — Piano AIB 2023-2025, aggiornamento 2024
**Publisher:** Regione Autonoma della Sardegna  
**URL:** https://www.sardegnaambiente.it/index.php?c=12428&s=450918&t=1&v=2&xsl=2282  
**Use:** source of historical PRAI material used for the initial 1998-2023 reconstruction.  
**Notes:** preserve because older statistical definitions differ from Fire Cloud totals.

### RAS-AIB-2026-UPDATE-02AUG — Campaign operational update, 2 Aug 2026
**Publisher:** Regione Autonoma della Sardegna  
**URL:** https://www.regione.sardegna.it/notizie/ambiente-campagna-aib-2026-riunione-di-tutte-le-componenti-operative-impegn  
**Use:** partial 2026 campaign snapshot.  
**Data used:** 1,550 fires and 9,478.69 ha total burned as of 2 Aug 2026.  
**Status:** partial-year operational figure; never compare directly with full-year totals without labelling.

### RAS-AIB-2026-UPDATE-16JUL — Campaign operational update, 16 Jul 2026
**Publisher:** Regione Autonoma della Sardegna  
**URL:** https://www.regione.sardegna.it/notizie/ambiente-campagna-aib-2026-nella-media-i-dati-a-meta-stagione-ma-la-vera  
**Use:** mid-season 2026 comparison.  
**Data used:** 1,185 fires and 5,718 ha at that date; regional comparison with recent historical mean.  
**Status:** partial-year.

## National / European-derived sources

### ISPRA-EFFIS-2024-ITALY — Analisi dati EFFIS 2024
**Publisher:** ISPRA  
**URL:** https://www.isprambiente.gov.it/it/attivita/Crisi-Emergenze-ambientali-e-Danno/centro-operativo-per-la-sorveglianza-ambientale/ecosistemi-ed-incendi-boschivi-in-italia/incendi-boschivi-2024/analisi-dati-effis-2024  
**Underlying system:** European Forest Fire Information System (EFFIS), Copernicus Emergency Management Service.  
**Use:** regional total burned area comparison.  
**Sardinia datum used:** 5,524 ha total burned in 2024.  
**Methodology note:** EFFIS remotely sensed burned-area products are not identical to the regional Fire Cloud administrative dataset.

### ISPRA-SARDEGNA-2024 — Sardegna ecosystem analysis 2024
**Publisher:** ISPRA  
**URL:** https://www.isprambiente.gov.it/it/attivita/Crisi-Emergenze-ambientali-e-Danno/centro-operativo-per-la-sorveglianza-ambientale/ecosistemi-ed-incendi-boschivi-in-italia/incendi-boschivi-2024/incendi-boschivi-regionale-1/sardegna  
**Use:** forest ecosystem impact and regional spatial analysis.  
**Data used:** 1,734 ha forest ecosystems burned; about 77% evergreen broadleaf / Mediterranean formations.

### ISPRA-REPORT-2024 — Ecosistemi terrestri ed incendi boschivi in Italia, 2024 report
**Publisher:** ISPRA  
**PDF:** https://www.isprambiente.gov.it/files2025/attivita/report_incendi_2024_ispra.pdf  
**Use:** province-level forest impact and national/regional comparisons.  
**Sardinia detail:** 2024 forest burned area by province is reported in the regional section.

### ISPRA-SI2024 — Stagione Incendi 2024
**Publisher:** ISPRA  
**PDF:** https://www.isprambiente.gov.it/files2024/attivita/ecosistemi-ed-incendi-boschivi/si2024_signed.pdf  
**Use:** seasonal EFFIS analysis.  
**Window:** 15 Jun-15 Sep 2024.  
**Important:** seasonal window, not full calendar year.

### ISPRA-2023 — Incendi boschivi nel 2023
**Publisher:** ISPRA  
**URL:** https://www.isprambiente.gov.it/it/archivio/notizie-e-novita-normative/notizie-ispra/2024/07/incendi-boschivi-nel-2023  
**Use:** 2023 regional burned-area context and methodology caveats.

## Methodology rules for this repo

1. Never merge Fire Cloud counts, >=0.1 ha historical counts and EFFIS event counts into one count series without an explicit methodology field.
2. Never compare partial-season data with calendar-year totals without displaying the observation window.
3. Keep total burned area and forest burned area as separate variables.
4. Record whether a value is administrative/field-reported or remote-sensing-derived.
5. Prefer the latest regional AIB plan for operational statistics and ISPRA/EFFIS for independent remotely sensed validation.
6. Every CSV added to `data/` should contain a `source_id` or equivalent field that maps back to this registry.

## Next sources to ingest

- Copernicus EFFIS downloadable burned-area perimeters
- NASA FIRMS MODIS/VIIRS active-fire detections
- Copernicus Land Monitoring Service land-cover layers
- ERA5 / Copernicus climate and weather data
- Sardegna municipal-level AIB statistics
- regional lookout / water-resource network from AIB Allegato 3

## Simulation sources

Sources used by the network design simulator (`simulation/`). Values taken
from them are tagged `provenance: literature` in the config; everything
else is `assumed` until measured.

### SIM-WSN-ECOLIND-2025 — Simulated fire observables for WSN optimisation
**Reference:** "Simulated fire observables as indicators for optimizing wireless sensor networks in wildfire risk monitoring", *Ecological Indicators* 175 (2025) 113509.  
**URL:** https://www.sciencedirect.com/science/article/pii/S1470160X2500439X · open copy: https://repositorio.comillas.edu/xmlui/handle/11531/102063  
**Use:** main methodological reference. Simulation-driven sensor placement as a multi-objective problem solved with NSGA-II, with stochastic ignition likelihood and weather; optimised layouts beat uniform grids and fixed-weather designs.  
**Status in V1:** we follow the same structure (stochastic scenarios → simulated observables → optimisation) with a greedy single-objective optimiser; NSGA-II is future work.

### SIM-WSN-TUNISIA-2026 — Satellite fire patterns and WSN planning (Tunisia)
**Reference:** "An integrated, simulation-based framework linking satellite fire patterns and wireless sensor network planning in Tunisia", *Scientific Reports* (2026).  
**URL:** https://www.nature.com/articles/s41598-026-46885-0  
**Use:** related Mediterranean case linking satellite fire history to WSN planning; candidate reference for the risk-based ignition layer.

### SIM-OSU-LORA — Oregon State University, LoRa-Based Wildfire Early Warning and Alert Network
**URL:** https://eecs.engineering.oregonstate.edu/capstone/submission/pages/viewSingleProject.php?id=mq7zrMDsxx7WPCjt  
**Use:** comparable system: low-power solar LoRa nodes sensing temperature, humidity and smoke particulates, gateway forwarding to a backend with alert logic and dashboard. Architecture reference, no performance data used.

### SIM-FLAMMAP — USDA Forest Service FlamMap / FARSITE
**URL:** https://research.fs.usda.gov/firelab/products/dataandtools/flammap  
**Use:** future `FarsiteAdapter` for fire spread. Not integrated in V1.

### SIM-WRF-SFIRE — WRF-SFIRE coupled atmosphere-fire model
**URL:** https://github.com/openwfm/WRF-SFIRE  
**Use:** future `WrfSfireAdapter`. Not integrated in V1.

### SIM-QUICFIRE-TOOLS — QUIC-Fire tools
**URL:** https://github.com/silvxlabs/quicfire-tools  
**Use:** future `QuicFireAdapter`. Not integrated in V1.

### SIM-HYSPLIT — NOAA HYSPLIT
**URL:** https://www.arl.noaa.gov/hysplit/  
**Use:** future `HysplitAdapter` replacing the parametric plume. Not integrated in V1.

### SIM-NS3-LORAWAN — ns-3 LoRaWAN module
**URL:** https://github.com/signetlabdei/lorawan  
**Use:** future `Ns3LoRaAdapter` replacing the log-distance link model. Not integrated in V1.

### SIM-URBANSKI-2014 — Wildland fire emission factors
**Reference:** Urbanski, S. (2014). Wildland fire emissions, carbon, and climate: Emission factors. *Forest Ecology and Management* 317, 51–60.  
**Use:** PM2.5 emission factor order of magnitude (`fire.ef_pm25_g_per_kg` = 12 g/kg, temperate forest range).

### SIM-BRIGGS-1973 — Rural dispersion coefficients
**Reference:** Briggs, G. A. (1973), rural dispersion curves, as tabulated in Hanna, Briggs & Hosker (1982), *Handbook on Atmospheric Diffusion*, DOE/TIC-11223.  
**Use:** class D σy, σz coefficients of the parametric plume shape. The plume model itself is not a validated dispersion model.

### SIM-PMS5003-DS — Plantower PMS5003 datasheet
**Use:** response time (≤ 10 s) and warm-up (30 s). Outdoor smoke sensitivity is not in the datasheet and is `assumed`.

### SIM-BME688-DS — Bosch Sensortec BME688 datasheet
**Use:** gas sensor stabilisation time. The BME688 gas signal is a non-specific VOC proxy; it does not identify smoke.

### SIM-SX1262-DS — Semtech SX1261/2 datasheet
**Use:** receiver sensitivity per spreading factor at 125 kHz.

### SIM-ETSI-EN300220 — ETSI EN 300 220 (SRD 863–870 MHz)
**Use:** 14 dBm e.r.p. transmit power limit in the EU868 band.

### OSM-OVERPASS — OpenStreetMap features for any study area
**Publisher:** OpenStreetMap contributors, via Overpass API. Licence ODbL 1.0.  
**Cache:** `simulation/data/osm_cache/` (git-ignored), one GeoJSON per rounded centre and radius, with fetch date inside.  
**Use:** risk layer outside the bundled Sibiri file; downloaded on demand for radius + 500 m.

### ERA5-LAND-TS — ERA5-Land hourly point time series
**Publisher:** Copernicus Climate Change Service (C3S) / ECMWF, via the Climate Data Store API (dataset `reanalysis-era5-land-timeseries`). Licence: Licence to use Copernicus Products.  
**Files:** `simulation/data/era5/<name>.csv.gz` (hourly wind direction/speed at 10 m, 2 m temperature, RH) and `<name>.json` (grid point, period, fetch date, derivations).  
**Sibiri:** grid point 39.5 N 8.6 E (~3 km from the centre), 2015-01-01 to 2026-09-22, 102 792 hours, fetched 2026-09-27.  
**On demand:** when the server has CDS credentials (`CDSAPI_KEY`), a climatology is downloaded for any new study area (one request, about a minute) and cached.  
**Derived:** direction and speed from u10/v10; RH from t2m and d2m with the Magnus formula (Alduchov & Eskridge 1996).  
**Use:** weather model `era5`: each simulated fire draws one real hour (June–September, 10–20 UTC by default).  
**Caveat:** a reanalysis averaged over ~9 km cells; it smooths gusts and ridge-top exposure. Refresh or add places with `scripts/fetch_era5_climatology.py` (needs a CDS account and the licence accepted).

### COP-DEM-30 — Copernicus DEM GLO-30
**Publisher:** ESA / Copernicus, distributed as cloud-optimised GeoTIFF on AWS open data (`copernicus-dem-30m`), 1° tiles, no account.  
**Use:** terrain-aware LoRa (knife-edge diffraction on a 64-point profile), slope factor on fire spread, relief map layer. Read per study area on demand, cached; Sibiri bundled (`simulation/data/sibiri/dem_*.npz`, fetched 2026-09-27).

### ESA-WC-2021 — ESA WorldCover 10 m v200 (2021)
**Publisher:** ESA WorldCover consortium, CC-BY 4.0, COG on AWS open data (`esa-worldcover`), 3° tiles, no account.  
**Use:** land-cover classes → burnable land and spread factor per class (factors are assumptions), vegetation map layer. Chosen over CORINE (CLMS) because it is global and openly downloadable; CORINE is Europe-only and ordered through EU Login.

### EFFIS-BA — EFFIS burnt areas
**Publisher:** European Forest Fire Information System (JRC / Copernicus EMS). Public WFS `https://maps.effis.emergency.copernicus.eu/effis`, layer `ms:modis.ba.poly`, GeoJSON by bounding box, no account.  
**Coverage:** fires of roughly 30 ha and more. **Sibiri:** 22 burnt areas within 25 km, 4 945 ha, 2016–2026 (fetched 2026-09-27).  
**Use:** past-fires map layer and a kernel term in the ignition-risk layer.

### CAMS-EAC4 — CAMS global reanalysis EAC4, surface PM2.5
**Publisher:** Copernicus Atmosphere Monitoring Service (ECMWF), Atmosphere Data Store API (dataset `cams-global-reanalysis-eac4`), same account/token as CDS after accepting the ADS policies and the dataset licence. Available to 2025-12-31 (checked 2026-09-27).  
**Resolution:** 0.75° (~80 km), 3-hourly. A regional background, not local air.  
**Sibiri:** June–September 2023–2025, grid point 39.75 N 8.25 E (~40 km), 2 928 samples: median 8.9 µg/m³, p90 20.9, p99 54.1, max 94.7. With the default alert threshold (25 µg/m³ above background) the background alone exceeds it in 3.3 % of season hours (~98 h per season).  
**Use:** `sensors.pms.background_source: cams` sets the PM background to the median and reports a background-only false-alert share. On demand the server downloads the latest complete season (one request, about a minute; three seasons took 6.4 min).

### OSM-NOMINATIM — OpenStreetMap place search
**URL:** https://nominatim.openstreetmap.org/ (usage policy: identifying User-Agent, max 1 request/s, no bulk).  
**Use:** the UI place search, proxied by `GET /api/geocode`.

### OSM-OVERPASS-SIBIRI — OpenStreetMap features around Sibiri
**Publisher:** OpenStreetMap contributors, via Overpass API. Licence ODbL 1.0.  
**File:** `simulation/data/sibiri/osm_features.geojson` (fetch date and OSM base timestamp inside the file).  
**Use:** roads/tracks, buildings and agricultural land use for the ignition-risk layer. Refresh with `make fetch-osm`.


## Sardegna Geoportale wildfire open data

### RAS-GEOPORTALE-CFVA-PERIMETERS — Perimetri dei soprassuoli percorsi dal fuoco
**Publisher:** Regione Autonoma della Sardegna / Sardegna Geoportale / CFVA  
**Catalog:** https://webgis2.regione.sardegna.it/download/  
**Coverage:** annual downloads 2005–2025.  
**Format:** ZIP / Shapefile.  
**Repo integration:** `simulation/data/sardegna_open_data_manifest.json` + `scripts/fetch_sardegna_open_data.py`.  
**Use:** historical wildfire geography, hotspot analysis and retrospective sensor-network coverage.

### RAS-GEOPORTALE-CFVA-LANDTYPES — Tipologie dei soprassuoli percorsi dal fuoco
**Publisher:** Regione Autonoma della Sardegna / Sardegna Geoportale / CFVA  
**Coverage:** annual downloads 2005–2025.  
**Format:** ZIP / Shapefile.  
**Use:** stratify historical burned areas by vegetation / soprassuolo. The regional metadata associates these records with fire events through the event identifier.

### RAS-GEOPORTALE-AIB-HAZARD-2023-2025 — Carta del Pericolo AIB
**Publisher:** Regione Autonoma della Sardegna / Protezione Civile  
**Coverage:** AIB 2023–2025.  
**Use:** hazard overlay and candidate-node placement prioritisation.

### RAS-GEOPORTALE-AIB-RISK-2023-2025 — Carta del Rischio AIB
**Publisher:** Regione Autonoma della Sardegna / Protezione Civile  
**Coverage:** AIB 2023–2025.  
**Use:** risk overlay, coverage-by-risk-class metrics and placement prioritisation.

### Reproducible download

```bash
python scripts/fetch_sardegna_open_data.py
python scripts/fetch_sardegna_open_data.py --from-year 2020 --to-year 2025 --only perimeters
python scripts/fetch_sardegna_open_data.py --only risk
```

Raw archives downloaded by the helper script are written to `data/raw/sardegna_geoportale/` and are intentionally git-ignored. The deployed service caches its on-demand CFVA archives under `/tmp/wildfire-sensor-poc/sardegna_geoportale/` by default. The manifest is the versioned source of truth for URLs and provenance.

**Critical limitation:** these GIS layers describe fire/burn geography and risk/hazard. They must not be interpreted as providing ignition time, first-report time, operational-awareness time or intervention time unless those fields are explicitly present and validated in the source data.
