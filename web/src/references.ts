import { constraints, recoveryGuide } from "./clinical";

export interface Paper { title: string; url: string }

/** Papers behind the cumulative limits and the recovery guide, by the start of the `source` text in clinical_data.py. */
const PAPERS: Record<string, Paper> = {
  "Nieder et al., IJROBP 2006": {
    title: "Update of human spinal cord reirradiation tolerance based on additional data from 38 patients",
    url: "https://doi.org/10.1016/j.ijrobp.2006.07.1383",
  },
  "Dabaghmanesh et al., ASTRO 2024 / IJROBP 2024": {
    title: "EQD2 Constraints for Organs at Risk in Re-Irradiation Planning for Thoracic and Head and Neck Cancers",
    url: "https://www.redjournal.org/article/S0360-3016(24)01920-5/fulltext",
  },
  "Embring et al., Cancers 2021": {
    title: "Re-Irradiation for Head and Neck Cancer: Cumulative Dose to Organs at Risk and Late Side Effects",
    url: "https://pmc.ncbi.nlm.nih.gov/articles/PMC8269009/",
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
  "Marks et al., IJROBP 2010": {
    title: "Radiation Dose-Volume Effects in the Lung",
    url: "https://pmc.ncbi.nlm.nih.gov/articles/PMC3576042/",
  },
  "Dawson et al., IJROBP 2010": {
    title: "Radiation-Associated Kidney Injury",
    url: "https://doi.org/10.1016/j.ijrobp.2009.02.089",
  },
  "Chuong et al., Adv Radiat Oncol 2021": {
    title: "Dose-Escalated Magnetic Resonance Image–Guided Abdominopelvic Reirradiation With Continuous Intrafraction Visualization, Soft Tissue Tracking, and Automatic Beam Gating",
    url: "https://pmc.ncbi.nlm.nih.gov/articles/PMC8802055/",
  },
  "Kirkpatrick et al., IJROBP 2010": {
    title: "Radiation Dose-Volume Effects in the Spinal Cord",
    url: "https://www.osti.gov/biblio/21372129",
  },
  "Lawrence et al., IJROBP 2010": {
    title: "Radiation Dose-Volume Effects in the Brain",
    url: "https://pmc.ncbi.nlm.nih.gov/articles/PMC3554255/",
  },
  "Lambrecht et al., Radiother Oncol 2018": {
    title: "Radiation dose constraints for organs at risk in neuro-oncology; the European Particle Therapy Network consensus",
    url: "https://cris.maastrichtuniversity.nl/en/publications/radiation-dose-constraints-for-organs-at-risk-in-neuro-oncology-t",
  },
  "Lee et al., IJROBP 2019": {
    title: "International Guideline on Dose Prioritization and Acceptance Criteria in Radiation Therapy Planning for Nasopharyngeal Carcinoma",
    url: "https://research.rug.nl/en/publications/international-guideline-on-dose-prioritization-and-acceptance-cri/",
  },
  "Strauss et al., BMC Cancer 2019": {
    title: "SCALOP-2 study protocol: radiotherapy for locally advanced pancreatic cancer (limits in Table 2)",
    url: "https://doi.org/10.1186/s12885-019-5307-z",
  },
  "Timmerman, IJROBP 2022": {
    title: "A Story of Hypofractionation and the Table on the Wall",
    url: "https://doi.org/10.1016/j.ijrobp.2021.09.027",
  },
  "Doi et al., Strahlenther Onkol 2021": {
    title: "New clinical data on human spinal cord re-irradiation tolerance",
    url: "https://doi.org/10.1007/s00066-021-01772-7",
  },
  "Price et al., Adv Radiat Oncol 2021": {
    title: "Practical Clinical Implementation of the Special Physics Consultation Process in the Re-irradiation Environment",
    url: "https://doi.org/10.1016/j.adro.2020.09.027",
  },
  "Nieder et al., Semin Radiat Oncol 2000": {
    title: "Tissue tolerance to reirradiation",
    url: "https://doi.org/10.1053/srao.2000.6593",
  },
  "Andratschke et al., Clin Transl Radiat Oncol 2024": {
    title: "Reirradiation − still navigating uncharted waters?",
    url: "https://www.sciencedirect.com/science/article/pii/S2405630824001484",
  },
  "Moreno-Olmedo et al., Tech Innov Patient Support Radiat Oncol 2025": {
    title: "Pelvic stereotactic ablative body radiotherapy (SABR) reirradiation: UK SABR consortium guidance for use in routine clinical care",
    url: "https://doi.org/10.1016/j.tipsro.2025.100326",
  },
  "Paradis et al., Adv Radiat Oncol 2019": {
    title: "The Special Medical Physics Consult Process for Reirradiation Patients (percentages in Appendix E2)",
    url: "https://pmc.ncbi.nlm.nih.gov/articles/PMC6817723/",
  },
  "Murrell et al., BMC Cancer 2026": {
    title: "Re-evaluating previous dose and allowing increasing recovery (REPAIR): study protocol for a thoracic reirradiation phase I dose escalation trial",
    url: "https://doi.org/10.1186/s12885-026-15942-2",
  },
};

/** The paper of a source text. `name` is how the text cites it and `detail` is the rest of that text. */
function findPaper(source: string | null | undefined): (Paper & { name: string; detail: string }) | null {
  const name = source && Object.keys(PAPERS).find((key) => source.startsWith(key));
  return name ? { ...PAPERS[name], name, detail: source.slice(name.length) } : null;
}

export const limitPaper = (organ: string) => findPaper(constraints[organ]?.source);
export const normalLimitPaper = (organ: string) => findPaper(constraints[organ]?.normal_limit?.source);
export const sourcePaper = findPaper;
export const michiganPaper = PAPERS["Paradis et al., Adv Radiat Oncol 2019"];
export const recoveryPaper = (organ: string) => findPaper(recoveryGuide[organ]?.source);
