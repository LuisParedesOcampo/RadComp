import { useEffect, useRef, useState } from "preact/hooks";
import { scheduleName, type Analysis, type ScheduleResult } from "./analysis";
import type { StructureResult } from "./Comparison";
import { COURSE_COLORS } from "./config";
import { fixed } from "./format";
import { GREEN_RATIO } from "./radcalc";

const BAR = 56;
const ROWS = { BED: 14, EQD2: 118 };
const AXIS = 202;
const LEFT = 52;
const RIGHT = 14;

function tickStep(max: number): number {
  const power = 10 ** Math.floor(Math.log10(max / 5));
  return [1, 2, 5, 10].map((m) => m * power).find((step) => max / step <= 6)!;
}

/** Width of an element, updated when it changes. */
function useWidth() {
  const box = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(640);
  useEffect(() => {
    const observer = new ResizeObserver(([entry]) => {
      // It reports 0 when the chart is removed from the page
      if (entry.contentRect.width > 0) setWidth(entry.contentRect.width);
    });
    observer.observe(box.current!);
    return () => observer.disconnect();
  }, []);
  return { box, width };
}

/** Horizontal scale from zero, with round ticks. */
function scale(max: number, width: number, left = LEFT) {
  const x = (value: number) => left + (value / max) * (width - left - RIGHT);
  const step = tickStep(max);
  const ticks = Array.from({ length: Math.floor(max / step) + 1 }, (_, i) => i * step);
  return { x, ticks };
}

function Axis({ x, ticks, bottom, width }: { x: (v: number) => number; ticks: number[]; bottom: number; width: number }) {
  return (
    <>
      {ticks.map((t) => (
        <g key={t}>
          <line x1={x(t)} x2={x(t)} y1={0} y2={bottom} class="grid" />
          <text x={x(t)} y={bottom + 18} text-anchor="middle" class="tick">{Number(t.toPrecision(6))}</text>
        </g>
      ))}
      <text x={width - RIGHT} y={bottom + 38} text-anchor="end" class="tick">Dose (Gy)</text>
    </>
  );
}

/** Stacked BED and EQD2 of all courses, with the constraint drawn on the EQD2 bar. */
export function Chart({ analysis }: { analysis: Analysis }) {
  const { box, width } = useWidth();
  const { courses, comparison } = analysis;
  // With another α/β or LQL the line is scaled so that bar / line equals the ratio
  const limit = comparison && comparison.ratio > 0 ? analysis.eqd2 / comparison.ratio : null;
  const max = Math.max(analysis.bed, analysis.eqd2, limit ?? 0, 1) * 1.04;
  const { x, ticks } = scale(max, width);

  const bar = (key: "BED" | "EQD2") => {
    let start = 0;
    return courses.map((c, i) => {
      const value = key === "BED" ? c.effectiveBed : c.effectiveEqd2;
      const from = x(start);
      start += value;
      const w = Math.max(x(start) - from - 2, 0);
      // Centered, or at one end of the segment if a limit line would cross the number
      const lines = key === "EQD2" && limit !== null ? [x(limit), x(GREEN_RATIO * limit)] : [];
      const label = [from + w / 2, from + 22, from + w - 22].find((at) =>
        w > 40 && lines.every((l) => Math.abs(l - at) > 24));
      return (
        <g key={c.name}>
          <title>{`${c.name}: ${fixed(value)} Gy ${key}`}</title>
          <rect x={from} y={ROWS[key]} width={w} height={BAR} fill={COURSE_COLORS[i]} />
          {label !== undefined && (
            <text x={label} y={ROWS[key] + BAR / 2 + 5} text-anchor="middle"
              class={i === 2 || i === 4 ? "on-light" : "on-dark"}>{fixed(value, 1)}</text>
          )}
        </g>
      );
    });
  };

  const summary = `Cumulative BED ${fixed(analysis.bed)} Gy and EQD2 ${fixed(analysis.eqd2)} Gy`;
  const top = ROWS.EQD2 - 8;
  const bottom = ROWS.EQD2 + BAR + 8;
  const line = (value: number, kind: string) => (
    <>
      <line x1={x(value)} x2={x(value)} y1={top} y2={bottom} class="halo" />
      <line x1={x(value)} x2={x(value)} y1={top} y2={bottom} class={kind} />
    </>
  );
  // Labels grow towards the side with room
  const anchor = (value: number) => (x(value) > width * 0.55 ? "end" : "start");

  return (
    <div class="chart" ref={box}>
      <ul class="legend">
        {courses.map((c, i) => (
          <li key={c.name}>
            <i style={{ background: COURSE_COLORS[i] }} />
            {c.name} {c.recovery === null ? "(planned)" : "(remaining)"}
          </li>
        ))}
      </ul>
      <svg width={width} height={AXIS + 44} role="img" aria-label={summary}>
        <Axis x={x} ticks={ticks} bottom={AXIS} width={width} />
        {(["BED", "EQD2"] as const).map((key) => (
          <g key={key}>
            <text x={0} y={ROWS[key] + BAR / 2 + 5} class="row">{key}</text>
            {bar(key)}
          </g>
        ))}
        {limit !== null && (
          <>
            {line(GREEN_RATIO * limit, "warn")}
            {line(limit, "limit")}
            <text x={x(limit)} y={top - 6} text-anchor={anchor(limit)} class="label">
              {comparison!.sameSum ? `Limit ${comparison!.constraint.eqd2} Gy` : "Limit (ratio 1.0)"}
            </text>
            <text x={x(GREEN_RATIO * limit)} y={bottom + 13} text-anchor={anchor(GREEN_RATIO * limit)} class="label">
              0.9 × limit
            </text>
          </>
        )}
      </svg>
      {comparison && !comparison.sameSum && (
        <p class="hint">
          The limit line is scaled to the model and α/β shown so that the bar-to-line proportion equals the
          ratio computed with LQ and α/β = {comparison.constraint.ab} Gy ({fixed(comparison.ratio)}).
        </p>
      )}
    </div>
  );
}

const THIN = 24;

/** BED and EQD2 of each schedule, side by side. */
export function ComparisonChart({ results }: { results: ScheduleResult[] }) {
  const { box, width } = useWidth();
  const max = Math.max(...results.map((r) => Math.max(r.bed, r.eqd2)), 1) * 1.12;
  const { x, ticks } = scale(max, width);
  const group = results.length * (THIN + 2);
  const tops = { bed: 8, eqd2: 8 + group + 22 };
  const bottom = tops.eqd2 + group + 8;
  return (
    <div class="chart" ref={box}>
      <ul class="legend">
        {results.map((r, i) => (
          <li key={r.name}><i style={{ background: COURSE_COLORS[i] }} />Schedule {r.name}{i === 0 && " (reference)"}</li>
        ))}
      </ul>
      <svg width={width} height={bottom + 44} role="img"
        aria-label={results.map((r) => `Schedule ${r.name}: BED ${fixed(r.bed)} Gy, EQD2 ${fixed(r.eqd2)} Gy`).join("; ")}>
        <Axis x={x} ticks={ticks} bottom={bottom} width={width} />
        {(["bed", "eqd2"] as const).map((key) => (
          <g key={key}>
            <text x={0} y={tops[key] + group / 2 + 4} class="row">{key.toUpperCase()}</text>
            {results.map((r, i) => {
              const y = tops[key] + i * (THIN + 2);
              return (
                <g key={r.name}>
                  <title>{`Schedule ${r.name}: ${fixed(r[key])} Gy ${key.toUpperCase()}`}</title>
                  <rect x={LEFT} y={y} width={x(r[key]) - LEFT} height={THIN} fill={COURSE_COLORS[i]} />
                  <text x={x(r[key]) + 6} y={y + 17} class="label">{fixed(r[key], 1)}</text>
                </g>
              );
            })}
          </g>
        ))}
      </svg>
    </div>
  );
}

/** EQD2 of every structure in each schedule, with the limit of the structure when it has one. */
export function StructureChart({ structures }: { structures: StructureResult[] }) {
  const { box, width } = useWidth();
  const values = structures.flatMap((s) => [s.lineLimit ?? 0, ...s.cells.map((c) => c?.eqd2 ?? 0)]);
  const max = Math.max(...values, 1) * 1.12;
  const { x, ticks } = scale(max, width, 6);
  const bars = structures[0].cells.length * (THIN + 2);
  const height = bars + 44;
  const bottom = structures.length * height;
  return (
    <div class="chart" ref={box}>
      <ul class="legend">
        {structures[0].cells.map((_, i) => (
          <li key={i}><i style={{ background: COURSE_COLORS[i] }} />Schedule {scheduleName(i)}{i === 0 && " (reference)"}</li>
        ))}
        {structures.some((s) => s.lineLimit !== null) && <li><i class="limit-key" />Limit</li>}
      </ul>
      <svg width={width} height={bottom + 44} role="img" aria-label="EQD2 of each structure in each schedule, as in the table above">
        <Axis x={x} ticks={ticks} bottom={bottom} width={width} />
        {structures.map((s, k) => {
          const top = k * height + 26;
          return (
            <g key={s.name}>
              <text x={6} y={top - 8} class="row">{k + 1}. {s.name}</text>
              {s.cells.map((c, i) => c && (
                <g key={i}>
                  <title>{`${s.name}, schedule ${c.name}: ${fixed(c.eqd2)} Gy EQD2`}</title>
                  <rect x={x(0)} y={top + i * (THIN + 2)} width={x(c.eqd2) - x(0)} height={THIN} fill={COURSE_COLORS[i]} />
                </g>
              ))}
              {s.lineLimit !== null && ["halo", "limit"].map((kind) => (
                <line key={kind} x1={x(s.lineLimit!)} x2={x(s.lineLimit!)} y1={top - 4} y2={top + bars + 2} class={kind} />
              ))}
              {s.cells.map((c, i) => {
                if (!c) return null;
                // Past the limit line when it would cross the number
                const end = x(c.eqd2);
                const line = s.lineLimit === null ? -1 : x(s.lineLimit);
                const at = line > end - 2 && line < end + 46 ? line : end;
                return <text key={i} x={at + 6} y={top + i * (THIN + 2) + 17} class="label">{fixed(c.eqd2, 1)}</text>;
              })}
            </g>
          );
        })}
      </svg>
    </div>
  );
}
