/** Standard Comparison: up to 6 schedules side by side, each on its own, for one or more structures. */
import {
  checkLimit, compareSchedules, doseLimit, doseToEnter, lqlOffered, scheduleName, suggestedLimit,
  type LimitCheck, type ScheduleResult,
} from "./analysis";
import {
  MAX_COURSES, MAX_STRUCTURES, MIN_COURSES, structuresOf, withoutDoses, withStructures, type CaseForm, type StructureForm,
} from "./case-io";
import { ComparisonChart, StructureChart } from "./Chart";
import { constraints, organs } from "./clinical";
import { Field, LqlOption, readAb, readDose, readFractions, Results, shownError, thresholdReason } from "./components";
import { COURSE_COLORS } from "./config";
import { fixed } from "./format";
import { GREEN_RATIO } from "./radcalc";

export interface StructureResult {
  /** The organ, numbered when it is repeated. */
  name: string;
  organ: string;
  ab: number | null;
  /** One per schedule; null while its dose, its fractions or the α/β are missing or invalid. */
  cells: (ScheduleResult & { check: LimitCheck | null } | null)[];
  /** Limit to draw next to the EQD2 shown; null if there is none or it was compared with another EQD2. */
  lineLimit: number | null;
}

type SetForm = (change: (form: CaseForm) => CaseForm) => void;

export function readComparison(form: CaseForm): StructureResult[] {
  const structures = structuresOf(form);
  return structures.map((s, k) => {
    const organ = organs[s.organ];
    const ab = readAb(s.ab).value;
    const same = structures.filter((other) => other.organ === s.organ);
    const cells = s.doses.map((d, i) => {
      const totalDose = readDose(d.dose).value;
      const fractions = readFractions(form.schedules[i].fractions).value;
      if (ab === null || totalDose === null || fractions === null) return null;
      const [result] = compareSchedules([{ totalDose, fractions, useLql: d.lql }], ab);
      return { ...result, name: scheduleName(i), check: checkLimit(organ, totalDose, fractions) };
    });
    return {
      name: same.length > 1 ? `${s.organ} ${structures.slice(0, k + 1).filter((o) => o.organ === s.organ).length}` : s.organ,
      organ: s.organ, ab, cells,
      lineLimit: cells.every((c) => !c || !comparedApart(c)) ? doseLimit(organ) : null,
    };
  });
}

/** Whether the limit is compared with an EQD2 other than the one shown, because of LQL or another α/β. */
const comparedApart = (cell: { eqd2: number; check: LimitCheck | null }) =>
  cell.check !== null && Math.abs(cell.check.eqd2 - cell.eqd2) > 1e-9;

const isTarget = (organ: string) => organ.includes("Tumor") || organ.includes("NSCLC");

/** Number of a structure, the same in the list, the cards, the table and the chart. */
const StructureNumber = ({ k }: { k: number }) => <i class="number">{k + 1}</i>;

const replaceAt = <T,>(list: T[], index: number, patch: Partial<T>) =>
  list.map((item, i) => (i === index ? { ...item, ...patch } : item));

export function StructureFields({ form, setForm }: { form: CaseForm; setForm: SetForm }) {
  const structures = structuresOf(form);
  const several = structures.length > 1;
  const change = (edit: (list: StructureForm[]) => StructureForm[]) =>
    setForm((f) => withStructures(f, edit(structuresOf(f))));
  // With several structures each dose is that of its organ, so it does not carry over to another one
  const choose = (k: number, organ: string) => change((list) => replaceAt(list, k, {
    organ, ab: String(organs[organ].ab), ...(list.length > 1 ? { doses: withoutDoses(list[k].doses) } : {}),
  }));
  const add = () => change((list) => {
    const used = list.map((s) => s.organ);
    const organ = Object.keys(organs).find((name) => !used.includes(name))!;
    return [...list, { organ, ab: String(organs[organ].ab), doses: withoutDoses(list[0].doses) }];
  });
  return (
    <section aria-label="Structures">
      <div class="heading">
        <h2>{several ? "Structures" : "Structure"}</h2>
        <div><button type="button" onClick={add} disabled={structures.length >= MAX_STRUCTURES}>Add structure</button></div>
      </div>
      {structures.map((s, k) => {
        const organ = organs[s.organ];
        const ab = readAb(s.ab);
        const suffix = k ? `-${k + 1}` : "";
        const volume = organ.limit_type === "Dmean" && constraints[s.organ]?.mean_dose_volume;
        return (
          <div class="structure-row" key={k}>
            <div class="field">
              <label for={`organ${suffix}`}>{several ? <><StructureNumber k={k} /> Structure</> : "Organ or tissue"}</label>
              <select id={`organ${suffix}`} value={s.organ} onChange={(e) => choose(k, e.currentTarget.value)}>
                {Object.keys(organs).map((name) => <option key={name}>{name}</option>)}
              </select>
            </div>
            <Field id={`ab${suffix}`} label="α/β ratio" unit="Gy" value={s.ab} error={ab.error}
              onChange={(v) => change((list) => replaceAt(list, k, { ab: v }))} />
            <p class="hint about">
              {suggestedLimit(organ)} {volume}
              <br />{ab.value === organ.ab ? `α/β source: ${organ.source.trim()}.` : `Custom α/β. Reference: ${organ.ab} Gy.`}
            </p>
            {several && (
              <button type="button" aria-label={`Remove structure ${k + 1}, ${s.organ}`}
                onClick={() => change((list) => list.filter((_, i) => i !== k))}>Remove</button>
            )}
          </div>
        );
      })}
    </section>
  );
}

export function ComparisonCards({ form, setForm, structures }: {
  form: CaseForm; setForm: SetForm; structures: StructureResult[];
}) {
  const { schedules } = form;
  const forms = structuresOf(form);
  const several = forms.length > 1;
  const changeDose = (k: number, i: number, patch: Partial<StructureForm["doses"][number]>) =>
    setForm((f) => withStructures(f, structuresOf(f).map((s, n) =>
      (n === k ? { ...s, doses: replaceAt(s.doses, i, patch) } : s))));
  const add = () => setForm((f) => ({
    ...f,
    schedules: [...f.schedules, { dose: "", fractions: "", lql: false }],
    extraStructures: f.extraStructures.map((s) => ({ ...s, doses: [...s.doses, { dose: "", lql: false }] })),
  }));
  const remove = () => setForm((f) => ({
    ...f,
    schedules: f.schedules.slice(0, -1),
    extraStructures: f.extraStructures.map((s) => ({ ...s, doses: s.doses.slice(0, -1) })),
  }));

  return (
    <section class="courses" aria-label="Schedules">
      <div class="heading">
        <h2>Schedules</h2>
        <div>
          <button type="button" disabled={schedules.length >= MAX_COURSES} onClick={add}>Add schedule</button>
          <button type="button" disabled={schedules.length <= MIN_COURSES} onClick={remove}>Remove last</button>
        </div>
      </div>
      <p class="hint">
        Schedule A is the reference. Each schedule is evaluated independently, without summation.
        {several && " Enter the dose that each structure receives in each plan, not the prescription dose. All the structures receive the same fractions."}
      </p>
      <div class={`cards ${several ? "several" : ""}`} style={{ "--rows": forms.length + 2 }}>
        {schedules.map((schedule, i) => {
          const name = scheduleName(i);
          const fractions = readFractions(schedule.fractions);
          const fractionsField = (
            <Field id={`schedule-fractions-${name}`} label="Fractions" value={schedule.fractions}
              error={shownError(schedule.fractions, fractions.error)}
              onChange={(v) => setForm((f) => ({ ...f, schedules: replaceAt(f.schedules, i, { fractions: v }) }))} />
          );
          const inputs = forms.map((s, k) => {
            const { cells, ab } = structures[k];
            const dose = readDose(s.doses[i].dose);
            const suffix = k ? `-${k + 1}` : "";
            const offered = ab !== null && dose.value !== null && fractions.value !== null &&
              lqlOffered(dose.value, fractions.value, ab);
            return {
              result: cells[i] ?? undefined, ab, title: structures[k].name,
              field: (
                <Field id={`schedule-dose-${name}${suffix}`} label={doseToEnter(organs[s.organ])} unit="Gy"
                  value={s.doses[i].dose} error={shownError(s.doses[i].dose, dose.error)}
                  onChange={(v) => changeDose(k, i, { dose: v })} />
              ),
              lql: offered && (
                <LqlOption id={`schedule-lql-${name}${suffix}`} checked={s.doses[i].lql} reason={thresholdReason(2 * ab)}
                  onChange={(lql) => changeDose(k, i, { lql })} />
              ),
            };
          });
          return (
            <article key={i} style={{ "--course": COURSE_COLORS[i] }}>
              <h3>{name} <span>{i === 0 ? "Reference" : "Alternative"}</span></h3>
              {several ? (
                <>
                  {fractionsField}
                  {inputs.map(({ title, field, lql, result, ab }, k) => (
                    <div class="dose-block" key={k} role="group" aria-label={`${title}, schedule ${name}`}>
                      <h4><StructureNumber k={k} />{title}<small>{isTarget(forms[k].organ) ? "Target" : "OAR"}</small></h4>
                      {field}
                      {lql}
                      <Results result={result} ab={ab} />
                    </div>
                  ))}
                </>
              ) : (
                <>
                  <div class="pair">{inputs[0].field}{fractionsField}</div>
                  {inputs[0].lql}
                  <Results result={inputs[0].result} ab={inputs[0].ab} />
                </>
              )}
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

const LIGHT = { within: "Below limit", borderline: "Near limit", above: "Above limit" };

/** The state in words, how much of the limit is used and the distance to it. */
function Light({ cell, limit }: { cell: { eqd2: number; check: LimitCheck | null }; limit: number | null }) {
  const { check } = cell;
  if (!check || limit === null) return null;
  const margin = check.eqd2 - limit;
  return (
    <>
      <span class={`light ${check.ratioClass}`}>{LIGHT[check.ratioClass]}</span>
      <span class="use">{fixed(100 * check.ratio, 1)}% of {limit} Gy</span>
      <span class="use">{fixed(Math.abs(margin))} Gy {margin < 0 ? "below" : margin > 0 ? "above" : "from the limit"}</span>
      {comparedApart(cell) && <span class="use">Compared: {fixed(check.eqd2)} Gy (LQ)</span>}
    </>
  );
}

/** What each color means. */
function LightLegend({ structures }: { structures: StructureResult[] }) {
  if (structures.every((s) => doseLimit(organs[s.organ]) === null)) return null;
  const percent = 100 * GREEN_RATIO;
  return (
    <div class="light-legend">
      <b>EQD2 compared with the dose limit of the organ</b>
      <ul>
        <li><span class="light within">{LIGHT.within}</span> less than {percent}% of the limit</li>
        <li><span class="light borderline">{LIGHT.borderline}</span> from {percent}% to less than 100%</li>
        <li><span class="light above">{LIGHT.above}</span> 100% or more</li>
      </ul>
    </div>
  );
}

function LightNote({ structures }: { structures: StructureResult[] }) {
  if (structures.every((s) => doseLimit(organs[s.organ]) === null)) return null;
  return (
    <p class="hint">
      The limits are those of a single course, without previous treatments. The comparison always uses LQ and the reference
      α/β of the organ. It does not replace DVH analysis.
    </p>
  );
}

function limitSummary(name: string): string {
  const organ = organs[name];
  if (organ.limit === null) return isTarget(name) ? "Target, no limit" : "No limit in the database";
  if (doseLimit(organ) === null) return `Not compared: its limit is a volume (${organ.limit_type})`;
  return `${organ.limit_type === "Dmean" ? "MEAN dose" : "Maximum dose"} ≤ ${organ.limit} Gy`;
}

function StructureTable({ structures }: { structures: StructureResult[] }) {
  return (
    <section aria-label="EQD2 by structure">
      <h2>EQD2 by structure</h2>
      <LightLegend structures={structures} />
      <div class="scroll">
        <table class="by-structure">
          <thead>
            <tr>
              <th scope="col">Structure</th>
              {structures[0].cells.map((_, i) => (
                <th key={i} scope="col"><i style={{ background: COURSE_COLORS[i] }} />{scheduleName(i)}</th>
              ))}
            </tr>
          </thead>
          <tbody aria-live="polite">
            {structures.map((s, k) => {
              const reference = s.cells[0];
              return (
                <tr key={k}>
                  <th scope="row">
                    <StructureNumber k={k} />{s.name}
                    <span class="hint">α/β {s.ab ?? "–"} Gy</span>
                    <span class="hint">{limitSummary(s.organ)}</span>
                  </th>
                  {s.cells.map((c, i) => (
                    <td key={i}>
                      {c ? (
                        <>
                          <b>{fixed(c.eqd2)}</b> Gy
                          <span class="hint">{i === 0 ? "Reference" : reference ? `${difference(c.eqd2, reference.eqd2)} vs A` : ""}</span>
                          <Light cell={c} limit={doseLimit(organs[s.organ])} />
                        </>
                      ) : "–"}
                    </td>
                  ))}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <LightNote structures={structures} />
    </section>
  );
}

export function ComparisonResults({ structures }: { structures: StructureResult[] }) {
  if (structures.length > 1) {
    return (
      <>
        <StructureTable structures={structures} />
        {structures.some((s) => s.cells.some((c) => c !== null)) && (
          <section aria-label="Comparison chart">
            <h2>EQD2 chart</h2>
            <StructureChart structures={structures} />
          </section>
        )}
      </>
    );
  }
  const [{ cells, organ }] = structures;
  const complete = cells.every((c) => c !== null);
  return (
    <>
      <aside aria-live="polite">
        <div class="verdict none">
          {complete ? (
            <>
              <h2>EQD2 vs A</h2>
              <table>
                <thead><tr><th scope="col">Schedule</th><th>EQD2 (Gy)</th><th>Difference</th></tr></thead>
                <tbody>
                  {cells.map((r, i) => (
                    <tr key={r!.name}>
                      <th scope="row">{r!.name}</th>
                      <td><b>{fixed(r!.eqd2)}</b><Light cell={r!} limit={doseLimit(organs[organ])} /></td>
                      <td>{i === 0 ? "Reference" : difference(r!.eqd2, cells[0]!.eqd2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <LightLegend structures={structures} />
              <LightNote structures={structures} />
            </>
          ) : (
            <>
              <h2>No result</h2>
              <p>Enter the dose and the fractions of every schedule to see the comparison.</p>
            </>
          )}
        </div>
      </aside>
      {complete && (
        <section aria-label="Comparison chart">
          <h2>BED and EQD2</h2>
          <ComparisonChart results={cells as ScheduleResult[]} />
        </section>
      )}
    </>
  );
}
