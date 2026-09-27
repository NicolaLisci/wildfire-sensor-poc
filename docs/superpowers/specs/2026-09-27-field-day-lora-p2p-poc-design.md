# Field-Day LoRa P2P Wildfire Sensor PoC — Design

Date: 2026-09-27
Status: approved architecture, implementation plan pending
Owner: Nicola Lisci

## 1. Purpose

Build a low-cost, supervised one-day field PoC for the wildfire early-warning
project. It validates the complete path from particulate and environmental
measurements to a live local display over a real EU868 LoRa link.

It is a field-validation device. It is not an unattended installation, a
certified fire alarm or a LoRaWAN validation.

## 2. Agreed requirements

| ID | Requirement |
| --- | --- |
| R1 | The field node reads a PMS5003 particulate sensor and a BME688 environmental/gas sensor. BME688 is a complementary signal, never a smoke identifier. |
| R2 | The node sends measurements and alarms every 30 s through direct LoRa peer-to-peer radio in EU868. It uses no LoRaWAN gateway, ChirpStack, OTAA or network server. |
| R3 | The node runs from a replaceable USB power bank or rechargeable battery for a supervised day. It has no solar panel, solar provision or multi-day autonomy target. |
| R4 | The first build uses two ready-made ESP32 + SX1262 development boards, sensor breakout/modules and commercial cables. It has no custom PCB. |
| R5 | The receiver is a second development board connected by USB to a Mac. It forwards received packets to the local dashboard or a serial log. |
| R6 | The node has a simple commercial enclosure with protected airflow sufficient for a supervised outdoor test. It does not claim permanent IP65 performance. |
| R7 | KiCad documents the wiring and enclosure interface for the PoC. A custom PCB, fabrication outputs and a production BOM are out of scope. |

## 3. System architecture

```text
field node, battery powered                         receiver, USB powered

PMS5003 --- UART ---+                           +--- USB serial ---> Mac/dashboard
                     |                           |
BME688 ---- I2C --- ESP32 + SX1262 -- LoRa P2P -- ESP32 + SX1262
                     |                           |
              power bank / battery          serial packet logger
```

The node reads both sensors, builds a versioned payload and transmits it at a
30-second cadence. The receiver records every packet with receive timestamp
and RSSI/SNR, then emits it through USB serial. The Mac maps packets to the
existing project dashboard or a simple local ingest process.

Both radios remain within the selected EU868 frequency-plan, EIRP and
duty-cycle constraints. The exact channel, spreading factor, bandwidth,
coding rate and transmit power are configuration values with cited sources;
they are not hard-coded in the design.

## 4. Components and interfaces

### 4.1 Node

- One ESP32 development board with integrated SX1262 868 MHz LoRa radio and
  antenna connector or documented supplied antenna.
- PMS5003 connected through the board's UART. Its 5 V rail is supplied from
  the external battery source as required by the selected module.
- BME688 breakout connected through I2C at the breakout's documented voltage
  and logic level.
- USB power bank or rechargeable battery selected after measuring the complete
  one-day profile. It is accessible for swap or recharge.
- Commercial enclosure, cable glands and a protected intake/exhaust path. The
  sensing path prevents direct rain contact during the attended test.

### 4.2 Receiver

- A second compatible ESP32 + SX1262 development board powered over USB.
- USB serial interface to the Mac. The receiver program never controls the
  node remotely; it only timestamps, validates and forwards packets.
- A known antenna position near the Mac, recorded in the field-test log.

Using ready-made boards removes custom RF matching, PCB fabrication and most
assembly risk. The final board, sensor-breakout and cable part numbers must be
documented from their primary datasheets before purchase or wiring.

## 5. Firmware and payload

The node wakes or runs according to the development board's practical power
behaviour, reads PMS5003 and BME688, and sends a compact payload every 30 s.
The payload has protocol version, sequence number, node uptime, battery
indicator when available, PM readings, BME688 readings and alarm/diagnostic
flags. A local alarm is a configurable rule; the PoC makes no confirmed-fire
claim.

The receiver checks protocol version and length, logs duplicates and gaps by
sequence number, and includes RSSI/SNR with the USB output. The Mac treats
missing or malformed packets as delivery failures rather than sensor values.

## 6. Cost boundary

The target is 75--110 EUR for the battery-powered node and 20--35 EUR for the
USB receiver, before delivery charges. These are planning estimates, not BOM
prices. The final cost record uses actual purchased part prices, dates and
source URLs.

Excluded: a LoRaWAN gateway, network server, solar subsystem, custom PCB,
long-duration battery, permanent weatherproof enclosure and installation
labour.

## 7. KiCad deliverables

The repository gains `hardware/field-day-lora-p2p-poc/` containing:

- a KiCad project and a wiring schematic for the node and receiver;
- connector pinout, voltage and logic-level annotations;
- enclosure cable/interface drawing;
- BOM of the selected off-the-shelf modules with manufacturer part numbers,
  source URLs, prices and dates;
- field-test checklist and packet format reference.

There is deliberately no custom `.kicad_pcb` requirement for this PoC. A
future permanent-node project starts with a separate specification and uses
the validated sensor, radio and power measurements here.

## 8. Acceptance tests

The PoC is accepted only when evidence exists for all of the following:

1. The wiring matches the selected board and sensor datasheets; correct supply
   voltages and logic levels are measured before firmware is connected.
2. A 30-second cadence produces valid PMS5003 and BME688 readings for a
   supervised continuous test.
3. The receiver logs sequence numbers, receive timestamp, RSSI and SNR; packet
   delivery ratio and consecutive-loss runs are reported for each field test.
4. The local dashboard or serial ingest displays received packets without
   treating missing data as a zero reading.
5. The node battery lasts for the documented test duration or is swapped under
   the documented procedure.
6. The selected radio configuration has a documented EU868 frequency, EIRP
   and duty-cycle rationale.
7. The enclosure keeps rain and insects away from the electronics during the
   attended test while preserving the PMS5003 intake/exhaust path.

## 9. Non-goals

- LoRaWAN join, gateway coverage, ChirpStack, OTAA or backhaul reliability.
- Multi-day autonomy, solar charging or unattended deployment.
- Custom PCB, RF layout, production enclosure or certification.
- Changing simulator sensitivity, false-alert or cost parameters before field
  measurements and purchase records exist.
- A claim that BME688 alone detects smoke or fire.

## 10. Sources

- `SIM-PMS5003-DS`, `SIM-BME688-DS`, `SIM-SX1262-DS` and
  `SIM-ETSI-EN300220` in `docs/data-sources.md`.
- SX1262 product documentation: https://www.semtech.com/products/wireless-rf/lora-connect/sx1262
- BME688 datasheet: https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bme688-ds000.pdf
