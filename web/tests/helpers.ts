import type { Course } from "../src/radcalc";

/** Course as exported by scripts/export_reference.py. */
export const toCourse = (c: any): Course => ({
  totalDose: c.total_dose, fractions: c.fractions, useLql: c.use_lql, recovery: c.recovery_percentage,
});
