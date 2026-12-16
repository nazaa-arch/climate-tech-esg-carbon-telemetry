import unittest

from esg_telemetry.calculator import CarbonCalculator
from esg_telemetry.factors import get_emission_factor
from esg_telemetry.models import Facility, Scope, TelemetryEvent


class TestCarbonCalculator(unittest.TestCase):
    def setUp(self) -> None:
        self.facilities = {
            "FAC-1": Facility(
                facility_id="FAC-1",
                name="Cikarang Hub",
                region="West Java",
                sector="Cold-Chain",
                grid_region="ID-JAVA-BALI",
                renewable_share_pct=50.0,
                production_units=1000.0,
            )
        }
        self.calc = CarbonCalculator(facilities=self.facilities)

    def test_scope2_market_based_ppa_blend(self) -> None:
        event = TelemetryEvent(
            event_id="E-S2-1",
            timestamp="2026-10-01T08:00:00Z",
            scope=Scope.SCOPE_2,
            activity_type="grid_electricity",
            quantity=1000.0,
            unit="kWh",
            facility_id="FAC-1",
            data_quality_score=5,
        )
        record = self.calc.calculate_event(event)
        # 50% of 0.78 (ID-JAVA-BALI) + 50% of 0.02 (renewable_ppa) = 0.40 kg/kWh
        self.assertAlmostEqual(record.emission_factor_used, 0.40, places=4)
        self.assertAlmostEqual(record.co2e_kg, 400.0, places=2)
        self.assertEqual(record.month, "2026-10")

    def test_scope2_mwh_unit_conversion(self) -> None:
        event = TelemetryEvent(
            event_id="E-S2-MWH",
            timestamp="2026-10-02T08:00:00Z",
            scope=Scope.SCOPE_2,
            activity_type="grid_electricity",
            quantity=2.0,
            unit="MWh",
            data_quality_score=4,
        )
        record = self.calc.calculate_event(event)
        # 2 MWh = 2000 kWh * 0.78 default ID-JAVA-BALI = 1560 kg
        self.assertAlmostEqual(record.co2e_kg, 1560.0, places=2)

    def test_scope3_freight_distance_weight_calculation(self) -> None:
        event = TelemetryEvent(
            event_id="E-S3-FR",
            timestamp="2026-10-05T10:00:00Z",
            scope=Scope.SCOPE_3,
            activity_type="truck_diesel",
            quantity=0.0,
            unit="km_tonne",
            distance_km=500.0,
            weight_tonnes=20.0,
            supplier_id="SUP-1",
            data_quality_score=4,
        )
        record = self.calc.calculate_event(event)
        # 500 * 20 = 10,000 tonne-km * 0.105 = 1050 kgCO2e
        self.assertAlmostEqual(record.co2e_kg, 1050.0, places=2)

    def test_emission_factor_override_takes_precedence(self) -> None:
        event = TelemetryEvent(
            event_id="E-OVR-1",
            timestamp="2026-10-06T10:00:00Z",
            scope=Scope.SCOPE_3,
            activity_type="raw_material_steel",
            quantity=10.0,
            unit="tonne",
            emission_factor_override=1.2,
            data_quality_score=5,
        )
        record = self.calc.calculate_event(event)
        # 10 tonnes = 10,000 kg * 1.2 = 12,000 kg
        self.assertAlmostEqual(record.co2e_kg, 12000.0, places=2)
        self.assertEqual(record.methodology, "custom-supplier-primary-factor")

    def test_invalid_inputs_and_fallback_grid(self) -> None:
        fallback = get_emission_factor("grid_electricity", grid_region="UNKNOWN-REGION")
        self.assertEqual(fallback.key, "grid_electricity:DEFAULT")

        with self.assertRaises(ValueError):
            get_emission_factor("non_existent_activity")

        with self.assertRaises(ValueError):
            TelemetryEvent(
                event_id="BAD-1",
                timestamp="2026-10-01T00:00:00Z",
                scope=Scope.SCOPE_1,
                activity_type="diesel_genset",
                quantity=-5.0,
                unit="liter",
            )

        with self.assertRaises(ValueError):
            TelemetryEvent(
                event_id="BAD-2",
                timestamp="2026-10-01T00:00:00Z",
                scope=Scope.SCOPE_1,
                activity_type="diesel_genset",
                quantity=5.0,
                unit="liter",
                data_quality_score=9,
            )


if __name__ == "__main__":
    unittest.main()
