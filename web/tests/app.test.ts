/**
 * The web analysis against the values displayed by the real Streamlit app (main.py),
 * compared as text: what a person reads on both screens must be the same.
 */
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { analyze, compareSchedules, courseBiology, lqlOffered, publishedForInterval, suggestedLimit, usesNormalLimit, type CaseInput } from "../src/analysis";
import { buildCase, CaseError, defaultMetric, parseCase, type CaseForm } from "../src/case-io";
import { constraints, isMeanDose, organs } from "../src/clinical";
import { fixed } from "../src/format";
import { buildReport, type Block } from "../src/report";
import { isNewer, packForm, unpackForm } from "../src/version";
import { toCourse } from "./helpers";

const load = (name: string) => readFileSync(new URL(`./fixtures/${name}`, import.meta.url), "utf8");
const reference = JSON.parse(load("app.json"));
const gy = (value: number) => `${fixed(value)} Gy`;

/** Texts in the order in which pdf_report.py writes them. */
function reportTexts(block: Block): string[] {
  switch (block.kind) {
    case "section": return [block.title];
    case "paragraph": return [block.text];
    case "rows": return block.rows.flat();
    case "table": return [...block.head, ...block.body.flat()];
    case "link": return [];
  }
}

describe("a new version of the page", () => {
  const form: CaseForm = {
    mode: "Re-irradiation", schedules: [{ dose: "", fractions: "", lql: false }, { dose: "", fractions: "", lql: false }],
    organ: "Aorta", ab: "3", type: "Re-irradiation Type 1",
    courses: [{ dose: "66", fractions: "30", lql: false, technique: "" }, { dose: "", fractions: "", lql: false, technique: "" }],
    recovery: ["30"], months: [""], caseId: "", metric: defaultMetric("Aorta"), notes: "a note",
  };

  it("is found only when it is later than the open one", () => {
    expect(isNewer("200", 100)).toBe(true);
    expect(isNewer("100", 100)).toBe(false);
    expect(isNewer("50", 100)).toBe(false);  // the previous version, still served for some minutes
    expect(isNewer("<!doctype html>", 100)).toBe(false);
    expect(isNewer("", 100)).toBe(false);
  });

  it("keeps the form, with fields still empty", () => {
    expect(unpackForm(packForm(form), form)).toEqual(form);
    expect(unpackForm(packForm({ ...form, ab: "2.5", metric: "D2cc" }), form)).toMatchObject({ ab: "2.5", metric: "D2cc" });
  });

  it("takes the new default values, not those of the old version", () => {
    expect(JSON.parse(packForm(form))).toMatchObject({ ab: null, metric: null });
  });

  it("starts empty when the old form cannot be read", () => {
    const old = JSON.parse(packForm(form));
    for (const change of [{ organ: "Unknown" }, { type: "Other" }, { months: [] }, { courses: [{}, {}] }, { notes: undefined }]) {
      expect(unpackForm(JSON.stringify({ ...old, ...change }), form)).toBeNull();
    }
    expect(unpackForm("not json", form)).toBeNull();
    expect(unpackForm(null, form)).toBeNull();
  });
});

describe("each course on its own", () => {
  it("is the same as in the whole case, in every reference case", () => {
    for (const { input } of reference.cases) {
      const courses = input.courses.map(toCourse);
      for (const c of analyze({ ...input, courses }).courses) {
        expect(courseBiology(c.totalDose, c.fractions, c.useLql, input.ab))
          .toEqual({ dosePerFraction: c.dosePerFraction, bed: c.bed, eqd2: c.eqd2 });
      }
    }
  });

  it("needs its own dose and fractions, and the α/β", () => {
    expect(fixed(courseBiology(45, 25, false, 2)!.eqd2)).toBe("42.75");
    expect(courseBiology(null, 25, false, 2)).toBeUndefined();
    expect(courseBiology(45, null, false, 2)).toBeUndefined();
    expect(courseBiology(45, 25, false, null)).toBeUndefined();
  });
});

describe("against the Streamlit app", () => {
  it("has cases for every traffic-light state and every organ", () => {
    const classes = new Set(reference.cases.map((c: any) => c.class));
    expect(classes).toEqual(new Set(["within", "borderline", "above", null]));
    const seen = new Set(reference.cases.map((c: any) => c.input.organ));
    for (const organ of Object.keys(constraints)) expect(seen).toContain(organ);
  });

  it.each<[number, string, any]>(reference.cases.map((c: any, i: number) => [i, c.input.organ, c]))("case %i, %s", (_i, _organ, expected) => {
    const input: CaseInput = { ...expected.input, courses: expected.input.courses.map(toCourse) };
    const result = analyze(input);
    const metrics = new Map(expected.metrics.map(([label, value, delta]: string[]) => [label, { value, delta }]));
    const shown = (label: string) => (metrics.get(label) as any)?.value;

    for (const c of result.courses) {
      expect(gy(c.dosePerFraction)).toBe(shown(`Dose per Fraction ${c.name}`));
      expect(gy(c.bed)).toBe(shown(`BED ${c.name}`));
      expect(gy(c.eqd2)).toBe(shown(`EQD2 ${c.name}`));
    }
    expect(gy(result.bed)).toBe(shown("Cumulative BED"));
    expect(gy(result.eqd2)).toBe(shown("Cumulative EQD2"));

    const cmp = result.comparison;
    expect(cmp?.ratioClass ?? null).toBe(expected.class);
    const limit = cmp && (metrics.get(`${usesNormalLimit(result.choice) ? "Normal" : "Re-irradiation"} limit (${isMeanDose(cmp.constraint) ? "Dmean, MEAN dose" : cmp.constraint.metric})`) as any);
    if (cmp) {
      const side = cmp.margin < 0 ? "below" : cmp.margin > 0 ? "above" : "at";
      expect(`Ratio ${fixed(cmp.ratio)} · ${fixed(Math.abs(cmp.margin))} Gy ${side} the limit`).toBe(limit.delta);
      expect(limit.value).toContain(`[${cmp.constraint.eqd2} Gy EQD2]`);
      expect(cmp.budget.budgetEqd2 <= 0).toBe(expected.budgetExhausted);
    } else {
      expect([...metrics.keys()].some((k: any) => k.includes(" limit ("))).toBe(false);
    }
    expect((cmp?.budget.rows ?? []).map((r) => Object.values(r))).toEqual(expected.budgetRows);

    expect(result.courses.flatMap((c, i) =>
      lqlOffered(c.totalDose, c.fractions, input.ab) ? [i + 1] : [])).toEqual(expected.lqlOffered);
    expect(result.orderIssues.length > 0).toBe(expected.orderWarning);
    if (expected.shortIntervalWarning === null) expect(result.shortIntervals).toEqual([]);
    else {
      expect(expected.shortIntervalWarning).toContain(
        result.shortIntervals.map((s) => `${s.name} (${s.months} months)`).join(", ") + ". Most");
    }
    // Streamlit shows the notice only next to a comparison, which is always the case when there is one
    expect(result.limitNotice).toEqual(expected.limitNotice);
    expect(result.monthsWarning).toEqual(expected.monthsWarning);
    expect(cmp?.courseNotices ?? []).toEqual(expected.courseNotices);
    const published = input.months.flatMap((m) => {
      const values = m === null ? [] : publishedForInterval(input.organ, m);
      return values.length === 0 ? [] : [`Published values for ${m} months (reference only): ` + values
        .map((v) => `${v.label}: ${v.percentage === null ? "no value" : `**${v.percentage}%**`}`).join("; ") + "."];
    });
    expect(published).toEqual(expected.published);

    // The PDF needs every interval, in both versions
    expect(input.months.every((m) => m !== null) && result.monthsWarning === null).toBe(expected.report !== null);
    if (expected.report !== null) {
      const { case_id, metric, techniques, notes } = expected.input;
      const report = buildReport({
        input, analysis: result, caseId: case_id, notes, techniques, metric: metric || defaultMetric(input.organ),
      });
      expect(report.flatMap(reportTexts)).toEqual(expected.report);
    }
  });
});

describe("Standard Comparison against the Streamlit app", () => {
  it.each<[number, string, any]>(reference.comparisons.map((c: any, i: number) => [i, c.input.organ, c]))("case %i, %s", (_i, organ, expected) => {
    const { ab, schedules } = expected.input;
    const results = compareSchedules(schedules.map(toCourse), ab);
    const shown = new Map(expected.metrics.map(([label, value]: string[]) => [label, value]));
    for (const r of results) {
      expect(gy(r.dosePerFraction)).toBe(shown.get(`Dose per Fraction ${r.name}`));
      expect(gy(r.bed)).toBe(shown.get(`BED ${r.name}`));
      expect(gy(r.eqd2)).toBe(shown.get(`EQD2 ${r.name}`));
    }
    expect(results.length).toBe([...shown.keys()].filter((k: any) => k.startsWith("EQD2 ")).length);
    expect(results.flatMap((r, i) => (r.dosePerFraction > 2 * ab ? [i + 1] : []))).toEqual(expected.lqlOffered);
    expect(suggestedLimit(organs[organ])).toBe(expected.limit);
  });
});

describe("case files", () => {
  const saved = reference.savedCase;
  const blank: CaseForm = {
    mode: "Re-irradiation", schedules: [], organ: "", ab: "", type: "", courses: [], recovery: [], months: [],
    caseId: "", metric: "", notes: "",
  };

  it("opens a file saved by the Streamlit app and saves the same content", () => {
    const form = { ...blank, ...parseCase(JSON.stringify(saved)) };
    expect(form.courses[1]).toMatchObject({ dose: "14", fractions: "1", lql: true });
    const again = JSON.parse(buildCase(form));
    expect({ ...again, saved_at: 0 }).toEqual({ ...saved, saved_at: 0, report: { ...saved.report, dose_metric: "Dmax" } });
  });

  it("keeps the months, and works them out from the intervals of older files", () => {
    const three = { ...saved, courses: [...saved.courses, saved.courses[1]], recovery_percentages: [0, 0] };
    const form = { ...blank, ...parseCase(JSON.stringify({ ...three, months_to_planned: [18, null] })) };
    expect(form.months).toEqual(["18", ""]);
    expect(JSON.parse(buildCase(form)).months_to_planned).toEqual([18, null]);
    const { months_to_planned: _, ...old } = three;
    const older = (intervals_months: unknown) =>
      parseCase(JSON.stringify({ ...old, interval_at_least_12_months: true, report: { intervals_months } })).months;
    expect(older([12, 6])).toEqual(["18", "6"]);
    expect(older([null, 6])).toEqual(["", "6"]);
    expect(older(undefined)).toEqual(["", ""]);
    expect(() => older([12, 1.5])).toThrow("Interval 2 must be a whole number");
  });

  it("does the same with a Standard Comparison file", () => {
    const form = { ...blank, ...parseCase(JSON.stringify(reference.savedComparison)) };
    expect({ ...JSON.parse(buildCase(form)), saved_at: 0 }).toEqual({ ...reference.savedComparison, saved_at: 0 });
  });

  it("reports every problem of an invalid file", () => {
    expect(() => parseCase("{")).toThrow(CaseError);
    expect(() => parseCase("{}")).toThrow("not a RadComp case");
    expect(() => parseCase(JSON.stringify({ ...saved, mode: "Other" }))).toThrow("Unknown calculation mode");
    expect(() => parseCase(JSON.stringify({ ...saved, organ: "toString" }))).toThrow("Unknown organ");
    expect(() => parseCase(JSON.stringify({ ...saved, alpha_beta: 0, recovery_percentages: [120] })))
      .toThrow(/Alpha\/beta must be ≥ 0.5.*Recovery of RT1 must be ≤ 100/);
  });
});
