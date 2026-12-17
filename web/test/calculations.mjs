import assert from "node:assert/strict";
import { loan, compute } from "../src/calculations.ts";
assert.equal(loan(12000, 0, 1).monthly, 1000);
assert.equal(loan(12000, 0, 2).monthly, 500);
assert.equal(loan(1_000_000, 8.5, 10).monthly.toFixed(2), "12398.57");
assert.equal(loan(1_000_000, 8.5, 10).data.at(-1).balance, 0);
assert.equal(loan(12, 5, 0), undefined);
assert.equal(loan(12, -1, 3), undefined);
assert.equal(compute([10, 0, "divide"], {}), null);
assert.equal(compute(["missing", 2, "add"], {}), null);
assert.equal(
  compute(
    ["amount", 1, "rate", 100, "divide", "add", 10, "power", "multiply"],
    { amount: 1000, rate: 5 },
  ).toFixed(2),
  "1628.89",
);
import { compareCells } from "../src/calculations.ts";
const rows = [
  { n: 0.05 },
  { n: -3 },
  {},
  { n: 0.4 },
  { n: -20 },
  { n: null },
  { n: 0 },
];
assert.deepEqual(
  rows.toSorted((a, b) => compareCells(a.n, b.n)).map((r) => r.n),
  [-20, -3, 0, 0.05, 0.4, undefined, null],
);
assert.deepEqual(
  rows.toSorted((a, b) => compareCells(a.n, b.n, true)).map((r) => r.n),
  [0.4, 0.05, 0, -3, -20, undefined, null],
);
assert.ok(compareCells("SKU2", "SKU10") < 0);
