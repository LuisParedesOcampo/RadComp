import { constraints } from "./clinical";

export interface Paper { title: string; url: string }

/** Papers behind the cumulative limits, by the start of the `source` text in clinical_data.py. */
const PAPERS: Record<string, Paper> = {
  "Nieder et al., IJROBP 2006": {
    title: "Update of human spinal cord reirradiation tolerance based on additional data from 38 patients",
    url: "https://doi.org/10.1016/j.ijrobp.2006.07.1383",
  },
  "Dabaghmanesh et al., ASTRO 2024 / IJROBP 2024": {
    title: "EQD2 Constraints for Organs at Risk in Re-Irradiation Planning for Thoracic and Head and Neck Cancers",
    url: "https://www.redjournal.org/article/S0360-3016(24)01920-5/fulltext",
  },
  "Simone et al., IJROBP 2025": {
    title: "American Radium Society Appropriate Use Criteria Systematic Review and Guidelines on Reirradiation for Non-Small Cell Lung Cancer Executive Summary",
    url: "https://doi.org/10.1016/j.ijrobp.2025.03.056",
  },
  "Slevin et al., Radiother Oncol 2021": {
    title: "An international Delphi consensus for pelvic Stereotactic Ablative Radiotherapy re-irradiation",
    url: "https://doi.org/10.1016/j.radonc.2021.09.010",
  },
  "Day et al., Tech Innov Patient Support Radiat Oncol 2025": {
    title: "A standardised workflow to manage the complexity of reirradiation and radiotherapy retreatments in clinical practice",
    url: "https://doi.org/10.1016/j.tipsro.2025.100336",
  },
  "Smith et al., Adv Radiat Oncol 2020": {
    title: "Stereotactic Body Radiation Therapy Reirradiation for Locally Recurrent Rectal Cancer: Outcomes and Toxicity",
    url: "https://pubmed.ncbi.nlm.nih.gov/33305093/",
  },
  "Mayer & Sminia, IJROBP 2008": {
    title: "Reirradiation Tolerance of the Human Brain",
    url: "https://doi.org/10.1016/j.ijrobp.2007.08.015",
  },
};

/** The paper of an organ's limit. `name` is how the source text cites it and `detail` is the rest of that text. */
export function limitPaper(organ: string): (Paper & { name: string; detail: string }) | null {
  const source = constraints[organ]?.source;
  const name = source && Object.keys(PAPERS).find((key) => source.startsWith(key));
  return name ? { ...PAPERS[name], name, detail: source.slice(name.length) } : null;
}
