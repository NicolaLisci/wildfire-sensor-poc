# Data sources

Central registry of external sources used by this repository. Prefer primary institutional sources. Every derived dataset should reference a source ID from this file.

Last verified: 2026-09-27.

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
