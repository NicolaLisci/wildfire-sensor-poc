# Sardinia wildfire historical analysis — PRAI 1998-2023

Source: Regione Autonoma della Sardegna, Piano regionale di previsione, prevenzione e lotta attiva contro gli incendi boschivi 2023-2025, revisione 2024, Allegato 5.

The companion file `data/sardinia-wildfires-1998-2023-prai.csv` transcribes the official homogeneous annual table.

## Long-run totals

Across 1998-2023 the regional table records:

- 42,835 fires >= 0.1 ha
- 120,839 ha forest burned
- 140,230 ha pasture burned
- 176,711 ha other land burned
- 437,780 ha total burned

That is about 16,838 ha per year on average over the 26-year period.

## Extreme years

Largest total burned area in the official series:

1. 2009 — 36,058 ha
2. 2007 — 34,334 ha
3. 1998 — 32,708 ha
4. 2021 — 27,880 ha
5. 1999 — 23,489 ha

The highest annual fire count was not in the year with the largest burned area. This reinforces that frequency and severity must be analysed separately.

## Concentration of damage

The regional plan provides a particularly important distribution for 2000-2023:

- fires <1 ha: 54.7% of events, 1.6% of burned area
- 1-5 ha: 29.1% of events, 6.9% of burned area
- 5-25 ha: 12.4% of events, 14.5% of burned area
- 25-100 ha: 2.9% of events, 19.8% of burned area
- 100-200 ha: 0.5% of events, 12.0% of burned area
- >=200 ha: **0.4% of events, 45.2% of burned area**

This is one of the strongest facts for the product thesis. The economic / ecological burden is dominated by a tiny tail of fires that escape initial containment.

A detection system therefore should not optimize only for “number of fires detected”. It should optimize for the probability of shortening detection time for fires with high propagation potential.

## Seasonality

The plan states that July is historically the month with the highest number of fires and the largest burned area.

For 2000-2023:
- July: 13,426 fires; 144,513 ha
- August: 9,206 fires; 98,869 ha
- June: 6,176 fires; 38,374 ha
- September: 5,436 fires; 32,290 ha

These four months account for the overwhelming majority of the campaign burden.

## Hour of ignition / alert

The historical hourly table shows strong concentration from late morning through afternoon. Counts rise sharply around 10:00 and remain high through roughly 18:00, with the peak number of recorded events around 13:00.

Product implication: energy management can potentially use dynamic sampling schedules, but a production safety system should not become blind outside peak hours.

## Causes

The regional plan classifies causes using five broad groups:
1. natural
2. accidental
3. negligent
4. intentional
5. doubtful

The plan states that in Sardinia the overwhelming majority of wildfires are attributable to human behaviour, whether negligent or intentional. Lightning-related natural fires are described as a very small share.

This means the node's purpose is not prediction of ignition from weather alone. A field node should detect the physical consequences of an ignition quickly.

## Geographic distribution

The plan includes municipal-level statistics and maps of:
- fire count by municipality
- total burned area by municipality
- forest burned area by municipality
- average fire size by municipality

The highest-risk zones are not identical depending on metric. This is useful for deployment design: node placement should be based on a composite of event frequency, large-fire history, valuable assets, vegetation, terrain and communications coverage rather than a single “risk map”.

## 2021 as a tail-risk example

The regional series records 1,445 fires >=0.1 ha in 2021 and 27,880 ha burned. This is fewer fires than many historical years, yet the fourth-largest total burned area in the 1998-2023 series.

That is exactly the failure mode early detection is intended to address: ordinary ignition frequency, extraordinary propagation impact.

## Implications for the PoC

The PoC should eventually answer four measurable questions:

1. **Detection latency:** how soon after smoke reaches a node does the anomaly trigger?
2. **Detection radius:** at what distance / concentration does a realistic outdoor smoke plume remain detectable?
3. **False alarm rate:** how often do dust, humidity, traffic, grills, agricultural activity or other aerosols trigger the same signature?
4. **Network coverage economics:** how much does it cost to achieve a useful probability of intercept in historically high-risk areas?

## Next data layers

- digitize municipality-level PRAI tables
- obtain event-level regional fire records if downloadable
- ingest EFFIS perimeters / MODIS / VIIRS detections
- add Copernicus land cover / forest type
- add ERA5 / regional weather and Fire Weather Index
- identify top historical large-fire polygons
- derive candidate PoC deployment areas

## Primary source

Regione Autonoma della Sardegna — Piano regionale AIB, revisione 2024, Allegato 5:
https://www.sardegnaambiente.it/documenti/20_453_20240531133723.pdf
