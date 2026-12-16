"""ESG scoring, decarbonization recommendations, and green-finance readiness."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from .models import ESGScorecard, Facility, Scope, Supplier
from .telemetry import TelemetryReport


@dataclass(frozen=True)
class GreenFinanceAssessment:
    """Readiness indicators aligned with Indonesian & ASEAN sustainable finance criteria."""

    readiness_score_pct: float
    eligible_for_green_loan: bool
    passed_checks: list[str]
    gaps: list[str]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


class GreenFinanceReadiness:
    """Evaluates telemetry completeness and decarbonization posture for green capital."""

    @staticmethod
    def evaluate(
        report: TelemetryReport,
        facilities: dict[str, Facility],
        suppliers: dict[str, Supplier],
    ) -> GreenFinanceAssessment:
        passed: list[str] = []
        gaps: list[str] = []

        # 1. Scope 1, 2, and 3 coverage
        has_all_scopes = all(
            report.scope_totals_tonnes.get(scope.value, 0.0) > 0.0 for scope in Scope
        )
        if has_all_scopes:
            passed.append("Full Scope 1, 2, and 3 GHG inventory coverage")
        else:
            gaps.append("Incomplete Scope 1-3 emissions coverage in telemetry stream")

        # 2. Primary data quality share (score >= 4 out of 5)
        high_quality_count = sum(1 for r in report.records if r.data_quality_score >= 4)
        quality_ratio = (high_quality_count / len(report.records) * 100.0) if report.records else 0.0
        if quality_ratio >= 50.0:
            passed.append(f"Audit-grade primary telemetry ratio ({quality_ratio:.1f}%)")
        else:
            gaps.append(f"Primary data coverage below 50% ({quality_ratio:.1f}%)")

        # 3. Renewable electricity integration across facilities
        avg_renewable = (
            sum(f.renewable_share_pct for f in facilities.values()) / len(facilities)
            if facilities
            else 0.0
        )
        if avg_renewable >= 25.0:
            passed.append(f"Facility renewable PPA adoption at {avg_renewable:.1f}%")
        else:
            gaps.append(f"Renewable electricity share below 25% ({avg_renewable:.1f}%)")

        # 4. Supplier SBTi alignment
        sbti_share = (
            sum(1 for s in suppliers.values() if s.verified_sbti) / len(suppliers) * 100.0
            if suppliers
            else 0.0
        )
        if sbti_share >= 30.0:
            passed.append(f"Supplier SBTi commitment coverage at {sbti_share:.1f}%")
        else:
            gaps.append(f"Supplier SBTi commitment below 30% ({sbti_share:.1f}%)")

        score = (len(passed) / 4.0) * 100.0
        return GreenFinanceAssessment(
            readiness_score_pct=round(score, 1),
            eligible_for_green_loan=score >= 75.0,
            passed_checks=passed,
            gaps=gaps,
        )


class ESGScorer:
    """Computes corporate & supply-chain ESG scorecards from telemetry reports."""

    @staticmethod
    def score(
        report: TelemetryReport,
        facilities: dict[str, Facility],
        suppliers: dict[str, Supplier],
    ) -> ESGScorecard:
        scope1 = report.scope_totals_tonnes.get(Scope.SCOPE_1.value, 0.0)
        scope2 = report.scope_totals_tonnes.get(Scope.SCOPE_2.value, 0.0)
        scope3 = report.scope_totals_tonnes.get(Scope.SCOPE_3.value, 0.0)
        total_tonnes = report.total_co2e_tonnes

        total_units = sum(f.production_units for f in facilities.values()) if facilities else 1.0
        intensity_kg_per_unit = (total_tonnes * 1000.0) / total_units if total_units > 0 else 0.0

        avg_renewable = (
            sum(f.renewable_share_pct for f in facilities.values()) / len(facilities)
            if facilities
            else 0.0
        )
        primary_records = sum(1 for r in report.records if r.data_quality_score >= 4)
        primary_data_share_pct = (
            (primary_records / len(report.records)) * 100.0 if report.records else 0.0
        )

        supplier_list = list(suppliers.values())
        sbti_coverage_pct = (
            (sum(1 for s in supplier_list if s.verified_sbti) / len(supplier_list)) * 100.0
            if supplier_list
            else 0.0
        )

        # Environmental (50% weight): renewable adoption, intensity benchmark, anomaly control
        intensity_component = max(0.0, min(100.0, 100.0 - (intensity_kg_per_unit * 0.6)))
        anomaly_penalty = min(20.0, len(report.anomalies) * 4.0)
        env_score = max(
            0.0,
            min(
                100.0,
                (0.45 * intensity_component)
                + (0.35 * avg_renewable)
                + (0.20 * primary_data_share_pct)
                - anomaly_penalty,
            ),
        )

        # Social (25% weight): supplier audit scores & workplace safety
        if supplier_list:
            avg_audit = sum(s.esg_audit_score for s in supplier_list) / len(supplier_list)
            avg_incident = sum(s.safety_incident_rate for s in supplier_list) / len(supplier_list)
            social_score = max(0.0, min(100.0, avg_audit - (avg_incident * 4.5)))
        else:
            social_score = 70.0

        # Governance (25% weight): transparency, SBTi coverage, primary data discipline
        if supplier_list:
            avg_gov = (
                sum(s.governance_transparency_score for s in supplier_list) / len(supplier_list)
            )
            gov_score = max(
                0.0,
                min(
                    100.0,
                    (0.55 * avg_gov)
                    + (0.25 * sbti_coverage_pct)
                    + (0.20 * primary_data_share_pct),
                ),
            )
        else:
            gov_score = 70.0

        overall = (0.50 * env_score) + (0.25 * social_score) + (0.25 * gov_score)
        rating = ESGScorer._score_to_rating(overall)
        readiness = GreenFinanceReadiness.evaluate(report, facilities, suppliers)
        recommendations = ESGScorer._build_recommendations(
            report=report,
            avg_renewable=avg_renewable,
            sbti_coverage_pct=sbti_coverage_pct,
            primary_data_share_pct=primary_data_share_pct,
        )

        return ESGScorecard(
            overall_score=round(overall, 1),
            environmental_score=round(env_score, 1),
            social_score=round(social_score, 1),
            governance_score=round(gov_score, 1),
            rating=rating,
            scope1_tonnes=round(scope1, 4),
            scope2_tonnes=round(scope2, 4),
            scope3_tonnes=round(scope3, 4),
            total_tonnes=round(total_tonnes, 4),
            carbon_intensity_kg_per_unit=round(intensity_kg_per_unit, 2),
            primary_data_share_pct=round(primary_data_share_pct, 1),
            sbti_supplier_coverage_pct=round(sbti_coverage_pct, 1),
            green_finance_readiness_pct=readiness.readiness_score_pct,
            recommendations=recommendations,
        )

    @staticmethod
    def _score_to_rating(score: float) -> str:
        if score >= 85.0:
            return "AAA"
        if score >= 75.0:
            return "AA"
        if score >= 65.0:
            return "A"
        if score >= 55.0:
            return "BBB"
        if score >= 45.0:
            return "BB"
        if score >= 35.0:
            return "B"
        return "CCC"

    @staticmethod
    def _build_recommendations(
        report: TelemetryReport,
        avg_renewable: float,
        sbti_coverage_pct: float,
        primary_data_share_pct: float,
    ) -> list[str]:
        recs: list[str] = []
        if avg_renewable < 40.0:
            recs.append(
                "Expand rooftop solar & I-REC/PPA procurement across Java-Bali facilities to cut Scope 2 grid emissions."
            )
        if report.supplier_hotspots:
            top = report.supplier_hotspots[0]
            if not top.verified_sbti:
                recs.append(
                    f"Engage top Scope 3 hotspot '{top.supplier_name}' ({top.share_pct:.1f}% share) to adopt SBTi-aligned reduction targets."
                )
        if any(r.activity_type == "air_freight" for r in report.records):
            recs.append(
                "Shift urgent air-freight lanes to sea or EV/rail cold-chain logistics to cut per-tonne-km intensity."
            )
        if primary_data_share_pct < 60.0:
            recs.append(
                "Upgrade Tier 1-2 supplier IoT/meter telemetry to raise primary data quality above 60%."
            )
        if report.anomalies:
            recs.append(
                f"Investigate {len(report.anomalies)} emission anomaly alert(s), starting with event '{report.anomalies[0].event_id}'."
            )
        if not recs:
            recs.append("Maintain current decarbonization trajectory and quarterly third-party assurance.")
        return recs
