export type Values = Record<string, string | number | boolean>;
const operations: Record<string, (...n: number[]) => number> = {
  add: (a, b) => a + b,
  subtract: (a, b) => a - b,
  multiply: (a, b) => a * b,
  divide: (a, b) => a / b,
  power: (a, b) => a ** b,
  min: (a, b) => Math.min(a, b),
  max: (a, b) => Math.max(a, b),
  sqrt: (a) => Math.sqrt(a),
  cos: (a) => Math.cos(a),
  sin: (a) => Math.sin(a),
};
export function compute(tokens: (string | number)[], state: Values) {
  const stack: number[] = [];
  for (const t of tokens) {
    if (typeof t === "number") stack.push(t);
    else if (Object.hasOwn(operations, t)) {
      const fn = operations[t];
      if (stack.length < fn.length) return null;
      stack.push(fn(...stack.splice(-fn.length)));
    } else if (Object.hasOwn(state, t) && typeof state[t] === "number")
      stack.push(Number(state[t]));
    else return null;
    if (!Number.isFinite(stack.at(-1))) return null;
  }
  return stack.length === 1 ? stack[0] : null;
}
export function loan(amount: number, rate: number, years: number) {
  if (
    ![amount, rate, years].every(Number.isFinite) ||
    amount <= 0 ||
    amount > 1e12 ||
    rate < 0 ||
    rate > 100 ||
    years < 1 ||
    years > 100 ||
    !Number.isInteger(years)
  )
    return;
  const r = rate / 1200,
    n = years * 12;
  const monthly =
    r === 0 ? amount / n : (amount * r) / -Math.expm1(-n * Math.log1p(r));
  if (!Number.isFinite(monthly)) return;
  let balance = amount;
  const data = [{ year: 0, balance }];
  for (let i = 1; i <= n; i++) {
    balance = Math.max(0, balance * (1 + r) - monthly);
    if (i % 12 === 0)
      data.push({
        year: i / 12,
        balance: i === n ? 0 : Math.round(balance * 100) / 100,
      });
  }
  return { monthly, data, interest: Math.max(0, monthly * n - amount) };
}

// Missing cells stay last in either direction. Never coerce identifiers to numbers.
export function compareCells(
  a: unknown,
  b: unknown,
  descending = false,
  locale = "en",
) {
  if (a == null || b == null) return Number(a == null) - Number(b == null);
  const order = (v: unknown) =>
    typeof v === "number" ? 0 : typeof v === "boolean" ? 1 : 2;
  const result =
    order(a) - order(b) ||
    (typeof a === "number" && typeof b === "number"
      ? a - b
      : String(a).localeCompare(String(b), locale, { numeric: true }));
  return descending ? -result : result;
}
