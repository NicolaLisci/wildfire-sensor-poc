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
