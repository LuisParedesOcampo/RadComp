/**
 * Tabs stay open for days, and an old page keeps its old limits. This finds out that a new version
 * has been published and carries the form over the reload.
 */
import { defaultMetric, MAX_COURSES, MAX_STRUCTURES, MIN_COURSES, type CaseForm } from "./case-io";
import { organs, reirradiationTypes } from "./clinical";

const CHECK_EVERY = 5 * 60_000;
const KEY = "radcomp-form";

/** Set by vite.config.ts, which also publishes it as version.txt. */
declare const __BUILD_TIME__: number;

/** Only a later version counts: for some minutes after publishing, the previous one can still be served. */
export const isNewer = (published: string, current: number) => /^\d+$/.test(published.trim()) && Number(published) > current;

/** Calls `found` once, when a later version has been published. Returns how to stop. */
export function watchVersion(found: () => void): () => void {
  const check = async () => {
    if (document.hidden) return;
    try {
      const response = await fetch("/version.txt", { cache: "no-store" });
      if (!response.ok || !isNewer(await response.text(), __BUILD_TIME__)) return;
      stop();
      found();
    } catch { /* offline: tried again later */ }
  };
  const timer = setInterval(check, CHECK_EVERY);
  const stop = () => { clearInterval(timer); document.removeEventListener("visibilitychange", check); };
  document.addEventListener("visibilitychange", check);
  return stop;
}

/** The form as text. Values that are the default ones are left out, so that the new version sets its own. */
export function packForm(form: CaseForm): string {
  return JSON.stringify({
    ...form,
    ab: form.ab === String(organs[form.organ].ab) ? null : form.ab,
    metric: form.metric === defaultMetric(form.organ) ? null : form.metric,
    extraStructures: form.extraStructures.map((s) => ({ ...s, ab: s.ab === String(organs[s.organ].ab) ? null : s.ab })),
  });
}

/** The form of a previous version, or null if this version cannot read it. */
export function unpackForm(raw: string | null, initial: CaseForm): CaseForm | null {
  try {
    const old = JSON.parse(raw!);
    if (!Object.hasOwn(organs, old.organ) || !Object.hasOwn(reirradiationTypes, old.type)) return null;
    // Missing in the versions with a single structure
    const extras: any[] = old.extraStructures ?? [];
    if (extras.length >= MAX_STRUCTURES || extras.some((s) => !Object.hasOwn(organs, s.organ))) return null;
    const extraStructures = extras.map((s) => ({ ...s, ab: s.ab ?? String(organs[s.organ].ab) }));
    const form: CaseForm = { ...old, extraStructures, ab: old.ab ?? String(organs[old.organ].ab), metric: old.metric ?? defaultMetric(old.organ) };
    const sameShape = (value: any, model: any): boolean =>
      Array.isArray(model) ? Array.isArray(value) && value.every((v) => sameShape(v, model[0]))
        : typeof model === "object" ? !!value && Object.keys(model).every((k) => sameShape(value[k], model[k]))
          : typeof value === typeof model;
    const size = (list: unknown[]) => list.length >= MIN_COURSES && list.length <= MAX_COURSES;
    const valid = sameShape({ ...form, extraStructures: [] }, initial) &&
      sameShape(extraStructures, [{ organ: "", ab: "", doses: [{ dose: "", lql: false }] }]) &&
      extraStructures.every((s) => s.doses.length === form.schedules.length) && size(form.courses) && size(form.schedules) &&
      form.recovery.length === form.courses.length - 1 && form.months.length === form.courses.length - 1;
    return valid ? form : null;
  } catch {
    return null;
  }
}

/** Kept only in this tab, and only until the page opens again. */
export function reloadWith(form: CaseForm) {
  try { sessionStorage.setItem(KEY, packForm(form)); } catch { /* storage blocked: the form is lost */ }
  location.reload();
}

export function takeForm(initial: CaseForm): CaseForm | null {
  try {
    const raw = sessionStorage.getItem(KEY);
    sessionStorage.removeItem(KEY);
    return unpackForm(raw, initial);
  } catch {
    return null;
  }
}
