/** Everything the re-irradiation screen shows for a case. Port of the logic in main.py. */
import { constraints, recoveryReferences, reirradiationTypes, type Constraint, type Organ } from "./clinical";
import {
  biologyCalculation, classifyRatio, cumulativeBed, cumulativeEqd2, doseBudget, effectiveBed,
  eqd2FromBed, monthsToPlanned, publishedRecovery, recoveryOrderIssues,
  type Biology, type Course, type DoseBudget, type RatioClass,
} from "./radcalc";

const BUDGET_FRACTIONS = [1, 3, 5, 10, 15, 25];

export interface CaseInput {
  organ: string;
  ab: number;
  type: string;
  /** Oldest first; the last one is the planned course. */
  courses: Course[];
  intervals: (number | null)[];
  /** Answer to INTERVAL_QUESTION, null if missing. Only some limits need it. */
  longInterval: boolean | null;
}

export interface CourseResult extends Biology, Course {
  name: string;
  effectiveBed: number;
  effectiveEqd2: number;
}

export interface Comparison {
  constraint: Constraint;
  /** Cumulative EQD2 with the α/β of the constraint. */
  eqd2: number;
  ratio: number;
  ratioClass: RatioClass;
  margin: number;
  sameAb: boolean;
  budget: DoseBudget;
}

export interface Analysis {
  courses: CourseResult[];
  bed: number;
  eqd2: number;
  comparison: Comparison | null;
  /** Why there is no comparison with a constraint. */
  notEvaluated: "category" | "interval" | "target" | "no-constraint" | null;
  orderIssues: [number, number][];
  months: (number | null)[];
  /** Previous courses with recovery assumed less than 6 months before the planned one. */
  shortIntervals: { name: string; months: number }[];
}

export const hasRecovery = (courses: Pick<Course, "recovery">[]) => courses.some((c) => (c.recovery ?? 0) > 0);

/** α/β that decides when LQL is offered: the lower of the organ's and the constraint's. */
export function lqlAlphaBeta(organ: string, ab: number): number {
  return Math.min(ab, constraints[organ]?.ab ?? ab);
}

/** LQL is offered when the dose per fraction exceeds dT = 2·α/β. */
export function lqlOffered(totalDose: number, fractions: number, organ: string, ab: number): boolean {
  return totalDose / fractions > 2 * lqlAlphaBeta(organ, ab);
}

export function publishedForInterval(organ: string, months: number) {
  return (recoveryReferences[organ]?.references ?? []).map((ref) => ({
    label: ref.label.split(" (")[0],
    percentage: publishedRecovery(ref.points, months),
  }));
}

export function analyze(input: CaseInput): Analysis {
  const { organ, ab } = input;
  const courses = input.courses.map((c, i): CourseResult => {
    const useLql = c.useLql && lqlOffered(c.totalDose, c.fractions, organ, ab);
    const biology = biologyCalculation(c.totalDose, c.fractions, ab, useLql);
    const remaining = effectiveBed(biology.bed, c.recovery);
    return {
      ...c, ...biology, useLql, name: `RT${i + 1}`,
      effectiveBed: remaining, effectiveEqd2: eqd2FromBed(remaining, ab),
    };
  });
  const previous = courses.slice(0, -1);
  const planned = courses[courses.length - 1];
  const bed = cumulativeBed(courses, ab);
  const eqd2 = eqd2FromBed(bed, ab);

  const constraint = applicableConstraint(constraints[organ], input.longInterval, hasRecovery(input.courses));
  let comparison: Comparison | null = null;
  let notEvaluated: Analysis["notEvaluated"] = null;
  if (!reirradiationTypes[input.type].cumulative) {
    notEvaluated = "category";
  } else if (!constraint && constraints[organ]) {
    notEvaluated = "interval";
  } else if (!constraint) {
    notEvaluated = organ.includes("Tumor") ? "target" : "no-constraint";
  } else {
    // A constraint derived with another α/β is compared with the sum for that α/β
    const sameAb = Math.abs(constraint.ab - ab) <= 1e-9;
    const compared = sameAb ? eqd2 : cumulativeEqd2(courses, constraint.ab);
    const ratio = compared / constraint.eqd2;
    const fractions = [...new Set([...BUDGET_FRACTIONS, planned.fractions])].sort((a, b) => a - b);
    comparison = {
      constraint, eqd2: compared, ratio, ratioClass: classifyRatio(ratio),
      margin: compared - constraint.eqd2, sameAb,
      budget: doseBudget(previous, constraint.eqd2, constraint.ab, fractions, planned.useLql),
    };
  }

  const months = monthsToPlanned(input.intervals);
  const complete = input.intervals.every((m) => m !== null);
  return {
    courses, bed, eqd2, comparison, notEvaluated, months,
    orderIssues: recoveryOrderIssues(previous.map((c) => c.recovery ?? 0)),
    shortIntervals: !complete ? [] : previous.flatMap((c, i) =>
      (c.recovery ?? 0) > 0 && months[i]! < 6 ? [{ name: c.name, months: months[i]! }] : []),
  };
}

/**
 * The limit to compare with. `longInterval` is the answer to INTERVAL_QUESTION, null if missing: then a
 * limit that depends on it is undefined. The maximum already allows for recovery, so it is used only
 * with 0% in every course. Port of applicable_constraint in clinical_data.py.
 */
export function applicableConstraint(constraint: Constraint | undefined, longInterval: boolean | null, anyRecovery: boolean) {
  if (!constraint?.min_interval_months || (longInterval && !anyRecovery)) return constraint;
  return longInterval === null ? undefined : { ...constraint, ...constraint.without_recovery! };
}

/** Which limit is in use and why, or null if there is nothing to say. Port of interval_notice. */
export function intervalNotice(organ: string, longInterval: boolean | null, anyRecovery: boolean): string | null {
  const constraint = constraints[organ];
  if (!constraint?.min_interval_months || longInterval === null) return null;
  const minimum = constraint.min_interval_months;
  const lower = `${constraint.without_recovery!.eqd2} Gy`;
  const maximum = `${constraint.eqd2} Gy`;
  if (!longInterval) {
    return `Limit in use: ${lower}, without recovery, because less than ${minimum} months have passed since the last ` +
      `treatment that irradiated this organ. The ${maximum} limit applies only from ${minimum} months.`;
  }
  return anyRecovery
    ? `Limit in use: ${lower}, without recovery, because you entered a recovery percentage. The ${maximum} limit ` +
      "already allows for some recovery, so using both would count it twice. It applies only with 0% in every previous course."
    : `Limit in use: ${maximum}, because ${minimum} months or more have passed since the last treatment that ` +
      "irradiated this organ and no recovery was entered. This limit already allows for some recovery.";
}

/** Warning when the last interval of the report contradicts the answer, or null. Port of interval_conflict. */
export function intervalConflict(organ: string, longInterval: boolean | null, intervals: (number | null)[]): string | null {
  const minimum = constraints[organ]?.min_interval_months;
  const last = intervals.at(-1) ?? null;
  if (!minimum || longInterval === null || last === null || (last >= minimum) === longInterval) return null;
  const count = intervals.length + 1;
  return `Check the interval: you answered ${longInterval ? "Yes" : "No"} to the question about the ${minimum} months, ` +
    `but the report says ${last} months from RT${count - 1} to RT${count}.` +
    (longInterval ? ` Yes is right only if RT${count - 1} gave almost no dose to this organ.` : "");
}

export interface Schedule { totalDose: number; fractions: number; useLql: boolean }

export interface ScheduleResult extends Biology, Schedule { name: string }

export const scheduleName = (index: number) => "ABCDEF"[index];

/** Standard Comparison: each schedule on its own, without summation. */
export function compareSchedules(schedules: Schedule[], ab: number): ScheduleResult[] {
  return schedules.map((s, i) => {
    const useLql = s.useLql && s.totalDose / s.fractions > 2 * ab;
    return { ...s, ...biologyCalculation(s.totalDose, s.fractions, ab, useLql), useLql, name: scheduleName(i) };
  });
}

/** First-course limit of the database, as shown in Standard Comparison. */
export function suggestedLimit({ limit, limit_type, limit_unit }: Organ): string {
  if (limit === null) return "No suggested dose limit in the database for this selection.";
  return limit_unit === "%"
    ? `Suggested Limit: ${limit_type} ≤ ${limit}% of the organ volume`
    : `Suggested Dose Limit: ${limit} Gy ${limit_type}`;
}
