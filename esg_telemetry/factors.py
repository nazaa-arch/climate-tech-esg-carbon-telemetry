"""Emission factor registry grounded in GHG Protocol and regional grid benchmarks."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EmissionFactor:
    """Standardized emission factor record."""

    key: str
    kg_co2e_per_unit: float
    unit: str
    source: str
    category: str


# Representative factors derived from GHG Protocol / DEFRA / Indonesian regional grid benchmarks.
EMISSION_FACTORS: dict[str, EmissionFactor] = {
    # Scope 1 - Stationary & Mobile Combustion + Fugitive Refrigerants
    "natural_gas": EmissionFactor(
        key="natural_gas",
        kg_co2e_per_unit=2.02,
        unit="m3",
        source="IPCC 2006 / GHG Protocol Stationary Combustion",
        category="Scope 1 Stationary",
    ),
    "diesel_genset": EmissionFactor(
        key="diesel_genset",
        kg_co2e_per_unit=2.68,
        unit="liter",
        source="DEFRA / GHG Protocol Diesel Fuel",
        category="Scope 1 Stationary",
    ),
    "cold_chain_refrigerant": EmissionFactor(
        key="cold_chain_refrigerant",
        kg_co2e_per_unit=1430.0,
        unit="kg",
        source="IPCC AR5 R-134a GWP100",
        category="Scope 1 Fugitive",
    ),
    # Scope 2 - Purchased Electricity (Regional Grid Benchmarks)
    "grid_electricity:ID-JAVA-BALI": EmissionFactor(
        key="grid_electricity:ID-JAVA-BALI",
        kg_co2e_per_unit=0.78,
        unit="kWh",
        source="Indonesia Ministry of Energy & PLN Jamali Grid Benchmark",
        category="Scope 2 Grid",
    ),
    "grid_electricity:ID-SUMATRA": EmissionFactor(
        key="grid_electricity:ID-SUMATRA",
        kg_co2e_per_unit=0.71,
        unit="kWh",
        source="Indonesia Regional Grid Benchmark",
        category="Scope 2 Grid",
    ),
    "grid_electricity:ID-KALIMANTAN": EmissionFactor(
        key="grid_electricity:ID-KALIMANTAN",
        kg_co2e_per_unit=0.84,
        unit="kWh",
        source="Indonesia Regional Grid Benchmark",
        category="Scope 2 Grid",
    ),
    "grid_electricity:SG": EmissionFactor(
        key="grid_electricity:SG",
        kg_co2e_per_unit=0.408,
        unit="kWh",
        source="Singapore EMA Grid Emission Factor",
        category="Scope 2 Grid",
    ),
    "grid_electricity:DEFAULT": EmissionFactor(
        key="grid_electricity:DEFAULT",
        kg_co2e_per_unit=0.52,
        unit="kWh",
        source="Global Average Grid Benchmark",
        category="Scope 2 Grid",
    ),
    "renewable_ppa": EmissionFactor(
        key="renewable_ppa",
        kg_co2e_per_unit=0.02,
        unit="kWh",
        source="Lifecycle Solar/Wind PPA Residual",
        category="Scope 2 Market-Based",
    ),
    # Scope 3 - Upstream & Downstream Freight (per tonne-km)
    "sea_freight": EmissionFactor(
        key="sea_freight",
        kg_co2e_per_unit=0.016,
        unit="tonne_km",
        source="DEFRA Container Vessel Average",
        category="Scope 3 Upstream Freight",
    ),
    "rail_freight": EmissionFactor(
        key="rail_freight",
        kg_co2e_per_unit=0.028,
        unit="tonne_km",
        source="DEFRA Rail Freight",
        category="Scope 3 Upstream Freight",
    ),
    "truck_diesel": EmissionFactor(
        key="truck_diesel",
        kg_co2e_per_unit=0.105,
        unit="tonne_km",
        source="DEFRA Heavy Goods Vehicle (Rigid/Articulated)",
        category="Scope 3 Upstream Freight",
    ),
    "truck_ev": EmissionFactor(
        key="truck_ev",
        kg_co2e_per_unit=0.032,
        unit="tonne_km",
        source="ASEAN EV Commercial Fleet Lifecycle",
        category="Scope 3 Upstream Freight",
    ),
    "air_freight": EmissionFactor(
        key="air_freight",
        kg_co2e_per_unit=0.602,
        unit="tonne_km",
        source="DEFRA International Air Cargo",
        category="Scope 3 Upstream Freight",
    ),
    # Scope 3 - Purchased Goods & Services
    "raw_material_steel": EmissionFactor(
        key="raw_material_steel",
        kg_co2e_per_unit=1.85,
        unit="kg",
        source="WorldSteel Global Average BOF/EAF Mix",
        category="Scope 3 Purchased Goods",
    ),
    "raw_material_packaging": EmissionFactor(
        key="raw_material_packaging",
        kg_co2e_per_unit=0.92,
        unit="kg",
        source="EcoInvent Recycled Corrugated & Bio-film Mix",
        category="Scope 3 Purchased Goods",
    ),
}


def get_emission_factor(activity_type: str, grid_region: str = "ID-JAVA-BALI") -> EmissionFactor:
    """Resolve an emission factor by activity type and optional regional grid."""
    normalized = activity_type.strip().lower()
    if normalized == "grid_electricity":
        regional_key = f"grid_electricity:{grid_region.strip().upper()}"
        if regional_key in EMISSION_FACTORS:
            return EMISSION_FACTORS[regional_key]
        return EMISSION_FACTORS["grid_electricity:DEFAULT"]

    if normalized not in EMISSION_FACTORS:
        supported = ", ".join(sorted(EMISSION_FACTORS.keys()))
        raise ValueError(f"Unsupported activity_type '{activity_type}'. Supported keys: {supported}")
    return EMISSION_FACTORS[normalized]


def list_emission_factors() -> list[EmissionFactor]:
    """Return all registered emission factors sorted by key."""
    return [EMISSION_FACTORS[k] for k in sorted(EMISSION_FACTORS.keys())]
