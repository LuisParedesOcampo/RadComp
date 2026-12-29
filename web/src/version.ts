/**
 * Tabs stay open for days, and an old page keeps its old limits. This finds out that a new version
 * has been published and carries the form over the reload.
 */
import { defaultMetric, MAX_COURSES, MIN_COURSES, type CaseForm } from "./case-io";
import { organs, reirradiationTypes } from "./clinical";

const CHECK_EVERY = 5 * 60_000;
const KEY = "radcomp-form";

/** The main file of a page: its name changes with the code and the clinical data. */
export const pageVersion = (html: string) => html.match(/\/assets\/index-[\w-]+\.js/)?.[0] ?? null;

/** Calls `found` once, when the published page is no longer this one. Returns how to stop. */
export function watchVersion(found: () => void): () => void {
  const current = pageVersion([...document.scripts].map((s) => s.src).join(" "));
  if (!current) return () => {};  // development server
  const check = async () => {
    if (document.hidden) return;
    try {
      const response = await fetch("/", { cache: "no-store" });
      const published = response.ok ? pageVersion(await response.text()) : null;
      if (!published || published === current) return;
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
  });
}

/** The form of a previous version, or null if this version cannot read it. */
export function unpackForm(raw: string | null, initial: CaseForm): CaseForm | null {
  try {
    const old = JSON.parse(raw!);
    if (!Object.hasOwn(organs, old.organ) || !Object.hasOwn(reirradiationTypes, old.type)) return null;
    const form: CaseForm = { ...old, ab: old.ab ?? String(organs[old.organ].ab), metric: old.metric ?? defaultMetric(old.organ) };
    const sameShape = (value: any, model: any): boolean =>
      Array.isArray(model) ? Array.isArray(value) && value.every((v) => sameShape(v, model[0]))
        : typeof model === "object" ? !!value && Object.keys(model).every((k) => sameShape(value[k], model[k]))
          : typeof value === typeof model;
    const size = (list: unknown[]) => list.length >= MIN_COURSES && list.length <= MAX_COURSES;
    const valid = sameShape(form, initial) && size(form.courses) && size(form.schedules) &&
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
