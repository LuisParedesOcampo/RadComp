/** Everything the re-irradiation screen shows for a case. Port of the logic in main.py. */
import { constraints, recoveryReferences, reirradiationTypes, type Constraint, type Organ } from "./clinical";
import {
  biologyCalculation, classifyRatio, cumulativeBed, cumulativeEqd2, doseBudget, effectiveBed,
  eqd2FromBed, publishedRecovery, recoveryOrderIssues,
  type Biology, type Course, type DoseBudget, type RatioClass,
} from "./radcalc";

const BUDGET_FRACTIONS = [1, 3, 5, 10, 15, 25];

export interface CaseInput {
  organ: string;
  ab: number;
  type: string;
  /** Oldest first; the last one is the planned course. */
  courses: Course[];
  /** From each previous course to the planned one; null if not entered. */
  months: (number | null)[];
}

export interface CourseResult extends Biology, Course {
  name: string;
  effectiveBed: number;
  effectiveEqd2: number;
}

/** Which of the two limits applies and why; null when the organ does not have two different ones. */
export type LimitChoice = "pending" | "order" | "first" | "short" | "recovery" | "reirradiation" | null;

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
  choice: LimitChoice;
  /** Which limit is in use and why, or null if there is nothing to say. */
  limitNotice: string | null;
  /** Why there is no comparison with a constraint. */
  notEvaluated: "category" | "interval" | "order" | "target" | "no-constraint" | null;
  orderIssues: [number, number][];
  monthsWarning: string | null;
  /** Previous courses with recovery assumed less than 6 months before the planned one. */
  shortIntervals: { name: string; months: number }[];
}

/** α/β that decides when LQL is offered: the lowest of the organ's and those of its limits. */
export function lqlAlphaBeta(organ: string, ab: number): number {
  const constraint = constraints[organ];
  return Math.min(ab, constraint?.ab ?? ab, constraint?.normal_limit?.ab ?? ab);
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

  const evaluated = reirradiationTypes[input.type].cumulative;
  const choice = evaluated ? limitChoice(constraints[organ], previous, input.months) : null;
  const constraint = applicableConstraint(constraints[organ], choice);
  let comparison: Comparison | null = null;
  let notEvaluated: Analysis["notEvaluated"] = null;
  if (!evaluated) {
    notEvaluated = "category";
  } else if (choice === "pending") {
    notEvaluated = "interval";
  } else if (choice === "order") {
    notEvaluated = "order";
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

  return {
    courses, bed, eqd2, comparison, notEvaluated, choice,
    limitNotice: limitNotice(constraints[organ], choice, lastInterval(previous, input.months)),
    monthsWarning: monthsOrderWarning(recoveryOrderIssues(input.months)),
    orderIssues: recoveryOrderIssues(previous.map((c) => c.recovery ?? 0)),
    shortIntervals: previous.flatMap((c, i) => {
      const months = input.months[i];
      return (c.recovery ?? 0) > 0 && months !== null && months < 6 ? [{ name: c.name, months }] : [];
    }),
  };
}

/** Port of limit_choice in clinical_data.py. Courses with no dose to the organ do not count. */
export function limitChoice(
  constraint: Constraint | undefined, previous: Course[], months: (number | null)[],
): LimitChoice {
  if (!constraint) return null;
  if (recoveryOrderIssues(months).length) return "order";
  if (!constraint.min_interval_months) return null;
  const last = previous.map((c) => c.totalDose > 0).lastIndexOf(true);
  if (last < 0) return "first";
  if (months[last] === null) return "pending";
  if (lastInterval(previous, months)! < constraint.min_interval_months) return "short";
  return previous.some((c) => c.totalDose > 0 && c.recovery! > 0) ? "recovery" : "reirradiation";
}

/** Months from the most recent course that irradiated the organ, or null. */
export function lastInterval(previous: Course[], months: (number | null)[]): number | null {
  const known = months.filter((m, i) => m !== null && previous[i].totalDose > 0) as number[];
  return known.length ? Math.min(...known) : null;
}

export const usesNormalLimit = (choice: LimitChoice) => choice === "first" || choice === "short" || choice === "recovery";

/** The limit to compare with, or undefined while the months are missing or impossible. */
export function applicableConstraint(constraint: Constraint | undefined, choice: LimitChoice): Constraint | undefined {
  if (choice === "pending" || choice === "order") return undefined;
  return usesNormalLimit(choice) ? { ...constraint!, ...constraint!.normal_limit! } : constraint;
}

/** Warning to show before a recovery percentage is entered. Port of recovery_limit_note. */
export function recoveryLimitNote(constraint: Constraint | undefined): string | null {
  if (!constraint?.min_interval_months) return null;
  return "If you enter a recovery percentage, the limit will be stricter: RadComp will use the normal limit, " +
    `${constraint.normal_limit!.eqd2} Gy, instead of the re-irradiation limit, ${constraint.eqd2} Gy, as it does when less than ` +
    `${constraint.min_interval_months} months have passed. The re-irradiation limit already allows for some recovery, ` +
    "so using both would count it twice.";
}

/** Port of limit_notice in clinical_data.py. */
function limitNotice(constraint: Constraint | undefined, choice: LimitChoice, months: number | null): string | null {
  if (choice === null || choice === "pending" || choice === "order") return null;
  const { min_interval_months: minimum, normal_limit: normalLimit, interval_from_source: fromSource, eqd2 } = constraint!;
  const normal = `Limit in use: ${normalLimit!.eqd2} Gy, the normal limit, because`;
  const reirradiation = `${eqd2} Gy`;
  const elapsed = `${months} month${months === 1 ? "" : "s"}`;
  switch (choice) {
    case "first": return `${normal} no previous course gave dose to this organ.`;
    case "short": return `${normal} the last treatment that irradiated this organ was ${elapsed} before. The ` +
      `re-irradiation limit, ${reirradiation}, applies only from ${minimum} months` +
      `${fromSource ? "" : " (a RadComp precaution, its source does not state a minimum interval)"}.`;
    case "recovery": return `${normal} you entered a recovery percentage. The re-irradiation limit, ${reirradiation}, ` +
      "already allows for some recovery, so using both would count it twice. It applies only with 0% in every previous course.";
    case "reirradiation": return `Limit in use: ${reirradiation}, the re-irradiation limit, because the last treatment ` +
      `that irradiated this organ was ${elapsed} before (minimum ${minimum}) and no recovery was entered.`;
  }
}

/** Port of months_order_warning. */
function monthsOrderWarning(pairs: [number, number][]): string | null {
  if (!pairs.length) return null;
  return "Check the months: a more recent course cannot be further from the planned course than an older one (" +
    `${pairs.map(([i, j]) => `RT${j} > RT${i}`).join(", ")}). Until this is corrected the cumulative dose is not ` +
    "compared and the PDF report is not available.";
}

/** Error of each months field that is longer than the one of an older course. */
export function monthsOrderErrors(months: (number | null)[], planned: string): (string | null)[] {
  const issues = recoveryOrderIssues(months);
  return months.map((_, k) => {
    const older = issues.filter(([, j]) => j === k + 1).map(([i]) => i);
    if (!older.length) return null;
    const i = older.reduce((a, b) => (months[b - 1]! < months[a - 1]! ? b : a));
    return `Cannot be longer than from RT${i} to ${planned} (${months[i - 1]}).`;
  });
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
export function suggestedLimit({ limit, limit_type, limit_unit, limit_source }: Organ): string {
  if (limit === null) return "No suggested dose limit in the database for this selection.";
  if (limit_unit === "%") return `Suggested Limit: ${limit_type} ≤ ${limit}% of the organ volume (${limit_source})`;
  return `Suggested Dose Limit: ${limit} Gy ${limit_type} (${limit_source})`;
}
