# Validation strategy and adversarial risk

Updated: 2026-10-03.

This note captures the current product-validation direction before further hardware spend. The goal is to validate both **market need** and **network resilience**, using existing data and low-cost research first.

## 1. Validate before spending

Current recommendation:

1. desk research and competitor scan;
2. passive social listening;
3. open-data analysis;
4. anonymous/low-exposure questionnaire distribution through third parties or group admins;
5. a small number of interviews with relevant operators or land owners;
6. only then build a 2–3 node physical PoC.

The initial hardware budget should stay small until there is evidence that the problem, buyer and deployment model are credible.

The key commercial question is not whether a wildfire sensor can be built. Comparable systems already exist. The question is whether a low-cost distributed network can protect a useful area at an acceptable cost per protected hectare, with acceptable false alarms, maintenance and detection latency.

## 2. Open data to use before the PoC

### Sardegna Geoportale / CFVA

The Sardegna Geoportale exposes annual wildfire-related GIS layers that can be used to reconstruct historical spatial patterns. Relevant layers include:

- wildfire perimeters / burned areas by year;
- vegetation / land-cover type affected by each fire;
- wildfire hazard maps;
- wildfire risk maps.

Historical wildfire perimeter data are available for roughly two decades, allowing hotspot and recurrence analysis. These data can be combined with the current AIB plan material already referenced in this repository.

Useful application for the simulator:

- derive historical ignition/burn concentration zones;
- compare candidate node placement against real historical fire geography;
- estimate how many historical events would fall within a chosen sensing radius;
- optimise 50 / 100 / 500 / 1,000 node layouts against past fire locations;
- overlay vegetation, roads, buildings, protected areas and infrastructure.

### EFFIS / Copernicus

EFFIS remains useful for independent remotely sensed validation and for larger-event perimeters. Copernicus products can add:

- active-fire detections;
- burned-area products;
- fire weather / danger layers;
- fuel / vegetation context.

### Important missing variable

The currently identified public datasets do **not** clearly expose, in a systematic form:

- estimated ignition time;
- first report time;
- first operational awareness time;
- first intervention time;
- reporting channel / detection mode.

This is a major gap for proving the value of early detection directly.

A particularly valuable future dataset would allow:

`ignition -> first detection/report -> dispatch/intervention`

and therefore measurement of real-world detection latency.

## 3. Historical-data experiment

Before buying additional hardware, run a retrospective experiment:

1. ingest Sardinian wildfire perimeters / ignition-related spatial data for the longest consistent period available;
2. build a spatial density / recurrence layer;
3. overlay current AIB hazard and risk layers;
4. simulate candidate networks with several sensing radii;
5. measure the fraction of historical events covered;
6. compute cost per protected hectare and cost per historically covered event.

This turns the simulator from a mostly parametric planning tool into a retrospective decision-support tool grounded in real Sardinian wildfire geography.

Suggested output metrics:

- historical event coverage share;
- hotspot coverage share;
- coverage by hazard/risk class;
- protected hectares;
- node count;
- cost per protected hectare;
- marginal gain of each additional node.

## 4. Human-caused and intentional fires

Regional reporting consistently shows a strong human component in Sardinian ignitions, including intentional fires. This does not remove the value of early detection, but it changes the threat model.

The network should not assume that all failures are random.

Relevant adversarial risks:

- deliberate destruction of a visible node;
- intentional removal or disconnection;
- placement avoidance if node locations are known;
- targeting of single points of failure;
- public disclosure of node coordinates revealing coverage gaps.

### Design implications

The physical and network architecture should therefore favour:

- inexpensive, replaceable nodes;
- redundancy;
- no public publication of exact node coordinates;
- no public publication of detailed coverage gaps;
- heartbeat / liveness telemetry;
- detection of unexpected node disappearance;
- correlation between node outage and nearby smoke / PM / VOC anomalies.

A node going offline should **not** be interpreted automatically as sabotage or fire. It should be a low-confidence signal that can increase priority when correlated with other evidence.

Example:

`node offline -> nearby PM/VOC anomaly -> elevated investigation priority`

## 5. Adversarial simulator mode

Add an explicit resilience analysis to the simulator.

The baseline question:

> How well does the network perform if some nodes fail?

The adversarial question:

> How well does the network perform if an attacker removes the most strategically important nodes?

Suggested scenarios:

- random loss of 1%, 5%, 10% of nodes;
- loss of highest-contribution nodes;
- loss of nodes nearest historical hotspots;
- loss of a gateway;
- clustered failures;
- repeated removals until coverage drops below target.

Suggested metrics:

- alert probability after node loss;
- historical coverage after node loss;
- largest drop caused by removing one node;
- number of node removals required to cross the target threshold;
- gateway single-point-of-failure exposure;
- redundancy score;
- worst-case coverage under a bounded attacker.

This allows comparison between architectures such as:

- fewer expensive, high-performance nodes;
- more low-cost, redundant, sacrificial nodes.

## 6. Product-validation hypotheses

The current hypotheses to test are:

### H1 — Real problem
There are locations in Sardinia where wildfire detection latency is operationally meaningful and current monitoring is insufficient or too expensive.

### H2 — Economic value
A distributed low-cost network can reduce effective detection latency at a cost acceptable to at least one customer segment.

Potential segments to test:

- municipalities;
- agricultural operators;
- forestry / land owners;
- tourism facilities and campsites;
- utilities / infrastructure operators;
- protected areas;
- industrial or energy sites near wildfire-prone land.

### H3 — Deployability
Nodes can operate outdoors with acceptable:

- power autonomy;
- radio delivery;
- maintenance burden;
- false-alarm rate;
- theft / vandalism exposure.

### H4 — Resilience
The network still provides useful coverage after realistic random failures and bounded intentional node removal.

## 7. Near-term milestones

Before meaningful hardware spend:

- [ ] ingest Sardegna wildfire GIS data;
- [ ] produce a historical hotspot map;
- [ ] connect historical events to simulator placement evaluation;
- [ ] add adversarial node-removal analysis;
- [ ] quantify cost per protected hectare;
- [ ] prepare a neutral questionnaire focused on the problem, not the proposed technology;
- [ ] identify one potential design partner for a field pilot.

Only after these milestones should the project move from simulation / discovery into a larger physical deployment.
