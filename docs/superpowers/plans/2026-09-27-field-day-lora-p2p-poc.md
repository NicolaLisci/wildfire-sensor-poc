# Field-Day LoRa P2P Wildfire Sensor PoC Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build and document a supervised, one-day LoRa peer-to-peer field PoC that records PMS5003 and BME688 readings on a Mac.

**Architecture:** A battery-powered ESP32-S3/SX1262 development board sends a versioned compact JSON payload every 30 seconds to a second, USB-powered board. The receiver writes an NDJSON record containing the payload, its monotonic receive time and link metrics; a local Python program adds the Mac UTC receive timestamp, validates it, prints a live status line and appends accepted samples to CSV. KiCad documents module-level wiring only.

**Tech Stack:** PlatformIO, Arduino framework, RadioLib, PMS5003 UART protocol, BME68x Arduino library, Python 3.11, PySerial, pytest, KiCad 10.

**Spec:** `docs/superpowers/specs/2026-09-27-field-day-lora-p2p-poc-design.md`

## Global Constraints

- Use LoRa peer-to-peer in EU868; do not add LoRaWAN, OTAA, ChirpStack or a gateway.
- The node sends one reading packet every 30 seconds during an attended one-day test.
- Use two ready-made ESP32 + SX1262 development boards and off-the-shelf sensor modules; do not create a custom PCB.
- PMS5003 and BME688 remain separate signals; BME688 never identifies smoke by itself.
- The receiver emits monotonic receive time, RSSI, SNR, payload and a protocol version over USB serial; the Mac records the UTC receive timestamp.
- The Mac must distinguish malformed, duplicate and missing packets from sensor readings.
- Every priced or performance-relevant item has a primary source recorded in `docs/data-sources.md`; estimates remain `assumed` until purchased or measured.
- The simulator’s performance, sensitivity and cost configuration remain unchanged until field measurements and purchase records exist.

## Review Focus

- A serial line that is syntactically valid JSON but has a wrong protocol version must be rejected and reported, never entered in the CSV.
- A duplicate or out-of-order sequence number must be retained in the diagnostic log but excluded from accepted-sample counts.
- A sequence gap must increment lost-packet count by the exact missing count, including 32-bit sequence-number wraparound.
- A PMS5003 frame with invalid header, length or checksum must not create a radio payload; the diagnostic flag must explain why.
- Radio parameters that differ between node and receiver must make startup fail visibly before a field test starts.

---

## File Structure

| Path | Responsibility |
| --- | --- |
| `docs/data-sources.md` | Primary source IDs and price/provenance for the selected boards, modules, battery and enclosure. |
| `hardware/field-day-lora-p2p-poc/README.md` | Selected parts, pin map, assembly notes, EU868 configuration and field-test procedure. |
| `hardware/field-day-lora-p2p-poc/field-day-lora-p2p-poc.kicad_pro` | KiCad project for the module-level wiring documentation. |
| `hardware/field-day-lora-p2p-poc/field-day-lora-p2p-poc.kicad_sch` | Node and receiver wiring schematic using connector/module symbols. |
| `hardware/field-day-lora-p2p-poc/firmware/platformio.ini` | Reproducible build targets for node and receiver. |
| `hardware/field-day-lora-p2p-poc/firmware/include/protocol.h` | Shared fixed protocol constants and bounded JSON formatting helpers. |
| `hardware/field-day-lora-p2p-poc/firmware/src/node_main.cpp` | Sensor acquisition, validation, payload production and periodic transmit. |
| `hardware/field-day-lora-p2p-poc/firmware/src/receiver_main.cpp` | LoRa receive, payload forwarding and RSSI/SNR serial envelope. |
| `simulation/field_poc/protocol.py` | Python dataclasses and strict validation for the receiver serial envelope. |
| `scripts/field_poc_ingest.py` | USB serial reader, live terminal display and CSV append-only recorder. |
| `tests/test_field_poc_protocol.py` | Protocol, sequence and CSV-recording unit tests. |

### Task 1: Select and document compatible off-the-shelf hardware

**Files:**
- Create: `hardware/field-day-lora-p2p-poc/README.md`
- Modify: `docs/data-sources.md`

**Interfaces:**
- Consumes: the field-PoC specification and each candidate’s primary datasheet.
- Produces: `PINMAP_NODE`, `PINMAP_RECEIVER`, `LORA_CONFIG` and selected manufacturer part numbers used by Tasks 3 and 5.

- [ ] **Step 1: Write the selection checklist before choosing parts**

Add this table to the README and leave a row only when the cited document proves every required field:

```markdown
| Item | Required proof | Selected value |
| --- | --- | --- |
| Development board | ESP32-S3, SX1262, board pin map, USB serial, 3.3 V GPIO | |
| PMS5003 interface | 5 V supply, UART TX/RX voltage levels, connector pinout | |
| BME688 breakout | supply range, I2C address/pinout, library support | |
| Battery/power bank | 5 V output, realistic capacity, connector/cable | |
| Enclosure | module dimensions, cable-gland openings, attended outdoor use | |
```

- [ ] **Step 2: Verify the checklist is initially incomplete**

Run: `rg -n "\| \|$|Selected value \|$" hardware/field-day-lora-p2p-poc/README.md`

Expected: the empty selection cells are visible before research.

- [ ] **Step 3: Select two identical radio boards and the sensor modules from primary documentation**

Use `Heltec WiFi LoRa 32 (V3)` only if its actual board revision provides the documented SX1262 pin mapping and sufficient accessible UART/I2C GPIO. Record the exact board revision, board URL, radio pins, BME688 breakout, PMS5003 cable mapping, power arrangement and enclosure dimensions. Add a source ID and URL for every selected component to `docs/data-sources.md`; record all prices as `assumed` with date and seller URL until purchased.

- [ ] **Step 4: Verify source and pin-map completeness**

Run: `rg -n "PINMAP_NODE|PINMAP_RECEIVER|LORA_CONFIG|source_id|PMS5003|BME688" hardware/field-day-lora-p2p-poc/README.md docs/data-sources.md`

Expected: both boards, both sensors, power and enclosure have an exact source and every wiring pin is named.

- [ ] **Step 5: Commit**

```bash
git add hardware/field-day-lora-p2p-poc/README.md docs/data-sources.md
git commit -m "docs: select field-day PoC modules"
```

### Task 2: Define and test the receiver serial protocol

**Files:**
- Create: `simulation/field_poc/__init__.py`
- Create: `simulation/field_poc/protocol.py`
- Create: `tests/test_field_poc_protocol.py`

**Interfaces:**
- Produces: `parse_receiver_line(line: str, received_at: datetime) -> ReceivedPacket`, `SequenceTracker.observe(packet: ReceivedPacket) -> SequenceOutcome`, and `csv_row(packet: ReceivedPacket) -> dict[str, str]`.
- Consumes: receiver lines of the exact form `{"kind":"lora_rx","receiver_uptime_ms":123456,"rssi_dbm":-97.0,"snr_db":7.5,"payload":{...}}`.

- [ ] **Step 1: Write failing protocol tests**

```python
from datetime import UTC, datetime
from simulation.field_poc.protocol import ProtocolError, SequenceTracker, parse_receiver_line


def line(sequence: int, **payload):
    body = {"v": 1, "node_id": "field-01", "sequence": sequence,
            "uptime_s": 30, "pm1_ug_m3": 1.2, "pm25_ug_m3": 2.3,
            "pm10_ug_m3": 3.4, "temperature_c": 24.0,
            "humidity_rh": 55.0, "pressure_hpa": 1012.0,
            "gas_resistance_ohm": 12000.0, "alarm": False,
            "diagnostics": [], **payload}
    import json
    return json.dumps({"kind": "lora_rx", "receiver_uptime_ms": 30000,
                       "rssi_dbm": -97.0, "snr_db": 7.5, "payload": body})


def test_parse_valid_receiver_line():
    packet = parse_receiver_line(line(7), datetime(2026, 9, 27, 12, 0, tzinfo=UTC))
    assert packet.payload.sequence == 7
    assert packet.rssi_dbm == -97.0


def test_bad_version_and_missing_required_metric_are_rejected():
    import pytest
    with pytest.raises(ProtocolError, match="protocol version"):
        parse_receiver_line(line(7, v=2), datetime.now(UTC))
    with pytest.raises(ProtocolError, match="rssi_dbm"):
        parse_receiver_line(line(7).replace('"rssi_dbm": -97.0, ', ""), datetime.now(UTC))


def test_tracker_counts_gap_duplicate_and_wraparound():
    tracker = SequenceTracker()
    now = datetime.now(UTC)
    assert tracker.observe(parse_receiver_line(line(0xFFFFFFFE), now)).missing == 0
    assert tracker.observe(parse_receiver_line(line(1), now)).missing == 2
    assert tracker.observe(parse_receiver_line(line(1), now)).duplicate is True
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_field_poc_protocol.py -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'simulation.field_poc'`.

- [ ] **Step 3: Implement strict, dependency-free parsing and tracking**

Define frozen dataclasses `SensorPayload`, `ReceivedPacket` and `SequenceOutcome`. `parse_receiver_line` must call `json.loads`, require the envelope keys, reject non-finite numeric values, require `v == 1`, bound `node_id` to ASCII `[A-Za-z0-9_-]{1,32}`, bound diagnostics to at most eight strings, and store the supplied UTC `received_at`. `SequenceTracker` stores the last accepted sequence per node and computes unsigned 32-bit forward gaps with `(current - previous) & 0xFFFFFFFF`; a gap larger than `0x7FFFFFFF` is out of order, not missing traffic.

- [ ] **Step 4: Extend failing tests for CSV conversion and malformed JSON, then implement**

```python
def test_csv_row_is_flat_and_never_conflates_missing_with_zero():
    from simulation.field_poc.protocol import csv_row
    row = csv_row(parse_receiver_line(line(9, pm25_ug_m3=None, diagnostics=["pms_invalid"]), datetime.now(UTC)))
    assert row["pm25_ug_m3"] == ""
    assert row["diagnostics"] == "pms_invalid"


def test_malformed_json_is_rejected():
    import pytest
    with pytest.raises(ProtocolError, match="JSON"):
        parse_receiver_line("not-json", datetime.now(UTC))
```

Run: `.venv/bin/pytest tests/test_field_poc_protocol.py -v`

Expected before implementation: FAIL for the newly added cases; after implementation: PASS.

- [ ] **Step 5: Run the project test suite and commit**

```bash
make test
git add simulation/field_poc tests/test_field_poc_protocol.py
git commit -m "feat: validate field PoC radio packets"
```

### Task 3: Build the Mac serial ingest and evidence recorder

**Files:**
- Modify: `pyproject.toml`
- Create: `scripts/field_poc_ingest.py`
- Modify: `tests/test_field_poc_protocol.py`
- Modify: `hardware/field-day-lora-p2p-poc/README.md`

**Interfaces:**
- Consumes: newline-delimited receiver envelopes validated by `parse_receiver_line`.
- Produces: append-only UTF-8 CSV rows with `received_at`, sensor values, RSSI/SNR, sequence status and diagnostics; terminal lines with accepted, rejected, duplicate and missing totals.

- [ ] **Step 1: Write failing ingestion tests using in-memory lines and a temporary CSV**

```python
from io import StringIO
from scripts.field_poc_ingest import ingest_lines


def test_ingest_accepts_one_line_and_reports_gap(tmp_path):
    output = StringIO()
    stats = ingest_lines(StringIO(line(1) + "\n" + line(3) + "\n"), tmp_path / "field.csv", output)
    assert stats.accepted == 2 and stats.missing == 1
    assert "missing=1" in output.getvalue()
    assert (tmp_path / "field.csv").read_text().count("field-01") == 2


def test_ingest_reports_rejected_line_without_writing_a_sample(tmp_path):
    output = StringIO()
    stats = ingest_lines(StringIO("broken\n"), tmp_path / "field.csv", output)
    assert stats.rejected == 1 and not (tmp_path / "field.csv").exists()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_field_poc_protocol.py -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'scripts.field_poc_ingest'`.

- [ ] **Step 3: Implement the reader and CLI without introducing a dashboard dependency**

Add `pyserial>=3.5` to the project dependencies. Implement `ingest_lines(lines: TextIO, csv_path: Path, output: TextIO) -> IngestStats`; call `parse_receiver_line(raw_line, datetime.now(UTC))`; create the CSV lazily only after an accepted packet; write its header once; flush after every accepted row; print rejected parse errors to stderr; and print one concise status line per accepted packet. Implement CLI arguments `--port`, `--baud` (default `115200`) and `--csv`, opening `serial.Serial(port, baudrate=baud, timeout=1)` only in `main()`.

- [ ] **Step 4: Run unit tests and a no-hardware CLI check**

Run: `.venv/bin/pytest tests/test_field_poc_protocol.py -v && .venv/bin/python scripts/field_poc_ingest.py --help`

Expected: all tests PASS; help lists `--port`, `--baud` and `--csv` without trying to open serial hardware.

- [ ] **Step 5: Add field-day commands and commit**

Add these exact commands to the README after substituting the discovered macOS serial path:

```bash
make install
.venv/bin/python scripts/field_poc_ingest.py \
  --port /dev/cu.usbmodemRECEIVER \
  --csv simulation/results/field-day-YYYY-MM-DD.csv
```

```bash
git add pyproject.toml scripts/field_poc_ingest.py tests/test_field_poc_protocol.py hardware/field-day-lora-p2p-poc/README.md
git commit -m "feat: record field PoC serial data"
```

### Task 4: Implement and compile node and receiver firmware

**Files:**
- Create: `hardware/field-day-lora-p2p-poc/firmware/platformio.ini`
- Create: `hardware/field-day-lora-p2p-poc/firmware/include/protocol.h`
- Create: `hardware/field-day-lora-p2p-poc/firmware/src/node_main.cpp`
- Create: `hardware/field-day-lora-p2p-poc/firmware/src/receiver_main.cpp`
- Modify: `hardware/field-day-lora-p2p-poc/README.md`

**Interfaces:**
- Consumes: the Task 1 pin map and constants `LORA_FREQUENCY_MHZ`, `LORA_BANDWIDTH_KHZ`, `LORA_SPREADING_FACTOR`, `LORA_CODING_RATE`, `LORA_TX_DBM`, `LORA_SYNC_WORD`.
- Produces: node payload JSON exactly accepted by Task 2; receiver serial envelope exactly consumed by Task 3.

- [ ] **Step 1: Add a compile target and make it fail before sources exist**

Create `platformio.ini` with two environments sharing `platform = espressif32`, `board = heltec_wifi_lora_32_V3`, `framework = arduino`, `monitor_speed = 115200`, and explicit library versions for `jgromes/RadioLib` and the selected BME68x library. Use build flags `-D ROLE_NODE` and `-D ROLE_RECEIVER` to compile each entry point separately.

Run: `cd hardware/field-day-lora-p2p-poc/firmware && pio run -e node`

Expected: FAIL because the node source and selected pin-map constants do not exist.

- [ ] **Step 2: Implement the shared payload contract and node loop**

In `protocol.h`, define `constexpr uint8_t PROTOCOL_VERSION = 1`, a fixed node ID, the exact LoRa configuration from Task 1 and `format_payload(...)` that never emits NaN/Infinity or a payload longer than 220 bytes. In `node_main.cpp`, initialise the selected radio and sensors, wait for PMS5003 frame header `0x42 0x4D`, require 32-byte frame length and checksum, read BME688 only when its data-ready condition succeeds, append named diagnostic flags on failure, and transmit once when `millis() - last_send_ms >= 30000`.

- [ ] **Step 3: Implement the receiver loop and make the serial envelope observable**

In `receiver_main.cpp`, initialise the radio with the same constants, use receive mode with CRC enabled, parse received bytes as bounded UTF-8 JSON, and print exactly one `lora_rx` NDJSON envelope containing `receiver_uptime_ms`, `rssi_dbm`, `snr_db` and raw payload. The Mac ingest process owns the UTC receive timestamp. Print radio CRC/timeout failures as `lora_error` diagnostic lines, never as `lora_rx`.

- [ ] **Step 4: Compile both roles and verify incompatible settings fail clearly**

Run: `cd hardware/field-day-lora-p2p-poc/firmware && pio run -e node && pio run -e receiver`

Expected: both environments compile successfully.

Temporarily change only receiver `LORA_SYNC_WORD`, run the receiver’s startup self-check command, and verify it prints the differing configuration tuple before restoring the shared constant. This verifies a technician can spot an incompatible pairing before field deployment.

- [ ] **Step 5: Flash and perform the bench radio smoke test**

Run the documented `pio run --target upload` command for each USB device. Place the boards 1–2 m apart, capture ten node transmissions, and use `field_poc_ingest.py` to verify ten accepted CSV rows with RSSI and SNR. Record board revisions, firmware git SHA and serial-device paths in the field log.

- [ ] **Step 6: Commit**

```bash
git add hardware/field-day-lora-p2p-poc/firmware hardware/field-day-lora-p2p-poc/README.md
git commit -m "feat: add field-day LoRa firmware"
```

### Task 5: Create and check the KiCad wiring documentation

**Files:**
- Create: `hardware/field-day-lora-p2p-poc/field-day-lora-p2p-poc.kicad_pro`
- Create: `hardware/field-day-lora-p2p-poc/field-day-lora-p2p-poc.kicad_sch`
- Create: `hardware/field-day-lora-p2p-poc/field-day-lora-p2p-poc-field-test.md`
- Modify: `hardware/field-day-lora-p2p-poc/README.md`

**Interfaces:**
- Consumes: Task 1 module pin maps and Task 4 firmware pin constants.
- Produces: a KiCad schematic whose labelled nets exactly match firmware configuration and a repeatable field-day checklist.

- [ ] **Step 1: Create a failing electrical-rule baseline**

Create the KiCad project and schematic with unconnected module interfaces, then run:

```bash
kicad-cli sch erc hardware/field-day-lora-p2p-poc/field-day-lora-p2p-poc.kicad_sch --exit-code-violations
```

Expected: FAIL, showing the deliberately unconnected module-interface pins.

- [ ] **Step 2: Draw module-level node and receiver sheets**

Add one sheet for the node and one for the receiver. Use connector/module blocks for the selected development board, PMS5003, BME688 breakout, USB/battery source and receiver USB link. Label every net with the Task 1 names, including `PMS_TX`, `PMS_RX`, `I2C_SDA`, `I2C_SCL`, `5V`, `3V3`, `GND`, radio antenna and the selected radio control pins. Mark intentional no-connect pins explicitly. Include a prominent note: `POC wiring documentation only — no custom PCB`.

- [ ] **Step 3: Run ERC and cross-check firmware constants**

Run:

```bash
kicad-cli sch erc hardware/field-day-lora-p2p-poc/field-day-lora-p2p-poc.kicad_sch --exit-code-violations
rg -n "PMS_|I2C_|LORA_|PROTOCOL_VERSION" hardware/field-day-lora-p2p-poc/firmware hardware/field-day-lora-p2p-poc/README.md
```

Expected: ERC PASS; every schematic net used by firmware appears with the same name in the README pin map.

- [ ] **Step 4: Write a field-test checklist with explicit evidence fields**

Create sections for: visual cable/polarity check; measured 5 V and 3.3 V rails; initial ten-packet bench run; receiver serial-port path; radio settings; start/end battery state; node and receiver placement; weather; packet total/accepted/rejected/duplicate/missing; RSSI/SNR summary; sensor diagnostics; data-file path; firmware git SHA; and operator sign-off. Require CSV and serial log preservation under `simulation/results/` without committing measurement data by default.

- [ ] **Step 5: Commit**

```bash
git add hardware/field-day-lora-p2p-poc
git commit -m "docs: add field-day PoC wiring and checklist"
```

### Task 6: Run the end-to-end supervised field rehearsal

**Files:**
- Modify: `hardware/field-day-lora-p2p-poc/field-day-lora-p2p-poc-field-test.md`
- Create: `simulation/results/field-day-YYYY-MM-DD.csv` (git-ignored evidence, not committed)
- Create: `simulation/results/field-day-YYYY-MM-DD.serial.log` (git-ignored evidence, not committed)

**Interfaces:**
- Consumes: flashed hardware, Task 3 ingestor and Task 5 checklist.
- Produces: repeatable field evidence and an explicit pass/fail record for every acceptance criterion in the spec.

- [ ] **Step 1: Verify all automated checks before connecting hardware**

Run:

```bash
make test
cd ui && npm test -- --run
cd ../hardware/field-day-lora-p2p-poc/firmware && pio run -e node && pio run -e receiver
kicad-cli sch erc ../field-day-lora-p2p-poc.kicad_sch --exit-code-violations
```

Expected: every command passes before a field run begins.

- [ ] **Step 2: Start the receiver recorder and capture a baseline**

Run:

```bash
.venv/bin/python scripts/field_poc_ingest.py \
  --port /dev/cu.usbmodemRECEIVER \
  --csv simulation/results/field-day-YYYY-MM-DD.csv \
  | tee simulation/results/field-day-YYYY-MM-DD.serial.log
```

Expected: one live line per accepted packet containing node ID, sequence, RSSI, SNR, accepted, duplicate, rejected and missing counts.

- [ ] **Step 3: Complete the one-day attended run**

Keep the PMS5003 powered continuously for its documented stabilisation interval before treating values as evidence. Perform and record a near-range baseline, at least three progressively longer line-of-sight positions, and one obstructed position only if safe. Record the start/end battery state and every physical move in the checklist; do not create smoke or fire as a test stimulus.

- [ ] **Step 4: Evaluate acceptance evidence and commit only the checklist result**

Calculate delivery ratio as `accepted / (accepted + missing)` per position, report the longest consecutive missing run, and record sensor diagnostic counts. Mark each spec acceptance criterion pass/fail/blocked with a link to the uncommitted evidence files. Do not change simulator parameters or costs from this field run.

```bash
git add hardware/field-day-lora-p2p-poc/field-day-lora-p2p-poc-field-test.md
git commit -m "docs: record field-day PoC rehearsal"
```

## Self-Review

1. **Spec coverage:** R1 is Tasks 1, 4 and 6; R2 is Tasks 2 and 4; R3 is Tasks 1 and 6; R4 is Tasks 1 and 4; R5 is Tasks 2–4; R6 is Tasks 1 and 5; R7 is Task 5. Non-goals are preserved by the global constraints and Tasks 5–6.
2. **Placeholder scan:** no TODO/TBD markers, unspecified interfaces or generic test steps remain; board selection is an explicit evidence-gated deliverable because no part number has yet been purchased.
3. **Type consistency:** firmware emits v1 `lora_rx` envelope; `parse_receiver_line` consumes it; `ingest_lines` consumes only parsed packets and makes CSV rows.
4. **Review focus:** wrong versions/missing metrics are Task 2; duplicates, gaps and wraparound are Task 2; malformed PMS frames and mismatched radio configuration are Task 4.
