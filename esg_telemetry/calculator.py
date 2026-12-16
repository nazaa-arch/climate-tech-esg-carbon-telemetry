"""GHG Protocol Scope 1, 2, and 3 emissions calculator."""

from __future__ import annotations

from .factors import get_emission_factor
from .models import EmissionRecord, Facility, Scope, TelemetryEvent

FREIGHT_ACTIVITIES = {
    "sea_freight",
    "rail_freight",
    "truck_diesel",
    "truck_ev",
    "air_freight",
}


class CarbonCalculator:
    """Computes CO2e emissions for operational and supply-chain telemetry events."""

    def __init__(self, facilities: dict[str, Facility] | None = None) -> None:
        self.facilities = facilities or {}

    def calculate_event(self, event: TelemetryEvent) -> EmissionRecord:
        """Compute an EmissionRecord for a single TelemetryEvent."""
        facility = self.facilities.get(event.facility_id) if event.facility_id else None
        grid_region = facility.grid_region if facility else "ID-JAVA-BALI"
        activity = event.activity_type.strip().lower()

        if event.emission_factor_override is not None:
            factor_value = event.emission_factor_override
            activity_amount = self._resolve_activity_amount(event, activity)
            methodology = "custom-supplier-primary-factor"
            notes = f"Override factor applied ({factor_value} kgCO2e/{event.unit})"
        else:
            factor = get_emission_factor(activity, grid_region=grid_region)
            factor_value = factor.kg_co2e_per_unit
            activity_amount = self._resolve_activity_amount(event, activity)
            methodology = factor.source
            notes = factor.category

        # Market-based Scope 2 adjustment when facility holds renewable PPA share
        if event.scope == Scope.SCOPE_2 and activity == "grid_electricity" and facility is not None:
            renewable_ratio = facility.renewable_share_pct / 100.0
            ppa_factor = get_emission_factor("renewable_ppa").kg_co2e_per_unit
            blended_factor = (factor_value * (1.0 - renewable_ratio)) + (ppa_factor * renewable_ratio)
            co2e_kg = activity_amount * blended_factor
            effective_factor = blended_factor
            notes = (
                f"{notes} | Market-based blend ({facility.renewable_share_pct:.1f}% renewable PPA)"
            )
        else:
            effective_factor = factor_value
            co2e_kg = activity_amount * effective_factor

        return EmissionRecord(
            event_id=event.event_id,
            timestamp=event.timestamp,
            month=event.month_key,
            scope=event.scope,
            activity_type=activity,
            co2e_kg=round(co2e_kg, 4),
            emission_factor_used=round(effective_factor, 6),
            methodology=methodology,
            data_quality_score=event.data_quality_score,
            facility_id=event.facility_id,
            supplier_id=event.supplier_id,
            notes=notes,
        )

    def calculate_batch(self, events: list[TelemetryEvent]) -> list[EmissionRecord]:
        """Compute EmissionRecords for a sequence of TelemetryEvents."""
        return [self.calculate_event(event) for event in events]

    @staticmethod
    def _resolve_activity_amount(event: TelemetryEvent, activity: str) -> float:
        """Resolve physical activity magnitude, supporting tonne-km calculation for freight."""
        unit = event.unit.strip().lower()
        if activity in FREIGHT_ACTIVITIES:
            if unit in {"tonne_km", "tkm", "tonne-km"}:
                return event.quantity
            if event.distance_km > 0.0 and event.weight_tonnes > 0.0:
                return event.distance_km * event.weight_tonnes
            if event.quantity > 0.0:
                return event.quantity
            raise ValueError(
                f"Freight event '{event.event_id}' requires tonne_km quantity or distance_km * weight_tonnes."
            )

        if activity == "grid_electricity" and unit == "mwh":
            return event.quantity * 1000.0

        if activity in {"raw_material_steel", "raw_material_packaging"} and unit in {"tonne", "tonnes", "t"}:
            return event.quantity * 1000.0

        return event.quantity
