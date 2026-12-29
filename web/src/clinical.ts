/** Clinical data generated from clinical_data.py by scripts/export_reference.py. */
import data from "./data/clinical-data.json";

export interface Organ {
  ab: number;
  source: string;
  /** Limit for a first course, shown only in Standard Comparison. */
  limit: number | null;
  limit_type: string;
  limit_unit?: string;
}
export interface Constraint {
  eqd2: number;
  metric: string;
  ab: number;
  source: string;
  note: string;
  /** Degree of agreement behind the limit. */
  evidence: string;
  /** Date of the last literature review, YYYY-MM-DD. */
  reviewed: string;
}
export interface ReirradiationType { cumulative: boolean; definition: string; when: string; calculation: string }
export interface RecoveryReference { label: string; source: string; evidence: string; points: number[][] }

export const organs: Record<string, Organ> = data.organs;
export const constraints: Record<string, Constraint | undefined> = data.constraints;
export const reirradiationTypes: Record<string, ReirradiationType> = data.types;
export const recoveryReferences: Record<string, { references: RecoveryReference[]; note: string } | undefined> =
  data.recoveryReferences;
export const RECOVERY_NO_CONSENSUS = data.recoveryNoConsensus;
export const RECOVERY_CONSTRAINT_CAUTION = data.recoveryConstraintCaution;
export const MEAN_DOSE_NOTICE = data.meanDoseNotice;

/** Limits of mean dose are pointed out everywhere, because all the others are of maximum dose. */
export const isMeanDose = (c: Constraint | undefined) => c?.metric === "Dmean";
export const metricName = (c: Constraint) => isMeanDose(c) ? `${c.metric}, MEAN dose` : c.metric;
export const limitText = (c: Constraint) => `${metricName(c)} ≤ ${c.eqd2} Gy EQD2 (α/β = ${c.ab} Gy)`;
