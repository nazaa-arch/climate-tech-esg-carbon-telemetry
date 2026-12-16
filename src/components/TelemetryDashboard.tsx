"use client";

import { useId, useMemo, useState } from "react";
import { aggregateTelemetry } from "@/lib/esg";
import { DEMO_EVENTS, DEMO_FACILITIES, DEMO_SUPPLIERS } from "@/lib/sampleTelemetry";

export function TelemetryDashboard() {
  const [selectedFacility, setSelectedFacility] = useState<string>("ALL");
  const [extraRenewablePct, setExtraRenewablePct] = useState<number>(0);
  const [evFreightShiftPct, setEvFreightShiftPct] = useState<number>(0);

  const facilitySelectId = useId();
  const renewableSliderId = useId();
  const evSliderId = useId();
  const hotspotCaptionId = useId();
  const monthlyCaptionId = useId();

  const filteredFacilities = useMemo(
    () =>
      selectedFacility === "ALL"
        ? DEMO_FACILITIES
        : DEMO_FACILITIES.filter((f) => f.facilityId === selectedFacility),
    [selectedFacility]
  );

  const filteredEvents = useMemo(
    () =>
      selectedFacility === "ALL"
        ? DEMO_EVENTS
        : DEMO_EVENTS.filter((ev) => ev.facilityId === selectedFacility),
    [selectedFacility]
  );

  const telemetry = useMemo(
    () =>
      aggregateTelemetry(filteredEvents, filteredFacilities, DEMO_SUPPLIERS, {
        extraRenewablePct,
        evFreightShiftPct,
      }),
    [filteredEvents, filteredFacilities, extraRenewablePct, evFreightShiftPct]
  );

  const { scorecard, monthlySeries, supplierHotspots, anomalies } = telemetry;
  const maxScopeTonnes = Math.max(
    scorecard.scope1Tonnes,
    scorecard.scope2Tonnes,
    scorecard.scope3Tonnes,
    1
  );

  return (
    <div className="app-shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">Indonesia &amp; ASEAN Climate Tech Telemetry</p>
          <h1 className="page-title">Carbon &amp; Supply-Chain ESG Telemetry</h1>
          <p className="subtitle">
            Unified Scope 1, 2, and 3 GHG accounting, supplier hotspot detection, and
            green-finance readiness tracking built for industrial and cold-chain operators.
          </p>
        </div>
        <div className="badge-group" aria-label="ESG status summary">
          <span className="pill pill--success">
            ESG Rating: {scorecard.rating} ({scorecard.overallScore}/100)
          </span>
          <span
            className={`pill ${
              scorecard.eligibleForGreenLoan ? "pill--success" : "pill--warn"
            }`}
          >
            Green Finance Readiness: {scorecard.greenFinanceReadinessPct}%
          </span>
        </div>
      </header>

      <main id="main-dashboard" tabIndex={-1}>
        <section className="controls-panel" aria-label="Simulation and facility filters">
          <div className="control-field">
            <label htmlFor={facilitySelectId}>Operational Facility</label>
            <select
              id={facilitySelectId}
              value={selectedFacility}
              onChange={(e) => setSelectedFacility(e.target.value)}
            >
              <option value="ALL">All Facilities ({DEMO_FACILITIES.length})</option>
              {DEMO_FACILITIES.map((facility) => (
                <option key={facility.facilityId} value={facility.facilityId}>
                  {facility.name} ({facility.gridRegion})
                </option>
              ))}
            </select>
          </div>

          <div className="control-field">
            <label htmlFor={renewableSliderId}>
              Simulated Additional Solar PPA (+{extraRenewablePct}%)
            </label>
            <input
              id={renewableSliderId}
              type="range"
              min={0}
              max={60}
              step={5}
              value={extraRenewablePct}
              onChange={(e) => setExtraRenewablePct(Number(e.target.value))}
            />
          </div>

          <div className="control-field">
            <label htmlFor={evSliderId}>
              Simulated Diesel-to-EV Trucking Shift ({evFreightShiftPct}%)
            </label>
            <input
              id={evSliderId}
              type="range"
              min={0}
              max={100}
              step={10}
              value={evFreightShiftPct}
              onChange={(e) => setEvFreightShiftPct(Number(e.target.value))}
            />
          </div>
        </section>

        <section className="kpi-grid" aria-label="Headline emissions and ESG metrics">
          <article className="card">
            <p className="kpi-label">Total GHG Footprint</p>
            <p className="kpi-value">{scorecard.totalTonnes.toLocaleString()} tCO2e</p>
            <p className="kpi-meta">
              Intensity: {scorecard.carbonIntensityKgPerUnit} kgCO2e / production unit
            </p>
          </article>

          <article className="card">
            <p className="kpi-label">Environmental Pillar</p>
            <p className="kpi-value">{scorecard.environmentalScore} / 100</p>
            <p className="kpi-meta">
              Primary telemetry share: {scorecard.primaryDataSharePct}%
            </p>
          </article>

          <article className="card">
            <p className="kpi-label">Social &amp; Governance</p>
            <p className="kpi-value">
              {scorecard.socialScore} / {scorecard.governanceScore}
            </p>
            <p className="kpi-meta">
              SBTi supplier coverage: {scorecard.sbtiSupplierCoveragePct}%
            </p>
          </article>

          <article className="card">
            <p className="kpi-label">Anomaly Alerts</p>
            <p className="kpi-value">{anomalies.length}</p>
            <p className="kpi-meta">
              Z-score threshold &ge; 2.0 across activity streams
            </p>
          </article>
        </section>

        <div className="split-grid">
          <section className="card" aria-labelledby="scope-breakdown-heading">
            <h2 id="scope-breakdown-heading" className="section-heading">
              GHG Protocol Scope Breakdown
            </h2>
            <div className="bar-list">
              <div>
                <div className="bar-row-header">
                  <span>Scope 1 (Combustion &amp; Refrigerants)</span>
                  <strong>{scorecard.scope1Tonnes} tCO2e</strong>
                </div>
                <div className="bar-track" aria-hidden="true">
                  <div
                    className="bar-fill bar-fill--s1"
                    style={{ width: `${(scorecard.scope1Tonnes / maxScopeTonnes) * 100}%` }}
                  />
                </div>
              </div>

              <div>
                <div className="bar-row-header">
                  <span>Scope 2 (Grid Electricity + PPA Blend)</span>
                  <strong>{scorecard.scope2Tonnes} tCO2e</strong>
                </div>
                <div className="bar-track" aria-hidden="true">
                  <div
                    className="bar-fill bar-fill--s2"
                    style={{ width: `${(scorecard.scope2Tonnes / maxScopeTonnes) * 100}%` }}
                  />
                </div>
              </div>

              <div>
                <div className="bar-row-header">
                  <span>Scope 3 (Upstream Freight &amp; Materials)</span>
                  <strong>{scorecard.scope3Tonnes} tCO2e</strong>
                </div>
                <div className="bar-track" aria-hidden="true">
                  <div
                    className="bar-fill bar-fill--s3"
                    style={{ width: `${(scorecard.scope3Tonnes / maxScopeTonnes) * 100}%` }}
                  />
                </div>
              </div>
            </div>
          </section>

          <section className="card" aria-labelledby="anomalies-heading">
            <h2 id="anomalies-heading" className="section-heading">
              Telemetry Anomaly Feed
            </h2>
            {anomalies.length === 0 ? (
              <p className="kpi-meta">No emission spikes detected for the current selection.</p>
            ) : (
              <ul className="alert-list">
                {anomalies.map((alert) => (
                  <li
                    key={alert.eventId}
                    className={`alert-item ${
                      alert.severity === "medium" ? "alert-item--medium" : ""
                    }`}
                  >
                    <div className="bar-row-header">
                      <strong>
                        {alert.eventId} &middot; {alert.activityType}
                      </strong>
                      <span className="pill pill--danger">z={alert.zScore}</span>
                    </div>
                    <p className="kpi-meta">
                      Measured {alert.co2eKg.toLocaleString()} kgCO2e vs baseline mean{" "}
                      {alert.baselineMeanKg.toLocaleString()} kgCO2e ({alert.facilityId ?? "N/A"})
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>

        <div className="split-grid">
          <div
            tabIndex={0}
            role="region"
            aria-labelledby={hotspotCaptionId}
            className="table-wrapper"
          >
            <table className="responsive-table">
              <caption id={hotspotCaptionId}>Scope 3 Supplier Carbon Hotspots</caption>
              <thead>
                <tr>
                  <th scope="col">Supplier</th>
                  <th scope="col">Tier</th>
                  <th scope="col">Emissions</th>
                  <th scope="col">Share</th>
                  <th scope="col">SBTi</th>
                </tr>
              </thead>
              <tbody>
                {supplierHotspots.map((hotspot) => (
                  <tr key={hotspot.supplierId}>
                    <th scope="row">{hotspot.supplierName}</th>
                    <td data-label="Tier">{hotspot.tier.toUpperCase()}</td>
                    <td data-label="Emissions">{hotspot.co2eTonnes} tCO2e</td>
                    <td data-label="Share">{hotspot.sharePct}%</td>
                    <td data-label="SBTi">
                      <span
                        className={`pill ${
                          hotspot.verifiedSbti ? "pill--success" : "pill--warn"
                        }`}
                      >
                        {hotspot.verifiedSbti ? "Verified" : "Unverified"}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div
            tabIndex={0}
            role="region"
            aria-labelledby={monthlyCaptionId}
            className="table-wrapper"
          >
            <table className="responsive-table">
              <caption id={monthlyCaptionId}>Monthly Emissions Trajectory (tCO2e)</caption>
              <thead>
                <tr>
                  <th scope="col">Month</th>
                  <th scope="col">Scope 1</th>
                  <th scope="col">Scope 2</th>
                  <th scope="col">Scope 3</th>
                  <th scope="col">Total</th>
                </tr>
              </thead>
              <tbody>
                {monthlySeries.map((row) => (
                  <tr key={row.month}>
                    <th scope="row">{row.month}</th>
                    <td data-label="Scope 1">{row.scope1Tonnes.toFixed(2)}</td>
                    <td data-label="Scope 2">{row.scope2Tonnes.toFixed(2)}</td>
                    <td data-label="Scope 3">{row.scope3Tonnes.toFixed(2)}</td>
                    <td data-label="Total">
                      <strong>{row.totalTonnes.toFixed(2)}</strong>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <section className="cli-box" aria-label="Python telemetry CLI sync command">
          <div># Run Python telemetry engine &amp; export JSON payload for Next.js:</div>
          <div>
            python -m esg_telemetry analyze --demo &amp;&amp; python -m esg_telemetry
            export-dashboard --out public/dashboard-data.json
          </div>
        </section>
      </main>
    </div>
  );
}
