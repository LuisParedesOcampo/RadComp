import { expect, test } from "vitest";
import { constraints, recoveryGuide } from "../src/clinical";
import { limitPaper, normalLimitPaper, recoveryPaper } from "../src/references";

test.each(Object.keys(constraints))("%s: the limit links to its paper", (organ) => {
  const paper = limitPaper(organ);
  expect(paper, `Add the paper of "${constraints[organ]!.source}" to src/references.ts`).not.toBeNull();
  expect(paper!.name + paper!.detail).toBe(constraints[organ]!.source);
});

test.each(Object.keys(constraints).filter((o) => constraints[o]!.normal_limit))("%s: the normal limit links to its paper", (organ) => {
  const paper = normalLimitPaper(organ);
  expect(paper!.name + paper!.detail).toBe(constraints[organ]!.normal_limit!.source);
});

test.each(Object.keys(recoveryGuide))("%s: the recovery guide links to its paper", (organ) => {
  expect(recoveryPaper(organ)?.name ?? null).toBe(recoveryGuide[organ]!.source);
});
