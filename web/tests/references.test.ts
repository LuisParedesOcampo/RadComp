import { expect, test } from "vitest";
import { constraints, recoveryGuide } from "../src/clinical";
import { limitPaper, recoveryPaper } from "../src/references";

test.each(Object.keys(constraints))("%s: the limit links to its paper", (organ) => {
  const paper = limitPaper(organ);
  expect(paper, `Add the paper of "${constraints[organ]!.source}" to src/references.ts`).not.toBeNull();
  expect(paper!.name + paper!.detail).toBe(constraints[organ]!.source);
});

test.each(Object.keys(recoveryGuide))("%s: the recovery guide links to its paper", (organ) => {
  expect(recoveryPaper(organ)?.name ?? null).toBe(recoveryGuide[organ]!.source);
});
