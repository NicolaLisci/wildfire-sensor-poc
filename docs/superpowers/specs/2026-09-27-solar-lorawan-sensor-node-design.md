# Battery-First LoRaWAN Wildfire Sensor Node — Design

Date: 2026-09-27
Status: approved architecture, implementation plan pending
Owner: Nicola Lisci

## 1. Purpose

Design the first field node for the wildfire early-warning PoC. The node
measures particulate matter and environmental conditions, sends evidence of an
anomaly over LoRaWAN EU868, and operates from a rechargeable battery. The PCB
is prepared for a future solar panel, which is not part of the first prototype.

This is a field-validation device. It is not a certified fire alarm, and its
measurements must not be presented as a validated fire-detection system.

## 2. Agreed requirements

| ID | Requirement |
| --- | --- |
| R1 | PMS5003 particulate sensor and BME688 environmental/gas sensor. The BME688 is a complementary signal, never a smoke identifier. |
| R2 | LoRaWAN EU868 with OTAA, an operator-owned gateway and ChirpStack. |
| R3 | SX1262-class radio, configured so the radiated installation remains within the applicable EU868 EIRP and duty-cycle limits. The simulator starts from 14 dBm EIRP. |
| R4 | Removable 1-cell LiFePO4 battery, manually recharged between deployments. The node runs for three consecutive AIB days between charges. A future solar panel can be connected without redesigning the PCB. |
| R5 | In the AIB season the PMS5003 remains powered and the node evaluates a sample every 30 s. Outside the AIB season it evaluates every 5 min. |
| R6 | Outdoor enclosure, weather protected airflow for the particulate sensor, external antenna, serviceable battery and field programming connector. |
| R7 | Schematic, PCB, fabrication outputs, BOM and test procedure are created in KiCad and stored in this repository. |

## 3. Key design consequence

The PMS5003 needs a 30 s stabilisation period in the current simulator model.
It therefore cannot be duty-cycled every 30 s and still provide a 30 s sample.
During the AIB profile it stays powered continuously. Its measured current,
not an assumed value, is the dominant input to the battery-sizing test.

The BME688 can use a low-power profile outside the AIB season. Its gas output
is broad VOC information; it supports fusion and diagnostics, but does not
prove combustion.

## 4. Electrical architecture

```text
1-cell LiFePO4 battery <--> protected battery connector
        |-----------------------> battery voltage/current monitor -> MCU ADC
        |
        +--> regulated 3.3 V --> MCU, BME688, SX1262 radio module
        |
        +--> protected/switched boost 5 V --> PMS5003

future 6 V solar panel --> protected, reverse-current-blocked input -->
LiFePO4-compatible solar charger --> battery

MCU <I2C> BME688
MCU <UART> PMS5003
MCU <SPI + IRQ + reset/busy> SX1262 radio module --> 50 ohm feed --> external antenna
MCU <SWD + reset> sealed service connector
```

### 4.1 Controller and radio

The controller is an STM32L0-family MCU with RTC, I2C, UART, SPI, ADC,
watchdog and sufficient flash/RAM for the chosen LoRaWAN stack. The selected
package must expose SWD and reserve no sensor or radio interrupt line for
debug-only use. STM32L0 is selected for its low-power stop states, rather than
for compute performance.

The radio is an SX1262-based, SPI-controlled 868 MHz module with its RF
matching network contained in the module. The initial PCB uses a module rather
than a bare RF IC to remove RF matching from the first field-node risk. The
final part number must meet all of these criteria before it enters the BOM:

- 863--870 MHz operation, SPI host interface and a documented LoRaWAN-capable
  driver path;
- 3.3 V logic and supply compatibility;
- RF output configurable to the chosen legal EIRP after cable and antenna gain;
- documented footprint, keep-out and 50 ohm antenna-feed requirements;
- documented supply transient and sleep current.

The LoRaWAN credentials are unique per node, stored outside source control and
injected during secure provisioning. The firmware uses OTAA and emits an
application payload containing device revision, battery state, PM readings,
BME688 readings, alarm state and diagnostic flags.

### 4.2 Power path

The power subsystem contains four independently testable blocks:

1. Battery input and storage: a keyed removable-battery connector, a fuse,
   reverse-polarity protection, battery measurement and undervoltage
   protection. The selected LiFePO4 pack must include or be paired with its
   required cell-protection circuit.
2. Solar provision: an unpopulated, labelled locking connector footprint and
   protected input path to a 1-cell LiFePO4-compatible solar charger. The
   charger, input-voltage regulation and its component footprints are included
   in the PCB design but remain unpopulated on the first build unless a panel
   is later selected and its open-circuit voltage is verified.
3. Logic rail: a regulated 3.3 V rail with separate measurement and RF
   decoupling; the regulator's quiescent current is part of the energy budget.
4. PMS rail: a current-limited 5 V boost converter, load switch and bulk
   capacitance. The MCU can remove this rail outside the AIB profile and on
   low-battery protection.

The battery is not sized from catalogue claims. The implementation measures
the complete AIB-profile energy over at least 24 h, applies a three-day
between-charge energy calculation, then documents the selected usable capacity,
temperature derating and low-voltage cutoff. If solar is added, the panel and
charger are selected from the same measured load plus the site's worst-case
seasonal insolation assumption.

## 5. Sensing and firmware profiles

| Profile | PMS5003 | BME688 | Radio | Purpose |
| --- | --- | --- | --- | --- |
| AIB | continuously powered; evaluate every 30 s | configured profile, read every 30 s | periodic health uplink plus immediate anomaly uplink | early-warning operation |
| Off-season | 5 V rail off between scheduled measurements | low-power configuration; evaluate every 5 min | low-rate health uplink | conserve battery and track baseline |
| Low battery | PMS rail off | reduced environmental reading | health/fault uplink only | preserve recoverability |

An alarm requires configurable persistence and is evaluated locally. The
backend receives readings and alarm evidence; it makes no claim of confirmed
fire without a separately validated decision policy.

## 6. PCB, RF and serviceability

Use a four-layer board: signal / solid ground / power / signal. Keep the radio
module, its keep-out and the antenna connector at the board edge. The antenna
feed is a controlled 50 ohm route with no copper or traces below it as required
by the selected module. Keep the boost converter, PMS5003 power connector and
their high-current loops away from the radio and BME688.

Provide labelled test points for future panel input, battery, 3.3 V, 5 V, ground,
PMS UART, radio SPI interrupt and reset. Provide a keyed SWD connector and
documented battery and future-panel connectors. The board revision and unique device ID
are visible without opening the electronics compartment.

## 7. Enclosure and installation

The electronics enclosure is at least IP65 when closed. The PMS5003 uses a
separate intake/exhaust path, insect mesh and a rain labyrinth; water cannot
fall directly onto the sensor or PCB. The BME688 is exposed through a shaded,
ventilated section that avoids direct solar heating. The external antenna has
strain relief and is mechanically separate from the sensor airflow. The
enclosure reserves a sealed knockout and mounting area for a future panel
cable; the initial battery-only build keeps it closed.

The installation guide specifies mast clearance around the antenna, a shaded
sensor orientation, cable drip loops, manual battery-access procedure and a
hard, ventilated mounting surface. The solar-upgrade addendum specifies panel
orientation.

## 8. KiCad deliverables

The repository gains `hardware/battery-lorawan-node/` with:

- `.kicad_pro`, `.kicad_sch` and `.kicad_pcb`;
- custom symbols/footprints only when a verified upstream library is absent;
- a BOM with manufacturer part number, lifecycle status, source URL, unit cost
  date and designator;
- fabrication drawing, assembly drawing, pick-and-place and Gerber outputs;
- a power-budget worksheet based on measured data;
- a manufacturing and field-test checklist.

Every component parameter that affects the simulation is added to
`docs/data-sources.md` with its primary datasource. The simulator hardware
cost is updated only after real part prices and measured consumption exist.

## 9. Acceptance tests

The hardware is accepted only when all of the following have evidence:

1. ERC and DRC clean in KiCad; footprint, connector and polarity review done.
2. Each rail remains within tolerance under PMS start-up, LoRa transmit and
   simultaneous sensor activity; the 5 V rail does not reset the MCU or radio.
3. Measured 24-hour AIB and off-season energy profiles support the documented
   three-day autonomy calculation.
4. OTAA join, periodic uplink, anomaly uplink and recovery after gateway loss
   work with the target ChirpStack gateway.
5. RF transmit setting, antenna gain and cable loss have a documented EIRP
   calculation for the installed antenna.
6. The PMS airflow path passes a rain-splash and insect-ingress inspection;
   the enclosure has no trapped-water path.
7. A field run compares the PMS5003/BME688 readings with a reference method
   before changing any simulator sensitivity or false-alert assumptions.

## 10. Non-goals

- Certification, CE conformity assessment or a production-ready fire-alarm
  claim.
- A final battery capacity before energy measurements or a solar-panel choice
  before a solar upgrade is requested.
- A custom bare-SX1262 RF design in the first prototype.
- A claim that BME688 alone detects smoke or fire.

## 11. Sources

- `SIM-PMS5003-DS` and `SIM-BME688-DS` in `docs/data-sources.md`.
- `SIM-SX1262-DS` and `SIM-ETSI-EN300220` in `docs/data-sources.md`.
- STM32L0 low-power documentation: https://www.st.com/en/microcontrollers-microprocessors/stm32l0-series.html
- SX1262 product documentation: https://www.semtech.com/products/wireless-rf/lora-connect/sx1262
- BME688 datasheet: https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bme688-ds000.pdf
