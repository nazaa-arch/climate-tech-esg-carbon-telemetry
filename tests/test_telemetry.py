import json
import tempfile
import unittest
from pathlib import Path

from esg_telemetry.models import Scope, Supplier, SupplierTier, TelemetryEvent
from esg_telemetry.sample_data import load_demo_dataset
from esg_telemetry.telemetry import TelemetryPipeline


class TestTelemetryPipeline(unittest.TestCase):
    def test_deduplication_and_anomaly_detection(self) -> None:
        suppliers = {
            "SUP-A": Supplier(
                supplier_id="SUP-A",
                name="Supplier Alpha",
                tier=SupplierTier.TIER_1,
                country="Indonesia",
                sector="Logistics",
                verified_sbti=True,
                primary_data_ratio=0.8,
            )
        }
        pipeline = TelemetryPipeline(suppliers=suppliers, anomaly_z_threshold=1.5)
        events = [
            TelemetryEvent(
                event_id="EV-1",
                timestamp="2026-10-01T09:00:00Z",
                scope=Scope.SCOPE_3,
                activity_type="truck_diesel",
                quantity=1000.0,
                unit="tonne_km",
                supplier_id="SUP-A",
            ),
            # Duplicate EV-1 should be skipped
            TelemetryEvent(
                event_id="EV-1",
                timestamp="2026-10-01T09:00:00Z",
                scope=Scope.SCOPE_3,
                activity_type="truck_diesel",
                quantity=1000.0,
                unit="tonne_km",
                supplier_id="SUP-A",
            ),
            TelemetryEvent(
                event_id="EV-2",
                timestamp="2026-10-05T09:00:00Z",
                scope=Scope.SCOPE_3,
                activity_type="truck_diesel",
                quantity=1100.0,
                unit="tonne_km",
                supplier_id="SUP-A",
            ),
            TelemetryEvent(
                event_id="EV-3",
                timestamp="2026-10-08T09:00:00Z",
                scope=Scope.SCOPE_3,
                activity_type="truck_diesel",
                quantity=1050.0,
                unit="tonne_km",
                supplier_id="SUP-A",
            ),
            TelemetryEvent(
                event_id="EV-SPIKE",
                timestamp="2026-10-12T09:00:00Z",
                scope=Scope.SCOPE_3,
                activity_type="truck_diesel",
                quantity=9500.0,
                unit="tonne_km",
                supplier_id="SUP-A",
            ),
        ]

        report = pipeline.ingest_events(events)
        self.assertEqual(report.event_count, 4)
        self.assertEqual(report.duplicate_events_skipped, 1)
        self.assertEqual(len(report.anomalies), 1)
        self.assertEqual(report.anomalies[0].event_id, "EV-SPIKE")
        self.assertEqual(report.supplier_hotspots[0].share_pct, 100.0)

    def test_ingest_json_and_csv_files(self) -> None:
        facilities, suppliers, _ = load_demo_dataset()
        pipeline = TelemetryPipeline(facilities=facilities, suppliers=suppliers)

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            json_path = tmp / "events.json"
            json_payload = {
                "events": [
                    {
                        "event_id": "J-1",
                        "timestamp": "2026-11-01T08:00:00Z",
                        "scope": "scope_1",
                        "activity_type": "diesel_genset",
                        "quantity": 100,
                        "unit": "liter",
                        "facility_id": "FAC-CKR-01",
                        "data_quality_score": 5,
                    }
                ]
            }
            json_path.write_text(json.dumps(json_payload), encoding="utf-8")
            json_report = pipeline.ingest_json(json_path)
            self.assertEqual(json_report.event_count, 1)
            self.assertAlmostEqual(json_report.total_co2e_tonnes, 0.268, places=4)

            csv_path = tmp / "events.csv"
            csv_path.write_text(
                "event_id,timestamp,scope,activity_type,quantity,unit,facility_id,supplier_id,distance_km,weight_tonnes,data_quality_score\n"
                "C-1,2026-11-02T10:00:00Z,scope_3,sea_freight,0,km_tonne,FAC-BTM-03,SUP-SGP-03,1000,50,4\n",
                encoding="utf-8",
            )
            csv_report = pipeline.ingest_csv(csv_path)
            self.assertEqual(csv_report.event_count, 1)
            # 1000 * 50 = 50,000 tkm * 0.016 = 800 kg = 0.8 tCO2e
            self.assertAlmostEqual(csv_report.total_co2e_tonnes, 0.8, places=4)


if __name__ == "__main__":
    unittest.main()
