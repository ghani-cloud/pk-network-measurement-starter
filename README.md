# Pakistan Network Censorship & Throttling Measurement (Starter Pipeline)

An open-source prototype for automated network interference measurements across Pakistani ISPs and mobile carriers using [OONI Probe](https://ooni.org) and Python.

## Overview
This repository serves as the initial technical prototype for measuring DNS tampering, SNI/HTTP filtering, instant messaging blocks, and circumvention (Tor/Psiphon) disruptions across fixed-line and mobile networks in Pakistan.

## Repository Structure
- `run_measurement.sh` — Automates OONI Probe (`circumvention` and `im`) measurement batches and exports structured records from the local OONI SQLite database (`~/.ooniprobe/db/main.sqlite3`) into `./data/` (supports `--export-only`).
- `parse_ooni.py` — Parses exported `.json`/`.jsonl` records in `./data/`, extracts ASN and country metadata, and classifies connectivity/censorship signals (`OK`, `BLOCKED`, `INACCESSIBLE`).
- `data/` — Exported measurement logs collected across Pakistani Autonomous System Numbers (ASNs).

## Quick Start

1. **Install `ooniprobe-cli`** following the [official OONI Debian/Ubuntu guide](https://ooni.org/install/cli/ubuntu-debian) and complete one-time onboarding (`ooniprobe onboard`).
2. **Run a measurement batch** (or pass `--export-only` to export existing measurements from `~/.ooniprobe/db/main.sqlite3` without running a new scan):
   ```bash
   chmod +x run_measurement.sh
   ./run_measurement.sh
   # Or export existing local OONI results only:
   # ./run_measurement.sh --export-only
   ```
3. **Parse and summarize the results:**
   ```bash
   python3 parse_ooni.py
   ```

### Sample Output (`AS24499` / Telenor Pakistan)
```text
TIMESTAMP              CC   ASN        TEST                 STATUS                       TARGET
--------------------------------------------------------------------------------------------------------------
2026-12-01 08:37:02    PK   AS24499    psiphon              INACCESSIBLE (unknown_failure: psiphonfeat: not enabled) N/A
2026-12-01 08:37:03    PK   AS24499    tor                  INACCESSIBLE (anomaly)       N/A
2026-12-01 08:40:38    PK   AS24499    facebook_messenger   OK                           N/A
2026-12-01 08:40:41    PK   AS24499    telegram             BLOCKED (telegram_http,telegram_web) N/A
2026-12-01 08:41:43    PK   AS24499    whatsapp             OK                           N/A
2026-12-01 08:41:50    PK   AS24499    signal               BLOCKED (signal_backend)     N/A
--------------------------------------------------------------------------------------------------------------
Total: 6 | OK: 2 | BLOCKED: 2 | INACCESSIBLE: 2
```

## Planned Stage 2 Roadmap
- **Multi-ASN Probe Coverage:** Scheduled automated measurements across major Pakistani fixed-line (PTCL, StormFiber, Nayatel) and mobile (Jazz, Telenor, Zong, Ufone) networks.
- **Localized Test Lists:** Curated Pakistan-specific URL and circumvention endpoint lists to track regional news, civil society, and messaging disruptions.
- **OONI Explorer API Aggregation:** Automated historical comparison scripts to correlate local probe anomalies with nationwide OONI Explorer telemetry.

## License
- **Code:** MIT License (see [LICENSE](LICENSE))
- **Measurement Data:** Publicly contributed to OONI Explorer under CC0 / OONI Data Policy.
