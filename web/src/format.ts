/**
 * Fixed decimals exactly as Python's f"{x:.2f}": exact ties go to the even digit
 * (0.125 -> 0.12), while toFixed would round them up. Keeps both versions identical.
 */
export function fixed(value: number, decimals = 2): string {
  const text = value.toFixed(decimals);
  // A tie at `decimals` digits is an odd multiple of 1 / 2^(decimals + 1)
  const scaled = value * 2 ** (decimals + 1);
  const isTie = Number.isInteger(scaled) && scaled % 2 !== 0;
  if (!isTie || Number(text.at(-1)) % 2 === 0) return text;
  const step = 10 ** -decimals;
  return (Number(text) - Math.sign(value) * step).toFixed(decimals);
}

/** Reads what a person types. Accepts a decimal comma. */
export function parseNumber(
  text: string, options: { min?: number; max?: number; integer?: boolean } = {},
): { value: number; error: null } | { value: null; error: string } {
  const { min, max, integer } = options;
  const clean = text.trim().replace(",", ".");
  if (clean === "") return { value: null, error: "Enter a value" };
  if (!/^(\d+\.?\d*|\.\d+)$/.test(clean)) return { value: null, error: "Enter a positive number" };
  const value = Number(clean);
  if (integer && !Number.isInteger(value)) return { value: null, error: "Enter a whole number" };
  if (min !== undefined && value < min) return { value: null, error: `Must be at least ${min}` };
  if (max !== undefined && value > max) return { value: null, error: `Must be at most ${max}` };
  return { value, error: null };
}
