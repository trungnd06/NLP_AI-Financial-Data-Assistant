const assert = require("node:assert/strict");
const R = require("../../app/static/risk-radar.js");
const t = 0.837,
  b = R.boundaries(t);
for (let i = 0; i < 5; i++) {
  assert.equal(R.level(b[i], t).index, i);
  if (i > 0) assert.equal(R.level(b[i] - 1e-9, t).index, i - 1);
}
assert.equal(R.level(1, t).index, 4);
for (const value of [null, undefined, NaN, Infinity, -0.1, 1.1, "0.3"])
  assert.equal(R.level(value, t).index, -1);
for (let i = 0; i <= 10000; i++) {
  const value = i / 10000,
    radius = R.radius(value, t);
  assert(radius >= 0 && radius < 1);
  assert.equal(Math.floor(radius * 5), R.level(value, t).index);
}
const companies = Array.from({ length: 2501 }, (_, i) => ({
  ticker: "DN" + String(i).padStart(4, "0"),
  short_name: "Company " + i,
  industry: "Industry " + (i % 17),
  score: i / 2500,
}));
companies.push(
  { ticker: "NONE", score: null },
  { ticker: "DISTRESSED", score: null, status: "distressed" },
);
const layout = R.layout(companies, t);
assert.equal(layout.all.length, 2503);
assert.equal(layout.points.length, 2501);
assert.equal(layout.sectors.length, 17);
assert(
  layout.points.every(
    (p) => Number.isFinite(p.x) && Number.isFinite(p.y) && Math.hypot(p.x, p.y) <= 250,
  ),
);
assert.deepEqual(
  R.layout([...companies].reverse(), t),
  layout,
  "Positions remain stable when the API sort order changes",
);
assert.equal(
  R.normalize(
    [
      { ticker: "X", score: 0 },
      { ticker: "X", score: 0.8 },
    ],
    t,
  ).length,
  1,
);
assert.equal(layout.all.find((c) => c.ticker === "DISTRESSED").status, "distressed");
assert.equal(R.radius(null, t), null);
console.log(
  "Risk radar: all companies, exact thresholds, valid scores, stable sectors and five-band geometry passed.",
);

assert.equal(R.fold("ĐẦU TƯ Địa Ốc"), "dau tu dia oc");
assert.equal(R.fold("  Hóa dầu PETROLIMEX  "), "hoa dau petrolimex");
