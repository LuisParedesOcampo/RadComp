/**
 * Contents of the re-irradiation report (ESTRO-EORTC / ReCOG). Port of pdf_report.py:
 * tests/app.test.ts checks that every text is the same as in the Streamlit PDF.
 */
import { hasRecovery, intervalConflict, intervalNotice, lqlAlphaBeta, type Analysis, type CaseInput, type CourseResult } from "./analysis";
import { constraints, isMeanDose, MEAN_DOSE_NOTICE, organs, reirradiationTypes } from "./clinical";
import { fixed } from "./format";

export const SLICER_EXTENSION_URL = "https://github.com/LuisParedesOcampo/SlicerRadReirradiation";

export type Block =
  | { kind: "section"; title: string }
  | { kind: "rows"; rows: [string, string][] }
  | { kind: "table"; widths: number[]; head: string[]; body: string[][] }
  | { kind: "paragraph"; text: string; style?: "italic" | "bold"; small?: boolean }
  | { kind: "link"; url: string };

export interface ReportInput {
  input: CaseInput;
  analysis: Analysis;
  caseId: string;
  metric: string;
  techniques: string[];
  notes: string;
}

const REPLACEMENTS: [string, string][] = [
  ["α/β", "alpha/beta"], ["α", "alpha"], ["β", "beta"], ["≤", "<="], ["≥", ">="], ["₂", "2"],
  ["–", "-"], ["—", "-"], ["’", "'"], ["“", '"'], ["”", '"'], ["⚠️", ""], ["**", ""],
];

/** The standard PDF fonts only have Latin-1 characters. */
function latin(text: string): string {
  const replaced = REPLACEMENTS.reduce((t, [from, to]) => t.replaceAll(from, to), text);
  return replaced.replace(/[^\u0000-\u00ff]/gu, "?");
}

/** Clinical values as Python prints them: 2 -> "2.0". */
const decimal = (value: number) => (Number.isInteger(value) ? value.toFixed(1) : String(value));
const gy = (value: number) => `${fixed(value)} Gy`;

const VERDICTS = {
  within: "Within re-irradiation cumulative constraint (model-based)",
  borderline: "Borderline cumulative dose – caution advised",
  above: "Above re-irradiation cumulative constraint – high risk",
  category: "Not evaluated: cumulative assessment not required for this category.",
  interval: "Not evaluated: the question about the 12 months has not been answered.",
  target: "Not evaluated: target volume, no upper dose constraint.",
  "no-constraint": "Not evaluated: no re-irradiation-specific cumulative constraint available.",
};

function recoveryWarning({ shortIntervals, orderIssues }: Analysis, planned: string): string {
  const warnings: string[] = [];
  if (shortIntervals.length) {
    const list = shortIntervals.map((s) => `${s.name} (${s.months} months)`).join(", ");
    warnings.push(`Recovery assumed with an interval shorter than 6 months before ${planned} for: ${list}. ` +
      "Most re-irradiation guidelines assume little or no recovery for such short intervals.");
  }
  if (orderIssues.length) {
    const list = orderIssues.map(([i, j]) => `RT${j} > RT${i}`).join(", ");
    warnings.push(`Recovery of a more recent course is higher than that of an older one (${list}), ` +
      "although a more recent course has had less time to recover.");
  }
  return warnings.join(" ");
}

function buildBlocks({ input, analysis, caseId, metric, techniques, notes }: ReportInput): Block[] {
  const { organ, ab, type } = input;
  const { courses, comparison: cmp } = analysis;
  const previous = courses.slice(0, -1);
  const planned = courses[courses.length - 1];
  const lqlAb = lqlAlphaBeta(organ, ab);
  const abSource = ab === organs[organ].ab ? organs[organ].source : "custom value entered by the user";
  const category = reirradiationTypes[type];
  const constraint = cmp?.constraint;
  const meanDose = isMeanDose(constraints[input.organ]);

  const model = (c: CourseResult) => {
    if (c.useLql && c.dosePerFraction > 2 * ab) return `LQL (dT = ${fixed(2 * ab, 1)} Gy)`;
    if (c.useLql && c.dosePerFraction > 2 * lqlAb) return `LQ (LQL for constraint, dT = ${fixed(2 * lqlAb, 1)} Gy)`;
    return "LQ";
  };
  const models = courses.map(model);

  const blocks: Block[] = [
    {
      kind: "paragraph", style: "italic",
      text: "Structured according to the ESTRO-EORTC re-irradiation consensus (ReCOG reporting framework).",
    },
    { kind: "section", title: "1. Case identification" },
    {
      kind: "rows",
      rows: [
        ["Case identifier", caseId || "Not provided"],
        ["Organ at risk / tissue", organ],
        ["Dose metric used", metric],
      ],
    },
    { kind: "section", title: "2. Re-irradiation classification (ESTRO-EORTC)" },
    {
      kind: "rows",
      rows: [
        ["Category", type],
        ["Definition", category.definition],
        ["Cumulative assessment", category.cumulative ? "Required" : "Not required (shown for reference only)"],
        ...input.intervals.map((m, i): [string, string] => [`Interval RT${i + 1} to RT${i + 2}`, `${m} months`]),
      ],
    },
    { kind: "section", title: `3. Treatment courses (${meanDose ? "mean dose" : "dose"} to the organ at risk)` },
    ...(meanDose ? [{ kind: "paragraph", text: MEAN_DOSE_NOTICE, style: "bold" } as const] : []),
    {
      kind: "table",
      widths: [14, 18, 13, 10, 12, 20, 13, 13],
      head: ["Course", "Technique", "Total dose (Gy)", "Fx", "Dose/fx (Gy)", "Model", "BED (Gy)", "EQD2 (Gy)"],
      body: courses.map((c, i) => [
        c.name, techniques[i] || "-", fixed(c.totalDose), String(c.fractions), fixed(c.dosePerFraction),
        models[i], fixed(c.bed), fixed(c.eqd2),
      ]),
    },
    { kind: "section", title: "4. Radiobiological assumptions" },
    {
      kind: "rows",
      rows: [
        ["alpha/beta used", `${gy(ab)} (${abSource})`],
        ["Summation method", `${meanDose ? "Sum of mean doses" : "Peak-to-peak"}: ` +
          `${previous.map((c) => c.name).join(", ")} (each after recovery) + ${planned.name}, ` +
          (meanDose ? "for the same organ volume in all courses." : "assuming the maximum doses of all courses coincide.")],
        ["How recovery is applied", "Each percentage refers only to its own course, is measured at the time of " +
          `${planned.name} and reduces only that course's BED. Recoveries are not chained between intervals; ` +
          `${planned.name} is counted at 100%.`],
        ["Cumulative BED formula", [
          ...previous.map((c) => `${c.name} ${fixed(c.bed)} x (1 - ${fixed(c.recovery! / 100)})`),
          `${planned.name} ${fixed(planned.bed)}`,
        ].join(" + ") + ` = ${gy(analysis.bed)}`],
        ...previous.map((c, i): [string, string] => [
          `Recovery of ${c.name} effect at the time of ${planned.name}`,
          `${c.recovery}% after ${analysis.months[i]} months (user-defined clinical judgement); ` +
            `BED after recovery ${gy(c.effectiveBed)}`,
        ]),
      ],
    },
  ];

  const warning = recoveryWarning(analysis, planned.name);
  if (warning) blocks.push({ kind: "paragraph", text: warning, style: "italic" });

  blocks.push({ kind: "section", title: "5. Cumulative dose and constraint" }, {
    kind: "rows",
    rows: [
      ["Cumulative BED", gy(analysis.bed)],
      ["Cumulative EQD2", `${gy(analysis.eqd2)} (alpha/beta = ${gy(ab)})`],
      ...(cmp ? [
        ["Constraint", `${cmp.constraint.metric}${meanDose ? " (MEAN DOSE)" : ""} <= ${decimal(cmp.constraint.eqd2)} Gy EQD2 (alpha/beta = ${decimal(cmp.constraint.ab)} Gy)`],
        ["Constraint source", cmp.constraint.source],
        ["Constraint evidence", cmp.constraint.evidence],
        ["Literature reviewed", cmp.constraint.reviewed],
        ["EQD2 compared", `${gy(cmp.eqd2)} (alpha/beta = ${decimal(cmp.constraint.ab)} Gy)`],
        ["Ratio to constraint", fixed(cmp.ratio)],
      ] as [string, string][] : []),
      ["Assessment", VERDICTS[cmp?.ratioClass ?? analysis.notEvaluated!]],
    ],
  });
  const interval = analysis.notEvaluated === "category" ? "" : [
    intervalNotice(input.organ, input.longInterval, hasRecovery(input.courses)),
    intervalConflict(input.organ, input.longInterval, input.intervals),
  ].filter(Boolean).join(" ");
  if (interval) blocks.push({ kind: "paragraph", text: interval, style: "bold" });
  if (constraint) blocks.push({ kind: "paragraph", text: `Note: ${constraint.note}`, style: "italic" });

  if (cmp) {
    const { budget } = cmp;
    blocks.push({ kind: "paragraph", text: `Dose budget for ${planned.name}`, style: "bold" }, {
      kind: "rows",
      rows: [
        ["Previous courses (after recovery)", `${gy(budget.previousEqd2)} EQD2`],
        ["Remaining budget", `${gy(Math.max(budget.budgetEqd2, 0))} EQD2`],
      ],
    });
    if (budget.rows.length) {
      blocks.push({
        kind: "table",
        widths: [12, 22, 18, 22, 18],
        head: ["Fx", "Max total dose, green <0.9 (Gy)", "Max dose/fx green (Gy)",
          "Max total dose below constraint <1.0 (Gy)", "Max dose/fx below constraint (Gy)"],
        body: budget.rows.map((r) => [
          String(r.fractions), fixed(r.maxGreen), fixed(r.maxGreenPerFx), fixed(r.maxLimit), fixed(r.maxLimitPerFx),
        ]),
      });
    }
  }

  if (notes) {
    blocks.push({ kind: "section", title: "6. Clinical notes" }, { kind: "paragraph", text: notes });
  }

  const references = [
    "Andratschke N, et al. European Society for Radiotherapy and Oncology and European Organisation for Research " +
      "and Treatment of Cancer consensus on re-irradiation: definition, reporting, and clinical decision making. " +
      "Lancet Oncol 2022;23:e469-e478.",
    ...(constraint ? [constraint.source] : []),
    ...(models.some((m) => m.includes("LQL")) ? ["Astrahan M. Some implications of linear-quadratic-linear radiation " +
      "dose-response with regard to hypofractionation. Med Phys 2008;35:4161-72."] : []),
  ];
  blocks.push(
    { kind: "section", title: "7. Limitations" },
    {
      kind: "paragraph",
      text: "Cumulative doses are point estimates from the doses entered by the user. They do not replace voxel-level " +
        "dose accumulation, deformable image registration, DVH analysis or clinical judgement. Recovery is a " +
        "user-defined assumption and is not derived from a built-in model. RadComp is intended for educational and " +
        "research purposes only and is not a medical device. All results must be independently verified by a " +
        "certified Medical Physicist or Radiation Oncologist.",
    },
    {
      kind: "paragraph",
      text: "For a 3D voxel-based volumetric analysis, the 3D Slicer extension SlicerRadReirradiation is recommended:",
    },
    { kind: "link", url: SLICER_EXTENSION_URL },
    { kind: "section", title: "8. References" },
    ...references.map((ref, i): Block => ({ kind: "paragraph", text: `[${i + 1}] ${ref}`, small: true })),
  );
  return blocks;
}

/** Report blocks in order, ready for the PDF fonts. Needs every interval to be filled in. */
export function buildReport(report: ReportInput): Block[] {
  return buildBlocks(report).map((block): Block => {
    switch (block.kind) {
      case "section": return { ...block, title: latin(block.title) };
      case "paragraph": return { ...block, text: latin(block.text) };
      case "rows": return { ...block, rows: block.rows.map(([a, b]) => [latin(a), latin(b)]) };
      case "table": return { ...block, body: block.body.map((row) => row.map(latin)) };
      case "link": return block;
    }
  });
}
