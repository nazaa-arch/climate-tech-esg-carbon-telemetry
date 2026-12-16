"""Supply-chain telemetry ingestion, aggregation, hotspot ranking, and anomaly detection."""

from __future__ import annotations

import csv
import json
import statistics
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .calculator import CarbonCalculator
from .models import EmissionRecord, Facility, Scope, Supplier, TelemetryEvent


@dataclass(frozen=True)
class SupplierHotspot:
    """Ranked Scope 3 supplier emission contribution."""

    supplier_id: str
    supplier_name: str
    tier: str
    country: str
    co2e_tonnes: float
    share_pct: float
    verified_sbti: bool
    primary_data_ratio: float


@dataclass(frozen=True)
class AnomalyAlert:
    """Telemetry emission spike detected against rolling historical baseline."""

    event_id: str
    timestamp: str
    activity_type: str
    co2e_kg: float
    baseline_mean_kg: float
    z_score: float
    severity: str
    facility_id: str | None = None
    supplier_id: str | None = None


@dataclass(frozen=True)
class TelemetryReport:
    """Complete aggregated telemetry summary."""

    event_count: int
    duplicate_events_skipped: int
    total_co2e_tonnes: float
    scope_totals_tonnes: dict[str, float]
    monthly_series: list[dict[str, Any]]
    facility_breakdown: list[dict[str, Any]]
    supplier_hotspots: list[SupplierHotspot]
    anomalies: list[AnomalyAlert]
    records: list[EmissionRecord]

    def to_dict(self) -> dict[str, Any]:
        """Serialize report into JSON-compatible dictionary."""
        return {
            "event_count": self.event_count,
            "duplicate_events_skipped": self.duplicate_events_skipped,
            "total_co2e_tonnes": self.total_co2e_tonnes,
            "scope_totals_tonnes": self.scope_totals_tonnes,
            "monthly_series": self.monthly_series,
            "facility_breakdown": self.facility_breakdown,
            "supplier_hotspots": [asdict(h) for h in self.supplier_hotspots],
            "anomalies": [asdict(a) for a in self.anomalies],
            "records": [
                {
                    "event_id": r.event_id,
                    "timestamp": r.timestamp,
                    "month": r.month,
                    "scope": r.scope.value,
                    "activity_type": r.activity_type,
                    "co2e_kg": r.co2e_kg,
                    "co2e_tonnes": round(r.co2e_tonnes, 6),
                    "emission_factor_used": r.emission_factor_used,
                    "methodology": r.methodology,
                    "data_quality_score": r.data_quality_score,
                    "facility_id": r.facility_id,
                    "supplier_id": r.supplier_id,
                    "notes": r.notes,
                }
                for r in self.records
            ],
        }


class TelemetryPipeline:
    """Ingests supply-chain telemetry and produces aggregated GHG insights."""

    def __init__(
        self,
        facilities: dict[str, Facility] | None = None,
        suppliers: dict[str, Supplier] | None = None,
        anomaly_z_threshold: float = 2.0,
    ) -> None:
        self.facilities = facilities or {}
        self.suppliers = suppliers or {}
        self.anomaly_z_threshold = anomaly_z_threshold
        self.calculator = CarbonCalculator(facilities=self.facilities)

    def ingest_events(self, events: list[TelemetryEvent]) -> TelemetryReport:
        """Process in-memory TelemetryEvents with deduplication and analytics."""
        seen_ids: set[str] = set()
        unique_events: list[TelemetryEvent] = []
        duplicates = 0

        for event in events:
            if event.event_id in seen_ids:
                duplicates += 1
                continue
            seen_ids.add(event.event_id)
            unique_events.append(event)

        records = self.calculator.calculate_batch(unique_events)
        scope_totals_kg = {
            Scope.SCOPE_1.value: 0.0,
            Scope.SCOPE_2.value: 0.0,
            Scope.SCOPE_3.value: 0.0,
        }
        monthly_buckets: dict[str, dict[str, float]] = {}
        facility_buckets: dict[str, dict[str, float]] = {}
        supplier_buckets: dict[str, float] = {}

        for record in records:
            scope_key = record.scope.value
            scope_totals_kg[scope_key] += record.co2e_kg

            month_bucket = monthly_buckets.setdefault(
                record.month,
                {"scope_1": 0.0, "scope_2": 0.0, "scope_3": 0.0, "total": 0.0},
            )
            month_bucket[scope_key] += record.co2e_tonnes
            month_bucket["total"] += record.co2e_tonnes

            if record.facility_id:
                fac_bucket = facility_buckets.setdefault(
                    record.facility_id,
                    {"scope_1": 0.0, "scope_2": 0.0, "scope_3": 0.0, "total": 0.0},
                )
                fac_bucket[scope_key] += record.co2e_tonnes
                fac_bucket["total"] += record.co2e_tonnes

            if record.supplier_id:
                supplier_buckets[record.supplier_id] = (
                    supplier_buckets.get(record.supplier_id, 0.0) + record.co2e_tonnes
                )

        scope_totals_tonnes = {k: round(v / 1000.0, 4) for k, v in scope_totals_kg.items()}
        total_co2e_tonnes = round(sum(scope_totals_tonnes.values()), 4)

        monthly_series = [
            {
                "month": month,
                "scope_1_tonnes": round(vals["scope_1"], 4),
                "scope_2_tonnes": round(vals["scope_2"], 4),
                "scope_3_tonnes": round(vals["scope_3"], 4),
                "total_tonnes": round(vals["total"], 4),
            }
            for month, vals in sorted(monthly_buckets.items())
        ]

        facility_breakdown = []
        for fac_id, vals in sorted(
            facility_buckets.items(), key=lambda item: item[1]["total"], reverse=True
        ):
            facility = self.facilities.get(fac_id)
            facility_breakdown.append(
                {
                    "facility_id": fac_id,
                    "facility_name": facility.name if facility else fac_id,
                    "region": facility.region if facility else "Unknown",
                    "renewable_share_pct": facility.renewable_share_pct if facility else 0.0,
                    "scope_1_tonnes": round(vals["scope_1"], 4),
                    "scope_2_tonnes": round(vals["scope_2"], 4),
                    "scope_3_tonnes": round(vals["scope_3"], 4),
                    "total_tonnes": round(vals["total"], 4),
                }
            )

        hotspots = self._rank_supplier_hotspots(supplier_buckets)
        anomalies = self._detect_anomalies(records)

        return TelemetryReport(
            event_count=len(unique_events),
            duplicate_events_skipped=duplicates,
            total_co2e_tonnes=total_co2e_tonnes,
            scope_totals_tonnes=scope_totals_tonnes,
            monthly_series=monthly_series,
            facility_breakdown=facility_breakdown,
            supplier_hotspots=hotspots,
            anomalies=anomalies,
            records=records,
        )

    def ingest_json(self, path: str | Path) -> TelemetryReport:
        """Load telemetry events from a JSON array or object with an 'events' list."""
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        event_dicts = raw["events"] if isinstance(raw, dict) else raw
        events = [self._dict_to_event(item) for item in event_dicts]
        return self.ingest_events(events)

    def ingest_csv(self, path: str | Path) -> TelemetryReport:
        """Load telemetry events from a CSV file."""
        events: list[TelemetryEvent] = []
        with Path(path).open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                events.append(self._dict_to_event(row))
        return self.ingest_events(events)

    def _rank_supplier_hotspots(self, supplier_buckets: dict[str, float]) -> list[SupplierHotspot]:
        total_supplier_tonnes = sum(supplier_buckets.values())
        hotspots: list[SupplierHotspot] = []
        for sup_id, tonnes in sorted(
            supplier_buckets.items(), key=lambda item: item[1], reverse=True
        ):
            supplier = self.suppliers.get(sup_id)
            share = (tonnes / total_supplier_tonnes * 100.0) if total_supplier_tonnes > 0.0 else 0.0
            hotspots.append(
                SupplierHotspot(
                    supplier_id=sup_id,
                    supplier_name=supplier.name if supplier else sup_id,
                    tier=supplier.tier.value if supplier else "unknown",
                    country=supplier.country if supplier else "Unknown",
                    co2e_tonnes=round(tonnes, 4),
                    share_pct=round(share, 2),
                    verified_sbti=supplier.verified_sbti if supplier else False,
                    primary_data_ratio=supplier.primary_data_ratio if supplier else 0.0,
                )
            )
        return hotspots

    def _detect_anomalies(self, records: list[EmissionRecord]) -> list[AnomalyAlert]:
        """Flag outlier emissions per activity_type using z-score against baseline."""
        by_activity: dict[str, list[EmissionRecord]] = {}
        for record in records:
            by_activity.setdefault(record.activity_type, []).append(record)

        alerts: list[AnomalyAlert] = []
        for activity, group in by_activity.items():
            if len(group) < 3:
                continue
            values = [r.co2e_kg for r in group]
            mean_val = statistics.mean(values)
            stdev_val = statistics.pstdev(values)
            if stdev_val <= 1e-9:
                continue
            for record in group:
                z = (record.co2e_kg - mean_val) / stdev_val
                if z >= self.anomaly_z_threshold:
                    severity = "high" if z >= (self.anomaly_z_threshold + 0.75) else "medium"
                    alerts.append(
                        AnomalyAlert(
                            event_id=record.event_id,
                            timestamp=record.timestamp,
                            activity_type=activity,
                            co2e_kg=round(record.co2e_kg, 2),
                            baseline_mean_kg=round(mean_val, 2),
                            z_score=round(z, 2),
                            severity=severity,
                            facility_id=record.facility_id,
                            supplier_id=record.supplier_id,
                        )
                    )
        alerts.sort(key=lambda item: item.z_score, reverse=True)
        return alerts

    @staticmethod
    def _dict_to_event(item: dict[str, Any]) -> TelemetryEvent:
        override_raw = item.get("emission_factor_override")
        override = (
            float(override_raw)
            if override_raw not in (None, "", "null", "None")
            else None
        )
        return TelemetryEvent(
            event_id=str(item["event_id"]),
            timestamp=str(item["timestamp"]),
            scope=Scope(str(item["scope"]).strip().lower()),
            activity_type=str(item["activity_type"]).strip().lower(),
            quantity=float(item.get("quantity", 0.0) or 0.0),
            unit=str(item.get("unit", "unit")).strip(),
            facility_id=str(item["facility_id"]).strip() if item.get("facility_id") else None,
            supplier_id=str(item["supplier_id"]).strip() if item.get("supplier_id") else None,
            distance_km=float(item.get("distance_km", 0.0) or 0.0),
            weight_tonnes=float(item.get("weight_tonnes", 0.0) or 0.0),
            emission_factor_override=override,
            data_quality_score=int(item.get("data_quality_score", 3) or 3),
        )
