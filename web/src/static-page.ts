/**
 * Text of the page that does not need JavaScript: search engines that only read the HTML,
 * and most AI assistants, see nothing of the calculator itself. vite.config.ts writes it into
 * index.html, with the limits taken from the same data as the calculator.
 */
import { MAX_COURSES } from "./case-io";
import {
  constraints, limitText, normalLimitText, organs, RECOVERY_GUIDE_NOTICE, RECOVERY_GUIDE_TITLE, MICHIGAN_NOTICE, recoveryGuide, recoveryText, reirradiationTypes,
} from "./clinical";
import { RADRESUME_URL, REPOSITORY_URL, SITE_URL, SLICER_EXTENSION_URL } from "./config";
import { limitPaper, michiganPaper, normalLimitPaper, recoveryPaper } from "./references";

const escape = (text: string) =>
  text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

const link = (url: string, text: string) =>
  `<a href="${escape(url)}" target="_blank" rel="noopener">${escape(text)}</a>`;

const limitRows = Object.entries(constraints).map(([organ, c]) => {
  const paper = limitPaper(organ);
  const normal = normalLimitPaper(organ);
  return `<tr><th scope="row">${escape(organ)}</th><td>${escape(normalLimitText(c!))}` +
    `${normal ? `<br />${link(normal.url, normal.name)}. ${escape(c!.normal_limit!.evidence)}. Last reviewed: <span class="date">${c!.normal_limit!.reviewed}</span>` : ""}</td><td>${escape(limitText(c!))}</td>` +
    `<td>${escape(c!.evidence)}</td><td class="date">${c!.reviewed}</td>` +
    `<td>${paper ? link(paper.url, paper.name) : escape(c!.source)}</td></tr>`;
}).join("\n");

const recoveryRows = Object.entries(recoveryGuide).map(([organ, guide]) => {
  const paper = recoveryPaper(organ);
  const comment = guide!.note;
  return `<tr><th scope="row">${escape(organ)}</th><td>${escape(recoveryText(guide!))}</td>` +
    `<td>${escape(guide!.evidence)}</td><td>${escape(guide!.michigan ?? "Not included")}</td><td>${escape(comment)}</td><td class="date">${guide!.reviewed}</td>` +
    `<td>${paper ? link(paper.url, paper.name) : ""}</td></tr>`;
}).join("\n");

const withoutLimit = Object.keys(organs).filter((name) => !constraints[name] && !/Tumor|General|NSCLC/.test(name));

const categories = Object.entries(reirradiationTypes)
  .map(([name, type]) => `<li><b>${escape(name)}.</b> ${escape(type.definition)}</li>`).join("\n");

const questions: [question: string, answer: string][] = [
  ["How are BED and EQD2 calculated?", `
    <p>With the linear-quadratic (LQ) model, for a total dose D given in fractions of dose d:</p>
    <p class="formula">BED = D × (1 + d / (α/β))<br />EQD2 = BED / (1 + 2 / (α/β))</p>
    <p>For example, 30 Gy in 10 fractions with α/β = 2 Gy is a BED of 75 Gy and an EQD2 of 37.5 Gy.</p>`],
  ["What changes at high doses per fraction (SBRT and SRS)?", `
    <p>The LQ model can overestimate the effect of large fractions. Above dT = 2 × α/β, RadComp offers the
    linear-quadratic-linear (LQL) model, in which BED grows linearly with dose per fraction
    (${link("https://doi.org/10.1118/1.2969065", "Astrahan, Med Phys 2008")}). The user decides whether to apply it. In re-irradiation it is for information only: the comparison with the limits
    always uses LQ, the more conservative model.</p>`],
  ["How is the cumulative re-irradiation dose calculated?", `
    <p>RadComp adds the BED received by the organ at risk in each course, from 2 to ${MAX_COURSES} courses, and converts the
    sum to EQD2. It is a peak-to-peak sum: the maximum doses of all courses are assumed to coincide. For
    limits of mean dose (liver, heart, lungs and kidneys), the mean doses are added instead. It does not replace
    DVH analysis or voxel-level dose accumulation.</p>
    <p>The user can enter a percentage of recovery for each previous course. The default is 0%, the most conservative option.</p>`],
  ["Which cumulative dose limits does it use for re-irradiation?", `
    <p>These cumulative EQD2 limits come from published re-irradiation studies. Many are based on retrospective data
    and are not firm limits. They can change as new evidence appears, so the table shows when the literature was last
    reviewed for each one.</p>
    <p>Each limit applies to the sum of all courses. The re-irradiation limit already allows for some recovery, so
    RadComp uses it only from a minimum interval and with 0% recovery. For shorter intervals, or if a percentage of
    recovery is entered, it uses the normal limit, that of a single course, so that recovery is not counted twice. The planned course on its
    own must also stay within the normal limit.</p>
    <div class="scroll"><table class="limits">
    <thead><tr><th scope="col">Organ at risk</th><th scope="col">Normal limit</th><th scope="col">Re-irradiation limit</th><th scope="col">Evidence</th><th scope="col">Last reviewed</th><th scope="col">Reference</th></tr></thead>
    <tbody>
${limitRows}
    </tbody></table></div>
    <p>No re-irradiation-specific cumulative limit is available in RadComp for: ${escape(withoutLimit.join(", "))}.</p>`],
  ["What percentage of recovery can be assumed for each organ?", `
    <p><b>${escape(RECOVERY_GUIDE_TITLE)}</b> ${escape(RECOVERY_GUIDE_NOTICE)}</p>
    <p>${escape(MICHIGAN_NOTICE)} ${link(michiganPaper.url, "Paradis et al. 2019, Appendix E2")}</p>
    <div class="scroll"><table class="limits recovery">
    <thead><tr><th scope="col">Organ at risk</th><th scope="col">Guide value</th><th scope="col">Evidence</th><th scope="col">Michigan template</th><th scope="col">Comment</th><th scope="col">Last reviewed</th><th scope="col">Reference</th></tr></thead>
    <tbody>
${recoveryRows}
    </tbody></table></div>`],
  ["Which re-irradiation classification does it follow?", `
    <p>The ESTRO-EORTC consensus (Andratschke et al., Lancet Oncol 2022;23:e469-e478), with four categories:</p>
    <ul>
${categories}
    </ul>`],
  ["Can I compare fractionation schedules?", `
    <p>Yes. Standard Comparison shows the BED and EQD2 of 2 to ${MAX_COURSES} schedules side by side, each evaluated on its own.
    It can include the tumor and several organs at risk, each with its own dose, α/β and, when there is one, dose limit.</p>`],
  ["Can I save my work or get a report?", `
    <p>Yes. A re-irradiation case can be downloaded as a PDF report, and any case can be saved as a file and loaded again.
    All calculations run in your browser, and the cases you enter are not sent or stored anywhere.</p>`],
  ["Is it free? Can I use it for clinical decisions?", `
    <p>RadComp is free, needs no account and is open source (${link(REPOSITORY_URL, "code on GitHub")}). It is for educational
    and research use only and is not a medical device. A certified Medical Physicist or Radiation Oncologist must
    independently verify any result before a clinical decision.</p>`],
  ["Can I do a voxel-based 3D analysis with DVH?", `
    <p>Not in RadComp, which works with the dose at a point or the mean dose. For that, use the sister tool
    ${link(SLICER_EXTENSION_URL, "RadReirradiation")}, a free and open-source extension of 3D Slicer. It registers the images of both
    treatments, adds the EQD2 voxel by voxel and shows the DVH of each structure. It is installed from the Extensions
    Manager of 3D Slicer and needs the SlicerRT extension.</p>`],
  ["What if a treatment was interrupted?", `
    <p>RadComp does not calculate the compensation of missed fractions. The sister tool ${link(RADRESUME_URL, "RadResume")} does.</p>`],
];

export const staticPage = `
<section id="about" aria-labelledby="about-title">
<h2 id="about-title">About RadComp</h2>
<p>RadComp is a free online radiotherapy calculator for medical physicists and radiation oncologists. It converts
physical dose to BED and EQD2, compares fractionation schedules, and estimates the cumulative dose to organs at risk in
re-irradiation, compared with published limits for ${Object.keys(constraints).length} organs.</p>
${questions.map(([question, answer]) => `<details>
<summary><h3>${question}</h3></summary>${answer}
</details>`).join("\n")}
</section>
<footer>
<p><b>Educational and research use only.</b> RadComp is not a medical device and has not been cleared by any
regulatory body (FDA, CE, etc.) for clinical use. Results must be independently verified by a certified
Medical Physicist or Radiation Oncologist before any clinical decision. The user assumes all responsibility
for their interpretation and application, and the developers are not liable for damages, clinical errors or
consequences arising from the use of this software.</p>
<p>All calculations run in your browser. The cases you enter are not sent or stored anywhere. Visits are counted
with Google Analytics. Developed by Luis Fernando Paredes, clinical medical physicist. ${link(REPOSITORY_URL, "Source code")}</p>
</footer>`;

/** Description of the app for search engines (schema.org). */
export const structuredData = JSON.stringify({
  "@context": "https://schema.org",
  "@type": "WebApplication",
  name: "RadComp",
  url: SITE_URL,
  description: "Free radiotherapy calculator: BED and EQD2, comparison of fractionation schedules, and cumulative " +
    "re-irradiation dose with organ-specific limits. Educational and research use only.",
  image: `${SITE_URL}social.png`,
  applicationCategory: "EducationalApplication",
  operatingSystem: "Any",
  browserRequirements: "Requires JavaScript",
  inLanguage: "en",
  isAccessibleForFree: true,
  offers: { "@type": "Offer", price: "0", priceCurrency: "USD" },
  license: `${REPOSITORY_URL}/blob/main/LICENSE`,
  sameAs: REPOSITORY_URL,
  author: { "@type": "Person", name: "Luis Fernando Paredes", jobTitle: "Clinical medical physicist" },
});
