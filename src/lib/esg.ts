export type Scope = "scope_1" | "scope_2" | "scope_3";

export interface Facility {
  facilityId: string;
  name: string;
  region: string;
  sector: string;
  gridRegion: "ID-JAVA-BALI" | "ID-SUMATRA" | "ID-KALIMANTAN" | "SG" | "DEFAULT";
  renewableSharePct: number;
  productionUnits: number;
}

export interface Supplier {
  supplierId: string;
  name: string;
  tier: "tier_1" | "tier_2" | "tier_3";
  country: string;
  sector: string;
  verifiedSbti: boolean;
  esgAuditScore: number;
  primaryDataRatio: number;
  safetyIncidentRate: number;
  governanceTransparencyScore: number;
}

export interface TelemetryEvent {
  eventId: string;
  timestamp: string;
  scope: Scope;
  activityType: string;
  quantity: number;
  unit: string;
  facilityId?: string;
  supplierId?: string;
  distanceKm?: number;
  weightTonnes?: number;
  emissionFactorOverride?: number;
  dataQualityScore: 1 | 2 | 3 | 4 | 5;
}

export interface EmissionRecord {
  eventId: string;
  timestamp: string;
  month: string;
  scope: Scope;
  activityType: string;
  co2eKg: number;
  co2eTonnes: number;
  emissionFactorUsed: number;
  dataQualityScore: number;
  facilityId?: string;
  supplierId?: string;
}

export interface SupplierHotspot {
  supplierId: string;
  supplierName: string;
  tier: string;
  country: string;
  co2eTonnes: number;
  sharePct: number;
  verifiedSbti: boolean;
  primaryDataRatio: number;
}

export interface AnomalyAlert {
  eventId: string;
  timestamp: string;
  activityType: string;
  co2eKg: number;
  baselineMeanKg: number;
  zScore: number;
  severity: "medium" | "high";
  facilityId?: string;
  supplierId?: string;
}

export interface MonthlyBucket {
  month: string;
  scope1Tonnes: number;
  scope2Tonnes: number;
  scope3Tonnes: number;
  totalTonnes: number;
}

export interface ESGScorecard {
  overallScore: number;
  environmentalScore: number;
  socialScore: number;
  governanceScore: number;
  rating: string;
  scope1Tonnes: number;
  scope2Tonnes: number;
  scope3Tonnes: number;
  totalTonnes: number;
  carbonIntensityKgPerUnit: number;
  primaryDataSharePct: number;
  sbtiSupplierCoveragePct: number;
  greenFinanceReadinessPct: number;
  eligibleForGreenLoan: boolean;
}

const FACTORS: Record<string, number> = {
  natural_gas: 2.02,
  diesel_genset: 2.68,
  cold_chain_refrigerant: 1430.0,
  "grid_electricity:ID-JAVA-BALI": 0.78,
  "grid_electricity:ID-SUMATRA": 0.71,
  "grid_electricity:ID-KALIMANTAN": 0.84,
  "grid_electricity:SG": 0.408,
  "grid_electricity:DEFAULT": 0.52,
  renewable_ppa: 0.02,
  sea_freight: 0.016,
  rail_freight: 0.028,
  truck_diesel: 0.105,
  truck_ev: 0.032,
  air_freight: 0.602,
  raw_material_steel: 1.85,
  raw_material_packaging: 0.92,
};

const FREIGHT_TYPES = new Set([
  "sea_freight",
  "rail_freight",
  "truck_diesel",
  "truck_ev",
  "air_freight",
]);

export function resolveFactor(activityType: string, gridRegion = "ID-JAVA-BALI"): number {
  const normalized = activityType.trim().toLowerCase();
  if (normalized === "grid_electricity") {
    return FACTORS[`grid_electricity:${gridRegion}`] ?? FACTORS["grid_electricity:DEFAULT"];
  }
  return FACTORS[normalized] ?? 0;
}

export function calculateEventEmission(
  event: TelemetryEvent,
  facilitiesById: Record<string, Facility>,
  options?: { extraRenewablePct?: number; evFreightShiftPct?: number }
): EmissionRecord {
  const facility = event.facilityId ? facilitiesById[event.facilityId] : undefined;
  const activity = event.activityType.trim().toLowerCase();
  const baseFactor =
    event.emissionFactorOverride ?? resolveFactor(activity, facility?.gridRegion ?? "ID-JAVA-BALI");

  let amount = event.quantity;
  if (FREIGHT_TYPES.has(activity)) {
    amount =
      event.unit.toLowerCase() === "tonne_km"
        ? event.quantity
        : (event.distanceKm ?? 0) * (event.weightTonnes ?? 0);
  }

  let effectiveFactor = baseFactor;
  if (event.scope === "scope_2" && activity === "grid_electricity") {
    const baseRenewable = facility?.renewableSharePct ?? 0;
    const simulatedRenewable = Math.min(100, baseRenewable + (options?.extraRenewablePct ?? 0));
    const ratio = simulatedRenewable / 100;
    effectiveFactor = baseFactor * (1 - ratio) + FACTORS.renewable_ppa * ratio;
  } else if (activity === "truck_diesel" && (options?.evFreightShiftPct ?? 0) > 0) {
    const shift = Math.min(100, Math.max(0, options?.evFreightShiftPct ?? 0)) / 100;
    effectiveFactor = baseFactor * (1 - shift) + FACTORS.truck_ev * shift;
  }

  const co2eKg = amount * effectiveFactor;
  return {
    eventId: event.eventId,
    timestamp: event.timestamp,
    month: event.timestamp.slice(0, 7),
    scope: event.scope,
    activityType: activity,
    co2eKg: Number(co2eKg.toFixed(2)),
    co2eTonnes: Number((co2eKg / 1000).toFixed(4)),
    emissionFactorUsed: Number(effectiveFactor.toFixed(4)),
    dataQualityScore: event.dataQualityScore,
    facilityId: event.facilityId,
    supplierId: event.supplierId,
  };
}

export function detectAnomalies(records: EmissionRecord[], zThreshold = 2.0): AnomalyAlert[] {
  const groups = new Map<string, EmissionRecord[]>();
  for (const r of records) {
    const list = groups.get(r.activityType) ?? [];
    list.push(r);
    groups.set(r.activityType, list);
  }

  const alerts: AnomalyAlert[] = [];
  for (const [activityType, items] of groups.entries()) {
    if (items.length < 3) continue;
    const mean = items.reduce((acc, item) => acc + item.co2eKg, 0) / items.length;
    const variance =
      items.reduce((acc, item) => acc + (item.co2eKg - mean) ** 2, 0) / items.length;
    const stdev = Math.sqrt(variance);
    if (stdev <= 1e-9) continue;

    for (const item of items) {
      const z = (item.co2eKg - mean) / stdev;
      if (z >= zThreshold) {
        alerts.push({
          eventId: item.eventId,
          timestamp: item.timestamp,
          activityType,
          co2eKg: Number(item.co2eKg.toFixed(2)),
          baselineMeanKg: Number(mean.toFixed(2)),
          zScore: Number(z.toFixed(2)),
          severity: z >= zThreshold + 0.75 ? "high" : "medium",
          facilityId: item.facilityId,
          supplierId: item.supplierId,
        });
      }
    }
  }
  return alerts.sort((a, b) => b.zScore - a.zScore);
}

export function aggregateTelemetry(
  events: TelemetryEvent[],
  facilities: Facility[],
  suppliers: Supplier[],
  options?: { extraRenewablePct?: number; evFreightShiftPct?: number }
): {
  records: EmissionRecord[];
  monthlySeries: MonthlyBucket[];
  supplierHotspots: SupplierHotspot[];
  anomalies: AnomalyAlert[];
  scorecard: ESGScorecard;
} {
  const facilitiesById = Object.fromEntries(facilities.map((f) => [f.facilityId, f]));
  const suppliersById = Object.fromEntries(suppliers.map((s) => [s.supplierId, s]));

  const seen = new Set<string>();
  const uniqueEvents = events.filter((ev) => {
    if (seen.has(ev.eventId)) return false;
    seen.add(ev.eventId);
    return true;
  });

  const records = uniqueEvents.map((ev) => calculateEventEmission(ev, facilitiesById, options));

  let scope1 = 0;
  let scope2 = 0;
  let scope3 = 0;
  const monthMap = new Map<string, MonthlyBucket>();
  const supplierMap = new Map<string, number>();

  for (const r of records) {
    if (r.scope === "scope_1") scope1 += r.co2eTonnes;
    if (r.scope === "scope_2") scope2 += r.co2eTonnes;
    if (r.scope === "scope_3") scope3 += r.co2eTonnes;

    const bucket = monthMap.get(r.month) ?? {
      month: r.month,
      scope1Tonnes: 0,
      scope2Tonnes: 0,
      scope3Tonnes: 0,
      totalTonnes: 0,
    };
    if (r.scope === "scope_1") bucket.scope1Tonnes += r.co2eTonnes;
    if (r.scope === "scope_2") bucket.scope2Tonnes += r.co2eTonnes;
    if (r.scope === "scope_3") bucket.scope3Tonnes += r.co2eTonnes;
    bucket.totalTonnes += r.co2eTonnes;
    monthMap.set(r.month, bucket);

    if (r.supplierId) {
      supplierMap.set(r.supplierId, (supplierMap.get(r.supplierId) ?? 0) + r.co2eTonnes);
    }
  }

  const totalSupplierTonnes = Array.from(supplierMap.values()).reduce((a, b) => a + b, 0);
  const supplierHotspots: SupplierHotspot[] = Array.from(supplierMap.entries())
    .sort((a, b) => b[1] - a[1])
    .map(([supplierId, co2eTonnes]) => {
      const sup = suppliersById[supplierId];
      return {
        supplierId,
        supplierName: sup?.name ?? supplierId,
        tier: sup?.tier ?? "unknown",
        country: sup?.country ?? "Unknown",
        co2eTonnes: Number(co2eTonnes.toFixed(2)),
        sharePct: totalSupplierTonnes > 0 ? Number(((co2eTonnes / totalSupplierTonnes) * 100).toFixed(1)) : 0,
        verifiedSbti: sup?.verifiedSbti ?? false,
        primaryDataRatio: sup?.primaryDataRatio ?? 0,
      };
    });

  const anomalies = detectAnomalies(records);
  const totalTonnes = scope1 + scope2 + scope3;
  const totalUnits = facilities.reduce((acc, f) => acc + f.productionUnits, 0) || 1;
  const intensity = (totalTonnes * 1000) / totalUnits;
  const avgRenewable =
    facilities.length > 0
      ? Math.min(
          100,
          facilities.reduce((acc, f) => acc + f.renewableSharePct, 0) / facilities.length +
            (options?.extraRenewablePct ?? 0)
        )
      : 0;
  const primaryRecords = records.filter((r) => r.dataQualityScore >= 4).length;
  const primaryShare = records.length > 0 ? (primaryRecords / records.length) * 100 : 0;
  const sbtiCoverage =
    suppliers.length > 0
      ? (suppliers.filter((s) => s.verifiedSbti).length / suppliers.length) * 100
      : 0;

  const intensityComponent = Math.max(0, Math.min(100, 100 - intensity * 0.6));
  const envScore = Math.max(
    0,
    Math.min(
      100,
      0.45 * intensityComponent +
        0.35 * avgRenewable +
        0.2 * primaryShare -
        Math.min(20, anomalies.length * 4)
    )
  );
  const socialScore =
    suppliers.length > 0
      ? Math.max(
          0,
          Math.min(
            100,
            suppliers.reduce((acc, s) => acc + s.esgAuditScore, 0) / suppliers.length -
              (suppliers.reduce((acc, s) => acc + s.safetyIncidentRate, 0) / suppliers.length) * 4.5
          )
        )
      : 70;
  const govScore =
    suppliers.length > 0
      ? Math.max(
          0,
          Math.min(
            100,
            0.55 *
              (suppliers.reduce((acc, s) => acc + s.governanceTransparencyScore, 0) /
                suppliers.length) +
              0.25 * sbtiCoverage +
              0.2 * primaryShare
          )
        )
      : 70;

  const overallScore = 0.5 * envScore + 0.25 * socialScore + 0.25 * govScore;
  const rating =
    overallScore >= 85
      ? "AAA"
      : overallScore >= 75
        ? "AA"
        : overallScore >= 65
          ? "A"
          : overallScore >= 55
            ? "BBB"
            : overallScore >= 45
              ? "BB"
              : overallScore >= 35
                ? "B"
                : "CCC";

  const checksPassed = [
    scope1 > 0 && scope2 > 0 && scope3 > 0,
    primaryShare >= 50,
    avgRenewable >= 25,
    sbtiCoverage >= 30,
  ].filter(Boolean).length;
  const greenFinanceReadinessPct = (checksPassed / 4) * 100;

  return {
    records,
    monthlySeries: Array.from(monthMap.values()).sort((a, b) => a.month.localeCompare(b.month)),
    supplierHotspots,
    anomalies,
    scorecard: {
      overallScore: Number(overallScore.toFixed(1)),
      environmentalScore: Number(envScore.toFixed(1)),
      socialScore: Number(socialScore.toFixed(1)),
      governanceScore: Number(govScore.toFixed(1)),
      rating,
      scope1Tonnes: Number(scope1.toFixed(2)),
      scope2Tonnes: Number(scope2.toFixed(2)),
      scope3Tonnes: Number(scope3.toFixed(2)),
      totalTonnes: Number(totalTonnes.toFixed(2)),
      carbonIntensityKgPerUnit: Number(intensity.toFixed(2)),
      primaryDataSharePct: Number(primaryShare.toFixed(1)),
      sbtiSupplierCoveragePct: Number(sbtiCoverage.toFixed(1)),
      greenFinanceReadinessPct,
      eligibleForGreenLoan: greenFinanceReadinessPct >= 75,
    },
  };
}
