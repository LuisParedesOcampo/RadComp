/** Standard Comparison: up to 6 schedules side by side, each evaluated on its own. */
import { compareSchedules, courseBiology, scheduleName, type ScheduleResult } from "./analysis";
import { MAX_COURSES, MIN_COURSES, type CaseForm } from "./case-io";
import { ComparisonChart } from "./Chart";
import { Field, LqlOption, readAb, readDose, readFractions, Results, shownError, thresholdReason } from "./components";
import { COURSE_COLORS } from "./config";
import { fixed } from "./format";

/** Results for the form, or null while any value is missing or invalid. */
export function readSchedules(form: CaseForm): ScheduleResult[] | null {
  const ab = readAb(form.ab).value;
  const schedules = form.schedules.map((s) => ({
    totalDose: readDose(s.dose).value, fractions: readFractions(s.fractions).value, useLql: s.lql,
  }));
  if (ab === null || schedules.some((s) => s.totalDose === null || s.fractions === null)) return null;
  return compareSchedules(schedules.map((s) => ({ ...s, totalDose: s.totalDose!, fractions: s.fractions! })), ab);
}

export function ComparisonCards({ form, update }: {
  form: CaseForm; update: (patch: Partial<CaseForm>) => void;
}) {
  const { schedules } = form;
  const ab = readAb(form.ab).value;
  const change = (index: number, patch: Partial<CaseForm["schedules"][number]>) =>
    update({ schedules: schedules.map((s, i) => (i === index ? { ...s, ...patch } : s)) });
  return (
    <section class="courses" aria-label="Schedules">
      <div class="heading">
        <h2>Schedules</h2>
        <div>
          <button type="button" disabled={schedules.length >= MAX_COURSES}
            onClick={() => update({ schedules: [...schedules, { dose: "", fractions: "", lql: false }] })}>Add schedule</button>
          <button type="button" disabled={schedules.length <= MIN_COURSES}
            onClick={() => update({ schedules: schedules.slice(0, -1) })}>Remove last</button>
        </div>
      </div>
      <p class="hint">Schedule A is the reference. Each schedule is evaluated independently, without summation.</p>
      <div class="cards">
        {schedules.map((s, i) => {
          const name = scheduleName(i);
          const dose = readDose(s.dose);
          const fractions = readFractions(s.fractions);
          const offered = ab !== null && dose.value !== null && fractions.value !== null &&
            dose.value / fractions.value > 2 * ab;
          return (
            <article key={i} style={{ "--course": COURSE_COLORS[i] }}>
              <h3>{name} <span>{i === 0 ? "Reference" : "Alternative"}</span></h3>
              <div class="pair">
                <Field id={`schedule-dose-${name}`} label="Total dose" unit="Gy" value={s.dose} error={shownError(s.dose, dose.error)}
                  onChange={(v) => change(i, { dose: v })} />
                <Field id={`schedule-fractions-${name}`} label="Fractions" value={s.fractions} error={shownError(s.fractions, fractions.error)}
                  onChange={(v) => change(i, { fractions: v })} />
              </div>
              {offered && (
                <LqlOption id={`schedule-lql-${name}`} checked={s.lql} reason={thresholdReason(2 * ab)}
                  onChange={(lql) => change(i, { lql })} />
              )}
              <Results result={courseBiology(dose.value, fractions.value, s.lql, ab)} ab={ab} />
            </article>
          );
        })}
      </div>
    </section>
  );
}

function difference(value: number, reference: number): string {
  const text = fixed(Math.abs(value - reference));
  if (text === "0.00") return text;
  return `${value > reference ? "+" : "−"}${text}`;
}

export function ComparisonResults({ results }: { results: ScheduleResult[] | null }) {
  return (
    <>
      <aside aria-live="polite">
        <div class="verdict none">
          {results ? (
            <>
              <h2>EQD2 vs A</h2>
              <table>
                <thead><tr><th scope="col">Schedule</th><th>EQD2 (Gy)</th><th>Difference</th></tr></thead>
                <tbody>
                  {results.map((r, i) => (
                    <tr key={r.name}>
                      <th scope="row">{r.name}</th><td><b>{fixed(r.eqd2)}</b></td>
                      <td>{i === 0 ? "Reference" : difference(r.eqd2, results[0].eqd2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </>
          ) : (
            <>
              <h2>No result</h2>
              <p>Enter the dose and the fractions of every schedule to see the comparison.</p>
            </>
          )}
        </div>
      </aside>
      {results && (
        <section aria-label="Comparison chart">
          <h2>BED and EQD2</h2>
          <ComparisonChart results={results} />
        </section>
      )}
    </>
  );
}
