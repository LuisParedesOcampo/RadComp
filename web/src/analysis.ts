/** Everything the re-irradiation screen shows for a case. Port of the logic in main.py. */
import { constraints, recoveryReferences, reirradiationTypes, type Constraint, type Organ } from "./clinical";
import { fixed } from "./format";
import {
  biologyCalculation, classifyRatio, cumulativeBed, cumulativeEqd2, doseBudget, effectiveBed,
  eqd2FromBed, maxPhysicalDose, publishedRecovery, recoveryOrderIssues,
  type Biology, type Course, type DoseBudget, type DoseCaps, type RatioClass,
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
  /** Cumulative EQD2 with LQ and the α/β of the constraint. */
  eqd2: number;
  ratio: number;
  /** Traffic light: that of the ratio, or a worse one because of `cause`. */
  ratioClass: RatioClass;
  /** What the sum does not show and changes the light: the planned course alone, or the conditions of the limit. */
  cause: "course" | "conditions" | null;
  courseNotices: string[];
  margin: number;
  /** false when `eqd2` is not the cumulative EQD2 shown, because of another α/β or LQL. */
  sameSum: boolean;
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

/** LQL is offered when the dose per fraction exceeds dT = 2·α/β. */
export function lqlOffered(totalDose: number, fractions: number, ab: number): boolean {
  return totalDose / fractions > 2 * ab;
}

/** BED and EQD2 of one course or schedule, or undefined while its own dose, fractions or α/β are missing. */
export function courseBiology(totalDose: number | null, fractions: number | null, useLql: boolean, ab: number | null): Biology | undefined {
  if (totalDose === null || fractions === null || ab === null) return undefined;
  return biologyCalculation(totalDose, fractions, ab, useLql && lqlOffered(totalDose, fractions, ab));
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
    const useLql = c.useLql && lqlOffered(c.totalDose, c.fractions, ab);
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
    // Always with LQ, the more conservative model, and the α/β of the constraint
    const lqCourses = courses.map((c) => ({ ...c, useLql: false }));
    const compared = cumulativeEqd2(lqCourses, constraint.ab);
    const sameSum = Math.abs(constraint.ab - ab) <= 1e-9 && !courses.some((c) => c.useLql);
    const ratio = compared / constraint.eqd2;
    const fractions = [...new Set([...BUDGET_FRACTIONS, planned.fractions])].sort((a, b) => a - b);
    const { above, conditions } = courseChecks(constraint, choice, courses);
    const sumClass = classifyRatio(ratio);
    const cause = above && sumClass !== "above" ? "course" : conditions.length && sumClass === "within" ? "conditions" : null;
    comparison = {
      constraint, eqd2: compared, ratio, cause,
      ratioClass: cause === "course" ? "above" : cause === "conditions" ? "borderline" : sumClass,
      courseNotices: above ? [above, ...conditions] : conditions,
      margin: compared - constraint.eqd2, sameSum,
      budget: doseBudget(lqCourses.slice(0, -1), constraint.eqd2, constraint.ab, fractions, false,
        plannedDoseCaps(constraint, choice, previous)),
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

/** Port of course_checks: what the sum cannot show when the re-irradiation limit is in use. Always LQ. */
export function courseChecks(
  constraint: Constraint, choice: LimitChoice, courses: (Course & { name: string })[],
): { above: string | null; conditions: string[] } {
  if (choice !== "reirradiation") return { above: null, conditions: [] };
  const planned = courses[courses.length - 1];
  const normal = constraint.normal_limit!;
  const { eqd2 } = biologyCalculation(planned.totalDose, planned.fractions, normal.ab);
  const above = eqd2 > normal.eqd2 + 1e-9
    ? `${planned.name} on its own gives ${fixed(eqd2)} Gy EQD2 (α/β = ${normal.ab} Gy), above the normal limit, ` +
      `${normal.eqd2} Gy. The planned course must stay within the normal limit, even when the sum is below the ` +
      "re-irradiation limit."
    : null;
  const rules = constraint.course_conditions;
  if (!rules) return { above, conditions: [] };
  const conditions: string[] = [];
  const results = courses.map((c) => biologyCalculation(c.totalDose, c.fractions, constraint.ab));
  const plannedEqd2 = results[results.length - 1].eqd2;
  const total = results.reduce((sum, r) => sum + r.eqd2, 0);
  // The conditions belong to the re-irradiation limit, not needed while the sum is within the normal one
  if (total <= normal.eqd2 + 1e-9) return { above, conditions: [] };
  const high = courses.flatMap((c, i) =>
    results[i].bed > rules.max_course_bed + 1e-9 ? [`${c.name} gives ${fixed(results[i].bed)} Gy₂`] : []);
  if (high.length) {
    conditions.push(`The re-irradiation limit was reported for courses of at most ${rules.max_course_bed} Gy₂ BED each ` +
      `(${rules.max_course_bed_source}): ${high.join(", ")}.`);
  }
  if (planned.fractions <= rules.sbrt_max_fractions &&
      (plannedEqd2 > rules.sbrt_max_eqd2 + 1e-9 || plannedEqd2 > rules.sbrt_max_share * total + 1e-9)) {
    conditions.push(`For SBRT re-irradiation (1 to ${rules.sbrt_max_fractions} fractions), the planned course should give ` +
      `at most ${rules.sbrt_max_eqd2} Gy EQD2 and at most ${100 * rules.sbrt_max_share}% of the total ` +
      `(${rules.sbrt_source}): ${planned.name} gives ${fixed(plannedEqd2)} Gy, ${fixed((100 * plannedEqd2) / total, 1)}%.`);
  }
  return { above, conditions };
}

/** Port of planned_dose_caps: the rules of courseChecks for the dose budget. */
function plannedDoseCaps(constraint: Constraint, choice: LimitChoice, previous: Course[]): DoseCaps | null {
  if (choice !== "reirradiation") return null;
  const { ab, normal_limit: normal, course_conditions: rules } = constraint;
  return (fractions, previousEqd2) => {
    const limit = maxPhysicalDose(normal!.eqd2 * (1 + 2 / normal!.ab), fractions, normal!.ab);
    if (!rules) return [limit, limit];
    let bed = rules.max_course_bed;
    if (previous.some((c) => biologyCalculation(c.totalDose, c.fractions, ab).bed > bed + 1e-9)) {
      bed = 0;
    } else if (fractions <= rules.sbrt_max_fractions) {
      const share = rules.sbrt_max_share;
      bed = Math.min(bed, Math.min(rules.sbrt_max_eqd2, (previousEqd2 * share) / (1 - share)) * (1 + 2 / ab));
    }
    // The conditions do not apply while the sum is within the normal limit
    bed = Math.max(bed, (normal!.eqd2 - previousEqd2) * (1 + 2 / ab));
    return [Math.min(limit, maxPhysicalDose(bed, fractions, ab)), limit];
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
export function suggestedLimit({ limit, limit_type, limit_unit, limit_source, limit_reviewed }: Organ): string {
  if (limit === null) return "No suggested dose limit in the database for this selection.";
  if (limit_unit === "%") return `Suggested Limit: ${limit_type} ≤ ${limit}% of the organ volume (${limit_source}). Last reviewed: ${limit_reviewed}.`;
  return `Suggested Dose Limit: ${limit} Gy ${limit_type} (${limit_source}). Last reviewed: ${limit_reviewed}.`;
}

export interface LimitCheck {
  /** EQD2 with LQ and the α/β of the database, whatever is shown. */
  eqd2: number;
  ratio: number;
  ratioClass: RatioClass;
}

/** Limit in Gy of Standard Comparison, or null when there is none or it is a volume (V20), not a dose. */
export const doseLimit = ({ limit, limit_unit }: Organ) => (limit_unit === "%" ? null : limit);

/** Which dose of the organ its limit refers to. The surrogate limit of the brain is one of maximum dose. */
export function doseToEnter({ limit, limit_type, limit_unit }: Organ): string {
  if (limit === null || limit_unit === "%") return "Total dose";
  return limit_type === "Dmean" ? "MEAN dose" : "Maximum dose";
}

/** One schedule against the first-course limit of the organ. */
export function checkLimit(organ: Organ, totalDose: number, fractions: number): LimitCheck | null {
  const limit = doseLimit(organ);
  if (limit === null) return null;
  const { eqd2 } = biologyCalculation(totalDose, fractions, organ.ab);
  return { eqd2, ratio: eqd2 / limit, ratioClass: classifyRatio(eqd2 / limit) };
}
