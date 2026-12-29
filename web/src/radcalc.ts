/**
 * Radiobiological calculation core. Port of radcalc.py: same formulas, same order of
 * operations. tests/radcalc.test.ts compares it with results exported from Python.
 */

export const GREEN_RATIO = 0.9; // ratio < 0.9  -> within constraint
export const LIMIT_RATIO = 1.0; // ratio >= 1.0 -> above constraint

export interface Course {
  totalDose: number;
  fractions: number;
  useLql: boolean;
  /** null for the planned course, which always counts at 100%. */
  recovery: number | null;
}

export interface Biology {
  bed: number;
  eqd2: number;
  dosePerFraction: number;
}

export type RatioClass = "within" | "borderline" | "above";

/** BED and EQD2 with LQ, or LQL (Astrahan 2008) above dT = 2·α/β when useLql is set. */
export function biologyCalculation(
  totalDose: number, fractions: number, ab: number, useLql = false,
): Biology {
  if (fractions <= 0 || ab <= 0) return { bed: 0, eqd2: 0, dosePerFraction: 0 };
  const d = totalDose / fractions;
  const dt = 2 * ab;
  let bed: number;
  if (useLql && d > dt) {
    const upToThreshold = dt * (1 + dt / ab);
    const linear = (d - dt) * (1 + (2 * dt) / ab);
    bed = (upToThreshold + linear) * fractions;
  } else {
    bed = totalDose * (1 + d / ab);
  }
  return { bed, eqd2: eqd2FromBed(bed, ab), dosePerFraction: d };
}

/** Largest total physical dose whose BED stays within the budget (inverse of the above). */
export function maxPhysicalDose(
  bedBudget: number, fractions: number, ab: number, useLql = false,
): number {
  if (bedBudget <= 0 || fractions <= 0 || ab <= 0) return 0;
  const n = fractions;
  const totalLq = ((n * ab) / 2) * (-1 + Math.sqrt(1 + (4 * bedBudget) / (n * ab)));
  const dt = 2 * ab;
  if (useLql && totalLq / n > dt) {
    const base = dt * (1 + dt / ab);
    const slope = 1 + (2 * dt) / ab;
    const d = dt + (bedBudget / n - base) / slope;
    if (d > dt) return d * n;
  }
  return totalLq;
}

export function eqd2FromBed(bed: number, ab: number): number {
  return bed / (1 + 2 / ab);
}

export function effectiveBed(bed: number, recovery: number | null): number {
  return recovery === null ? bed : bed * (1 - recovery / 100);
}

/** Peak-to-peak sum. Each recovery reduces only its own course; they are not chained. */
export function cumulativeBed(courses: Course[], ab: number): number {
  return courses.reduce((total, c) =>
    total + effectiveBed(biologyCalculation(c.totalDose, c.fractions, ab, c.useLql).bed, c.recovery), 0);
}

export function cumulativeEqd2(courses: Course[], ab: number): number {
  return eqd2FromBed(cumulativeBed(courses, ab), ab);
}

/** Pairs [i, j] (from 1) where the more recent course j has a higher value (recovery or months) than the older i. */
export function recoveryOrderIssues(values: (number | null)[]): [number, number][] {
  const issues: [number, number][] = [];
  values.forEach((older, i) => {
    for (let j = i + 1; j < values.length; j++) {
      const recent = values[j];
      if (older !== null && recent !== null && recent > older) issues.push([i + 1, j + 1]);
    }
  });
  return issues;
}

export function classifyRatio(ratio: number): RatioClass {
  if (ratio < GREEN_RATIO) return "within";
  return ratio < LIMIT_RATIO ? "borderline" : "above";
}

/** Rounds down to 2 decimals, so that the maximum doses shown never overshoot. */
export function floor2(value: number): number {
  return Math.floor(value * 100) / 100;
}

export interface BudgetRow {
  fractions: number;
  maxGreen: number;
  maxGreenPerFx: number;
  maxLimit: number;
  maxLimitPerFx: number;
}

export interface DoseBudget {
  previousEqd2: number;
  budgetEqd2: number;
  rows: BudgetRow[];
}

/** Highest physical dose of the planned course on its own: [to stay green, to stay below the limit]. */
export type DoseCaps = (fractions: number, previousEqd2: number) => [number, number];

/** Remaining margin for the planned course, with the α/β of the constraint. */
export function doseBudget(
  previous: Course[], limitEqd2: number, limitAb: number,
  fractionsList: number[], useLqlPlanned = false, caps: DoseCaps | null = null,
): DoseBudget {
  const previousEqd2 = cumulativeEqd2(previous, limitAb);
  const budgetEqd2 = limitEqd2 - previousEqd2;
  const greenEqd2 = GREEN_RATIO * limitEqd2 - previousEqd2;
  const factor = 1 + 2 / limitAb;
  const rows = budgetEqd2 <= 0 ? [] : fractionsList.map((fractions) => {
    const [capGreen, capLimit] = caps?.(fractions, previousEqd2) ?? [Infinity, Infinity];
    const green = Math.min(maxPhysicalDose(Math.max(greenEqd2, 0) * factor, fractions, limitAb, useLqlPlanned), capGreen);
    const limit = Math.min(maxPhysicalDose(budgetEqd2 * factor, fractions, limitAb, useLqlPlanned), capLimit);
    return {
      fractions,
      maxGreen: floor2(green),
      maxGreenPerFx: floor2(green / fractions),
      maxLimit: floor2(limit),
      maxLimitPerFx: floor2(limit / fractions),
    };
  });
  return { previousEqd2, budgetEqd2, rows };
}

/** Months from each previous course to the planned one; null if an interval is missing. */
export function monthsToPlanned(intervals: (number | null)[]): (number | null)[] {
  return intervals.map((_, k) =>
    intervals.slice(k).reduce<number | null>(
      (sum, m) => (sum === null || m === null ? null : sum + m), 0));
}

/** Published % for an interval: the last point already reached, without interpolation. */
export function publishedRecovery(points: number[][], months: number | null): number | null {
  if (months === null) return null;
  let value: number | null = null;
  for (const [pointMonths, pct] of [...points].sort((a, b) => a[0] - b[0])) {
    if (months >= pointMonths) value = pct;
  }
  return value;
}
