# Sardinia wildfire baseline

Updated: 2026-09-27.

## Main finding

The Sardinian wildfire problem is not well described as a simple monotonic increase in fire count. Official data show large year-to-year variability. A more useful observation for this project is that a near-normal number of ignitions can still produce very large burned areas when propagation conditions are severe.

## Recent quantitative baseline

| Year | Total burned | Forest burned | Comparability |
|---|---:|---:|---|
| 2021 | 20,587 ha | 6,147 ha | full year, ISPRA/EFFIS |
| 2022 | — | 206 ha | 1 Jun–31 Aug only |
| 2023 | ~2,520 ha | 482 ha | full year, ISPRA/EFFIS |
| 2024 | 5,524 ha | 1,734 ha | full year, ISPRA/EFFIS |
| 2025 | 3,031 ha | — | 15 Jun–15 Sep only |
| 2026 | 9,478.69 ha | ~157 ha | through 2 Aug only |

Do not run a naive trend line across these rows: 2022, 2025 and 2026 have different observation windows.

## 2026

As of 2 August, Regione Sardegna reported 1,550 fires, almost exactly the 12-year average (+0.1%), but 9,478.69 ha had already burned.

The Region reported non-forest burned area +38% and forest burned area -63% versus the comparison period.

On 16 July the campaign had recorded 1,185 fires and 5,718 ha burned. The Region stated the burned area was 25% above the 2014-2025 average for that point in the season.

**Product implication:** fire count alone is a weak proxy for impact. Detection latency and propagation conditions matter.

## 2021 extreme-event evidence

ISPRA reports 20,587 ha total burned in Sardinia in 2021, including 6,147 ha of forest.

ISPRA highlighted that the concerning feature was the extent and destructive violence of individual events, particularly the Montiferru event, rather than simply the number of fires.

This supports measuring future system value using:
- time to detection;
- time to verification;
- false alarms per protected hectare;
- detection coverage;
- ability to identify remote ignition before large propagation.

## Ecosystems

In 2024, 1,734 ha of forest ecosystems burned. ISPRA reported that about 77% of this was evergreen broadleaf vegetation / Mediterranean formations.

A Sardinian sensor system should therefore eventually be validated against Mediterranean fuels and smoke profiles, not only generic indoor smoke.

## Causes and role of the system

Regional operational reporting emphasizes a strong human component in ignition, while heat, drought, wind, vegetation and terrain affect propagation.

A sensor network does not prevent human ignition. Its potential contribution is reducing the interval between ignition and operational awareness.

## Interpretation

Supported:
- wildfire is a persistent structural risk in Sardinia;
- annual impact is highly variable;
- a small number of extreme events can dominate damage;
- high burned area can occur even when ignition count is near the recent average;
- Mediterranean forest and shrub ecosystems are repeatedly exposed.

Not yet supported:
- that fire frequency increases monotonically every year;
- that one factor alone explains the trend;
- a quantified ROI for this sensor network.

## Next analysis

1. Build a consistent 2006-2025 EFFIS series.
2. Separate event count, total burned area and forest burned area.
3. Add event coordinates / municipality.
4. Add weather, drought and Fire Weather Index.
5. Measure concentration: share of annual area caused by largest fires.
6. Overlay forests, protected areas, tourism, agriculture and infrastructure.
7. Model candidate node density and cost per protected hectare.

## Sources

- Regione Sardegna — Campagna AIB update, 2 Aug 2026
  https://www.regione.sardegna.it/notizie/ambiente-campagna-aib-2026-riunione-di-tutte-le-componenti-operative-impegn
- Regione Sardegna — Campagna AIB update, 16 Jul 2026
  https://www.regione.sardegna.it/notizie/ambiente-campagna-aib-2026-nella-media-i-dati-a-meta-stagione-ma-la-vera
- ISPRA — Sardegna, incendi 2024
  https://www.isprambiente.gov.it/it/attivita/Crisi-Emergenze-ambientali-e-Danno/centro-operativo-per-la-sorveglianza-ambientale/ecosistemi-ed-incendi-boschivi-in-italia/incendi-boschivi-2024/incendi-boschivi-regionale-1/sardegna
- ISPRA — Sardegna, incendi 2021
  https://www.isprambiente.gov.it/it/attivita/Crisi-Emergenze-ambientali-e-Danno/centro-operativo-per-la-sorveglianza-ambientale/ecosistemi-ed-incendi-boschivi-in-italia/incendi-boschivi-2021/sardegna
- ISPRA — indicator 2018-2025
  https://indicatoriambientali.isprambiente.it/it/patrimonio-forestale/superfici-di-ecosistemi-forestali-percorse-da-incendi-stato-e-variazioni
