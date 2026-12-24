/** The TypeScript core against results exported from radcalc.py. */
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { fixed, parseNumber } from "../src/format";
import {
  biologyCalculation, classifyRatio, cumulativeBed, cumulativeEqd2, doseBudget, maxPhysicalDose,
  monthsToPlanned, publishedRecovery, recoveryOrderIssues, type Course,
} from "../src/radcalc";
import { toCourse } from "./helpers";

const reference = JSON.parse(readFileSync(new URL("./fixtures/radcalc.json", import.meta.url), "utf8"));

/** Equal up to floating-point noise (relative 1e-12). */
function same(actual: number, expected: number) {
  expect(Math.abs(actual - expected)).toBeLessThanOrEqual(1e-12 * Math.max(1, Math.abs(expected)));
}

describe("against radcalc.py", () => {
  it("BED, EQD2 and dose per fraction", () => {
    expect(reference.bed.length).toBe(600);
    for (const { args, result } of reference.bed) {
      const r = biologyCalculation(...(args as [number, number, number, boolean]));
      same(r.bed, result[0]);
      same(r.eqd2, result[1]);
      same(r.dosePerFraction, result[2]);
    }
  });

  it("maximum physical dose", () => {
    for (const { args, result } of reference.maxDose) {
      same(maxPhysicalDose(...(args as [number, number, number, boolean])), result);
    }
  });

  it("cumulative dose, traffic light, recovery order and dose budget", () => {
    expect(reference.cases.length).toBe(400);
    for (const c of reference.cases) {
      const courses: Course[] = c.courses.map(toCourse);
      const previous = courses.slice(0, -1);
      same(cumulativeBed(courses, c.ab), c.bed);
      const eqd2 = cumulativeEqd2(courses, c.ab);
      same(eqd2, c.eqd2);
      expect(classifyRatio(eqd2 / c.limit)).toBe(c.class);
      expect(recoveryOrderIssues(previous.map((p) => p.recovery!))).toEqual(c.orderIssues);
      const budget = doseBudget(previous, c.limit, c.ab, [1, 3, 5, 10, 15, 25], courses.at(-1)!.useLql);
      same(budget.previousEqd2, c.budget.previous_eqd2);
      same(budget.budgetEqd2, c.budget.budget_eqd2);
      expect(budget.rows).toEqual(c.budget.rows.map((r: any) => ({
        fractions: r.fractions, maxGreen: r.max_green, maxGreenPerFx: r.max_green_per_fx,
        maxLimit: r.max_limit, maxLimitPerFx: r.max_limit_per_fx,
      })));
    }
  });

  it("rounds like Python", () => {
    for (const { value, f1, f2 } of reference.format) {
      expect(fixed(value, 1)).toBe(f1);
      expect(fixed(value, 2)).toBe(f2);
    }
  });
});

describe("hand-checked values", () => {
  it("abstract case, spinal cord 30 Gy/10 fx + 14 Gy/1 fx", () => {
    const courses = (useLql: boolean): Course[] => [
      { totalDose: 30, fractions: 10, useLql, recovery: 0 },
      { totalDose: 14, fractions: 1, useLql, recovery: null },
    ];
    expect(cumulativeEqd2(courses(false), 2)).toBeCloseTo(93.5, 10);
    expect(cumulativeEqd2(courses(true), 2)).toBeCloseTo(68.5, 10);
  });

  it("traffic light thresholds", () => {
    expect([0.8999, 0.9, 0.9999, 1].map(classifyRatio)).toEqual(["within", "borderline", "borderline", "above"]);
  });

  it("intervals and published recovery", () => {
    expect(monthsToPlanned([12, 6])).toEqual([18, 6]);
    expect(monthsToPlanned([null, 6])).toEqual([null, 6]);
    const rule = [[6, 25], [12, 50]];
    expect([null, 3, 6, 11, 12, 40].map((m) => publishedRecovery(rule, m))).toEqual([null, null, 25, 25, 50, 50]);
  });
});

describe("typed numbers", () => {
  it("accepts a decimal comma", () => {
    expect(parseNumber("67,75").value).toBe(67.75);
    expect(parseNumber(" 45 ").value).toBe(45);
  });
  it.each(["", "-5", "abc", "1.2.3", "1.000,5", "1e3"])("rejects %j", (text) => {
    expect(parseNumber(text).value).toBeNull();
  });
  it("checks limits and whole numbers", () => {
    expect(parseNumber("2.5", { integer: true }).value).toBeNull();
    expect(parseNumber("0", { min: 1 }).value).toBeNull();
    expect(parseNumber("101", { max: 100 }).value).toBeNull();
  });
});
