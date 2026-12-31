// Run: node tests/app/test_evaluation_ui.cjs (saved artifacts only; no server or LLM).
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const root = path.resolve(__dirname, "../..");
const read = (file) => JSON.parse(fs.readFileSync(path.join(root, file), "utf8"));
const source = fs.readFileSync(path.join(root, "app/static/app.js"), "utf8");
const renderer = source.slice(
  source.indexOf("  async function renderEvaluation()"),
  source.indexOf(
    "  // ------------------------------------------------------------------ methodology",
  ),
);
const benchmark = read("reports/benchmark/summary.json");
const gemini = read("reports/benchmark/gemini_llm_full/summary.json");
const comparison = read("reports/benchmark/gemini_llm_full/comparison.summary.json");
const table = (columns, rows) => ({ columns, rows });
const data = {
  benchmark,
  benchmark_gemini: gemini,
  benchmark_comparison: comparison,
  template_benchmark: read("evaluation/questions/nlp_bench_v2/benchmark_manifest.json"),
  // Legacy outputs may exist only in deployment data; use a recognizable fixture.
  nlp: {
    test: {
      summary: {
        methods: {
          rule_based: {
            questions: 60,
            execution_accuracy: 1,
            action_accuracy: 1,
            overall_accuracy: 1,
          },
          hybrid: { questions: 60, execution_accuracy: 1, action_accuracy: 1, overall_accuracy: 1 },
        },
      },
      by_type: table(["query_type", "rule_based"], [["ranking", 1]]),
    },
  },
  hard_benchmark: read("reports/benchmarks/nlp_hard_v1/summary.json"),
  hard_robustness: read("reports/benchmarks/nlp_hard_v1/robustness/summary.json"),
  nlp_lexicon: {
    variants: { full: {} },
    splits: {
      test: {
        full: {
          overall_accuracy: 1,
          vs_full: { p_value: 1, lost: 0 },
        },
      },
    },
  },
  robustness: {
    before: table(["perturbation", "accuracy"], [["original", 1]]),
    after: table(["perturbation", "accuracy"], [["original", 1]]),
  },
  analysis: {
    cost: table(["split", "method"], [["test", "rule_based"]]),
    errors: table(["split", "method", "correct"], [["test", "rule_based", 60]]),
  },
  risk: {
    metrics: table(
      ["method_id", "label", "pr_auc", "pr_auc_lo", "pr_auc_hi"],
      [["B0", "Saved model", 0.8, 0.7, 0.9]],
    ),
  },
};
const escape = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;",
      })[c],
  );

async function render(fixture) {
  const nodes = new Map(),
    charts = [],
    tables = [],
    requests = [];
  const node = (id) => ({
    id,
    open: false,
    listeners: {},
    classList: { toggle() {} },
    addEventListener(event, fn) {
      this.listeners[event] = fn;
    },
  });
  const page = node("page-evaluation");
  let html = "";
  Object.defineProperty(page, "innerHTML", {
    get: () => html,
    set: (value) => {
      html = value;
      nodes.clear();
      nodes.set("#page-evaluation", page);
      for (const [, id] of value.matchAll(/id="([^"]+)"/g)) nodes.set(`#${id}`, node(id));
    },
  });
  nodes.set("#page-evaluation", page);
  const buttons = Object.keys(fixture.nlp || {}).map((split) => ({
    ...node(split),
    dataset: { s: split },
  }));
  const context = vm.createContext({
    $: (selector) => nodes.get(selector),
    $$: () => buttons,
    cached: async (key, url) => {
      requests.push(url);
      assert.equal(url, "/api/evaluation");
      return fixture;
    },
    loading: () => "loading",
    errorBox: (error) => {
      throw error;
    },
    esc: escape,
    nfmt: (number, digits) =>
      new Intl.NumberFormat("vi-VN", { maximumFractionDigits: digits }).format(number),
    tile: (title, value, sub) => `<div>${escape(title)}: ${escape(value)} · ${escape(sub)}</div>`,
    state: { labels: {} },
    QTYPE: {},
    methodLabel: (value) => value,
    envToObjects: (env) =>
      (env?.rows || []).map((row) =>
        Object.fromEntries(env.columns.map((col, i) => [col, row[i]])),
      ),
    wireTable: (element, value) => {
      assert(element);
      tables.push({ id: element.id, value });
    },
    C: Object.fromEntries(
      ["bars", "hbars", "forest"].map((kind) => [
        kind,
        (element, options) => {
          assert(element);
          charts.push({ id: element.id, kind, options });
        },
      ]),
    ),
  });
  vm.runInContext(renderer, context);
  await context.renderEvaluation();
  return { page, nodes, charts, tables, requests, buttons };
}

(async () => {
  const view = await render(data),
    html = view.page.innerHTML;
  assert(html.indexOf("Benchmark hiện tại") < html.indexOf("ev-archive"));
  assert(html.indexOf("ev-benchmark") < html.indexOf("Benchmark khó:"));
  assert(html.includes("90 cơ bản · 30 tổ hợp"));
  assert(html.includes("840 lượt đánh giá bộ luật đã lưu"));
  const primary = html.slice(0, html.indexOf("Benchmark khó:"));
  const percent = (value) =>
    new Intl.NumberFormat("vi-VN", { minimumFractionDigits: 1, maximumFractionDigits: 1 }).format(
      value,
    ) + "%";
  for (const row of comparison.results) {
    assert(
      primary.includes(percent(row.gemini_accuracy_percent)),
      `Missing saved score ${row.perturbation}`,
    );
  }
  assert(primary.includes("94,4%") && primary.includes("793/840 câu đúng"));
  assert(primary.includes("80,4%") && primary.includes("675/840 câu đúng"));
  assert(primary.includes("Đã hoàn tất: 840/840"));
  assert.equal((primary.match(/Kết quả từ máy khác/g) || []).length, 0);
  assert(!primary.includes("100%"));
  assert(!primary.includes("hybrid"));
  const archived = html.slice(html.indexOf("<details"), html.indexOf("</details>"));
  assert(archived.includes('id="ev-methods"'));
  assert(archived.includes('id="ev-types"'));
  assert(archived.includes('id="ev-cost"'));
  assert(archived.includes('id="ev-lexicon"'));
  assert(!archived.match(/<details[^>]*\sopen(?:\s|>)/));
  assert(!view.charts.some((c) => c.id === "ev-methods"), "Old scores stay collapsed by default");
  const current = view.charts.find((c) => c.id === "ev-benchmark").options;
  assert.equal(current.series.length, 2);
  assert.equal(current.labels.length, 7);
  assert.deepEqual(
    Array.from(current.series[0].values),
    benchmark.results.map((r) => r.accuracy * 100),
  );
  assert.deepEqual(
    Array.from(current.series[1].values),
    comparison.results.map((r) => r.gemini_accuracy_percent),
  );
  assert(
    view.charts.some((c) => c.id === "ev-risk-forest"),
    "Risk evaluation remains independent",
  );
  const archive = view.nodes.get("#ev-archive");
  archive.open = true;
  archive.listeners.toggle();
  assert(view.charts.some((c) => c.id === "ev-methods"));
  assert(view.tables.some((t) => t.id === "ev-cost"));
  const count = view.charts.length;
  archive.open = false;
  archive.listeners.toggle();
  archive.open = true;
  archive.listeners.toggle();
  assert.equal(
    view.charts.length,
    count,
    "Opening archive twice must not duplicate listeners/charts",
  );
  view.buttons[0].listeners.click();
  assert.deepEqual(view.requests, ["/api/evaluation"]);

  const stale = structuredClone(comparison);
  stale.results.forEach((row) => {
    row.gemini_accuracy_percent = 60;
    row.gemini_source = "user_reported_other_machine";
  });
  const fresh = await render({ benchmark, benchmark_gemini: gemini, benchmark_comparison: stale });
  assert.deepEqual(
    Array.from(fresh.charts.find((c) => c.id === "ev-benchmark").options.series[1].values),
    gemini.results.map((r) => r.accuracy * 100),
  );
  assert(
    !fresh.page.innerHTML.includes("Kết quả từ máy khác"),
    "Completed predictions supersede stale external percentages",
  );
  const pending = structuredClone(gemini);
  Object.assign(pending, {
    completed: false,
    status: "blocked",
    completed_runs: 360,
    overall_accuracy: null,
  });
  pending.results
    .slice(3)
    .forEach((r) =>
      Object.assign(r, { complete: false, completed: 0, correct: 0, accuracy: null }),
    );
  const local = await render({ benchmark, benchmark_gemini: pending });
  const partial = local.charts.find((c) => c.id === "ev-benchmark").options.series[1];
  assert.equal(
    partial.values.filter((v) => v === null).length,
    4,
    "Incomplete local groups never become full scores",
  );
  assert(!local.page.innerHTML.includes("94,4%"), "Partial runs never claim a full aggregate");
  assert(!local.nodes.has("#ev-archive"));
  const missing = await render({ nlp: data.nlp });
  assert(missing.page.innerHTML.includes("Chưa có kết quả benchmark hiện tại"));
  assert(
    !missing.charts.some((c) => c.id === "ev-methods"),
    "Missing current results cannot promote old test scores",
  );
  console.log(
    "Evaluation UI: current saved benchmark, archived scores, partial results, and risk isolation passed.",
  );
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
