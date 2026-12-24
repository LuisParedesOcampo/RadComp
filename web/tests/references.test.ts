import { expect, test } from "vitest";
import { constraints } from "../src/clinical";
import { limitPaper } from "../src/references";

test.each(Object.keys(constraints))("%s: the limit links to its paper", (organ) => {
  const paper = limitPaper(organ);
  expect(paper, `Add the paper of "${constraints[organ]!.source}" to src/references.ts`).not.toBeNull();
  expect(paper!.name + paper!.detail).toBe(constraints[organ]!.source);
});
