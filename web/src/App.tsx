import { useEffect, useMemo, useRef, useState } from "preact/hooks";
import { analyze, applicableConstraint, courseBiology, lqlOffered, monthsOrderErrors, publishedForInterval, recoveryLimitNote, usesNormalLimit, type Analysis, type CaseInput } from "./analysis";
import { buildCase, CaseError, defaultMetric, MAX_COURSES, MIN_COURSES, parseCase, structuresOf, withoutDoses, withStructures, type CaseForm, type Mode } from "./case-io";
import { Chart } from "./Chart";
import {
  constraints, INTERVAL_PENDING, isMeanDose, limitText, meanDoseNotice, metricName, normalLimitText, organs, RECOVERY_CONSTRAINT_CAUTION,
  RECOVERY_GUIDE_NOTICE, RECOVERY_GUIDE_TITLE, RECOVERY_NO_CONSENSUS, MICHIGAN_NOTICE, recoveryGuide, recoveryReferences, recoveryText, SHORT_INTERVAL_NOTE,
  reirradiationTypes, type Constraint,
} from "./clinical";
import { ComparisonCards, ComparisonResults, readComparison, StructureFields } from "./Comparison";
import { Field, LqlOption, readAb, readDose, readFractions, Results, shownError, thresholdReason } from "./components";
import { COURSE_COLORS, DONATION_URL, RADRESUME_URL, SLICER_EXTENSION_URL } from "./config";
import { fixed, parseNumber } from "./format";
import { michiganPaper, recoveryPaper, sourcePaper } from "./references";
import { buildReport } from "./report";
import { reloadWith, takeForm, watchVersion } from "./version";

const firstOrgan = Object.keys(organs)[0];

const initialForm: CaseForm = {
  mode: "Re-irradiation",
  // Empty: example doses would give a traffic light that nobody has asked for
  schedules: [{ dose: "", fractions: "", lql: false }, { dose: "", fractions: "", lql: false }],
  extraStructures: [],
  organ: firstOrgan,
  ab: String(organs[firstOrgan].ab),
  type: Object.keys(reirradiationTypes)[0],
  courses: [
    { dose: "", fractions: "", lql: false, technique: "" },
    { dose: "", fractions: "", lql: false, technique: "" },
  ],
  recovery: ["0"],
  months: [""],
  caseId: "",
  metric: defaultMetric(firstOrgan),
  notes: "",
};

const readRecovery = (text: string) => parseNumber(text, { min: 0, max: 100, integer: true });
const readMonths = (text: string) =>
  text.trim() === "" ? { value: null, error: null } : parseNumber(text, { min: 0, integer: true });

/** Values of the form, or null while any of them is missing or invalid. */
function readForm(form: CaseForm): CaseInput | null {
  const ab = readAb(form.ab).value;
  const courses = form.courses.map((c, i) => ({
    totalDose: readDose(c.dose).value,
    fractions: readFractions(c.fractions).value,
    useLql: c.lql,
    recovery: i < form.recovery.length ? readRecovery(form.recovery[i]).value : null,
  }));
  const valid = ab !== null && courses.every((c, i) => c.totalDose !== null && c.fractions !== null &&
    (c.recovery !== null || i === courses.length - 1));
  if (!valid) return null;
  return {
    organ: form.organ, ab, type: form.type,
    courses: courses.map((c) => ({ ...c, totalDose: c.totalDose!, fractions: c.fractions! })),
    months: form.months.map((text) => readMonths(text).value),
  };
}

const VERDICT = {
  within: { title: "Within limit", advice: "Model-based estimate." },
  borderline: { title: "Borderline", advice: "Caution advised." },
  above: { title: "Above limit", advice: "High risk." },
  course: { title: "Planned course too high", advice: "High risk." },
  conditions: { title: "Conditions not met", advice: "Caution advised." },
};

const NOT_EVALUATED = {
  category: "Cumulative dose is shown for reference only. This category is not compared with a cumulative limit.",
  interval: INTERVAL_PENDING,
  target: "Target volume selected. No upper dose constraint applies, as dose escalation may be clinically intended.",
  "no-constraint": "No re-irradiation-specific cumulative constraint is available for this organ, so the cumulative dose is not compared.",
};

function Verdict({ analysis, organ, empty }: { analysis: Analysis | null; organ: string; empty: boolean }) {
  if (!analysis) {
    return (
      <div class="verdict none">
        <h2>{empty ? "Enter the doses" : "No result"}</h2>
        <p>{empty ? "Enter the dose to the organ and the fractions of every course to see the cumulative dose."
          : "Correct the fields marked in the form to see the cumulative dose."}</p>
      </div>
    );
  }
  const cmp = analysis.comparison;
  const totals = (
    <dl>
      <div><dt>Cumulative EQD2</dt><dd>{fixed(analysis.eqd2)} Gy</dd></div>
      <div><dt>Cumulative BED</dt><dd>{fixed(analysis.bed)} Gy</dd></div>
      {cmp && <div><dt>{usesNormalLimit(analysis.choice) ? "Normal limit" : "Re-irradiation limit"} ({metricName(cmp.constraint)})</dt><dd>{cmp.constraint.eqd2} Gy EQD2</dd></div>}
      {cmp && !cmp.sameSum && (
        <div><dt>EQD2 compared (LQ, α/β {cmp.constraint.ab})</dt><dd>{fixed(cmp.eqd2)} Gy</dd></div>
      )}
    </dl>
  );
  if (!cmp) {
    return (
      <div class="verdict none">
        <p class="organ">{organ}</p>
        <h2>{analysis.notEvaluated === "interval" ? "Months needed" : analysis.notEvaluated === "order" ? "Check the months" : "Not compared"}</h2>
        <p>{analysis.notEvaluated === "order" ? analysis.monthsWarning : NOT_EVALUATED[analysis.notEvaluated!]}</p>
        {totals}
      </div>
    );
  }
  const verdict = VERDICT[cmp.cause ?? cmp.ratioClass];
  const side = cmp.margin < 0 ? "below" : cmp.margin > 0 ? "above" : "at";
  return (
    <div class={`verdict ${cmp.ratioClass}`}>
      <div class="lights" aria-hidden="true"><i /><i /><i /></div>
      <p class="organ">{organ}</p>
      <h2>{verdict.title}</h2>
      <p class="ratio"><b>{fixed(cmp.ratio)}</b> of the {isMeanDose(cmp.constraint) ? "mean dose limit" : "limit"}</p>
      <p>
        <strong>{cmp.cause && "The sum is "}{fixed(Math.abs(cmp.margin))} Gy {side} the limit{cmp.cause ? ", but:" : "."}</strong>
        {!cmp.cause && ` ${verdict.advice}`}
      </p>
      {cmp.courseNotices.map((notice) => <p key={notice}>{notice}</p>)}
      {cmp.cause && <p>{verdict.advice}</p>}
      {totals}
    </div>
  );
}

/** The citation of a limit, linked to the paper. Falls back to the plain text. */
function LimitSource({ source, short }: { source: string; short?: boolean }) {
  const paper = sourcePaper(source);
  if (!paper) return <>{source}</>;
  return (
    <>
      <a href={paper.url} title={paper.title} target="_blank" rel="noopener">{paper.name}</a>
      {!short && paper.detail}
    </>
  );
}

function LimitTable() {
  return (
    <details>
      <summary>Limits and references for all organs</summary>
      <div class="scroll">
        <table class="limits">
          <thead><tr><th scope="col">Organ</th><th scope="col">Normal limit</th><th scope="col">Re-irradiation limit</th><th scope="col">Evidence</th><th scope="col">Last reviewed</th><th scope="col">Reference</th></tr></thead>
          <tbody>
            {Object.entries(constraints).map(([name, c]) => (
              <tr key={name}>
                <th scope="row">{name}</th>
                <td>
                  {normalLimitText(c!)}
                  {c!.normal_limit && <><br /><LimitSource source={c!.normal_limit.source} short />. {c!.normal_limit.evidence}. Last reviewed: <span class="date">{c!.normal_limit.reviewed}</span></>}
                </td>
                <td>{limitText(c!)}</td>
                <td>{c!.evidence}</td>
                <td class="date">{c!.reviewed}</td>
                <td><LimitSource source={c!.source} short /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p class="hint">
        Both limits apply to the sum of all courses, with the metric of the re-irradiation limit. The re-irradiation
        limit already allows for some recovery, so it is used only from the interval shown and with 0% recovery. The normal
        limit, that of a single course, is used in any other case.
      </p>
      <p class="hint">RadComp has no re-irradiation-specific cumulative limit for the organs that are not listed.</p>
    </details>
  );
}

function RecoveryTable({ selected }: { selected: string }) {
  return (
    <details>
      <summary>Guide to recovery values for all organs (very little consensus)</summary>
      <p class="notice warn"><b>{RECOVERY_GUIDE_TITLE}</b> {RECOVERY_GUIDE_NOTICE}</p>
      <p class="hint">{MICHIGAN_NOTICE} <a href={michiganPaper.url} title={michiganPaper.title} target="_blank" rel="noopener">Paradis et al. 2019, Appendix E2</a></p>
      <div class="scroll">
        <table class="limits recovery">
          <thead><tr><th scope="col">Organ</th><th scope="col">Guide value</th><th scope="col">Evidence</th><th scope="col">Michigan template</th><th scope="col">Comment</th><th scope="col">Last reviewed</th><th scope="col">Reference</th></tr></thead>
          <tbody>
            {Object.entries(recoveryGuide).map(([name, guide]) => {
              const paper = recoveryPaper(name);
              return (
                <tr key={name} class={name === selected ? "selected" : ""}>
                  <th scope="row">{name}</th>
                  <td>{recoveryText(guide!)}</td>
                  <td>{guide!.evidence}</td>
                  <td>{guide!.michigan ?? "Not included"}</td>
                  <td>{guide!.note}</td>
                  <td class="date">{guide!.reviewed}</td>
                  <td>{paper && <a href={paper.url} title={paper.title} target="_blank" rel="noopener">{paper.name}</a>}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </details>
  );
}

function fileName(caseId: string, fallback: string): string {
  return caseId.replace(/[^A-Za-z0-9_-]+/g, "_").replace(/^_+|_+$/g, "") || fallback;
}

/**
 * The PDF code is a separate file. main.tsx loads it right after the page, so that a tab left
 * open for hours does not mix it with the file of a later version of the site.
 */
export const loadPdf = () => import("./pdf");

function download(content: Blob, name: string) {
  const url = URL.createObjectURL(content);
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}

function courseTitle(index: number, count: number): string {
  if (index === count - 1) return "Planned course";
  return index === 0 ? "Previous course" : "Previous re-irradiation";
}

function plural(n: number, word: string) {
  return `${n} ${word}${n === 1 ? "" : "s"}`;
}

export function App() {
  const [form, setForm] = useState<CaseForm>(() => takeForm(initialForm) ?? initialForm);
  const [outdated, setOutdated] = useState(false);
  useEffect(() => watchVersion(() => setOutdated(true)), []);
  const [message, setMessage] = useState<{ error: boolean; text: string } | null>(null);
  const file = useRef<HTMLInputElement>(null);
  const input = useMemo(() => readForm(form), [form]);
  const analysis = useMemo(() => input && analyze(input), [input]);

  const update = (patch: Partial<CaseForm>) => setForm((f) => ({ ...f, ...patch }));
  const updateCourse = (index: number, patch: Partial<CaseForm["courses"][number]>) =>
    setForm((f) => ({ ...f, courses: f.courses.map((c, i) => (i === index ? { ...c, ...patch } : c)) }));
  const replaceAt = (list: string[], index: number, value: string) =>
    list.map((old, i) => (i === index ? value : old));

  const comparing = form.mode === "Standard Comparison";
  const comparison = useMemo(() => readComparison(form), [form]);

  const count = form.courses.length;
  const last = `RT${count}`;
  const organ = organs[form.organ];
  // The limit in use: the re-irradiation or the normal one, by the months and the recovery entered
  const reirradiationLimit: Constraint | undefined = constraints[form.organ];
  const constraint = applicableConstraint(reirradiationLimit, analysis?.choice ?? null) ?? reirradiationLimit;
  const limitNotice = analysis?.limitNotice;
  const recoveryNote = reirradiationTypes[form.type].cumulative ? recoveryLimitNote(reirradiationLimit) : null;
  const anyRecovery = form.recovery.some((text) => (readRecovery(text).value ?? 0) > 0);
  const meanDose = isMeanDose(constraint);
  const ab = readAb(form.ab);
  const type = reirradiationTypes[form.type];
  const references = recoveryReferences[form.organ];
  const guide = recoveryGuide[form.organ];
  const planned = analysis?.courses.at(-1);
  const budget = analysis?.comparison?.budget;
  const currentRow = budget?.rows.find((r) => r.fractions === planned!.fractions);

  // The doses are those received by the chosen organ, so they do not carry over to another one
  const chooseOrgan = (name: string) => update({
    organ: name, ab: String(organs[name].ab), metric: defaultMetric(name), courses: withoutDoses(form.courses),
    ...otherFirstStructure(name),
  });
  /** With several structures, the doses of the first one are its own too. */
  const otherFirstStructure = (name: string) =>
    name !== form.organ && form.extraStructures.length ? { schedules: withoutDoses(form.schedules) } : {};

  const addCourse = () => setForm((f) => ({
    ...f,
    courses: [...f.courses, { dose: "", fractions: "", lql: false, technique: "" }],
    recovery: [...f.recovery, "0"],
    // The planned course is another one, so the months are asked again
    months: f.courses.map(() => ""),
  }));
  const removeCourse = () => setForm((f) => ({
    ...f,
    courses: f.courses.slice(0, -1), recovery: f.recovery.slice(0, -1), months: f.recovery.slice(1).map(() => ""),
  }));

  const monthsErrors = monthsOrderErrors(form.months.map((text) => readMonths(text).value), `RT${form.courses.length}`);
  const monthsValid = form.months.every((text) => readMonths(text).error === null);
  const canSave = comparing ? comparison.every((s) => s.cells.every((c) => c !== null)) : analysis !== null && monthsValid;
  const save = () => {
    // Saved as applied: LQL ticked for a dose that no longer needs it is not kept
    const text = buildCase(comparing
      ? withStructures(form, structuresOf(form).map((s, k) => ({
          ...s, doses: s.doses.map((d, i) => ({ ...d, lql: comparison[k].cells[i]!.useLql })),
        })))
      : { ...form, courses: form.courses.map((c, i) => ({ ...c, lql: analysis!.courses[i].useLql })) });
    download(new Blob([text], { type: "application/json" }), `radcomp_case_${fileName(form.caseId, "report")}.json`);
  };
  const monthsComplete = input !== null && input.months.every((m) => m !== null) && monthsErrors.every((e) => e === null);
  const downloadPdf = async () => {
    const blocks = buildReport({
      input: input!, analysis: analysis!, caseId: form.caseId, metric: form.metric,
      techniques: form.courses.map((c) => c.technique), notes: form.notes,
    });
    try {
      const { renderReport } = await loadPdf();
      download(renderReport(blocks).output("blob"), `radcomp_reirradiation_${fileName(form.caseId, "report")}.pdf`);
    } catch (error) {
      console.error(error);
      setMessage({ error: true, text: "The PDF could not be created. Save the case, reload the page, load the case and try again." });
      scrollTo({ top: 0 });
    }
  };
  const load = async (input: HTMLInputElement) => {
    const chosen = input.files?.[0];
    input.value = "";
    if (!chosen) return;
    try {
      const loaded = parseCase(await chosen.text());
      update({ ...otherFirstStructure(loaded.organ!), ...loaded });
      setMessage({ error: false, text: `Case loaded from ${chosen.name}.` });
    } catch (error) {
      if (!(error instanceof CaseError)) throw error;
      setMessage({ error: true, text: `Case not loaded: ${error.message}` });
    }
  };

  return (
    <>
      <header>
        <h1>RadComp</h1>
        <p>BED, EQD2 and re-irradiation</p>
        <p class="sister">
          Treatment interrupted? <a href={RADRESUME_URL} target="_blank" rel="noopener">Open RadResume</a>
        </p>
        <p class="sister">
          Need a 3D DVH? <a href={SLICER_EXTENSION_URL} target="_blank" rel="noopener"
            title="Free and open-source extension of 3D Slicer">Open RadReirradiation</a>
        </p>
        <nav>
          <button type="button" onClick={() => file.current!.click()}>Load case</button>
          <button type="button" onClick={save} disabled={!canSave}>Save case</button>
          {DONATION_URL && <a class="button" href={DONATION_URL} target="_blank" rel="noopener">Support RadComp</a>}
          <input ref={file} id="case-file" type="file" accept=".json,application/json" hidden
            aria-label="Case file" onChange={(e) => load(e.currentTarget)} />
        </nav>
      </header>
      {outdated && (
        <p class="notice bad outdated" role="alert">
          <b>This page is out of date.</b> A new version of RadComp is available, and its limits may have changed.{" "}
          <button type="button" onClick={() => reloadWith(form)}>Reload and keep my data</button>
        </p>
      )}
      {message && (
        <p class={`notice ${message.error ? "bad" : ""}`} role="status">
          {message.text} <button type="button" class="link" onClick={() => setMessage(null)}>Dismiss</button>
        </p>
      )}

      <main class={comparing && form.extraStructures.length ? "wide" : ""}>
        <section class="setup" aria-label="Settings">
          <fieldset class="modes">
            <legend>Calculation mode</legend>
            {(["Re-irradiation", "Standard Comparison"] as Mode[]).map((mode) => (
              <label key={mode}>
                <input type="radio" name="mode" checked={form.mode === mode} onChange={() => update({ mode })} />
                {mode}
              </label>
            ))}
          </fieldset>
          {!comparing && <>
          <div class="field">
            <label for="organ">Organ or tissue</label>
            <select id="organ" value={form.organ} onChange={(e) => chooseOrgan(e.currentTarget.value)}>
              {Object.keys(organs).map((name) => <option key={name}>{name}</option>)}
            </select>
            <p class="hint">
              {constraint
                ? `Re-irradiation limit: ${limitText(constraints[form.organ]!)}`
                : "No re-irradiation-specific cumulative limit available."}
            </p>
          </div>
          <Field id="ab" label="α/β ratio" unit="Gy" value={form.ab} error={ab.error} onChange={(v) => update({ ab: v })}>
            <p class="hint">{ab.value === organ.ab ? `Source: ${organ.source.trim()}` : `Custom value. Reference: ${organ.ab} Gy`}</p>
          </Field>
          <div class="field">
            <label for="type">ESTRO-EORTC classification</label>
            <select id="type" value={form.type} onChange={(e) => update({ type: e.currentTarget.value })}>
              {Object.keys(reirradiationTypes).map((name) => <option key={name}>{name}</option>)}
            </select>
            <p class="hint">{type.definition}</p>
          </div>
          <details>
            <summary>What do the four categories mean?</summary>
            {Object.entries(reirradiationTypes).map(([name, info]) => (
              <p key={name}><b>{name}.</b> {info.definition} {info.when} {info.calculation}</p>
            ))}
            <p class="hint">Source: Andratschke et al., Lancet Oncol 2022;23:e469-e478.</p>
          </details>
          </>}
        </section>

        {comparing ? (
          <>
            <StructureFields form={form} setForm={setForm} />
            <ComparisonCards form={form} setForm={setForm} structures={comparison} />
            <ComparisonResults structures={comparison} />
          </>
        ) : <>
        <section class="courses" aria-label="Radiation courses">
          <div class="heading">
            <h2>Dose to the organ at risk</h2>
            <div>
              <button type="button" onClick={addCourse} disabled={count >= MAX_COURSES}>Add course</button>
              <button type="button" onClick={removeCourse} disabled={count <= MIN_COURSES}>Remove last</button>
            </div>
          </div>
          <p class="hint">
            Enter the dose received by the organ{constraint ? ` (${metricName(constraint)})` : ""}, not the prescription
            dose. The last course, {last}, is the planned one.
          </p>
          {meanDose && <p class="mean-dose"><b>{form.organ}:</b> {meanDoseNotice(constraint)}</p>}
          {/* Once, before the courses, so that it is read before any percentage is entered */}
          {recoveryNote && <p class="notice warn">{recoveryNote}</p>}
          <div class="cards">
            {form.courses.map((c, i) => {
              const dose = readDose(c.dose);
              const fractions = readFractions(c.fractions);
              const isPlanned = i === count - 1;
              const offered = ab.value !== null && dose.value !== null && fractions.value !== null &&
                lqlOffered(dose.value, fractions.value, ab.value);
              const months = isPlanned ? null : readMonths(form.months[i]).value;
              return (
                <article key={i} style={{ "--course": COURSE_COLORS[i] }}>
                  <h3>RT{i + 1} <span>{courseTitle(i, count)}</span></h3>
                  <div class="pair">
                    <Field id={`dose-${i + 1}`} label={meanDose ? "Total MEAN dose" : "Total dose"} unit="Gy" value={c.dose} error={shownError(c.dose, dose.error)}
                      onChange={(v) => updateCourse(i, { dose: v })} />
                    <Field id={`fractions-${i + 1}`} label="Fractions" value={c.fractions} error={shownError(c.fractions, fractions.error)}
                      onChange={(v) => updateCourse(i, { fractions: v })} />
                  </div>
                  {isPlanned ? (
                    <p class="hint">Counted at 100%.</p>
                  ) : (
                    <Field id={`recovery-${i + 1}`} label={`Recovery by the time of ${last}`} unit="%"
                      value={form.recovery[i]} error={readRecovery(form.recovery[i]).error}
                      onChange={(v) => update({ recovery: replaceAt(form.recovery, i, v) })}>
                      {guide && (
                        <p class="hint">
                          Guide only, very little consensus: {recoveryText(guide)}.
                          {guide.michigan && ` Michigan template: ${guide.michigan}.`}
                        </p>
                      )}
                    </Field>
                  )}
                  {!isPlanned && (
                    <Field id={`months-${i + 1}`} label={`Time from RT${i + 1} to ${last}`} unit="months"
                      value={form.months[i]} error={readMonths(form.months[i]).error ?? monthsErrors[i]}
                      onChange={(v) => update({ months: replaceAt(form.months, i, v) })}>
                      {form.months[i].trim() === "" && <p class="hint">Needed to choose the limit and for the PDF report.</p>}
                      {references && months !== null && (
                        <p class="hint">
                          {`Published for ${plural(months, "month")} (reference only): ` + publishedForInterval(form.organ, months)
                              .map((p) => `${p.label} ${p.percentage === null ? "no value" : `${p.percentage}%`}`).join("; ") + "."}
                        </p>
                      )}
                    </Field>
                  )}
                  {offered && (
                    <LqlOption id={`lql-${i + 1}`} checked={c.lql} onChange={(lql) => updateCourse(i, { lql })}
                      reason={thresholdReason(2 * ab.value!)} informative />
                  )}
                  <Results result={courseBiology(dose.value, fractions.value, c.lql, ab.value)} ab={ab.value} />
                </article>
              );
            })}
          </div>
          {analysis && analysis.orderIssues.length > 0 && (
            <p class="notice warn">
              A more recent course has more recovery than an older one (
              {analysis.orderIssues.map(([i, j]) => `RT${j} > RT${i}`).join(", ")}). It has had less time to recover,
              and re-irradiated tissue may have a reduced recovery capacity. Check that this is intended.
            </p>
          )}
          {analysis && analysis.shortIntervals.length > 0 && (
            <p class="notice warn">
              Recovery is assumed less than 6 months before {last} for{" "}
              {analysis.shortIntervals.map((s) => `${s.name} (${plural(s.months, "month")})`).join(", ")}. Most
              re-irradiation guidelines assume little or no recovery for such short intervals.
            </p>
          )}
          {anyRecovery && analysis?.comparison && !limitNotice && <p class="notice warn">{RECOVERY_CONSTRAINT_CAUTION}</p>}
          <details>
            <summary>How recovery is applied, and published values</summary>
            <p>
              Each percentage reduces only the BED of its own course. It is measured at the time of the planned course
              ({last}), counting all the time elapsed since that course. Recoveries are not chained between intervals.
              0% means no recovery, the most conservative option. The value is a clinical judgement of the user.
            </p>
            {references ? (
              <>
                {references.references.map((ref) => (
                  <p key={ref.label}>
                    <b>{ref.label}.</b> {ref.evidence}: {ref.points.map(([m, pct]) => `${pct}% at ${m} months`).join(", ")}. {ref.source}.
                  </p>
                ))}
                <p>{references.note}</p>
                <p>These values are never filled in automatically. They must be adapted to the patient.</p>
              </>
            ) : <p>{RECOVERY_NO_CONSENSUS}</p>}
          </details>
          <RecoveryTable selected={form.organ} />
        </section>

        <aside>
          {limitNotice && <p class="notice interval" role="status">{limitNotice}</p>}
          <div aria-live="polite"><Verdict analysis={analysis} organ={form.organ} empty={form.courses.some((c) => c.dose.trim() === "" || c.fractions.trim() === "")} /></div>
          <p class="short-interval">{SHORT_INTERVAL_NOTE}</p>
          {constraint && (
            <p class="hint source">
              <b>Source of the limit:</b> <LimitSource source={constraint.source} />.
              <br /><b>Evidence:</b> {constraint.evidence}.
              <br /><b>Literature last reviewed:</b> <span class="date">{constraint.reviewed}</span>.
            </p>
          )}
        </aside>

        {analysis && (
          <section aria-label="Cumulative dose">
            <h2>Cumulative dose</h2>
            <Chart analysis={analysis} />
            <p class="formula">
              BED = {analysis.courses.map((c) => (c.recovery === null
                ? `${c.name} ${fixed(c.bed)}`
                : `${c.name} ${fixed(c.bed)} × (1 − ${fixed(c.recovery / 100)})`)).join(" + ")} = <b>{fixed(analysis.bed)} Gy</b>
              <br />
              EQD2 = {fixed(analysis.bed)} / (1 + 2/{fixed(ab.value!)}) = <b>{fixed(analysis.eqd2)} Gy</b>
            </p>
            <p class="hint">
              {meanDose
                ? "Sum of the mean doses of all courses, for the same organ volume."
                : "Peak-to-peak sum: the maximum doses of all courses are assumed to coincide."} It does not replace DVH
              analysis or voxel-level dose accumulation.
            </p>
            <p class="hint">
              For a voxel-by-voxel 3D analysis with DVH, use our free and open-source 3D Slicer
              extension, <a href={SLICER_EXTENSION_URL} target="_blank" rel="noopener">RadReirradiation</a>.
            </p>
          </section>
        )}

        <section aria-label="Reference of the limit">
          <h2>Re-irradiation limit and reference</h2>
          {constraint ? (
            <>
              <p>
                <b>{form.organ}, re-irradiation limit:</b> {limitText(constraints[form.organ]!)}.{" "}
                <LimitSource source={constraints[form.organ]!.source} />.
                <br /><b>Normal limit:</b> {normalLimitText(constraints[form.organ]!)}.{" "}
                {constraint.normal_limit && <><LimitSource source={constraint.normal_limit.source} />.</>}
              </p>
              <p>
                {limitNotice && <>{limitNotice} </>}<b>Evidence:</b> {constraint.evidence}. <b>Literature last reviewed:</b> <span class="date">{constraint.reviewed}</span>.
              </p>
              <p>{constraint.note}</p>
            </>
          ) : <p>No re-irradiation-specific cumulative limit is available for {form.organ}.</p>}
          <LimitTable />
        </section>

        {budget && (
          <section aria-label="Dose budget">
            <h2>Dose budget for {last}</h2>
            {budget.budgetEqd2 <= 0 ? (
              <p class="notice bad">
                No dose budget left. The previous courses, after recovery, already reach {fixed(budget.previousEqd2)} Gy
                EQD2, at or above the limit ({constraint!.eqd2} Gy).
              </p>
            ) : (
              <>
                <p>
                  With {plural(planned!.fractions, "fraction")}, {last} can deliver up to <b>{fixed(currentRow!.maxGreen)} Gy</b> to
                  the organ and stay green, and up to <b>{fixed(currentRow!.maxLimit)} Gy</b> and stay below the limit.
                  You entered {fixed(planned!.totalDose)} Gy.
                </p>
                <div class="scroll">
                  <table>
                    <thead>
                      <tr><th rowSpan={2}>Fractions</th><th colSpan={2}>Green (&lt; 0.9)</th><th colSpan={2}>Below limit (&lt; 1.0)</th></tr>
                      <tr><th>Total Gy</th><th>Gy/fx</th><th>Total Gy</th><th>Gy/fx</th></tr>
                    </thead>
                    <tbody>
                      {budget.rows.map((r) => (
                        <tr key={r.fractions} class={r === currentRow ? "current" : ""}>
                          <th scope="row">{r.fractions}</th>
                          <td>{fixed(r.maxGreen)}</td><td>{fixed(r.maxGreenPerFx)}</td>
                          <td>{fixed(r.maxLimit)}</td><td>{fixed(r.maxLimitPerFx)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <p class="hint">
                  Previous courses use {fixed(budget.previousEqd2)} Gy EQD2 after recovery, which leaves{" "}
                  {fixed(budget.budgetEqd2)} Gy EQD2 (α/β = {constraint!.ab} Gy). {meanDose ? "Highest physical MEAN dose" : "Maximum physical dose"} to the organ,
                  rounded down. LQ model.
                  {analysis!.choice === "reirradiation" && ` ${last} on its own is also kept within the normal limit${
                    constraint!.course_conditions ? " and, for green, within the conditions of the re-irradiation limit" : ""}.`}
                </p>
              </>
            )}
          </section>
        )}

        <section aria-label="Report">
          <h2>Re-irradiation report (ReCOG)</h2>
          <p class="hint">
            For documentation only: these fields appear in the PDF and are saved with the case, but do not change the
            calculation. Do not enter patient names or other identifiers.
          </p>
          <div class="grid">
            <Field id="case-id" text label="Case identifier (anonymized)" value={form.caseId} onChange={(v) => update({ caseId: v })} />
            <Field id="metric" text label="Dose metric" value={form.metric} onChange={(v) => update({ metric: v })} />
            {form.courses.map((c, i) => (
              <Field key={`t${i}`} id={`technique-${i + 1}`} text label={`RT${i + 1} technique`} value={c.technique}
                onChange={(v) => updateCourse(i, { technique: v })} />
            ))}
            <div class="field wide">
              <label for="notes">Clinical notes</label>
              <textarea id="notes" rows={3} value={form.notes} onInput={(e) => update({ notes: e.currentTarget.value })} />
            </div>
          </div>
          <div class="report">
            <button type="button" class="primary" onClick={downloadPdf} disabled={!monthsComplete}>Download PDF report</button>
            {!monthsComplete && (
              <p class="hint">
                {analysis?.monthsWarning ? "Correct the months marked in the form to create the PDF."
                  : analysis ? "Enter the months of every previous course, below its recovery percentage, to create the PDF."
                  : "Complete the dose and the fractions of every course, and correct any field marked in the form, to create the PDF."}
              </p>
            )}
          </div>
        </section>
        </>}
      </main>
    </>
  );
}
