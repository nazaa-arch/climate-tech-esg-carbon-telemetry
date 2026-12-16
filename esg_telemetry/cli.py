"""Command-line interface for Climate Tech Carbon & Supply-Chain ESG Telemetry."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path
from typing import Sequence

from .esg import ESGScorer, GreenFinanceReadiness
from .factors import list_emission_factors
from .sample_data import load_demo_dataset
from .telemetry import TelemetryPipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="esg-telemetry",
        description="Supply-chain carbon accounting and ESG telemetry CLI.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    analyze_p = subparsers.add_parser(
        "analyze", help="Run carbon telemetry analysis on a JSON/CSV file or built-in demo."
    )
    analyze_p.add_argument("--input", type=str, default="", help="Path to JSON or CSV telemetry file.")
    analyze_p.add_argument("--demo", action="store_true", help="Use built-in Indonesian climate-tech demo dataset.")
    analyze_p.add_argument("--format", choices=["text", "json"], default="text")

    score_p = subparsers.add_parser(
        "scorecard", help="Compute corporate ESG scorecard and green-finance readiness."
    )
    score_p.add_argument("--input", type=str, default="", help="Path to JSON or CSV telemetry file.")
    score_p.add_argument("--demo", action="store_true", help="Use built-in demo dataset.")
    score_p.add_argument("--format", choices=["text", "json"], default="text")

    export_p = subparsers.add_parser(
        "export-dashboard", help="Export full JSON payload for the Next.js dashboard."
    )
    export_p.add_argument("--input", type=str, default="", help="Optional JSON/CSV input file.")
    export_p.add_argument("--out", type=str, default="dashboard-data.json", help="Output JSON path.")

    subparsers.add_parser("factors", help="List built-in GHG emission factors.")
    return parser


def _load_report(input_path: str, use_demo: bool):
    facilities, suppliers, demo_events = load_demo_dataset()
    pipeline = TelemetryPipeline(facilities=facilities, suppliers=suppliers)
    if input_path and not use_demo:
        path = Path(input_path)
        if path.suffix.lower() == ".csv":
            report = pipeline.ingest_csv(path)
        else:
            report = pipeline.ingest_json(path)
    else:
        report = pipeline.ingest_events(demo_events)
    return facilities, suppliers, report


def _render_analyze_text(report) -> str:
    lines = [
        "=== Climate Tech Carbon Telemetry Summary ===",
        f"Events Processed : {report.event_count} (duplicates skipped: {report.duplicate_events_skipped})",
        f"Total Emissions  : {report.total_co2e_tonnes:.2f} tCO2e",
        f"  - Scope 1      : {report.scope_totals_tonnes.get('scope_1', 0.0):.2f} tCO2e",
        f"  - Scope 2      : {report.scope_totals_tonnes.get('scope_2', 0.0):.2f} tCO2e",
        f"  - Scope 3      : {report.scope_totals_tonnes.get('scope_3', 0.0):.2f} tCO2e",
        "",
        "Top Scope 3 Supplier Hotspots:",
    ]
    for hotspot in report.supplier_hotspots:
        sbti = "SBTi" if hotspot.verified_sbti else "Non-SBTi"
        lines.append(
            f"  - {hotspot.supplier_name} ({hotspot.tier}, {sbti}): "
            f"{hotspot.co2e_tonnes:.2f} tCO2e ({hotspot.share_pct:.1f}%)"
        )
    if report.anomalies:
        lines.append("")
        lines.append("Emission Anomaly Alerts:")
        for alert in report.anomalies:
            lines.append(
                f"  - [{alert.severity.upper()}] {alert.event_id} ({alert.activity_type}): "
                f"{alert.co2e_kg:.1f} kgCO2e (z={alert.z_score:.2f})"
            )
    return "\n".join(lines)


def _render_scorecard_text(scorecard, readiness) -> str:
    lines = [
        "=== ESG & Green Finance Scorecard ===",
        f"Overall ESG Score      : {scorecard.overall_score:.1f} / 100 (Rating: {scorecard.rating})",
        f"  - Environmental      : {scorecard.environmental_score:.1f}",
        f"  - Social             : {scorecard.social_score:.1f}",
        f"  - Governance         : {scorecard.governance_score:.1f}",
        f"Carbon Intensity       : {scorecard.carbon_intensity_kg_per_unit:.2f} kgCO2e / unit",
        f"Primary Telemetry Share: {scorecard.primary_data_share_pct:.1f}%",
        f"SBTi Supplier Coverage : {scorecard.sbti_supplier_coverage_pct:.1f}%",
        f"Green Finance Readiness: {readiness.readiness_score_pct:.1f}% "
        f"(Eligible: {'Yes' if readiness.eligible_for_green_loan else 'No'})",
        "",
        "Priority Decarbonization Actions:",
    ]
    for rec in scorecard.recommendations:
        lines.append(f"  * {rec}")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "factors":
        for factor in list_emission_factors():
            print(
                f"{factor.key:<30} {factor.kg_co2e_per_unit:>8.4f} kgCO2e/{factor.unit:<10} [{factor.category}]"
            )
        return 0

    if args.command == "analyze":
        _, _, report = _load_report(args.input, args.demo or not args.input)
        if args.format == "json":
            print(json.dumps(report.to_dict(), indent=2))
        else:
            print(_render_analyze_text(report))
        return 0

    if args.command == "scorecard":
        facilities, suppliers, report = _load_report(args.input, args.demo or not args.input)
        scorecard = ESGScorer.score(report, facilities, suppliers)
        readiness = GreenFinanceReadiness.evaluate(report, facilities, suppliers)
        if args.format == "json":
            payload = {
                "scorecard": asdict(scorecard),
                "green_finance_readiness": readiness.to_dict(),
            }
            print(json.dumps(payload, indent=2))
        else:
            print(_render_scorecard_text(scorecard, readiness))
        return 0

    if args.command == "export-dashboard":
        facilities, suppliers, report = _load_report(args.input, not args.input)
        scorecard = ESGScorer.score(report, facilities, suppliers)
        readiness = GreenFinanceReadiness.evaluate(report, facilities, suppliers)
        payload = {
            "report": report.to_dict(),
            "scorecard": asdict(scorecard),
            "green_finance_readiness": readiness.to_dict(),
        }
        out_path = Path(args.out)
        out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"Exported telemetry dashboard payload to {out_path}")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
