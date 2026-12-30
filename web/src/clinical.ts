/** Clinical data generated from clinical_data.py by scripts/export_reference.py. */
import data from "./data/clinical-data.json";

export interface Organ {
  ab: number;
  source: string;
  /** Limit for a first course, shown only in Standard Comparison. */
  limit: number | null;
  limit_type: string;
  limit_unit?: string;
  /** Paper of the limit; `source` is the one of the α/β. */
  limit_source?: string;
  /** Date of the last literature review of the limit, YYYY-MM-DD. */
  limit_reviewed?: string;
}
export interface Constraint {
  eqd2: number;
  metric: string;
  ab: number;
  source: string;
  note: string;
  /** Volume to which the mean dose refers, when the organ needs it to be pointed out. */
  mean_dose_volume?: string;
  /** Limit for a single course, compared with the same metric. Missing when no comparable one was found. */
  normal_limit?: { eqd2: number; ab: number; source: string; evidence: string; note: string; reviewed: string };
  /** From this interval on, and with 0% recovery, the re-irradiation limit replaces the normal one. */
  min_interval_months?: number;
  /** false when the interval is a precaution of RadComp and not a value of the source. */
  interval_from_source?: boolean;
  /** Conditions of each course with which the re-irradiation limit was published. */
  course_conditions?: {
    max_course_bed: number; max_course_bed_source: string;
    sbrt_max_fractions: number; sbrt_max_eqd2: number; sbrt_max_share: number; sbrt_source: string;
  };
  /** Degree of agreement behind the limit. */
  evidence: string;
  /** Date of the last literature review, YYYY-MM-DD. */
  reviewed: string;
}
export interface ReirradiationType { cumulative: boolean; definition: string; when: string; calculation: string }
export interface RecoveryReference { label: string; source: string; evidence: string; points: number[][] }
/** Guide to the recovery percentage of an organ. It is never filled in nor used in the calculation. */
export interface RecoveryGuide {
  /** null when no published value was found. */
  value: string | null;
  evidence: string;
  source: string | null;
  note: string;
  /** Percentages of the Michigan template and its own limit; null when it does not include the organ. */
  michigan: string | null;
  /** Date of the last literature review, YYYY-MM-DD. */
  reviewed: string;
}

export const organs: Record<string, Organ> = data.organs;
export const constraints: Record<string, Constraint | undefined> = data.constraints;
export const reirradiationTypes: Record<string, ReirradiationType> = data.types;
export const recoveryReferences: Record<string, { references: RecoveryReference[]; note: string } | undefined> =
  data.recoveryReferences;
export const recoveryGuide: Record<string, RecoveryGuide | undefined> = data.recoveryGuide;
export const RECOVERY_GUIDE_NOTICE = data.recoveryGuideNotice;
export const RECOVERY_GUIDE_TITLE = data.recoveryGuideTitle;
export const MICHIGAN_NOTICE = data.michiganNotice;
export const recoveryText = (guide: RecoveryGuide) =>
  guide.value ?? (guide.michigan ? "No other published value" : "No published value");
export const RECOVERY_NO_CONSENSUS = data.recoveryNoConsensus;
export const RECOVERY_CONSTRAINT_CAUTION = data.recoveryConstraintCaution;
export const SHORT_INTERVAL_NOTE = data.shortIntervalNote;
export const INTERVAL_PENDING = data.intervalPending;

/** Limits of mean dose are pointed out everywhere, because all the others are of maximum dose. */
export const isMeanDose = (c: Constraint | undefined) => c?.metric === "Dmean";
export const meanDoseNotice = (c: Constraint | undefined) =>
  [data.meanDoseNotice, c?.mean_dose_volume].filter(Boolean).join(" ");
export const metricName = (c: Constraint) => isMeanDose(c) ? `${c.metric}, MEAN dose` : c.metric;
export const limitText = (c: Constraint) => `${metricName(c)} ≤ ${c.eqd2} Gy EQD2 (α/β = ${c.ab} Gy)` +
  (c.min_interval_months ? ` from ${c.min_interval_months} months and with 0% recovery` : "");
export const normalLimitText = ({ normal_limit: n }: Constraint) =>
  n ? `≤ ${n.eqd2} Gy EQD2 (α/β = ${n.ab} Gy)` : "No comparable limit found";
