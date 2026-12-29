import type { ComponentChildren } from "preact";
import { fixed, parseNumber } from "./format";

export const readAb = (text: string) => parseNumber(text, { min: 0.5, max: 20 });
export const readDose = (text: string) => parseNumber(text, { min: 0 });
export const readFractions = (text: string) => parseNumber(text, { min: 1, integer: true });

/** Error to show in a field: none while it is empty, as when the page opens. */
export const shownError = (text: string, error: string | null) => (text.trim() === "" ? null : error);

export function Field(props: {
  id: string; label: string; value: string; unit?: string; error?: string | null;
  text?: boolean; onChange: (value: string) => void; children?: ComponentChildren;
}) {
  const { id, label, value, unit, error, text, onChange, children } = props;
  return (
    <div class="field">
      <label for={id}>{label}</label>
      <div class={`input ${error ? "invalid" : ""}`}>
        <input id={id} value={value} type="text" inputMode={text ? "text" : "decimal"}
          autocomplete="off" aria-invalid={Boolean(error)} aria-describedby={error ? `${id}-error` : undefined}
          onInput={(e) => onChange(e.currentTarget.value)} />
        {unit && <span>{unit}</span>}
      </div>
      {error && <p class="error" id={`${id}-error`}>{error}</p>}
      {children}
    </div>
  );
}

/** LQL checkbox, for a dose per fraction above dT. */
export function LqlOption(props: {
  id: string; checked: boolean; reason: string; informative?: boolean; onChange: (checked: boolean) => void;
}) {
  const { id, checked, reason, informative, onChange } = props;
  return (
    <div class="lql">
      <label>
        <input type="checkbox" id={id} checked={checked} onChange={(e) => onChange(e.currentTarget.checked)} />
        Use LQL (Astrahan 2008)
      </label>
      <p class="hint">
        {reason}
        {informative && " LQL is for information: the comparison with the limit and the dose budget always use LQ, the more conservative model."}
        {checked && " LQL gives lower BED and EQD2 than LQ. Do not escalate dose based on this reduction alone."}
      </p>
    </div>
  );
}

export const thresholdReason = (dt: number) =>
  `Dose per fraction exceeds the LQ validity threshold, dT = ${fixed(dt, 1)} Gy.`;

export function Results({ result, ab }: { result?: { dosePerFraction: number; bed: number; eqd2: number }; ab: number | null }) {
  const show = (value?: number | null) => (value == null ? "–" : `${fixed(value)} Gy`);
  return (
    <dl>
      <div><dt>Dose per fraction</dt><dd>{show(result?.dosePerFraction)}</dd></div>
      <div><dt>BED</dt><dd>{show(result?.bed)}</dd></div>
      <div class="main"><dt>EQD2</dt><dd>{show(result?.eqd2)}</dd></div>
      <div><dt>α/β ratio</dt><dd>{show(ab)}</dd></div>
    </dl>
  );
}
