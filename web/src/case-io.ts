/**
 * Save and load a case as JSON, in the same format as case_io.py: files saved by the
 * Streamlit app open here and the other way round. Inputs only; results are recalculated.
 */
import { constraints, organs, reirradiationTypes } from "./clinical";
import { parseNumber } from "./format";
import { monthsToPlanned } from "./radcalc";

export const MIN_COURSES = 2;
export const MAX_COURSES = 6;
export const MAX_STRUCTURES = 10;

export type Mode = "Re-irradiation" | "Standard Comparison";

export interface ScheduleForm { dose: string; fractions: string; lql: boolean }

/** A structure of Standard Comparison: its own α/β, and its own dose in each schedule. */
export interface StructureForm { organ: string; ab: string; doses: { dose: string; lql: boolean }[] }

/** Form contents. Numbers are kept as typed until they are read. */
export interface CaseForm {
  mode: Mode;
  /** Schedules of Standard Comparison, kept apart from the courses. */
  schedules: ScheduleForm[];
  /**
   * Structures of Standard Comparison after the first one, which is `organ`, `ab` and the doses of
   * `schedules`. All of them share the fractions of `schedules`.
   */
  extraStructures: StructureForm[];
  organ: string;
  ab: string;
  type: string;
  courses: (ScheduleForm & { technique: string })[];
  /** One per previous course. */
  recovery: string[];
  /** Months from each previous course to the planned one; empty if not entered. */
  months: string[];
  caseId: string;
  metric: string;
  notes: string;
}

/** All the structures of Standard Comparison, the first one included. */
export const structuresOf = (form: CaseForm): StructureForm[] => [
  { organ: form.organ, ab: form.ab, doses: form.schedules.map(({ dose, lql }) => ({ dose, lql })) },
  ...form.extraStructures,
];

/** The form with these structures. The doses of the courses belong to an organ, so they go with it. */
export function withStructures(form: CaseForm, [first, ...extraStructures]: StructureForm[]): CaseForm {
  const sameOrgan = first.organ === form.organ;
  return {
    ...form, organ: first.organ, ab: first.ab, extraStructures,
    schedules: form.schedules.map((s, i) => ({ ...s, ...first.doses[i] })),
    ...(sameOrgan ? {} : { metric: defaultMetric(first.organ), courses: withoutDoses(form.courses) }),
  };
}

export const withoutDoses = <T extends { dose: string; lql: boolean }>(list: T[]): T[] =>
  list.map((item) => ({ ...item, dose: "", lql: false }));

export class CaseError extends Error {}

export const defaultMetric = (organ: string) => constraints[organ]?.metric ?? "Dmax";

const read = (text: string) => parseNumber(text).value;

/** `lql` must say whether LQL is applied, not only ticked. */
export function buildCase(form: CaseForm, now = new Date()): string {
  const comparing = form.mode === "Standard Comparison";
  const local = new Date(now.getTime() - now.getTimezoneOffset() * 60_000);
  const common = {
    format: "radcomp-case",
    // Version 2 only when needed: a reader of version 1 would open it without the other structures
    version: comparing && form.extraStructures.length ? 2 : 1,
    saved_at: local.toISOString().slice(0, 19),
    mode: form.mode,
    organ: form.organ,
    alpha_beta: read(form.ab),
  };
  const course = (c: ScheduleForm) => ({ total_dose: read(c.dose), fractions: read(c.fractions), lql: c.lql });
  const content = comparing ? {
    courses: form.schedules.map(course),
    ...(form.extraStructures.length ? {
      extra_structures: form.extraStructures.map((s) => ({
        organ: s.organ, alpha_beta: read(s.ab), doses: s.doses.map((d) => ({ total_dose: read(d.dose), lql: d.lql })),
      })),
    } : {}),
  } : {
    courses: form.courses.map((c) => ({ ...course(c), technique: c.technique })),
    recovery_percentages: form.recovery.map(read),
    reirradiation_type: form.type,
    months_to_planned: form.months.map(read),
    report: {
      case_id: form.caseId,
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
  if (data.version !== 1 && data.version !== 2) throw new CaseError(`Unsupported case version: ${data.version}.`);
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
    const extras = data.version === 2 ? data.extra_structures : [];
    if (!Array.isArray(extras) || extras.length >= MAX_STRUCTURES) {
      throw new CaseError(`The case must have at most ${MAX_STRUCTURES} structures.`);
    }
    const extraStructures = extras.map((s: any, i: number): StructureForm => {
      const name = `Structure ${i + 2}`;
      if (!Object.hasOwn(organs, s?.organ)) errors.push(`${name}: unknown organ or tissue: ${s?.organ}.`);
      const doses = Array.isArray(s?.doses) ? s.doses : [];
      if (doses.length !== list.length) errors.push(`${name} must have ${list.length} doses.`);
      return {
        organ: s?.organ, ab: number(s?.alpha_beta, `${name} alpha/beta`, 0.5, 20),
        doses: doses.map((d: any, j: number) => ({
          dose: number(d?.total_dose, `${name} dose ${j + 1}`, 0), lql: Boolean(d?.lql),
        })),
      };
    });
    if (errors.length) throw new CaseError(errors.join(" "));
    return { ...common, schedules, extraStructures };
  }

  const report = data.report ?? {};
  /** Older files have the intervals between consecutive courses in the report instead. */
  const readMonths = (): string[] => {
    const older = data.months_to_planned === undefined;
    const name = older ? "intervals_months" : "months_to_planned";
    const found = values((older ? report[name] : data[name]) ?? list.slice(1).map(() => null), name)
      .map((v, i) => (v === null ? "" : number(v, `${older ? "Interval " : "Months of RT"}${i + 1}`, 0, Infinity, true)));
    if (!older || errors.length) return found;
    return monthsToPlanned(found.map((v) => (v === "" ? null : Number(v)))).map((m) => (m === null ? "" : String(m)));
  };
  const form = {
    ...common,
    type: data.reirradiation_type,
    courses: schedules.map((c, i) => ({
      ...c,
      technique: text(list[i]?.technique, `Course ${i + 1} technique`),
    })),
    recovery: values(data.recovery_percentages, "recovery_percentages")
      .map((v, i) => number(v, `Recovery of RT${i + 1}`, 0, 100, true)),
    months: readMonths(),
    caseId: text(report.case_id, "Case identifier"),
    metric: text(report.dose_metric, "Dose metric") || defaultMetric(data.organ),
    notes: text(report.notes, "Notes"),
  };
  if (!Object.hasOwn(reirradiationTypes, form.type)) {
    errors.push(`Unknown re-irradiation classification: ${form.type}.`);
  }
  if (errors.length) throw new CaseError(errors.join(" "));
  return form;
}
