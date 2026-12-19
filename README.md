# Climate Tech Carbon & Supply-Chain ESG Telemetry

[![CI](https://github.com/nazaa-arch/climate-tech-esg-carbon-telemetry/actions/workflows/ci.yml/badge.svg)](https://github.com/nazaa-arch/climate-tech-esg-carbon-telemetry/actions/workflows/ci.yml) ![Update](https://img.shields.io/badge/label-update%20%7C%202026--12--19-2ea44f) ![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

A Python + Next.js climate-tech telemetry starter repository for tracking **Scope 1, Scope 2, and Scope 3 supply-chain carbon emissions**, ranking supplier decarbonization hotspots, detecting telemetry spikes, and evaluating **green-finance readiness** across industrial and cold-chain operations in Indonesia and ASEAN.

## Purpose

As sustainable financing and climate-tech ecosystems expand across Indonesia, operators and institutional green investors need auditable, granular telemetry connecting facility energy meters, logistics fleets, and Tier 1–3 supplier activity directly to GHG Protocol accounting and ESG scoring.

This repository provides:
- A **zero-dependency Python core engine** (`esg_telemetry`) built strictly on the Python standard library.
- A **TypeScript + Next.js App Router dashboard** (`src/`) mirroring the carbon accounting engine with interactive PPA & EV fleet decarbonization scenario sliders.

## Key Features

- **GHG Protocol Scope 1, 2 & 3 Accounting**: Supports stationary combustion (`natural_gas`, `diesel_genset`), cold-chain fugitive refrigerants, regional grid electricity (`ID-JAVA-BALI`, `ID-SUMATRA`, `ID-KALIMANTAN`, `SG`) with market-based renewable PPA blending, upstream freight (`sea_freight`, `rail_freight`, `truck_diesel`, `truck_ev`, `air_freight`), and purchased materials.
- **Telemetry Ingestion & Deduplication**: Ingests JSON or CSV telemetry feeds with automatic `event_id` deduplication and unit conversion (`MWh` -> `kWh`, `tonne` -> `kg`, `distance_km * weight_tonnes` -> `tonne_km`).
- **Scope 3 Supplier Hotspot Ranking**: Pareto contribution ranking across Tier 1–3 suppliers with SBTi verification and primary-data ratio tracking.
- **Z-Score Anomaly Detection**: Flags unexpected fuel, refrigerant, or logistics emission spikes against rolling activity baselines.
- **ESG Scorecard & Green Finance Readiness**: Computes weighted Environmental, Social, and Governance scores (`AAA`–`CCC`), carbon intensity (`kgCO2e/unit`), and green-loan readiness checks.
- **Interactive Next.js Dashboard**: Filter by facility, simulate additional rooftop solar PPA or diesel-to-EV fleet shifts in real time, and inspect responsive, keyboard-accessible hotspot and monthly trajectory tables.

## Architecture

```text
climate-tech-esg-carbon-telemetry/
├── esg_telemetry/              # Zero-dependency Python stdlib engine
│   ├── __init__.py
│   ├── __main__.py             # Enables `python -m esg_telemetry`
│   ├── models.py               # Facility, Supplier, TelemetryEvent, ESGScorecard
│   ├── factors.py              # GHG Protocol / DEFRA / Indonesia grid factors
│   ├── calculator.py           # Scope 1, 2 (PPA blend), & Scope 3 calculations
│   ├── telemetry.py            # CSV/JSON ingestion, hotspots, anomaly detection
│   ├── esg.py                  # ESG scoring & green-finance readiness engine
│   ├── sample_data.py          # Built-in Indonesian & ASEAN cold-chain demo data
│   └── cli.py                  # CLI entrypoint (`analyze`, `scorecard`, `export-dashboard`, `factors`)
├── src/                        # Next.js 15 + TypeScript App Router UI
│   ├── app/
│   │   ├── globals.css
│   │   ├── layout.tsx
│   │   └── page.tsx
│   ├── components/
│   │   └── TelemetryDashboard.tsx
│   └── lib/
│       ├── esg.ts              # TypeScript carbon & ESG telemetry engine
│       └── sampleTelemetry.ts  # Demo facilities, suppliers, and events
├── tests/                      # Python unittest suite
│   ├── test_calculator.py
│   ├── test_cli.py
│   ├── test_esg.py
│   └── test_telemetry.py
├── package.json
├── pyproject.toml
├── tsconfig.json
├── next.config.ts
├── .gitignore
└── LICENSE
```

## Installation & Usage

### 1. Python Telemetry Engine & CLI (Zero External Dependencies)

Requires Python 3.10+. No `pip install` is required.

```bash
# Run built-in demo telemetry analysis
python -m esg_telemetry analyze --demo

# Generate ESG scorecard & green-finance readiness report
python -m esg_telemetry scorecard --demo

# List built-in emission factors
python -m esg_telemetry factors

# Analyze a custom JSON or CSV telemetry file as JSON
python -m esg_telemetry analyze --input path/to/events.csv --format json

# Export dashboard payload for Next.js consumption
python -m esg_telemetry export-dashboard --out public/dashboard-data.json
```

### 2. Run Python Unit Tests

```bash
python -m unittest discover -s tests -v
```

### 3. Next.js Telemetry Dashboard

```bash
npm install
npm run dev
```

Then open [http://localhost:3000](http://localhost:3000) to explore facility filtering, live PPA & EV freight decarbonization sliders, supplier hotspot rankings, and anomaly alerts.

## License

MIT License — Copyright (c) 2026 Muhammad Naza Firmansyah. See [LICENSE](LICENSE).
