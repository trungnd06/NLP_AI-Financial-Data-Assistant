/* Native SVG risk radar. No dependencies, model calls or synthetic scores. */
(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.RiskRadar = api;
})(typeof window !== "undefined" ? window : globalThis, function () {
  "use strict";
  const LEVELS = [
    { label: "Rất thấp", tone: "info", color: "#679dd6", dot: "#23579b" },
    { label: "Thấp", tone: "low", color: "#55b9cc", dot: "#08778c" },
    { label: "Trung bình", tone: "watch", color: "#e3bc58", dot: "#89620a" },
    { label: "Cao", tone: "high", color: "#e49a63", dot: "#a34e15" },
    { label: "Rất cao", tone: "critical", color: "#d97880", dot: "#9c2636" },
  ];
  const esc = (v) =>
    String(v ?? "").replace(
      /[&<>"']/g,
      (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
    );
  const valid = (v) => typeof v === "number" && Number.isFinite(v) && v >= 0 && v <= 1;
  const fold = (v) =>
    String(v ?? "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replace(/[đĐ]/g, "d")
      .toLowerCase()
      .trim();
  function boundaries(threshold) {
    const t = valid(threshold) && threshold > 0 && threshold < 1 ? threshold : 0.5;
    return [0, t * 0.3, t * 0.6, t, t + 0.5 * (1 - t), 1];
  }
  function level(score, threshold) {
    if (!valid(score))
      return {
        index: -1,
        label: "Chưa có điểm",
        tone: "neutral",
        color: "#94a3b8",
        dot: "#64748b",
      };
    const b = boundaries(threshold);
    const index = score >= b[4] ? 4 : score >= b[3] ? 3 : score >= b[2] ? 2 : score >= b[1] ? 1 : 0;
    return { ...LEVELS[index], index };
  }
  function radius(score, threshold) {
    if (!valid(score)) return null;
    const b = boundaries(threshold),
      i = level(score, threshold).index;
    // Same five thresholds as the table; each display band gets equal visual width.
    const f = (score - b[i]) / (b[i + 1] - b[i]);
    return Math.max(0.025, Math.min(0.985, (i + f) / 5));
  }
  function normalize(companies, threshold) {
    const unique = new Map();
    for (const row of companies || []) {
      if (!row.ticker || unique.has(String(row.ticker))) continue;
      const status =
        row.status === "distressed" ? "distressed" : valid(row.score) ? "scored" : "unscored";
      const item = {
        ...row,
        ticker: String(row.ticker),
        industry: row.industry || "Chưa phân ngành",
        status,
      };
      item.level =
        status === "scored"
          ? level(row.score, threshold)
          : {
              index: -1,
              label: status === "distressed" ? "Đang suy giảm" : "Chưa có điểm",
              tone: status === "distressed" ? "critical" : "neutral",
              color: status === "distressed" ? "#d97880" : "#94a3b8",
              dot: status === "distressed" ? "#9c2636" : "#64748b",
            };
      unique.set(item.ticker, item);
    }
    return [...unique.values()].sort((a, b) => a.ticker.localeCompare(b.ticker));
  }
  function layout(companies, threshold) {
    const all = normalize(companies, threshold),
      groups = new Map();
    for (const c of all.filter((c) => c.status === "scored")) {
      if (!groups.has(c.industry)) groups.set(c.industry, []);
      groups.get(c.industry).push(c);
    }
    const total = [...groups.values()].reduce((n, g) => n + g.length, 0),
      points = [],
      sectors = [];
    let start = -Math.PI / 2;
    for (const name of [...groups.keys()].sort()) {
      const group = groups.get(name),
        width = (Math.PI * 2 * group.length) / total;
      sectors.push({ name, start, end: start + width, count: group.length });
      group.forEach((c, i) => {
        const angle = start + width * (0.08 + (0.84 * (i + 0.5)) / group.length);
        const r = radius(c.score, threshold) * 250;
        points.push({ ...c, x: Math.cos(angle) * r, y: Math.sin(angle) * r });
      });
      start += width;
    }
    return { all, points, sectors };
  }
  const scoreText = (v) =>
    valid(v)
      ? new Intl.NumberFormat("vi-VN", {
          minimumFractionDigits: 3,
          maximumFractionDigits: 3,
        }).format(v)
      : "–";
  function mount(root, options) {
    const threshold = options.threshold,
      model = layout(options.companies, threshold);
    const uid = "risk-radar-" + ++mount.instances;
    const state = {
      industry: "",
      query: "",
      filter: "all",
      scale: 1,
      x: 0,
      y: 0,
      selected: null,
      moved: false,
    };
    const pointByTicker = new Map(model.points.map((p) => [p.ticker, p]));
    let drag = null;
    root.innerHTML = `<div class="risk-radar-grid">
      <section class="card risk-radar-card"><div class="card-head"><div><h3>Phân bố rủi ro doanh nghiệp</h3><p>Góc: ngành · Khoảng cách: mức rủi ro</p></div></div>
        <div class="radar-filters"><label>Ngành <select class="input" data-radar-industry><option value="">Tất cả ngành</option>${[
          ...new Set(model.all.map((c) => c.industry)),
        ]
          .sort()
          .map((i) => `<option value="${esc(i)}">${esc(i)}</option>`)
          .join("")}</select></label>
        <label class="radar-search">Tìm doanh nghiệp<input class="input" data-radar-search placeholder="Mã hoặc tên doanh nghiệp…" type="search"></label></div>
        <div class="radar-plot" data-radar-plot><svg class="risk-radar-svg" viewBox="-360 -360 720 720" role="group" aria-label="Radar năm mức rủi ro; dùng nút zoom hoặc cuộn chuột, kéo để di chuyển"></svg>
          <div class="radar-meteors" aria-hidden="true">${[
            ["0px", "8s", "-1.1s"],
            ["14%", "9.5s", "-4.2s"],
            ["32%", "10s", "-7.1s"],
            ["56%", "8.8s", "-2.6s"],
            ["77%", "11s", "-8.7s"],
            ["calc(100% - 24px)", "9.2s", "-5.3s"],
          ]
            .map(
              ([left, period, delay]) =>
                `<div class="radar-meteor-rail" style="left:${left};--meteor-period:${period};--meteor-delay:${delay}"><i class="radar-meteor"></i><i class="radar-meteor"></i></div>`,
            )
            .join("")}</div>
          <div class="radar-tools" role="group" aria-label="Điều khiển radar"><button type="button" class="icon-btn" data-zoom="in" aria-label="Phóng to">+</button><button type="button" class="icon-btn" data-zoom="out" aria-label="Thu nhỏ">−</button><button type="button" class="icon-btn" data-zoom="reset" aria-label="Về toàn cảnh">⛶</button></div>
          <div class="radar-tooltip" data-radar-tooltip hidden></div><div class="radar-empty" data-radar-empty hidden>Không có doanh nghiệp có điểm phù hợp bộ lọc.</div>
        </div>
        <div class="radar-scale"><div class="radar-gradient"></div><div class="radar-levels">${LEVELS.map((l, i) => `<button type="button" data-level="${i}" aria-pressed="false" title="Lọc ${esc(l.label)}">${l.label}</button>`).join("")}</div></div>
        <div class="radar-status-filters"><button type="button" class="chip" data-level="all" aria-pressed="true">Tất cả</button><button type="button" class="chip" data-level="distressed" aria-pressed="false">Đang suy giảm</button><button type="button" class="chip" data-level="unscored" aria-pressed="false">Chưa có điểm</button></div>
        <p class="small muted radar-help">Cuộn để zoom (tự hiện mã DN) · Kéo để di chuyển · Chạm/nhấn điểm để xem hồ sơ. Điểm chưa được hiệu chỉnh thành xác suất.</p>
        <details class="radar-method"><summary>Ngưỡng chia 5 mức</summary><p class="small muted">Các vòng có cùng bề rộng hiển thị, dùng các ngưỡng thống nhất với bảng: ${boundaries(threshold).map(scoreText).join(" → ")}. Góc sắp theo ngành và mã, không biểu thị mức rủi ro. Doanh nghiệp đang suy giảm hoặc chưa có điểm nằm trong danh sách riêng, không gán vào vòng dự báo.</p></details>
      </section>
      <section class="card radar-priority"><div class="card-head"><div><h3>Cảnh báo ưu tiên</h3><p data-radar-count aria-live="polite"></p></div></div><div class="radar-results" data-radar-results></div><a class="btn primary radar-ranking-link" href="#risk-ranking">Xem bảng xếp hạng</a></section>
    </div>`;
    const $ = (s) => root.querySelector(s),
      svg = $(".risk-radar-svg"),
      plot = $("[data-radar-plot]");
    const tooltip = $("[data-radar-tooltip]"),
      results = $("[data-radar-results]");
    const gradient = `<defs><radialGradient id="${uid}">${[
      [0, LEVELS[0].color],
      [0.1, LEVELS[0].color],
      [0.3, LEVELS[1].color],
      [0.5, LEVELS[2].color],
      [0.7, LEVELS[3].color],
      [0.9, LEVELS[4].color],
      [1, LEVELS[4].color],
    ]
      .map(([at, col]) => `<stop offset="${at * 100}%" stop-color="${col}"/>`)
      .join("")}</radialGradient></defs>`;
    const guides = `<circle r="250" fill="url(#${uid})"/>${[50, 100, 150, 200, 250].map((r) => `<circle r="${r}" class="radar-ring"/>`).join("")}`;
    const sectors = model.sectors
      .map((s) => {
        const angle = (s.start + s.end) / 2,
          short = s.name.length > 18 ? s.name.slice(0, 17) + "…" : s.name;
        return `<line x1="0" y1="0" x2="${Math.cos(s.start) * 250}" y2="${Math.sin(s.start) * 250}" class="radar-spoke"/>${s.end - s.start > 0.12 ? `<text x="${Math.cos(angle) * 295}" y="${Math.sin(angle) * 295}" class="radar-sector"><title>${esc(s.name)}</title>${esc(short)}</text>` : ""}`;
      })
      .join("");
    const sweep = `<g class="radar-sweep" aria-hidden="true"><path d="M 0 0 L 0 -250 A 250 250 0 0 1 105.65 -226.58 Z" class="radar-sweep-fill"/><line x1="0" y1="0" x2="0" y2="-250" class="radar-sweep-edge"/></g>`;
    svg.innerHTML = `${gradient}<g data-radar-viewport>${guides}${sweep}${sectors}<g data-radar-points></g></g>`;
    const viewport = $("[data-radar-viewport]"),
      points = $("[data-radar-points]");
    function matched(c) {
      return (
        (!state.industry || c.industry === state.industry) &&
        (!state.query || fold(`${c.ticker} ${c.short_name || ""}`).includes(state.query)) &&
        (state.filter === "all" ||
          state.filter === c.status ||
          (c.status === "scored" && state.filter === String(c.level.index)))
      );
    }
    function updateMeteorMask() {
      const layer = $(".radar-meteors"),
        matrix = viewport.getScreenCTM();
      if (
        !matrix ||
        !plot.clientWidth ||
        !window.CSS?.supports("mask-image", "radial-gradient(circle, transparent 50%, black 51%)")
      )
        return;
      const box = plot.getBoundingClientRect(),
        style = getComputedStyle(layer);
      layer.style.setProperty(
        "--meteor-x",
        `${matrix.e - box.left - plot.clientLeft - parseFloat(style.left)}px`,
      );
      layer.style.setProperty(
        "--meteor-y",
        `${matrix.f - box.top - plot.clientTop - parseFloat(style.top)}px`,
      );
      layer.style.setProperty("--meteor-radius", `${250 * Math.hypot(matrix.a, matrix.b) + 5}px`);
      layer.style.visibility = "visible";
    }
    const meteorResize =
      typeof ResizeObserver !== "undefined" ? new ResizeObserver(updateMeteorMask) : null;
    meteorResize?.observe(plot);
    window.addEventListener("resize", updateMeteorMask);
    function updateTransform() {
      viewport.setAttribute("transform", `translate(${state.x} ${state.y}) scale(${state.scale})`);
      updateMeteorMask();
      root.classList.toggle("radar-is-zoomed", state.scale > 1.01);
      points
        .querySelectorAll(".radar-symbol")
        .forEach((n) => n.setAttribute("transform", `scale(${1 / state.scale})`));
      tooltip.hidden = true;
      root.querySelector('[data-zoom="in"]').disabled = state.scale >= 6;
      root.querySelector('[data-zoom="out"]').disabled = state.scale <= 1;
    }
    function show(c, target) {
      tooltip.innerHTML = `<button class="radar-close" data-close aria-label="Đóng thông tin">×</button><b>${esc(c.ticker)}</b><div>${esc(c.short_name || "")}</div><div class="radar-detail-level" style="color:${c.level.dot}">${esc(c.level.label)}${c.status === "scored" ? " · " + scoreText(c.score) : ""}</div><button class="btn" data-open="${esc(c.ticker)}">Mở hồ sơ →</button>`;
      tooltip.hidden = false;
      const box = plot.getBoundingClientRect(),
        rect = target?.getBoundingClientRect();
      tooltip.style.left =
        Math.max(8, Math.min(box.width - 244, rect ? rect.left - box.left + 16 : box.width - 250)) +
        "px";
      tooltip.style.top =
        Math.max(8, Math.min(box.height - 160, rect ? rect.top - box.top : 20)) + "px";
    }
    function select(ticker, target) {
      state.selected = ticker;
      root
        .querySelectorAll("[data-company]")
        .forEach((n) => n.classList.toggle("is-selected", n.dataset.company === ticker));
      points.querySelectorAll(".is-selected").forEach((n) => n.classList.remove("is-selected"));
      const node = [...points.children].find((n) => n.dataset.ticker === ticker);
      if (node) node.classList.add("is-selected");
      show(
        model.all.find((c) => c.ticker === ticker),
        target || node,
      );
    }
    function draw() {
      tooltip.hidden = true;
      const visible = model.all.filter(matched),
        shown = new Set(visible.map((c) => c.ticker));
      const plotted = model.points.filter((c) => shown.has(c.ticker));
      const priority = new Set(
        [...plotted]
          .filter((c) => c.level.index >= 3)
          .sort((a, b) => b.score - a.score)
          .slice(0, 8)
          .map((c) => c.ticker),
      );
      points.innerHTML = plotted
        .map(
          (c, i) =>
            `<g class="radar-point${priority.has(c.ticker) ? " is-priority" : ""}${state.selected === c.ticker ? " is-selected" : ""}" transform="translate(${c.x} ${c.y})" data-ticker="${esc(c.ticker)}" tabindex="0" role="button" aria-label="${esc(c.ticker + " " + (c.short_name || "") + " · " + c.level.label + " · " + scoreText(c.score))}" style="--point-color:${c.level.dot};--delay:${Math.min(i, 30) * 9}ms"><title>${esc(c.ticker)} · ${esc(c.level.label)} · ${scoreText(c.score)}</title><g class="radar-symbol" transform="scale(${1 / state.scale})"><circle class="radar-halo" r="9"/><circle class="radar-dot" r="4.3"/><text class="radar-point-label" x="9" y="-8">${esc(c.ticker)}</text></g></g>`,
        )
        .join("");
      $("[data-radar-empty]").hidden = plotted.length > 0;
      const distressed = visible.filter((c) => c.status === "distressed").length,
        unscored = visible.filter((c) => c.status === "unscored").length;
      $("[data-radar-count]").textContent =
        `${visible.length}/${model.all.length} DN · ${plotted.length} có điểm · ${distressed} đang suy giảm · ${unscored} chưa có điểm`;
      const sorted = [...visible].sort(
        (a, b) =>
          (a.status === "distressed" ? 0 : a.status === "scored" ? 1 : 2) -
            (b.status === "distressed" ? 0 : b.status === "scored" ? 1 : 2) ||
          (b.score ?? -1) - (a.score ?? -1) ||
          a.ticker.localeCompare(b.ticker),
      );
      results.innerHTML = sorted.length
        ? sorted
            .map(
              (c) =>
                `<button type="button" class="radar-result" data-company="${esc(c.ticker)}"><span class="radar-result-dot" style="background:${c.level.dot}"></span><span class="radar-result-name"><b>${esc(c.ticker)}</b><small>${esc(c.short_name || "")} · ${esc(c.industry)}</small></span><span class="radar-result-level" style="--level-color:${c.level.dot}">${esc(c.level.label)}${c.status === "scored" ? `<small>${scoreText(c.score)}</small>` : ""}</span></button>`,
            )
            .join("")
        : '<div class="empty">Không có doanh nghiệp phù hợp.</div>';
      root
        .querySelectorAll("[data-level]")
        .forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.level === state.filter)));
    }
    function coordinate(e) {
      const point = svg.createSVGPoint();
      point.x = e.clientX;
      point.y = e.clientY;
      return point.matrixTransform(svg.getScreenCTM().inverse());
    }
    function zoom(value, anchor = { x: 0, y: 0 }) {
      const next = Math.max(1, Math.min(6, value)),
        ratio = next / state.scale;
      state.x = anchor.x - (anchor.x - state.x) * ratio;
      state.y = anchor.y - (anchor.y - state.y) * ratio;
      state.scale = next;
      if (next === 1) state.x = state.y = 0;
      updateTransform();
    }
    svg.addEventListener(
      "wheel",
      (e) => {
        e.preventDefault();
        zoom(
          state.scale * Math.exp(-Math.max(-100, Math.min(100, e.deltaY)) * 0.003),
          coordinate(e),
        );
      },
      { passive: false },
    );
    svg.addEventListener("pointerdown", (e) => {
      if (e.button !== 0) return;
      const p = coordinate(e);
      drag = {
        id: e.pointerId,
        x: p.x,
        y: p.y,
        startX: state.x,
        startY: state.y,
        ticker: e.target.closest("[data-ticker]")?.dataset.ticker,
      };
      state.moved = false;
      tooltip.hidden = true;
      svg.setPointerCapture(e.pointerId);
    });
    svg.addEventListener("pointermove", (e) => {
      if (!drag || e.pointerId !== drag.id) return;
      const p = coordinate(e),
        dx = p.x - drag.x,
        dy = p.y - drag.y;
      if (Math.hypot(dx, dy) > 4) {
        state.moved = true;
        svg.setPointerCapture(e.pointerId);
        svg.classList.add("is-panning");
      }
      if (state.moved) {
        state.x = drag.startX + dx;
        state.y = drag.startY + dy;
        updateTransform();
      }
    });
    const finish = () => {
      drag = null;
      svg.classList.remove("is-panning");
    };
    svg.addEventListener("pointerup", () => {
      if (drag?.ticker && !state.moved) select(drag.ticker);
      finish();
    });
    svg.addEventListener("pointercancel", finish);
    svg.addEventListener("lostpointercapture", finish);
    points.addEventListener("pointerover", (e) => {
      const p = e.target.closest("[data-ticker]");
      if (p && !drag) show(pointByTicker.get(p.dataset.ticker), p);
    });
    points.addEventListener("focusin", (e) => {
      const p = e.target.closest("[data-ticker]");
      if (p) show(pointByTicker.get(p.dataset.ticker), p);
    });
    points.addEventListener("click", (e) => {
      const p = e.target.closest("[data-ticker]");
      if (p && !state.moved) select(p.dataset.ticker, p);
    });
    points.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        const p = e.target.closest("[data-ticker]");
        if (p) {
          e.preventDefault();
          select(p.dataset.ticker, p);
        }
      }
    });
    root.addEventListener("click", (e) => {
      const control = e.target.closest("[data-zoom]");
      if (control) {
        if (control.dataset.zoom === "reset") {
          state.x = state.y = 0;
          state.scale = 1;
          updateTransform();
        } else zoom(state.scale * (control.dataset.zoom === "in" ? 1.3 : 1 / 1.3));
      }
      const filter = e.target.closest("[data-level]");
      if (filter) {
        state.filter = state.filter === filter.dataset.level ? "all" : filter.dataset.level;
        draw();
      }
      const company = e.target.closest("[data-company]");
      if (company) {
        const c = model.all.find((c) => c.ticker === company.dataset.company);
        if (c.status === "scored") {
          const p = pointByTicker.get(c.ticker);
          state.x = -p.x * state.scale;
          state.y = -p.y * state.scale;
          updateTransform();
          select(c.ticker);
        } else options.onOpen(c.ticker);
      }
      const open = e.target.closest("[data-open]");
      if (open) options.onOpen(open.dataset.open);
      if (e.target.closest("[data-close]")) tooltip.hidden = true;
      if (e.target.closest(".radar-ranking-link")) {
        e.preventDefault();
        document.getElementById("risk-ranking")?.scrollIntoView({
          behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches
            ? "auto"
            : "smooth",
          block: "start",
        });
      }
    });
    root.addEventListener("keydown", (e) => {
      if (e.key === "Escape") tooltip.hidden = true;
    });
    $("[data-radar-industry]").addEventListener("change", (e) => {
      state.industry = e.target.value;
      draw();
      options.onIndustryChange?.(state.industry);
    });
    $("[data-radar-search]").addEventListener("input", (e) => {
      state.query = fold(e.target.value);
      draw();
    });
    draw();
    updateTransform();
    return {
      setIndustry(value) {
        if (state.industry === value) return;
        state.industry = value;
        $("[data-radar-industry]").value = value;
        draw();
      },
      destroy() {
        meteorResize?.disconnect();
        window.removeEventListener("resize", updateMeteorMask);
      },
      total: model.all.length,
    };
  }
  mount.instances = 0;
  return { LEVELS, boundaries, level, radius, normalize, layout, fold, mount };
});
