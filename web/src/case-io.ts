/**
 * Save and load a case as JSON, in the same format as case_io.py: files saved by the
 * Streamlit app open here and the other way round. Inputs only; results are recalculated.
 */
import { constraints, organs, reirradiationTypes } from "./clinical";
import { parseNumber } from "./format";

export const MIN_COURSES = 2;
export const MAX_COURSES = 6;

export type Mode = "Re-irradiation" | "Standard Comparison";

export interface ScheduleForm { dose: string; fractions: string; lql: boolean }

/** Form contents. Numbers are kept as typed until they are read. */
export interface CaseForm {
  mode: Mode;
  /** Schedules of Standard Comparison, kept apart from the courses. */
  schedules: ScheduleForm[];
  organ: string;
  ab: string;
  type: string;
  courses: (ScheduleForm & { technique: string })[];
  /** One per previous course. */
  recovery: string[];
  /** Months between consecutive courses; empty if not known. */
  intervals: string[];
  /** Answer to INTERVAL_QUESTION, null if not answered. */
  longInterval: boolean | null;
  caseId: string;
  metric: string;
  notes: string;
}

export class CaseError extends Error {}

export const defaultMetric = (organ: string) => constraints[organ]?.metric ?? "Dmax";

const read = (text: string) => parseNumber(text).value;

/** `lql` must say whether LQL is applied, not only ticked. */
export function buildCase(form: CaseForm, now = new Date()): string {
  const local = new Date(now.getTime() - now.getTimezoneOffset() * 60_000);
  const common = {
    format: "radcomp-case",
    version: 1,
    saved_at: local.toISOString().slice(0, 19),
    mode: form.mode,
    organ: form.organ,
    alpha_beta: read(form.ab),
  };
  const course = (c: ScheduleForm) => ({ total_dose: read(c.dose), fractions: read(c.fractions), lql: c.lql });
  const content = form.mode === "Standard Comparison" ? { courses: form.schedules.map(course) } : {
    courses: form.courses.map((c) => ({ ...course(c), technique: c.technique })),
    recovery_percentages: form.recovery.map(read),
    reirradiation_type: form.type,
    interval_at_least_12_months: form.longInterval,
    report: {
      case_id: form.caseId,
      intervals_months: form.intervals.map(read),
      dose_metric: form.metric,
      notes: form.notes,
    },
  };
  return JSON.stringify({ ...common, ...content }, null, 2);
}

/** Reads a case file: the fields of its mode. Throws a CaseError with every problem found. */
export function parseCase(raw: string): Partial<CaseForm> {
  let data: any;
  try {
    data = JSON.parse(raw);
  } catch {
    throw new CaseError("The file is not valid JSON.");
  }
  if (data?.format !== "radcomp-case") throw new CaseError("The file is not a RadComp case.");
  if (data.version !== 1) throw new CaseError(`Unsupported case version: ${data.version}.`);
  if (data.mode !== "Re-irradiation" && data.mode !== "Standard Comparison") {
    throw new CaseError(`Unknown calculation mode: ${data.mode}.`);
  }
  if (!Object.hasOwn(organs, data.organ)) throw new CaseError(`Unknown organ or tissue: ${data.organ}.`);
  const list = data.courses;
  if (!Array.isArray(list) || list.length < MIN_COURSES || list.length > MAX_COURSES) {
    throw new CaseError(`The case must have ${MIN_COURSES} to ${MAX_COURSES} courses.`);
  }

  const errors: string[] = [];
  const number = (value: unknown, name: string, min: number, max = Infinity, integer = false) => {
    if (typeof value !== "number") errors.push(`${name} must be a number.`);
    else if (integer && !Number.isInteger(value)) errors.push(`${name} must be a whole number.`);
    else if (value < min) errors.push(`${name} must be ≥ ${min}.`);
    else if (value > max) errors.push(`${name} must be ≤ ${max}.`);
    return String(value);
  };
  const text = (value: unknown, name: string) => {
    if (value === null || value === undefined) return "";
    if (typeof value !== "string") errors.push(`${name} must be text.`);
    return String(value);
  };
  const values = (value: unknown, name: string): unknown[] => {
    if (Array.isArray(value) && value.length === list.length - 1) return value;
    errors.push(`${name} must have ${list.length - 1} values.`);
    return [];
  };

  const common = { mode: data.mode, organ: data.organ, ab: number(data.alpha_beta, "Alpha/beta", 0.5, 20) };
  const schedules = list.map((c: any, i: number): ScheduleForm => ({
    dose: number(c?.total_dose, `Course ${i + 1} total dose`, 0),
    fractions: number(c?.fractions, `Course ${i + 1} fractions`, 1, Infinity, true),
    lql: Boolean(c?.lql),
  }));
  if (data.mode === "Standard Comparison") {
    if (errors.length) throw new CaseError(errors.join(" "));
    return { ...common, schedules };
  }

  const report = data.report ?? {};
  const form = {
    ...common,
    type: data.reirradiation_type,
    courses: schedules.map((c, i) => ({
      ...c,
      technique: text(list[i]?.technique, `Course ${i + 1} technique`),
    })),
    recovery: values(data.recovery_percentages, "recovery_percentages")
      .map((v, i) => number(v, `Recovery of RT${i + 1}`, 0, 100, true)),
    intervals: values(report.intervals_months ?? list.slice(1).map(() => null), "intervals_months")
      .map((v, i) => (v === null ? "" : number(v, `Interval ${i + 1}`, 0, Infinity, true))),
    // Cases saved before this question existed do not have it
    longInterval: (data.interval_at_least_12_months ?? null) as boolean | null,
    caseId: text(report.case_id, "Case identifier"),
    metric: text(report.dose_metric, "Dose metric") || defaultMetric(data.organ),
    notes: text(report.notes, "Notes"),
  };
  if (form.longInterval !== null && typeof form.longInterval !== "boolean") {
    errors.push("interval_at_least_12_months must be true, false or null.");
  }
  if (!Object.hasOwn(reirradiationTypes, form.type)) {
    errors.push(`Unknown re-irradiation classification: ${form.type}.`);
  }
  if (errors.length) throw new CaseError(errors.join(" "));
  return form;
}
