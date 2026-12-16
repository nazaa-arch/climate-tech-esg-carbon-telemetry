"""Core domain models for carbon accounting and supply-chain ESG telemetry."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class Scope(str, Enum):
    """GHG Protocol corporate emissions scopes."""

    SCOPE_1 = "scope_1"
    SCOPE_2 = "scope_2"
    SCOPE_3 = "scope_3"


class SupplierTier(str, Enum):
    """Supply-chain tier classification."""

    TIER_1 = "tier_1"
    TIER_2 = "tier_2"
    TIER_3 = "tier_3"


class TransportMode(str, Enum):
    """Supported logistics and energy activity keys."""

    SEA_FREIGHT = "sea_freight"
    RAIL_FREIGHT = "rail_freight"
    TRUCK_DIESEL = "truck_diesel"
    TRUCK_EV = "truck_ev"
    AIR_FREIGHT = "air_freight"
    GRID_ELECTRICITY = "grid_electricity"
    RENEWABLE_PPA = "renewable_ppa"
    NATURAL_GAS = "natural_gas"
    DIESEL_GENSET = "diesel_genset"
    COLD_CHAIN_REFRIGERANT = "cold_chain_refrigerant"
    RAW_MATERIAL_STEEL = "raw_material_steel"
    RAW_MATERIAL_PACKAGING = "raw_material_packaging"


@dataclass(frozen=True)
class Facility:
    """Operational site generating Scope 1 and Scope 2 telemetry."""

    facility_id: str
    name: str
    region: str
    sector: str
    grid_region: str = "ID-JAVA-BALI"
    renewable_share_pct: float = 0.0
    production_units: float = 1.0

    def __post_init__(self) -> None:
        if not 0.0 <= self.renewable_share_pct <= 100.0:
            raise ValueError("renewable_share_pct must be between 0 and 100.")
        if self.production_units <= 0.0:
            raise ValueError("production_units must be positive.")


@dataclass(frozen=True)
class Supplier:
    """Value-chain partner contributing to Scope 3 emissions and ESG posture."""

    supplier_id: str
    name: str
    tier: SupplierTier
    country: str
    sector: str
    verified_sbti: bool = False
    esg_audit_score: float = 65.0
    primary_data_ratio: float = 0.5
    safety_incident_rate: float = 1.0
    governance_transparency_score: float = 70.0

    def __post_init__(self) -> None:
        if not 0.0 <= self.esg_audit_score <= 100.0:
            raise ValueError("esg_audit_score must be between 0 and 100.")
        if not 0.0 <= self.primary_data_ratio <= 1.0:
            raise ValueError("primary_data_ratio must be between 0.0 and 1.0.")
        if not 0.0 <= self.governance_transparency_score <= 100.0:
            raise ValueError("governance_transparency_score must be between 0 and 100.")


@dataclass(frozen=True)
class TelemetryEvent:
    """Raw operational or supply-chain telemetry event."""

    event_id: str
    timestamp: str
    scope: Scope
    activity_type: str
    quantity: float
    unit: str
    facility_id: str | None = None
    supplier_id: str | None = None
    distance_km: float = 0.0
    weight_tonnes: float = 0.0
    emission_factor_override: float | None = None
    data_quality_score: int = 3
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.event_id.strip():
            raise ValueError("event_id cannot be empty.")
        if self.quantity < 0.0:
            raise ValueError("quantity cannot be negative.")
        if self.distance_km < 0.0 or self.weight_tonnes < 0.0:
            raise ValueError("distance_km and weight_tonnes cannot be negative.")
        if self.emission_factor_override is not None and self.emission_factor_override < 0.0:
            raise ValueError("emission_factor_override cannot be negative.")
        if not 1 <= self.data_quality_score <= 5:
            raise ValueError("data_quality_score must be an integer between 1 and 5.")
        # Validate ISO timestamp prefix or full ISO-8601 format
        datetime.fromisoformat(self.timestamp.replace("Z", "+00:00"))

    @property
    def month_key(self) -> str:
        """Return YYYY-MM bucket for time-series aggregation."""
        return self.timestamp[:7]


@dataclass(frozen=True)
class EmissionRecord:
    """Calculated GHG emission result linked back to a telemetry event."""

    event_id: str
    timestamp: str
    month: str
    scope: Scope
    activity_type: str
    co2e_kg: float
    emission_factor_used: float
    methodology: str
    data_quality_score: int
    facility_id: str | None = None
    supplier_id: str | None = None
    notes: str = ""

    @property
    def co2e_tonnes(self) -> float:
        return self.co2e_kg / 1000.0


@dataclass(frozen=True)
class ESGScorecard:
    """Aggregated corporate and supply-chain ESG scorecard."""

    overall_score: float
    environmental_score: float
    social_score: float
    governance_score: float
    rating: str
    scope1_tonnes: float
    scope2_tonnes: float
    scope3_tonnes: float
    total_tonnes: float
    carbon_intensity_kg_per_unit: float
    primary_data_share_pct: float
    sbti_supplier_coverage_pct: float
    green_finance_readiness_pct: float
    recommendations: list[str] = field(default_factory=list)
