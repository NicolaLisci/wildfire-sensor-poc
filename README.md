<p align="center">
<img src="docs/images/readme/hero.png" alt="Wildfire Sensor PoC: low-cost smoke sensors for Sardinia. A simulated fire near Sibiri sends its smoke plume over sensor 1, which raises the alert after 2 minutes." width="100%">
</p>

<p align="center">
<a href="https://github.com/NicolaLisci/wildfire-sensor-poc/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/NicolaLisci/wildfire-sensor-poc/actions/workflows/ci.yml/badge.svg"></a>
<img alt="Python" src="https://img.shields.io/badge/simulator-Python%20·%20NumPy-1d5e4c?style=flat-square">
<img alt="UI" src="https://img.shields.io/badge/UI-React%20·%20Leaflet%20·%20three.js-1d5e4c?style=flat-square">
<img alt="Sensors" src="https://img.shields.io/badge/sensors-PMS5003%20·%20BME688-e8692c?style=flat-square">
<img alt="Radio" src="https://img.shields.io/badge/radio-LoRa%20EU868-e8692c?style=flat-square">
</p>

<p align="center">
Cheap ground sensors that smell smoke, placed where they matter, talking over LoRa.<br>
This repository holds the three pieces that decide whether that idea works:<br>
<b>the fire data</b> behind the problem, <b>a simulator</b> that designs the network, and <b>a field prototype</b> to test it outdoors.
</p>

## The problem in one chart

<p align="center">
<img src="docs/images/readme/fire-history.svg" alt="Burned area in Sardinia per year from 1998 to 2023, peaking in 2009 (36k ha), 2007 (34k ha) and 2021 (28k ha). Fires of 200 ha or more are 0.4% of events but 45.2% of the burned area." width="100%">
</p>

Most fires in Sardinia stay small. The few that escape early containment do almost all
of the damage: between 2000 and 2023, fires of 200 ha or more were **0.4 % of events and
45.2 % of the burned area**. July alone holds the largest share of fires and hectares.

So the target is to **cut detection time for the fires that can run**, rather than simply
count more detections. The island already has a lookout network;
a dense mesh of ~€100 ground sensors could catch the first minutes it misses.
Analysis: [`docs/sardinia-wildfire-historical-analysis.md`](docs/sardinia-wildfire-historical-analysis.md).

## The simulator

<p align="center">
<img src="docs/images/readme/showcase.png" alt="Three views of the simulator: the result panel (76.5% end-to-end alerts within 10 minutes, 95% CI 74.7-78.3%, and why the other fires were missed), the phone layout, and the sensor node exploded in 3D." width="100%">
</p>

Pick a place, set a goal, get a verdict. **Where**: any place on Earth, Sibiri (Sardinia)
by default. **Goal**: *alert within 10 minutes in 85 % of fires for €3,000*. **Result**:
the simulator proposes the smallest network that meets it, or evaluates the sensors you
drop on the map, then tells you why the remaining fires were missed: no sensor reached
the threshold, the alert came too late, or the radio lost it.

It also lets you:

- 🔥 **Watch a single fire**: drag the ignition, set the wind, play the smoke plume minute by minute and see which sensor raises the alert first.
- 🧭 **Run a sensitivity analysis**: find the assumptions that move the result most, and therefore what to measure next.
- ⚖️ **Compare networks** side by side.
- 🗺️ **Check against history**: replay official Sardegna CFVA burned-area perimeters over your network.
- 🧩 **Inspect the node in 3D**: parts, cost and an exploded view.

Real terrain and climate come in on demand: Copernicus DEM, ESA WorldCover vegetation,
ERA5-Land wind and humidity, CAMS background air, EFFIS and CFVA fire history, and
OpenStreetMap roads and buildings as ignition risk. Every source is listed in
[`docs/data-sources.md`](docs/data-sources.md).

### How a verdict is built

<p align="center">
<img src="docs/images/readme/pipeline.svg" alt="Six steps per simulated fire: ignition, fire spread and ground plume, sensor response with lag and noise, LoRa delivery with terrain loss, first alert, and the verdict over thousands of fires with confidence interval and cost." width="100%">
</p>

Each scenario is one fire: where it starts, how its smoke reaches the ground, how a
PMS5003 + BME688 node responds (with lag, sampling and noise), and whether its LoRa packet
survives the terrain to the gateway. A Monte Carlo run repeats that for thousands of fires
and stops when the confidence interval is tight enough.

**Every number carries its provenance.** Each model parameter is tagged `measured`,
`literature`, `assumed` or `simulated`, with its source. Every run saves the config, the
seed, the model version and the git commit, so the same inputs always give the same
answer. The models are parametric, so **results are comparative decision support, not
predictions**. The weakest assumptions are named in every result: the outdoor smoke
response of the sensors and the share of smoke that stays near the ground.

## The hardware

The node is deliberately boring: off-the-shelf modules, no custom PCB until field data
picks the sensors.

| Part | Role |
|---|---|
| Plantower **PMS5003** | particulate (PM2.5), the main smoke signal |
| Bosch **BME688** | gas, temperature, humidity: a supporting signal, never a smoke identifier on its own |
| **ESP32 + SX1262** | microcontroller and LoRa radio, EU868 |

**Next step: a field day.** Two battery-powered sensor nodes send readings and alarms
every 30 s over LoRa peer-to-peer to a USB receiver on a laptop. The test is supervised
and uses no gateway or network server. Target cost is €75–110 per node. Firmware, packet
protocol, serial logger and KiCad wiring are on branch `feature/field-day-lora-p2p-poc`;
the outdoor rehearsal is waiting for the hardware.
Design: [`docs/superpowers/specs/2026-09-27-field-day-lora-p2p-poc-design.md`](docs/superpowers/specs/2026-09-27-field-day-lora-p2p-poc-design.md).

Later on, the fixed nodes can be joined by mobile, relay and drone nodes:
[`docs/multimodal-network-vision.md`](docs/multimodal-network-vision.md).

## Built on open data and published research

Every external number in this repository points back to a source. The full registry, with
licences, fetch dates and caveats, is [`docs/data-sources.md`](docs/data-sources.md).

### Data the simulator pulls in

| Source | What it gives the simulator |
|---|---|
| [ERA5-Land](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-land-timeseries) · Copernicus C3S / ECMWF | real summer hours of wind, temperature and humidity; Sibiri has 102,792 hours from 2015 to 2026 |
| [Copernicus DEM GLO-30](https://registry.opendata.aws/copernicus-dem/) · ESA | terrain for LoRa diffraction, slope for fire spread, relief layer |
| [ESA WorldCover 10 m](https://esa-worldcover.org/) · ESA | what can burn and how fast, vegetation layer |
| [CAMS EAC4](https://ads.atmosphere.copernicus.eu/datasets/cams-global-reanalysis-eac4) · Copernicus Atmosphere | background PM2.5, and so the false alarms that clean air alone would cause |
| [EFFIS burnt areas](https://forest-fire.emergency.copernicus.eu/) · JRC / Copernicus EMS | past fires of about 30 ha or more, as a map layer and in the ignition risk |
| [Sardegna Geoportale](https://webgis2.regione.sardegna.it/download/) · CFVA | official burned-area perimeters for the historical validation |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) · Overpass, Nominatim | roads and buildings as ignition risk, place search |

The fire statistics in [`data/`](data/) come from the Sardinian regional fire plans
([Piano AIB 2026-2028](https://www.sardegnaambiente.it/index.php?c=4577&httphst=www.sardegnaambiente.it&s=450124&t=1&v=2&xsl=612),
[PRAI 2023-2025](https://www.sardegnaambiente.it/index.php?c=12428&s=450918&t=1&v=2&xsl=2282))
and from [ISPRA's EFFIS reports](https://www.isprambiente.gov.it/it/attivita/Crisi-Emergenze-ambientali-e-Danno/centro-operativo-per-la-sorveglianza-ambientale/ecosistemi-ed-incendi-boschivi-in-italia/incendi-boschivi-2024/analisi-dati-effis-2024).

### Studies behind the design

**Sensor network planning**
- *Simulated fire observables as indicators for optimizing wireless sensor networks in wildfire risk monitoring*, Ecological Indicators 175 (2025). [Paper](https://www.sciencedirect.com/science/article/pii/S1470160X2500439X) · [open copy](https://repositorio.comillas.edu/xmlui/handle/11531/102063). The method the simulator follows: stochastic fires, simulated observables, then optimisation.
- *An integrated, simulation-based framework linking satellite fire patterns and wireless sensor network planning in Tunisia*, Scientific Reports (2026). [Paper](https://www.nature.com/articles/s41598-026-46885-0). A Mediterranean case close to Sardinia.
- [LoRa-Based Wildfire Early Warning and Alert Network](https://eecs.engineering.oregonstate.edu/capstone/submission/pages/viewSingleProject.php?id=mq7zrMDsxx7WPCjt), Oregon State University. A comparable LoRa smoke-node system.

**Physics and parts**
- Urbanski (2014), *Wildland fire emissions, carbon, and climate: Emission factors*, Forest Ecology and Management 317: how much PM2.5 a fire emits.
- Briggs (1973) rural dispersion coefficients, from Hanna, Briggs & Hosker (1982), *Handbook on Atmospheric Diffusion*: the shape of the smoke plume.
- Plantower PMS5003, Bosch BME688 and Semtech SX1262 datasheets, and ETSI EN 300 220 for the EU868 power limit.

**Where the network goes next: mobile, relay and drone nodes**
- *An edge-intelligent three-tier framework for real-time forest fire detection, integrating WSNs, WMSNs, and UAVs*, Internet of Things 36 (2026). [DOI](https://doi.org/10.1016/j.iot.2025.101861)
- *Towards early forest fire detection and prevention using AI-powered drones and the IoT* (2024). [Paper](https://www.sciencedirect.com/science/article/pii/S2542660524001896)
- *Design and analysis of a LoRa-based system with scheduled transmissions from IoT nodes to UAV in rural areas*, Ad Hoc Networks 175 (2025). [DOI](https://doi.org/10.1016/j.adhoc.2025.103868)
- *A hybrid Zigbee-LoRa sensor network with integrated machine learning for ignition-stage wildfire risk monitoring*, Frontiers in Communications and Networks (2026). [DOI](https://doi.org/10.3389/frcmn.2026.1783392)
- *Intelligent UAV-UGV-SN Systems for Monitoring and Avoiding Wildfires*, Sustainability (2026). [DOI](https://doi.org/10.3390/su18083908)
- *Addressing Decentralized LoRaWAN-Based Wildfire Monitoring in Forested Environments*, IEEE NCA 2025. [DOI](https://doi.org/10.1109/NCA67271.2025.00034)
- [Project Prometheus](https://escholarship.org/uc/item/589590hd), University of California.

**Models we can plug in later.** The simulator's models sit behind swappable interfaces,
with adapters stubbed for [FlamMap / FARSITE](https://research.fs.usda.gov/firelab/products/dataandtools/flammap),
[WRF-SFIRE](https://github.com/openwfm/WRF-SFIRE), [QUIC-Fire](https://github.com/silvxlabs/quicfire-tools),
[HYSPLIT](https://www.arl.noaa.gov/hysplit/) and [ns-3 LoRaWAN](https://github.com/signetlabdei/lorawan)
([ADR 0001](docs/adr/0001-parametric-v1.md)).

### Research notes in this repo

- [Sardinia wildfire baseline](docs/sardinia-wildfire-baseline.md): recent seasons and why fire count is a weak proxy for damage.
- [Historical analysis 1998-2023](docs/sardinia-wildfire-historical-analysis.md): size classes, seasonality, hour of ignition.
- [Multimodal network vision](docs/multimodal-network-vision.md) and its [references](docs/multimodal-network-references.md): fixed, mobile, relay and drone nodes.
- [Validation strategy and adversarial risk](docs/validation-and-adversarial-risk.md): checking the need and the network's resilience before spending on hardware.
- [Performance](docs/performance.md): what a run costs and how it was made faster.

## Run it

```bash
make install                        # Python env (uv)
make ui-install && make ui-build    # build the web UI once
make run                            # http://localhost:8000
```

Without the UI:

```bash
python simulation/simulator.py --config simulation/configs/sibiri_v1.yaml --scenarios 1000
python simulation/simulator.py --config simulation/configs/sibiri_v1.yaml --placement optimized
```

Tests: `make test` (Python), `cd ui && npm test -- --run` (UI and Italian translation
completeness), `cd ui && npm run build && npm run e2e` (Playwright end to end).

The public demo is offline while it moves to a new host. The `Dockerfile` builds UI and
API into one image. Guide and deployment knobs: [`docs/simulator-v1.md`](docs/simulator-v1.md).

## What's inside

```text
data/                  Sardinia fire statistics, each row tied to its official source
docs/                  baseline analysis, data-source registry, specs, plans, ADRs
simulation/            V1 simulator: models, optimizer, data sources, FastAPI app
simulation/legacy_v0.py  the frozen v0 Monte Carlo, kept bit-identical by a test
ui/                    React + Vite + Leaflet + three.js, Italian and English
tests/                 pytest suite
```

## Principles

1. Validate sensing before radio, radio before mechanics, and only then a custom PCB.
2. Never invent sensor performance: every parameter has a provenance and a source.
3. Keep raw data. The dataset may end up being the most valuable thing here.
4. Reuse validated academic hardware and algorithms where they exist.
5. This is research and decision support, **not a certified fire alarm**.

<sub>README visuals are built from real app screenshots and the repository's data by
[`docs/tools/readme-art.py`](docs/tools/readme-art.py).</sub>
