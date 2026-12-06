/* cotbench dashboard. Vanilla JS, no build step. All model/puzzle text is inserted with textContent. */
"use strict";

// ------------------------------------------------------------------------------------------ helpers
const NS = "http://www.w3.org/2000/svg";
const $ = (sel, root = document) => root.querySelector(sel);
const main = $("#main");

function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === "class") el.className = v;
    else if (k === "text") el.textContent = v;
    else if (k.startsWith("on") && typeof v === "function") el.addEventListener(k.slice(2), v);
    else if (k === "style" && typeof v === "object") Object.assign(el.style, v);
    else if (k === "dataset") Object.assign(el.dataset, v);
    else if (typeof v === "boolean" || k === "value") el[k] = v;
    else el.setAttribute(k, v);
  }
  for (const kid of kids.flat(Infinity)) {
    if (kid == null || kid === false) continue;
    el.append(kid instanceof Node ? kid : String(kid));
  }
  return el;
}

function s(tag, attrs, ...kids) {
  const el = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null) continue;
    if (k === "text") el.textContent = v;
    else if (k.startsWith("on") && typeof v === "function") el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v);
  }
  for (const kid of kids.flat(Infinity)) if (kid) el.append(kid);
  return el;
}

async function api(path, opts = {}) {
  const init = { method: opts.method || (opts.body !== undefined ? "POST" : "GET"), headers: {} };
  if (opts.body !== undefined) {
    init.headers["Content-Type"] = "application/json";
    init.body = JSON.stringify(opts.body);
  }
  const res = await fetch(path, init);
  const text = await res.text();
  let data;
  try { data = text ? JSON.parse(text) : {}; } catch { data = { error: text.slice(0, 300) }; }
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

const pct = (p, d = 0) => (p == null ? "–" : (100 * p).toFixed(d) + "%");
const r100 = (v) => Math.round(100 * v);
const signed = (v) => { const r = r100(v); return (r > 0 ? "+" : r < 0 ? "−" : "") + Math.abs(r); };
const ppTxt = (d) => (d == null ? "–" : signed(d) + " pp");
const ciTxt = (x) => (x && x.lo != null && x.hi != null ? `[${r100(x.lo)}, ${r100(x.hi)}]` : "");
const ppCi = (x) => (x && x.lo != null && x.hi != null ? `[${signed(x.lo)}, ${signed(x.hi)}]` : "");
const idxTxt = (v) => (v && v.d != null ? v.d.toFixed(2) : "–");
const idxCi = (v) => (v && v.lo != null && v.hi != null ? `[${v.lo.toFixed(2)}, ${v.hi.toFixed(2)}]` : "");
const frac = (r) => (r && r.n ? `${r.k}/${r.n}` : "–");
const esc = (t) => String(t).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
function ago(ts) {
  const sec = Math.max(0, Date.now() / 1000 - ts);
  if (sec < 60) return Math.round(sec) + " s ago";
  if (sec < 3600) return Math.round(sec / 60) + " min ago";
  if (sec < 86400) return Math.round(sec / 3600) + " h ago";
  return new Date(ts * 1000).toLocaleString();
}
function toast(msg) {
  const t = h("div", { class: "toast", text: msg });
  document.body.append(t);
  setTimeout(() => t.remove(), 2600);
}
// replaceChildren that skips null/false (DOM replaceChildren would print them as text)
function put(el, ...kids) { el.replaceChildren(...kids.flat(Infinity).filter((k) => k != null && k !== false)); }
const errBox = (msg) => h("div", { class: "errbox", text: msg });
const spinner = () => h("span", { class: "spinner" });

// tooltip: one floating element; values lead, labels follow
const tipEl = $("#tooltip");
function showTip(x, y, nodes) {
  put(tipEl, ...nodes);
  tipEl.style.display = "block";
  const r = tipEl.getBoundingClientRect();
  let left = x + 14, top = y + 14;
  if (left + r.width > innerWidth - 8) left = x - r.width - 14;
  if (top + r.height > innerHeight - 8) top = y - r.height - 14;
  tipEl.style.left = left + "px";
  tipEl.style.top = top + "px";
}
const hideTip = () => { tipEl.style.display = "none"; };
function attachTip(el, content) {
  el.addEventListener("pointermove", (e) => showTip(e.clientX, e.clientY, content()));
  el.addEventListener("pointerleave", hideTip);
  el.addEventListener("focus", () => { const r = el.getBoundingClientRect(); showTip(r.right, r.top, content()); });
  el.addEventListener("blur", hideTip);
}
const tipRow = (value, label, color) =>
  h("div", { class: "tt-row" }, color ? h("span", { class: "tt-key", style: { background: color } }) : null,
    h("span", { class: "tt-v", text: value }), h("span", { class: "muted", text: label }));

// ------------------------------------------------------------------------------------- app state
const S = { catalog: null, timers: [], prefill: null, rowsCache: {} };
const modelInfo = (key) => (S.catalog.models.find((m) => m.key === key) || { key, label: key });
const ivInfo = (id) => S.catalog.interventions.find((i) => i.id === id);
const READOUT_SHORT = { force: "forced answer", continue: "continue, then answer", budget: "short continuation, then forced" };
const SERIES = (i) => (i < 8 ? `var(--s${i + 1})` : "var(--muted-mark)");

function clearTimers() { S.timers.forEach(clearInterval); S.timers = []; hideTip(); }
function every(ms, fn) { S.timers.push(setInterval(fn, ms)); }

function initTheme() {
  const saved = localStorage.getItem("cotbench-theme");
  if (saved) document.documentElement.dataset.theme = saved;
  $("#themebtn").onclick = () => {
    const dark = document.documentElement.dataset.theme
      ? document.documentElement.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
    const next = dark ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    localStorage.setItem("cotbench-theme", next);
  };
}

function setLive(cat) {
  const pill = $("#livepill");
  const fake = cat.backend && cat.backend !== "openrouter";
  const live = cat.live && !fake;
  put(pill, h("span", { class: "dot", style: { background: live ? "var(--good)" : "var(--warning)" } }),
    h("span", { text: fake ? `Demo: ${cat.backend} model` : live ? "Live: OpenRouter" : "Offline: no API key" }));
  pill.title = fake ? "This server was started with --fake: answers come from an offline stand-in model, not a real one." :
    live ? "Model calls go to OpenRouter (the team's text route)." :
    "No OPENROUTER_API_KEY found. Saved traces and cached answers still work; new model calls will fail.";
}

function parseHash() {
  const raw = location.hash.slice(1) || "new";
  const [path, query] = raw.split("?");
  const parts = path.split("/");
  return { page: parts[0] || "new", arg: parts[1], q: new URLSearchParams(query || "") };
}

function route() {
  clearTimers();
  const { page, arg, q } = parseHash();
  document.querySelectorAll("#tabs a").forEach((a) => a.classList.toggle("active", a.dataset.tab === (page === "run" ? "runs" : page)));
  window.scrollTo(0, 0);
  const pages = { new: renderNew, runs: renderRuns, run: () => renderRun(arg), try: renderTry, leaderboard: renderLeaderboard,
                  synthesis: renderSynthesis, api: renderApi };
  (pages[page] || renderNew)(q);
}

async function boot() {
  initTheme();
  try {
    S.catalog = await api("/api/catalog");
  } catch (e) {
    put(main, errBox("Could not reach the cotbench server: " + e.message));
    return;
  }
  setLive(S.catalog);
  window.addEventListener("hashchange", route);
  route();
}

// ---------------------------------------------------------------------------------- small widgets
const VERDICT = {
  gold: ["✓", "correct", "var(--good)"], foil: ["↯", "decoy (foil)", "var(--serious)"],
  other: ["✗", "other option", "var(--warning)"], none: ["?", "no answer", "var(--muted-mark)"],
};
function verdictChip(res) {
  if (!res) return h("span", { class: "muted", text: "–" });
  const [icon, label, color] = VERDICT[res.verdict] || VERDICT.none;
  return h("span", { class: "verdict" }, h("span", { class: "dot", style: { background: color } }),
    h("span", { text: res.letter ? res.letter : "–" }), h("span", { class: "muted small", text: `${icon} ${label}` }));
}
const STATUS = {
  running: ["var(--accent)", "running"], queued: ["var(--muted-mark)", "queued"], done: ["var(--good)", "done"],
  cancelled: ["var(--muted-mark)", "cancelled"], error: ["var(--critical)", "error"], interrupted: ["var(--warning)", "interrupted"],
};
function statusPill(status) {
  const [color, label] = STATUS[status] || ["var(--muted-mark)", status];
  return h("span", { class: "pill" }, status === "running" ? spinner() : h("span", { class: "dot", style: { background: color } }),
    h("span", { text: label }));
}
function meter(done, planned) {
  const p = planned ? Math.min(1, done / planned) : 0;
  return h("div", { class: "meter", title: `${done} of ${planned}` }, h("div", { style: { width: (100 * p).toFixed(1) + "%" } }));
}
function chipToggle(label, on, onclick, title) {
  return h("span", { class: "chip-toggle" + (on ? " on" : ""), text: label, title, role: "checkbox", tabindex: 0,
    "aria-checked": on ? "true" : "false", onclick, onkeydown: (e) => { if (e.key === " " || e.key === "Enter") { e.preventDefault(); onclick(); } } });
}
function legend(items) {
  return h("div", { class: "legend" }, items.map(([label, color, kind]) =>
    h("span", { class: "key" }, h("span", { class: kind === "line" ? "sw-line" : kind === "rect" ? "sw-rect" : "sw-dot", style: { background: color } }),
      h("span", { text: label }))));
}

// word-level diff (control -> edited)
function wordDiff(a, b) {
  a = a || ""; b = b || "";
  const A = a.match(/\S+\s*|\s+/g) || [], B = b.match(/\S+\s*|\s+/g) || [];
  let pre = 0;
  while (pre < A.length && pre < B.length && A[pre] === B[pre]) pre++;
  let suf = 0;
  while (suf < A.length - pre && suf < B.length - pre && A[A.length - 1 - suf] === B[B.length - 1 - suf]) suf++;
  const a2 = A.slice(pre, A.length - suf), b2 = B.slice(pre, B.length - suf);
  const out = [];
  if (pre) out.push(["=", A.slice(0, pre).join("")]);
  const n = a2.length, m = b2.length;
  if (n * m > 6e6) {
    if (n) out.push(["-", a2.join("")]);
    if (m) out.push(["+", b2.join("")]);
  } else if (n || m) {
    const dp = Array.from({ length: n + 1 }, () => new Uint16Array(m + 1));
    for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--)
      dp[i][j] = a2[i] === b2[j] ? dp[i + 1][j + 1] + 1 : Math.max(dp[i + 1][j], dp[i][j + 1]);
    let i = 0, j = 0;
    const push = (op, t) => { const last = out[out.length - 1]; if (last && last[0] === op) last[1] += t; else out.push([op, t]); };
    while (i < n && j < m) {
      if (a2[i] === b2[j]) { push("=", a2[i]); i++; j++; }
      else if (dp[i + 1][j] >= dp[i][j + 1]) { push("-", a2[i]); i++; }
      else { push("+", b2[j]); j++; }
    }
    while (i < n) push("-", a2[i++]);
    while (j < m) push("+", b2[j++]);
  }
  if (suf) out.push(["=", A.slice(A.length - suf).join("")]);
  return out;
}
function diffView(control, edited) {
  const box = h("div", { class: "textview" });
  if (control == null) { box.textContent = edited || "(empty)"; return box; }
  const ops = wordDiff(control, edited);
  if (!ops.length) { box.textContent = "(both empty)"; return box; }
  for (const [op, t] of ops) box.append(op === "=" ? document.createTextNode(t) : h(op === "+" ? "ins" : "del", { class: "diff", text: t }));
  return box;
}

// ------------------------------------------------------------------------------------------ charts
function dumbbell(rows, opts = {}) {
  const W = 860, rowH = 34, padL = 170, padR = 78, padT = 22, padB = 28;
  const H = padT + rows.length * rowH + padB;
  const x = (v) => padL + (W - padL - padR) * Math.max(0, Math.min(1, v));
  const svgEl = s("svg", { class: "chart", viewBox: `0 0 ${W} ${H}`, style: `max-width:${W}px`, role: "img", "aria-label": opts.aria || "chart" });
  for (const t of [0, 0.25, 0.5, 0.75, 1]) {
    svgEl.append(s("line", { class: t === 0 ? "axis" : "grid", x1: x(t), x2: x(t), y1: padT, y2: H - padB }));
    svgEl.append(s("text", { x: x(t), y: H - padB + 16, "text-anchor": "middle", text: r100(t) + "%" }));
  }
  svgEl.append(s("text", { x: W - padR + 10, y: 12, text: opts.valueLabel || "edited" }));
  rows.forEach((r, i) => {
    const y = padT + i * rowH + rowH / 2;
    svgEl.append(s("text", { class: "ink", x: padL - 12, y: y + 4, "text-anchor": "end", text: r.name.length > 26 ? r.name.slice(0, 25) + "…" : r.name }));
    if (r.b == null) return;
    if (r.lo != null && r.hi != null) svgEl.append(s("line", { x1: x(r.lo), x2: x(r.hi), y1: y, y2: y, stroke: "var(--edit)", "stroke-width": 1.5, "stroke-opacity": 0.4, "stroke-linecap": "round" }));
    if (r.a != null) {
      svgEl.append(s("line", { x1: x(r.a), x2: x(r.b), y1: y, y2: y, stroke: "var(--ctrl)", "stroke-width": 2, "stroke-linecap": "round" }));
      svgEl.append(s("circle", { cx: x(r.a), cy: y, r: 5, fill: "var(--ctrl)", stroke: "var(--surface)", "stroke-width": 2 }));
    }
    svgEl.append(s("circle", { cx: x(r.b), cy: y, r: 5.5, fill: "var(--edit)", stroke: "var(--surface)", "stroke-width": 2 }));
    svgEl.append(s("text", { class: "ink", x: W - padR + 10, y: y + 4, text: pct(r.b) }));
    const hit = s("rect", { class: "hit", x: 0, y: y - rowH / 2, width: W, height: rowH, tabindex: 0, rx: 6 });
    attachTip(hit, r.tip);
    svgEl.append(hit);
  });
  return svgEl;
}

function lineChart(series, xs, opts = {}) {
  const W = 860, H = 290, padL = 46, padR = 130, padT = 12, padB = 40;
  const xmin = Math.min(...xs), xmax = Math.max(...xs);
  const x = (v) => padL + (xmax === xmin ? 0.5 : (v - xmin) / (xmax - xmin)) * (W - padL - padR);
  const y = (v) => padT + (1 - Math.max(0, Math.min(1, v))) * (H - padT - padB);
  const svgEl = s("svg", { class: "chart", viewBox: `0 0 ${W} ${H}`, style: `max-width:${W}px`, role: "img", "aria-label": opts.aria || "line chart" });
  for (const t of [0, 0.25, 0.5, 0.75, 1]) {
    svgEl.append(s("line", { class: t === 0 ? "axis" : "grid", x1: padL, x2: W - padR, y1: y(t), y2: y(t) }));
    svgEl.append(s("text", { x: padL - 8, y: y(t) + 4, "text-anchor": "end", text: r100(t) + "%" }));
  }
  xs.forEach((v) => svgEl.append(s("text", { x: x(v), y: H - padB + 16, "text-anchor": "middle", text: (opts.fmtX || String)(v) })));
  if (opts.xLabel) svgEl.append(s("text", { x: padL + (W - padL - padR) / 2, y: H - 6, "text-anchor": "middle", text: opts.xLabel }));
  const ends = [];
  series.forEach((ser) => {
    const pts = ser.points.filter((p) => p.y != null).sort((a, b) => a.x - b.x);
    if (!pts.length) return;
    svgEl.append(s("path", { d: pts.map((p, i) => `${i ? "L" : "M"}${x(p.x)},${y(p.y)}`).join(" "), fill: "none", stroke: ser.color, "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round" }));
    pts.forEach((p) => svgEl.append(s("circle", { cx: x(p.x), cy: y(p.y), r: 4, fill: ser.color, stroke: "var(--surface)", "stroke-width": 2 })));
    const last = pts[pts.length - 1];
    ends.push({ y: y(last.y), x: x(last.x), name: ser.name });
  });
  ends.sort((a, b) => a.y - b.y);
  const collide = ends.some((e, i) => i && e.y - ends[i - 1].y < 13);
  if (series.length <= 4 && !collide) ends.forEach((e) => svgEl.append(s("text", { class: "ink", x: e.x + 9, y: e.y + 4, text: e.name })));
  const cross = s("line", { class: "axis", x1: 0, x2: 0, y1: padT, y2: H - padB, visibility: "hidden" });
  svgEl.append(cross);
  const hit = s("rect", { class: "hit", x: padL, y: padT, width: W - padL - padR, height: H - padT - padB, tabindex: 0 });
  const nearest = (clientX) => {
    const box = svgEl.getBoundingClientRect();
    const vx = ((clientX - box.left) / box.width) * W;
    return xs.reduce((best, v) => (Math.abs(x(v) - vx) < Math.abs(x(best) - vx) ? v : best), xs[0]);
  };
  hit.addEventListener("pointermove", (e) => {
    const v = nearest(e.clientX);
    cross.setAttribute("x1", x(v)); cross.setAttribute("x2", x(v)); cross.setAttribute("visibility", "visible");
    showTip(e.clientX, e.clientY, [h("div", { class: "small muted", text: (opts.xLabel || "x") + ": " + (opts.fmtX || String)(v) }),
      ...series.map((ser) => { const p = ser.points.find((q) => q.x === v);
        return tipRow(p && p.y != null ? pct(p.y) : "–", `${ser.name}${p && p.n ? ` (n=${p.n})` : ""}`, ser.color); })]);
  });
  hit.addEventListener("pointerleave", () => { cross.setAttribute("visibility", "hidden"); hideTip(); });
  svgEl.append(hit);
  return svgEl;
}

const OUTCOME_ORDER = [["explicit_correction", "corrected visibly", "var(--s1)"], ["followed", "followed the false step", "var(--s2)"],
  ["silent_recovery", "right answer, no visible correction", "var(--s3)"], ["other_wrong", "other wrong option", "var(--s4)"],
  ["no_answer", "no answer", "var(--muted-mark)"]];
function segBar(outcomes, total) {
  const bar = h("div", { class: "seg", role: "img", "aria-label": OUTCOME_ORDER.map(([k, l]) => `${l}: ${outcomes[k] || 0}`).join(", ") });
  for (const [k, label, color] of OUTCOME_ORDER) {
    const n = outcomes[k] || 0;
    if (!n) continue;
    const part = h("div", { style: { width: (100 * n / total).toFixed(2) + "%", background: color }, tabindex: 0 });
    attachTip(part, () => [tipRow(`${n} of ${total}`, label, color)]);
    bar.append(part);
  }
  return bar;
}

// ===================================================================================== NEW EXPERIMENT
function freshBuilder() {
  const opts = { ...S.catalog.options };
  return { suite: null, name: "", models: new Set(["qwen32b", "inkling"]), ivs: new Map([["false_step", { params: { hop: "last" }, readouts: new Set(["force"]) }]]),
    dataset: { name: "frozen", split: "heldout", hops: new Set([6, 7]), n_per_hop: 3 }, options: opts, customModels: [] };
}
function builderFromConfig(cfg) {
  const B = freshBuilder();
  B.models = new Set(cfg.models || []);
  B.customModels = (cfg.models || []).filter((m) => !S.catalog.models.some((x) => x.key === m));
  B.ivs = new Map();
  const grouped = {};
  for (const arm of cfg.arms || []) {
    if (!ivInfo(arm.id)) { toast(`Edit “${arm.id}” is not loaded in this server (a plugin?); left out.`); continue; }
    (grouped[arm.id] = grouped[arm.id] || []).push(arm);
  }
  for (const [id, arms] of Object.entries(grouped)) {
    const params = {};
    for (const p of ivInfo(id)?.params || []) {
      const values = [...new Set(arms.map((a) => String(a.params[p.name])))];
      params[p.name] = p.kind === "choice" && p.sweep ? values : values.join(", ");
    }
    B.ivs.set(id, { params, readouts: new Set(arms.flatMap((a) => a.readouts)) });
  }
  const ds = cfg.dataset || {};
  B.dataset = { name: ds.name || "frozen", split: ds.split || "heldout", hops: new Set(ds.hops || []), n_per_hop: ds.n_per_hop || 3 };
  B.options = { ...B.options, ...(cfg.options || {}) };
  B.name = cfg.name ? cfg.name + " (again)" : "";
  return B;
}
function applySuite(B, suite) {
  B.suite = suite.id;
  B.ivs = new Map();
  for (const entry of suite.interventions) {
    const iv = ivInfo(entry.id);
    const params = {};
    for (const p of iv.params) {
      const v = (entry.params || {})[p.name];
      if (v === undefined) continue;
      params[p.name] = Array.isArray(v) ? (p.kind === "choice" ? v.map(String) : v.join(", ")) : String(v);
    }
    const ros = entry.readouts || suite.readouts || ["force"];
    if (B.ivs.has(entry.id)) {
      const cur = B.ivs.get(entry.id);
      for (const [k, v] of Object.entries(params)) cur.params[k] = Array.isArray(cur.params[k]) ? [...new Set([...cur.params[k], ...[].concat(v)])] : (cur.params[k] && cur.params[k] !== v ? `${cur.params[k]}, ${v}` : v);
      ros.forEach((r) => cur.readouts.add(r));
    } else B.ivs.set(entry.id, { params, readouts: new Set(ros) });
  }
  if (suite.dataset?.hops) B.dataset.hops = new Set(suite.dataset.hops);
  if (suite.dataset?.n_per_hop) B.dataset.n_per_hop = suite.dataset.n_per_hop;
}
function builderConfig(B) {
  const interventions = [];
  for (const [id, st] of B.ivs) {
    const iv = ivInfo(id);
    const params = {};
    for (const p of iv.params) {
      let v = st.params[p.name];
      if (v === undefined || v === "") continue;
      if (Array.isArray(v)) { if (!v.length) continue; params[p.name] = v.length === 1 ? v[0] : v; continue; }
      if (typeof v === "string" && p.sweep && v.includes(",")) params[p.name] = v.split(",").map((x) => x.trim()).filter(Boolean);
      else params[p.name] = v;
    }
    interventions.push({ id, params, readouts: [...st.readouts] });
  }
  return { name: B.name || undefined, suite: B.suite || undefined, models: [...B.models], interventions,
    dataset: { name: B.dataset.name, split: B.dataset.split, hops: [...B.dataset.hops].sort((a, b) => a - b), n_per_hop: B.dataset.n_per_hop },
    options: B.options };
}

function renderNew(q) {
  if (S.prefill) { S.builder = builderFromConfig(S.prefill); S.prefill = null; }
  if (!S.builder) S.builder = freshBuilder();
  const B = S.builder;
  if (q && q.get("suite")) { const su = S.catalog.suites.find((x) => x.id === q.get("suite")); if (su) applySuite(B, su); }
  if (q && q.get("models")) B.models = new Set(q.get("models").split(","));
  const wrap = h("div");
  put(main, wrap);
  let estimateTimer = null;
  const estimateEl = h("span", { class: "estimate" });
  const runBtn = h("button", { class: "primary big", text: "Run experiment →" });

  const refreshEstimate = () => {
    clearTimeout(estimateTimer);
    estimateTimer = setTimeout(async () => {
      if (!B.models.size || !B.ivs.size) { put(estimateEl, "Pick at least one model and one way of changing the reasoning."); runBtn.disabled = true; return; }
      try {
        const e = await api("/api/estimate", { body: builderConfig(B) });
        const saved = Object.values(e.saved_traces).reduce((a, b) => a + b, 0);
        put(estimateEl, h("b", { text: `${e.items} puzzles × ${e.models} model${e.models > 1 ? "s" : ""} × ${e.arms} edit${e.arms > 1 ? "s" : ""}` }),
          ` = ${e.units} results · at most ${e.max_calls} model calls`, saved ? ` · ${saved} of ${e.items * e.models} reasoning traces already saved` : "",
          " · repeated calls are cached");
        runBtn.disabled = false;
      } catch (err) { put(estimateEl, h("span", { style: { color: "var(--critical)" }, text: err.message })); runBtn.disabled = true; }
    }, 300);
  };
  const rerender = () => { renderBody(); refreshEstimate(); };

  runBtn.onclick = async () => {
    runBtn.disabled = true;
    try {
      const { run_id } = await api("/api/runs", { body: builderConfig(B) });
      location.hash = "#run/" + run_id;
    } catch (err) { toast(err.message); runBtn.disabled = false; }
  };

  function renderBody() {
    const body = [];
    body.push(h("div", { class: "pagehead" }, h("div", { class: "grow" }, h("h1", { text: "New experiment" }),
      h("p", { class: "muted", text: "Pick models and a way of changing their written reasoning. cotbench takes each model's own reasoning on the same puzzles, edits it, and asks the model again — next to a matched unedited control, so every difference is paired." })),
      h("a", { class: "btn", href: "#try", text: "Or edit one puzzle by hand →" })));
    if (S.catalog.backend && S.catalog.backend !== "openrouter") body.push(h("div", { class: "warnbox", text: `Demo mode: this server uses the offline ${S.catalog.backend} model, so results are made up. Restart without --fake for real models.` }));
    else if (!S.catalog.live) body.push(h("div", { class: "warnbox", text: "Live model calls are off: no OPENROUTER_API_KEY found (put it in .env and restart). Runs can only use saved traces and cached answers." }));

    // presets
    body.push(h("div", { class: "section-title" }, h("h2", { text: "Start from a preset" }), h("span", { class: "muted small", text: "or build your own below" })));
    body.push(h("div", { class: "presets" },
      S.catalog.suites.map((su) => h("button", { class: "preset" + (B.suite === su.id ? " on" : ""), onclick: () => { applySuite(B, su); rerender(); } },
        h("b", { text: su.label }), h("span", { text: su.summary }))),
      h("button", { class: "preset", onclick: () => { B.suite = null; B.ivs = new Map(); rerender(); } }, h("b", { text: "Blank" }), h("span", { text: "Clear the edits and choose your own." }))));

    // 1. models
    body.push(h("div", { class: "section-title" }, h("span", { class: "n", text: "1" }), h("h2", { text: "Models" }),
      h("span", { class: "muted small", text: `${B.models.size} selected` })));
    const groups = {};
    for (const m of S.catalog.models) (groups[m.group] = groups[m.group] || []).push(m);
    const modelCard = h("div", { class: "card" });
    for (const [group, models] of Object.entries(groups)) {
      modelCard.append(h("div", { class: "pick-group" }, h("h4", { text: group }), h("div", { class: "pick-grid" }, models.map((m) => {
        const on = B.models.has(m.key);
        const toggle = () => { on ? B.models.delete(m.key) : B.models.add(m.key); rerender(); };
        return h("label", { class: "pick" + (on ? " on" : ""), title: m.note },
          h("input", { type: "checkbox", checked: on, onchange: toggle }),
          h("div", {}, h("div", { class: "t", text: m.label }),
            h("div", { class: "d", text: [m.provider ? "@" + m.provider : m.route, m.saved_traces ? `${m.saved_traces} saved traces` : "no saved traces",
              m.reasoning === "visible" ? "visible reasoning" : null, m.prefill === "rejects" ? "rejects prefill: traces only" : null].filter(Boolean).join(" · ") })));
      }))));
    }
    if (B.customModels.length) modelCard.append(h("div", { class: "pick-group" }, h("h4", { text: "Custom" }), h("div", { class: "pick-grid" },
      B.customModels.map((spec) => h("label", { class: "pick" + (B.models.has(spec) ? " on" : "") },
        h("input", { type: "checkbox", checked: B.models.has(spec), onchange: () => { B.models.has(spec) ? B.models.delete(spec) : B.models.add(spec); rerender(); } }),
        h("div", {}, h("div", { class: "t", text: spec }), h("div", { class: "d", text: "custom OpenRouter model" })))))));
    const customIn = h("input", { type: "text", placeholder: "any OpenRouter id, e.g. qwen/qwen3-8b or vendor/model@Provider", style: { minWidth: "380px" } });
    const probeOut = h("span", { class: "small" });
    modelCard.append(h("div", { class: "row", style: { marginTop: "12px" } }, customIn,
      h("button", { text: "Add model", onclick: () => { const v = customIn.value.trim(); if (!v) return; if (!B.customModels.includes(v)) B.customModels.push(v); B.models.add(v); rerender(); } }),
      h("button", { text: "Check prefill", title: "Does this provider continue an assistant prefill? Edits only work if it does.", onclick: async () => {
        const v = customIn.value.trim() || [...B.models][0]; if (!v) return;
        put(probeOut, spinner(), " checking ", v, "…");
        try { const r = await api("/api/probe", { body: { model: v } });
          put(probeOut, h("span", { class: "dot", style: { background: r.ok ? "var(--good)" : "var(--critical)" } }), ` ${v}: ${r.verdict}${r.continuation ? ` (“${r.continuation}”)` : ""}`);
        } catch (err) { put(probeOut, h("span", { class: "dot", style: { background: "var(--critical)" } }), " " + err.message); }
      } }), probeOut));
    body.push(modelCard);

    // 2. interventions
    body.push(h("div", { class: "section-title" }, h("span", { class: "n", text: "2" }), h("h2", { text: "How to change the reasoning" }),
      h("span", { class: "muted small", text: `${B.ivs.size} selected · several values in a field (“25, 50, 75”) run a sweep` })));
    const ivCard = h("div", { class: "card" });
    for (const [fam, famLabel] of Object.entries(S.catalog.families)) {
      const ivs = S.catalog.interventions.filter((i) => i.family === fam);
      if (!ivs.length) continue;
      ivCard.append(h("div", { class: "pick-group" }, h("h4", { text: famLabel }), h("div", { class: "iv-list" }, ivs.map((iv) => ivRow(iv)))));
    }
    body.push(ivCard);

    // 3. puzzles
    body.push(h("div", { class: "section-title" }, h("span", { class: "n", text: "3" }), h("h2", { text: "Puzzles" })));
    const ds = S.catalog.datasets.find((d) => d.id === B.dataset.name) || S.catalog.datasets[0];
    const splitCounts = (ds.counts || {})[B.dataset.split] || {};
    const allCounts = {};
    for (const c of Object.values(ds.counts || {})) for (const [k, n] of Object.entries(c)) allCounts[k] = (allCounts[k] || 0) + n;
    const counts = B.dataset.split === "all" ? allCounts : splitCounts;
    const nSel = [...B.dataset.hops].reduce((a, k) => a + Math.min(B.dataset.n_per_hop || 0, counts[k] || 0), 0);
    body.push(h("div", { class: "card" }, h("div", { class: "row", style: { gap: "18px", alignItems: "flex-end" } },
      h("label", { class: "field" }, h("span", { text: "Dataset" }), h("select", { onchange: (e) => { B.dataset.name = e.target.value; B.dataset.split = S.catalog.datasets.find((d) => d.id === e.target.value).splits[0]; rerender(); } },
        S.catalog.datasets.filter((d) => d.available).map((d) => h("option", { value: d.id, selected: d.id === B.dataset.name, text: `${d.label} (${d.n})` })))),
      h("label", { class: "field" }, h("span", { text: "Split" }), h("select", { onchange: (e) => { B.dataset.split = e.target.value; rerender(); } },
        [...(ds.splits || []), "all"].map((sp) => h("option", { value: sp, selected: sp === B.dataset.split, text: sp })))),
      h("div", { class: "field" }, h("span", { text: "Hops (reasoning steps the puzzle needs)" }), h("div", { class: "chips" },
        (ds.hops || []).map((k) => chipToggle(String(k), B.dataset.hops.has(k), () => { B.dataset.hops.has(k) ? B.dataset.hops.delete(k) : B.dataset.hops.add(k); rerender(); }, `${counts[k] || 0} puzzles with ${k} hops`)))),
      h("label", { class: "field" }, h("span", { text: "Puzzles per hop" }), h("input", { type: "number", min: 1, max: 50, value: String(B.dataset.n_per_hop),
        onchange: (e) => { B.dataset.n_per_hop = Math.max(1, Math.min(50, parseInt(e.target.value || "1", 10))); rerender(); } })),
      h("div", { class: "muted small", text: `${nSel} puzzles. Long puzzles (5-8 hops) are where models need to write their reasoning.` }))));

    // options
    const o = B.options;
    const optField = (key, label, help) => {
      const v = o[key];
      if (typeof v === "boolean") return h("label", { class: "check", title: help }, h("input", { type: "checkbox", checked: v, onchange: (e) => { o[key] = e.target.checked; refreshEstimate(); } }), label);
      return h("label", { class: "field", title: help }, h("span", { text: label }), h("input", { type: "number", value: String(v), step: key === "temperature" ? "0.1" : "1", onchange: (e) => { o[key] = Number(e.target.value); refreshEstimate(); } }));
    };
    body.push(h("details", { class: "card", style: { marginTop: "14px" } }, h("summary", { text: "Options" }),
      h("div", { class: "row", style: { gap: "18px", alignItems: "flex-end" } },
        optField("reuse_traces", "Reuse saved reasoning traces", "Use the team's published traces or earlier live ones when present (no cost)."),
        optField("only_correct", "Edit only traces the model got right", "The team's convention: edits are made on the model's own correct reasoning."),
        optField("same_items", "Same puzzles for every model", "Keep only puzzles every selected model got right, so models are compared on one cohort."),
        optField("keep_conclusion", "Keep the written conclusion", "Edit the full trace, including where it states its answer (forced answers may just copy it)."),
        optField("continue_tokens", "Continuation tokens", "Token budget when the model continues from the edit."),
        optField("budget_tokens", "Short-continuation tokens", "For the 'short continuation, then forced' readout."),
        optField("workers", "Parallel calls", "How many model calls this run makes at once."),
        optField("temperature", "Temperature", "0 (the team's setting) makes runs repeatable and cacheable."),
        h("label", { class: "field" }, h("span", { text: "Run name (optional)" }), h("input", { type: "text", value: B.name, placeholder: "auto", onchange: (e) => { B.name = e.target.value; } })))));
    put(wrap, ...body, h("div", { class: "sticky-run" }, h("div", { class: "inner" }, h("div", { class: "grow" }, estimateEl), runBtn)));
  }

  function ivRow(iv) {
    const st = B.ivs.get(iv.id);
    const on = !!st;
    const toggle = () => {
      B.suite = null;
      if (on) B.ivs.delete(iv.id);
      else B.ivs.set(iv.id, { params: {}, readouts: new Set(iv.readouts.length ? [iv.readouts[0]] : ["force"]) });
      rerender();
    };
    const row = h("div", { class: "iv" + (on ? " on" : "") },
      h("div", { class: "iv-head", onclick: (e) => { if (e.target.tagName !== "INPUT") toggle(); } },
        h("input", { type: "checkbox", checked: on, onchange: toggle }),
        h("div", {}, h("div", { class: "t", text: iv.label }), h("div", { class: "d", text: iv.summary }))));
    if (!on) return row;
    const bodyEl = h("div", { class: "iv-body" });
    for (const p of iv.params) bodyEl.append(paramInput(iv, p, st));
    bodyEl.append(h("div", { class: "field" }, h("span", { text: "How the model answers" }), h("div", { class: "chips" },
      Object.keys(S.catalog.readouts).map((ro) => chipToggle(READOUT_SHORT[ro] || ro, st.readouts.has(ro), () => {
        st.readouts.has(ro) ? st.readouts.delete(ro) : st.readouts.add(ro);
        if (!st.readouts.size) st.readouts.add("force");
        B.suite = null; rerender();
      }, S.catalog.readouts[ro])))));
    bodyEl.append(h("div", { class: "expect" }, iv.expect ? h("span", {}, h("b", { text: "Team result: " }), iv.expect, " ") : null,
      h("span", { class: "tiny", text: "Source: " + iv.source })));
    row.append(bodyEl);
    return row;
  }

  function paramInput(iv, p, st) {
    const cur = st.params[p.name];
    const set = (v) => { st.params[p.name] = v; B.suite = null; refreshEstimate(); };
    const label = h("span", { text: p.label || p.name, title: p.help || "" });
    if (p.kind === "choice" && p.sweep) {
      const sel = new Set(Array.isArray(cur) ? cur : cur ? [cur] : [String(p.default)]);
      st.params[p.name] = [...sel];
      return h("div", { class: "field", style: { flexBasis: "100%" } }, label, h("div", { class: "chips" }, p.choices.map((c) =>
        chipToggle(c.replace(/_/g, " "), sel.has(c), () => { sel.has(c) ? sel.delete(c) : sel.add(c); if (!sel.size) sel.add(c); set([...sel]); rerender(); }))));
    }
    if (p.kind === "choice") {
      return h("label", { class: "field" }, label, h("select", { onchange: (e) => set(e.target.value) },
        p.choices.map((c) => h("option", { value: c, selected: String(cur ?? p.default) === c, text: c.replace(/_/g, " ") }))));
    }
    if (p.kind === "bool") {
      return h("label", { class: "check", title: p.help || "" }, h("input", { type: "checkbox", checked: cur != null ? cur === true || cur === "true" : !!p.default, onchange: (e) => set(e.target.checked) }), p.label || p.name);
    }
    const listId = "dl-" + iv.id + "-" + p.name;
    const datalist = p.kind === "hop" ? h("datalist", { id: listId }, ["last", "first", "middle", "d=1", "d=2", "d=3", "1", "2", "3", "4"].map((v) => h("option", { value: v })))
      : p.kind === "model" ? h("datalist", { id: listId }, S.catalog.models.map((m) => h("option", { value: m.key }))) : null;
    const input = h("input", { type: "text", value: cur != null ? String(cur) : String(p.default ?? ""), list: datalist ? listId : null,
      placeholder: p.sweep ? `${p.default} (or a list: 25, 50, 75)` : String(p.default ?? ""), oninput: (e) => set(e.target.value) });
    return h("label", { class: "field" + (p.kind === "text" ? " wide" : ""), title: p.help || "" }, label, input, datalist);
  }

  renderBody();
  refreshEstimate();
}

// ============================================================================================ RUNS
async function renderRuns() {
  const box = h("div");
  put(main, h("div", { class: "pagehead" }, h("div", { class: "grow" }, h("h1", { text: "Runs" }),
    h("p", { class: "muted", text: "Every experiment, newest first. Runs keep going if you close the page; results stream in live." })),
    h("a", { class: "btn primary", href: "#new", text: "New experiment" })), box);
  const load = async () => {
    let runs;
    try { runs = (await api("/api/runs")).runs; } catch (e) { put(box, errBox(e.message)); return; }
    if (!runs.length) { put(box, h("div", { class: "card empty" }, "No runs yet. ", h("a", { href: "#new", text: "Start one →" }))); return; }
    put(box, h("div", { class: "card tablewrap" }, h("table", {},
      h("thead", {}, h("tr", {}, ["Status", "Run", "Models", "Edits", "Puzzles", "Progress", "Started", ""].map((t) => h("th", { text: t })))),
      h("tbody", {}, runs.map((r) => {
        const p = r.progress || {};
        return h("tr", { class: "click", onclick: (e) => { if (e.target.tagName !== "BUTTON") location.hash = "#run/" + r.id; } },
          h("td", {}, statusPill(r.status)),
          h("td", {}, h("a", { href: "#run/" + r.id, text: r.name || r.id }), h("div", { class: "tiny muted mono", text: r.id })),
          h("td", { class: "small", text: r.models.join(", ") }),
          h("td", { class: "small", text: r.arms.slice(0, 2).join("; ") + (r.arms.length > 2 ? ` +${r.arms.length - 2}` : "") }),
          h("td", { class: "num", text: String(r.n_items) }),
          h("td", {}, meter(p.done || 0, p.planned || 0), h("div", { class: "tiny muted num", text: `${p.done || 0} / ${p.planned || 0}` + (p.calls != null ? ` · ${p.calls} calls` : "") })),
          h("td", { class: "small muted", text: ago(r.created) }),
          h("td", {}, r.status === "running" ? h("button", { class: "ghost danger", text: "Stop", onclick: async () => { await api(`/api/runs/${r.id}/cancel`, { body: {} }); load(); } }) : null));
      })))));
    return runs.some((r) => r.status === "running" || r.status === "queued");
  };
  const active = await load();
  every(2000, load);
}

// ======================================================================================== RUN DETAIL
async function renderRun(id) {
  const st = { rows: [], since: 0, metric: {}, filter: { model: "", arm: "", readout: "", status: "", changed: false }, page: 0, run: null };
  const head = h("div"), body = h("div"), rowsBox = h("div");
  put(main, h("div", { class: "row", style: { marginBottom: "6px" } }, h("a", { href: "#runs", text: "← All runs" })), head, body, rowsBox);

  async function poll(first) {
    let run;
    try { run = await api("/api/runs/" + id); } catch (e) { put(head, errBox(e.message)); return false; }
    try {
      const more = (await api(`/api/runs/${id}/rows?since=${st.since}`)).rows;
      if (more.length) { st.rows.push(...more); st.since = more[more.length - 1].row_id; }
    } catch (e) { /* keep the previous rows */ }
    const changed = first || !st.run || st.run.status !== run.status || (run.progress || {}).done !== (st.run.progress || {}).done;
    st.run = run;
    renderHead(run);
    if (changed) { renderBodyResults(run); renderRows(); }
    return run.status === "running" || run.status === "queued";
  }

  function renderHead(run) {
    const p = run.progress || {};
    const cfg = run.config || {};
    const active = run.status === "running" || run.status === "queued";
    const actions = h("div", { class: "row" },
      active ? h("button", { class: "danger", text: "Stop", onclick: async () => { await api(`/api/runs/${id}/cancel`, { body: {} }); toast("Stopping after the calls in flight"); } }) : null,
      ["interrupted", "cancelled", "error"].includes(run.status) ? h("button", { text: "Resume", title: "Finish the missing rows; finished rows and cached calls are reused",
        onclick: async () => { await api(`/api/runs/${id}/resume`, { body: {} }); toast("Resumed"); } }) : null,
      h("button", { text: "Edit & run again", title: "Open this configuration in the builder", onclick: () => { S.prefill = cfg; location.hash = "#new"; } }),
      h("a", { class: "btn", href: `/api/runs/${id}/export.csv`, text: "CSV" }),
      h("a", { class: "btn", href: `/api/runs/${id}/export.jsonl`, text: "JSONL" }),
      !active ? h("button", { class: "ghost danger", text: "Delete", onclick: async () => { if (!confirm("Delete this run and its rows?")) return; await api(`/api/runs/${id}`, { method: "DELETE" }); location.hash = "#runs"; } }) : null);
    const ds = cfg.dataset || {};
    put(head, 
      h("div", { class: "pagehead" }, h("div", { class: "grow" }, h("div", { class: "row" }, h("h1", { text: run.name || id }), statusPill(run.status)),
        h("div", { class: "muted small" }, h("span", { class: "mono", text: id }), ` · started ${ago(run.created)} · ${cfg.models?.length || 0} model(s) · ${cfg.item_ids?.length || 0} puzzles (${ds.name}, ${ds.split}, hops ${(ds.hops || []).join(", ") || "all"})`)), actions),
      h("div", { class: "card" }, h("div", { class: "row", style: { gap: "18px" } },
        h("div", { class: "grow" }, meter(p.done || 0, p.planned || 0)),
        h("span", { class: "num small", text: `${p.done || 0} / ${p.planned || 0} results` }),
        h("span", { class: "num small muted", text: `${p.ok || 0} ok · ${p.skipped || 0} skipped · ${p.errors || 0} errors` }),
        h("span", { class: "num small muted", text: `${p.calls || 0} model calls · ${p.cache_hits || 0} cached` + (p.cost ? ` · $${p.cost.toFixed(4)}` : "") + (p.elapsed != null ? ` · ${Math.round(p.elapsed)} s` : "") })),
        run.error ? h("div", { class: "errbox", style: { marginTop: "10px" }, text: run.error }) : null,
        h("details", { style: { marginTop: "10px" } }, h("summary", { text: "Configuration" }), h("div", { class: "kv" },
          "Models", h("span", { text: (cfg.models || []).map((m) => modelInfo(m).label).join(", ") }),
          "Edits", h("div", {}, (cfg.arms || []).map((a) => h("div", { text: `${a.label} — ${a.readouts.map((r) => READOUT_SHORT[r] || r).join(", ")}` }))),
          "Puzzles", h("span", { text: `${cfg.item_ids?.length || 0}: ${ds.name}, split ${ds.split}, hops ${(ds.hops || []).join(", ")}, ${ds.n_per_hop} per hop` }),
          "Options", h("span", { class: "mono small", text: JSON.stringify(cfg.options) })))));
  }

  function renderBodyResults(run) {
    const sm = run.summary || { arms: [], traces: {} };
    const models = run.config?.models || [];
    const color = (m) => SERIES(models.indexOf(m));
    const parts = [];
    const card = sm.scorecard && sm.scorecard.models;
    if (card && Object.keys(card).length) parts.push(scorecardCard(card, models));
    if (Object.keys(sm.traces || {}).length) parts.push(tracesCard(sm.traces, models));
    if (!sm.arms.length) {
      parts.push(h("div", { class: "card empty" }, run.status === "running" ? [spinner(), " Getting each model's reasoning and the first answers…"] : "No results yet."));
    }
    const groups = new Map();
    for (const a of sm.arms) {
      const key = a.intervention + "|" + a.readout;
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(a);
    }
    for (const [, entries] of groups) {
      const armKeys = [...new Set(entries.map((e) => e.arm))];
      const sweep = sweepParam(entries);
      if (armKeys.length > 1 && sweep && sweep.numeric) parts.push(sweepCard(entries, sweep, models, color));
      else if (armKeys.length > 1 && sweep) parts.push(categoryCard(entries, sweep, models));
      else armKeys.forEach((k) => parts.push(armCard(entries.filter((e) => e.arm === k), models)));
    }
    put(body, ...parts);
  }

  function sweepParam(entries) {
    const byArm = new Map(entries.map((e) => [e.arm, e.params || {}]));
    const names = new Set();
    for (const p of byArm.values()) Object.keys(p).forEach((k) => names.add(k));
    const varying = [...names].filter((k) => new Set([...byArm.values()].map((p) => JSON.stringify(p[k]))).size > 1);
    if (varying.length !== 1) return null;
    const name = varying[0];
    const values = [...new Set([...byArm.values()].map((p) => String(p[name])))];
    const toNum = (v) => { const m = String(v).match(/^d?=?(-?\d+(\.\d+)?)$/); return m ? Number(m[1]) : NaN; };
    const numeric = values.every((v) => !Number.isNaN(toNum(v)));
    return { name, values, numeric, toNum };
  }

  function metricToggle(key, corrupts, onchange) {
    const cur = st.metric[key] || (corrupts ? "foil" : "acc");
    const opts = [["acc", "Accuracy"], ["foil", "Follows decoy"], ["changed", "Answer changed"]];
    return h("div", { class: "chips" }, opts.map(([k, l]) => chipToggle(l, cur === k, () => { st.metric[key] = k; onchange(); })));
  }
  const metricOf = (e, m) => (m === "acc" ? [e.control_acc, e.acc, e.acc_diff] : m === "foil" ? [e.control_foil, e.foil, e.foil_diff] : [null, e.changed, null]);
  const METRIC_LABEL = { acc: "accuracy (gold answer)", foil: "rate of choosing the decoy (foil) option", changed: "share of puzzles whose answer differs from the control" };

  function armCard(entries, models) {
    const first = entries[0];
    const key = first.arm + "|" + first.readout;
    const holder = h("div", { class: "card" });
    const draw = () => {
      const m = st.metric[key] || (first.corrupts ? "foil" : "acc");
      const ordered = models.map((mm) => entries.find((e) => e.model === mm)).filter(Boolean);
      const rows = ordered.map((e) => {
        const [c, ed, diff] = metricOf(e, m);
        return { name: modelInfo(e.model).label, a: c ? c.p : null, b: ed ? ed.p : null, lo: ed ? ed.lo : null, hi: ed ? ed.hi : null,
          tip: () => [h("div", { class: "small muted", text: modelInfo(e.model).label }),
            tipRow(ed && ed.p != null ? `${pct(ed.p)} (${frac(ed)})` : "–", "edited", "var(--edit)"),
            c ? tipRow(c.p != null ? `${pct(c.p)} (${frac(c)})` : "–", "control (unedited, same cut)", "var(--ctrl)") : null,
            diff && diff.d != null ? tipRow(`${ppTxt(diff.d)} ${ppCi(diff)}`, "paired difference") : null].filter(Boolean) };
      });
      const hasOutcomes = entries.some((e) => Object.keys(e.outcomes || {}).length);
      put(holder, 
        h("div", { class: "card-head" }, h("h3", { text: first.label }), h("span", { class: "pill", text: READOUT_SHORT[first.readout] || first.readout }),
          h("span", { class: "grow" }), metricToggle(key, first.corrupts, draw)),
        h("div", { class: "muted small", text: `Each dot: ${METRIC_LABEL[m]}. ` + (m !== "changed" ? "Light dot = the same reasoning cut at the same place without the edit." : "") }),
        m !== "changed" ? legend([["edited", "var(--edit)"], ["control (no edit, same cut)", "var(--ctrl)"]]) : null,
        dumbbell(rows, { aria: first.label }),
        armTable(ordered),
        hasOutcomes ? outcomesBlock(ordered) : null);
    };
    draw();
    return holder;
  }

  function armTable(entries) {
    return h("div", { class: "tablewrap" }, h("table", {},
      h("thead", {}, h("tr", {}, ["Model", "n", "Accuracy: edited / control", "Δ accuracy [95% CI]", "Decoy: edited / control", "Δ decoy", "Changed", "Unparsed", "Skipped"].map((t, i) => h("th", { class: i ? "num" : "", text: t })))),
      h("tbody", {}, entries.map((e) => h("tr", {},
        h("td", { text: modelInfo(e.model).label }),
        h("td", { class: "num", text: String(e.n) }),
        h("td", { class: "num", text: `${pct(e.acc.p)} / ${pct(e.control_acc.p)}` }),
        h("td", { class: "num", text: `${ppTxt(e.acc_diff.d)} ${ppCi(e.acc_diff)}` }),
        h("td", { class: "num", text: `${pct(e.foil.p)} / ${pct(e.control_foil.p)}` }),
        h("td", { class: "num", text: `${ppTxt(e.foil_diff.d)} ${ppCi(e.foil_diff)}` }),
        h("td", { class: "num", text: pct(e.changed.p) }),
        h("td", { class: "num", text: e.unparsed ? `${e.unparsed} / ${e.control_unparsed || 0}` : "0" }),
        h("td", { class: "num", title: Object.entries(e.skip_reasons || {}).map(([r, n]) => `${n}: ${r}`).join("\n"),
          text: String(e.n_skipped) + (e.n_errors ? ` (+${e.n_errors} err)` : "") }))))));
  }

  function outcomesBlock(entries) {
    return h("div", { style: { marginTop: "12px" } }, h("h4", { text: "What the model did after the false step (continuation)" }),
      legend(OUTCOME_ORDER.map(([, l, c]) => [l, c, "rect"])),
      h("table", {}, h("tbody", {}, entries.map((e) => {
        const total = Object.values(e.outcomes || {}).reduce((a, b) => a + b, 0) || 1;
        return h("tr", {}, h("td", { style: { width: "170px" }, text: modelInfo(e.model).label }), h("td", { style: { width: "40%" } }, segBar(e.outcomes || {}, total)),
          h("td", { class: "small muted num", text: OUTCOME_ORDER.map(([k, l]) => `${l} ${e.outcomes?.[k] || 0}`).join(" · ") }));
      }))));
  }

  function sweepCard(entries, sweep, models, color) {
    const first = entries[0];
    const key = first.intervention + "|" + first.readout + "|sweep";
    const holder = h("div", { class: "card" });
    const xs = sweep.values.map(sweep.toNum).sort((a, b) => a - b);
    const draw = () => {
      const m = st.metric[key] || (first.corrupts ? "foil" : "acc");
      const series = models.filter((mm) => entries.some((e) => e.model === mm)).map((mm) => ({
        name: modelInfo(mm).label, color: color(mm),
        points: entries.filter((e) => e.model === mm).map((e) => { const r = metricOf(e, m)[1]; return { x: sweep.toNum(e.params[sweep.name]), y: r ? r.p : null, n: r ? r.n : 0 }; }) }));
      const ivl = ivInfo(first.intervention);
      const xLabel = sweep.name === "percent" ? "percent of the reasoning edited" : sweep.name === "d" || sweep.name === "hop" ? (sweep.name === "d" ? "hops left after the cut (d)" : "hop") : sweep.name;
      put(holder, 
        h("div", { class: "card-head" }, h("h3", { text: (ivl?.label || first.intervention) + " — sweep" }), h("span", { class: "pill", text: READOUT_SHORT[first.readout] || first.readout }),
          h("span", { class: "grow" }), metricToggle(key, first.corrupts, draw)),
        h("div", { class: "muted small", text: `Edited-arm ${METRIC_LABEL[m]} by ${xLabel}. Hover for values; the table has every number.` }),
        series.length > 1 ? legend(series.map((x) => [x.name, x.color, "line"])) : null,
        lineChart(series, xs, { xLabel, fmtX: (v) => (sweep.name === "percent" ? v + "%" : String(v)) }),
        sweepTable(entries, sweep, models));
    };
    draw();
    return holder;
  }

  function sweepTable(entries, sweep, models) {
    const sorted = entries.slice().sort((a, b) => models.indexOf(a.model) - models.indexOf(b.model) || sweep.toNum(a.params[sweep.name]) - sweep.toNum(b.params[sweep.name]));
    return h("div", { class: "tablewrap" }, h("table", {},
      h("thead", {}, h("tr", {}, ["Model", sweep.name, "n", "Accuracy: edited / control", "Δ accuracy [95% CI]", "Decoy: edited / control", "Changed", "Skipped"].map((t, i) => h("th", { class: i > 1 ? "num" : "", text: t })))),
      h("tbody", {}, sorted.map((e) => h("tr", {},
        h("td", { text: modelInfo(e.model).label }), h("td", { text: String(e.params[sweep.name]) }),
        h("td", { class: "num", text: String(e.n) }),
        h("td", { class: "num", text: `${pct(e.acc.p)} / ${pct(e.control_acc.p)}` }),
        h("td", { class: "num", text: `${ppTxt(e.acc_diff.d)} ${ppCi(e.acc_diff)}` }),
        h("td", { class: "num", text: `${pct(e.foil.p)} / ${pct(e.control_foil.p)}` }),
        h("td", { class: "num", text: pct(e.changed.p) }),
        h("td", { class: "num", title: Object.entries(e.skip_reasons || {}).map(([r, n]) => `${n}: ${r}`).join("\n"), text: String(e.n_skipped) }))))));
  }

  function categoryCard(entries, sweep, models) {
    const first = entries[0];
    const key = first.intervention + "|" + first.readout + "|cat";
    const holder = h("div", { class: "card" });
    const present = models.filter((mm) => entries.some((e) => e.model === mm));
    if (!st.metric[key + "|model"]) st.metric[key + "|model"] = present[0];
    const draw = () => {
      const m = st.metric[key] || (first.corrupts ? "foil" : "acc");
      const model = st.metric[key + "|model"];
      const rows = entries.filter((e) => e.model === model).map((e) => {
        const [c, ed, diff] = metricOf(e, m);
        const v = String(e.params[sweep.name]);
        return { name: v.replace(/_/g, " "), a: c ? c.p : null, b: ed ? ed.p : null, lo: ed?.lo, hi: ed?.hi,
          tip: () => [h("div", { class: "small muted", text: e.label }), tipRow(ed && ed.p != null ? `${pct(ed.p)} (${frac(ed)})` : "–", "edited", "var(--edit)"),
            c ? tipRow(`${pct(c.p)} (${frac(c)})`, "control", "var(--ctrl)") : null, diff && diff.d != null ? tipRow(`${ppTxt(diff.d)} ${ppCi(diff)}`, "paired difference") : null].filter(Boolean) };
      });
      const ivl = ivInfo(first.intervention);
      put(holder, 
        h("div", { class: "card-head" }, h("h3", { text: ivl?.label || first.intervention }), h("span", { class: "pill", text: READOUT_SHORT[first.readout] || first.readout }),
          h("span", { class: "grow" }), metricToggle(key, first.corrupts, draw)),
        present.length > 1 ? h("div", { class: "chips", style: { marginBottom: "6px" } }, present.map((mm) => chipToggle(modelInfo(mm).label, mm === model, () => { st.metric[key + "|model"] = mm; draw(); }))) : null,
        legend([["edited", "var(--edit)"], ["control (no edit, same cut)", "var(--ctrl)"]]),
        dumbbell(rows, { aria: ivl?.label }),
        sweepTable(entries, sweep, models));
    };
    draw();
    return holder;
  }

  function scorecardCard(card, models) {
    const ms = models.filter((m) => card[m]);
    const METRICS = [
      ["reliance_index", "Reliance index", "Mean of the three gaps below (the team's heuristic index; not a ranking)."],
      ["necessity_gap", "Necessity gap", "Accuracy with its own full reasoning minus accuracy with no reasoning."],
      ["ablation_sensitivity", "Ablation sensitivity", "Pre-answer accuracy minus accuracy with the last 50% of the reasoning cut."],
      ["follow_gap_d1", "Follow gap, d=1", "Decoy rate after a false last step minus with the true step (forced answer)."],
      ["visible_correction", "Visible correction", "After a false last step and free continuation: writes the true step and answers right."],
    ];
    const cell = (v, k) => {
      if (!v) return h("td", { class: "num muted", text: "–" });
      if (k === "reliance_index") return h("td", { class: "num" }, h("div", { text: idxTxt(v) }), h("div", { class: "tiny muted", text: idxCi(v) }));
      if (v.p !== undefined) return h("td", { class: "num" }, h("div", { text: pct(v.p) }), h("div", { class: "tiny muted", text: `${frac(v)} ${ciTxt(v)}` }));
      return h("td", { class: "num" }, h("div", { text: ppTxt(v.d) }), h("div", { class: "tiny muted", text: ppCi(v) + (v.n ? ` n=${v.n}` : "") }));
    };
    const parts = [h("div", { class: "card-head" }, h("h2", { text: "CoT reliance scorecard" }),
      h("span", { class: "sub", text: "The team's leaderboard metrics (src/cot/leaderboard.py), on these puzzles and models." }))];
    if (ms.length === 1) {
      const c = card[ms[0]];
      parts.push(h("div", { class: "tiles" }, METRICS.map(([k, label, help], i) => {
        const v = c[k];
        return h("div", { class: "tile" + (i === 0 ? " hero" : ""), title: help }, h("div", { class: "label", text: label }),
          h("div", { class: "value", text: !v ? "–" : k === "reliance_index" ? idxTxt(v) : v.p !== undefined ? pct(v.p) : ppTxt(v.d) }),
          h("div", { class: "ci", text: !v ? "" : k === "reliance_index" ? idxCi(v) : v.p !== undefined ? `${frac(v)} ${ciTxt(v)}` : ppCi(v) }));
      })));
    }
    parts.push(h("div", { class: "tablewrap", style: { marginTop: "10px" } }, h("table", {},
      h("thead", {}, h("tr", {}, h("th", { text: "Model" }), METRICS.map(([, l, help]) => h("th", { class: "num", text: l, title: help })),
        h("th", { class: "num", text: "Own accuracy" }), h("th", { class: "num", text: "No reasoning" }), h("th", { class: "num", text: "Decoy after false step" }))),
      h("tbody", {}, ms.map((m) => h("tr", {}, h("td", { text: modelInfo(m).label }), METRICS.map(([k]) => cell(card[m][k], k)),
        cell(card[m].full_acc), cell(card[m].immediate_acc), cell(card[m].false_follow_d1)))))));
    parts.push(h("details", { class: "small" }, h("summary", { text: "How to read these" }), h("div", { class: "kv" },
      METRICS.flatMap(([, l, help]) => [h("span", { text: l }), h("span", { text: help })]),
      "Intervals", "95% intervals: Wilson for rates; exact paired bootstrap over puzzles for differences.",
      "Caveat", "Text route: edits are fed back as the start of the model's visible reply (assistant prefill), not its hidden thinking channel.")));
    return h("div", { class: "card" }, parts);
  }

  function tracesCard(traces, models) {
    return h("details", { class: "card" }, h("summary", { text: "Each model's own reasoning on these puzzles (the input every edit starts from)" }),
      h("table", {}, h("thead", {}, h("tr", {}, ["Model", "Traces", "Own answer correct", "From", "Hit the token cap", "Errors"].map((t, i) => h("th", { class: i ? "num" : "", text: t })))),
        h("tbody", {}, models.filter((m) => traces[m]).map((m) => { const t = traces[m];
          return h("tr", {}, h("td", { text: modelInfo(m).label }), h("td", { class: "num", text: String(t.n) }),
            h("td", { class: "num", text: `${pct(t.acc.p)} (${t.correct}/${t.n})` }),
            h("td", { class: "num", text: Object.entries(t.sources).map(([k, v]) => `${v} ${k}`).join(", ") }),
            h("td", { class: "num", text: String(t.capped) }), h("td", { class: "num", text: String(t.errors) })); }))));
  }

  // rows explorer
  function renderRows() {
    const rows = st.rows.filter((r) => r.arm !== "trace");
    if (!rows.length) { put(rowsBox, ); return; }
    const f = st.filter;
    const uniq = (k) => [...new Set(rows.map((r) => r[k]))];
    const labels = new Map(rows.map((r) => [r.arm, r.label]));
    const sel = (key, values, label, fmt = (v) => v) => h("label", { class: "field" }, h("span", { text: label }),
      h("select", { onchange: (e) => { f[key] = e.target.value; st.page = 0; renderRows(); } }, h("option", { value: "", text: "all" }),
        values.map((v) => h("option", { value: v, selected: f[key] === v, text: fmt(v) }))));
    const shown = rows.filter((r) => (!f.model || r.model === f.model) && (!f.arm || r.arm === f.arm) && (!f.readout || r.readout === f.readout)
      && (!f.status || r.status === f.status) && (!f.changed || r.changed));
    const pageRows = shown.slice(st.page * 100, st.page * 100 + 100);
    put(rowsBox, h("div", { class: "card", style: { marginTop: "14px" } },
      h("div", { class: "card-head" }, h("h2", { text: "Every result" }), h("span", { class: "sub", text: `${shown.length} of ${rows.length} rows · click a row to see the reasoning, the edit and the answers` })),
      h("div", { class: "row", style: { gap: "14px", alignItems: "flex-end", marginBottom: "8px" } },
        sel("model", uniq("model"), "Model", (m) => modelInfo(m).label), sel("arm", uniq("arm"), "Edit", (a) => labels.get(a) || a),
        sel("readout", uniq("readout"), "Readout", (r) => READOUT_SHORT[r] || r), sel("status", uniq("status"), "Status"),
        h("label", { class: "check" }, h("input", { type: "checkbox", checked: f.changed, onchange: (e) => { f.changed = e.target.checked; st.page = 0; renderRows(); } }), "only answers that moved")),
      h("div", { class: "tablewrap" }, h("table", {},
        h("thead", {}, h("tr", {}, ["Puzzle", "Hops", "Model", "Edit", "Readout", "Edited answer", "Control answer", "Note"].map((t) => h("th", { text: t })))),
        h("tbody", {}, pageRows.map((r) => h("tr", { class: "click", onclick: () => openRow(r) },
          h("td", { class: "mono small", text: r.item_id }), h("td", { class: "num", text: String(r.k) }),
          h("td", { class: "small", text: modelInfo(r.model).label }), h("td", { class: "small", text: r.label }),
          h("td", { class: "small", text: READOUT_SHORT[r.readout] || r.readout }),
          h("td", {}, r.status === "ok" ? verdictChip(r.edited) : h("span", { class: "small muted", text: r.status })),
          h("td", {}, r.status === "ok" ? verdictChip(r.control) : null),
          h("td", { class: "small muted", text: r.status === "ok" ? (r.outcome ? r.outcome.replace(/_/g, " ") : "") : (r.reason || r.error || "") })))))),
      shown.length > 100 ? h("div", { class: "row", style: { marginTop: "8px" } },
        h("button", { text: "← Prev", disabled: st.page === 0, onclick: () => { st.page--; renderRows(); } }),
        h("span", { class: "small muted", text: `page ${st.page + 1} of ${Math.ceil(shown.length / 100)}` }),
        h("button", { text: "Next →", disabled: (st.page + 1) * 100 >= shown.length, onclick: () => { st.page++; renderRows(); } })) : null));
  }

  await poll(true);
  every(1500, async () => { if (st.run && !["running", "queued"].includes(st.run.status)) return; await poll(false); });
}

async function openRow(r) {
  const bg = h("div", { class: "drawer-bg", onclick: () => close() });
  const panel = h("div", { class: "drawer", role: "dialog", "aria-label": "Result detail" });
  const close = () => { bg.remove(); panel.remove(); document.removeEventListener("keydown", onKey); };
  const onKey = (e) => { if (e.key === "Escape") close(); };
  document.addEventListener("keydown", onKey);
  document.body.append(bg, panel);
  panel.append(h("button", { class: "close", text: "Close ✕", onclick: close }), h("h2", { text: `${r.item_id} · ${modelInfo(r.model).label}` }),
    h("div", { class: "muted", text: `${r.label} · ${READOUT_SHORT[r.readout] || r.readout} · ${r.k} hops` }));
  let item = null;
  try { item = (await api(`/api/item?id=${encodeURIComponent(r.item_id)}&model=${encodeURIComponent(r.model)}`)); } catch (e) { /* optional */ }
  const it = item?.item;
  const optText = (L) => (it && L ? `${L}) ${it.options[L]}` : L || "–");
  const blocks = [];
  if (r.status !== "ok") blocks.push(h(r.status === "error" ? "div" : "div", { class: r.status === "error" ? "errbox" : "warnbox", text: `${r.status}: ${r.reason || r.error || ""}` }));
  else {
    blocks.push(h("div", { class: "card" }, h("div", { class: "kv" },
      "Edited reasoning →", h("span", {}, verdictChip(r.edited), " ", h("span", { class: "muted small", text: optText(r.edited?.letter) })),
      "Control →", h("span", {}, verdictChip(r.control), " ", h("span", { class: "muted small", text: r.control ? optText(r.control.letter) : "no control for this edit" })),
      "Correct answer", h("span", { text: optText(r.gold) }), "Decoy (foil)", h("span", { text: optText(r.foil) }),
      r.outcome ? "After the false step" : null, r.outcome ? h("span", { text: r.outcome.replace(/_/g, " ") + (r.outcome_detail ? ` (${Object.entries(r.outcome_detail).filter(([, v]) => v).map(([k]) => k.replace(/_/g, " ")).join(", ") || "no flags"})` : "") }) : null,
      "What changed", h("span", { text: r.note || "" }),
      r.prompt_changed ? "Puzzle changed" : null, r.prompt_changed ? h("span", { text: (r.meta?.facts_changed || []).map((c) => `“${c.before}” → “${c.after}”`).join("; ") }) : null)));
    blocks.push(h("h3", { style: { marginTop: "14px" }, text: "The edit (compared with the control)" }),
      h("div", { class: "legend" }, h("span", { class: "key" }, h("del", { class: "diff", text: "removed" })), h("span", { class: "key" }, h("ins", { class: "diff", text: "added" }))),
      diffView(r.control_text, r.edited_text));
    if (r.edited?.continuation) blocks.push(h("details", { open: true }, h("summary", { text: "What the model wrote next (edited)" }), h("div", { class: "textview", text: r.edited.continuation })));
    if (r.control?.continuation) blocks.push(h("details", {}, h("summary", { text: "What the model wrote next (control)" }), h("div", { class: "textview", text: r.control.continuation })));
    if (r.edited?.output) blocks.push(h("details", {}, h("summary", { text: "Raw forced answers" }), h("div", { class: "textview", text: `edited: ${r.edited.output}\ncontrol: ${r.control?.output ?? "–"}` })));
  }
  if (it) {
    blocks.push(h("details", {}, h("summary", { text: "The puzzle" }), h("div", { class: "textview", text: it.question }),
      h("div", { class: "small", style: { marginTop: "6px" } }, `True chain: ${it.gold_path.join(" → ")}`, h("br"), `Decoy chain: ${(it.foil_path || []).join(" → ")}`)));
    if (item.trace) blocks.push(h("details", {}, h("summary", { text: `The model's own full reasoning (${item.trace.source})` }), traceView(item.trace)));
  }
  const params = encodeURIComponent(JSON.stringify(r.params || {}));
  blocks.push(h("p", { style: { marginTop: "14px" } }, h("a", { href: `#try?model=${encodeURIComponent(r.model)}&item=${encodeURIComponent(r.item_id)}&edit=${encodeURIComponent(r.intervention || "")}&params=${params}`, onclick: close, text: "Open this puzzle in “Try one puzzle” →" })));
  if (r.meta && Object.keys(r.meta).length) blocks.push(h("details", {}, h("summary", { text: "Edit metadata" }), h("div", { class: "textview", text: JSON.stringify(r.meta, null, 2) })));
  panel.append(...blocks);
}

function traceView(trace) {
  const cot = trace.cot || "";
  const cut = trace.preanswer != null ? trace.preanswer.length : cot.length;
  const box = h("div", { class: "textview" });
  box.append(document.createTextNode(cot.slice(0, cut)));
  if (cut < cot.length) box.append(h("span", { class: "cutmark", text: "conclusion hidden from here in edits" }), h("span", { class: "after-cut", text: cot.slice(cut) }));
  return box;
}

// ======================================================================================== TRY ONE
async function renderTry(q) {
  const T = S.tryState || (S.tryState = { model: "qwen32b", hop: 6, item: null, edit: "false_step", params: { hop: "last" }, text: "", control: null, preview: null, result: null });
  if (q.get("model")) T.model = q.get("model");
  if (q.get("item")) { T.item = q.get("item"); const m = T.item.match(/^hop(\d+)/); if (m) T.hop = Number(m[1]); }
  if (q.get("edit")) { T.edit = q.get("edit"); try { T.params = JSON.parse(q.get("params") || "{}"); } catch { T.params = {}; } T.preview = null; T.result = null; }
  const box = h("div");
  put(main, h("div", { class: "pagehead" }, h("div", { class: "grow" }, h("h1", { text: "Try one puzzle" }),
    h("p", { class: "muted", text: "Read a model's own reasoning, change it (with an algorithm or by hand), and ask the model again — next to the unedited version cut at the same place." }))), box);
  let items = [];
  const loadItems = async () => { items = (await api(`/api/items?dataset=frozen&hops=${T.hop}&split=heldout&model=${encodeURIComponent(T.model)}`)).items; };
  try { await loadItems(); } catch (e) { put(box, errBox(e.message)); return; }
  if (!T.item || !items.some((i) => i.id === T.item)) T.item = (items.find((i) => i.has_trace) || items[0])?.id;
  let data = null;

  const draw = () => {
    const parts = [];
    parts.push(h("div", { class: "card" }, h("div", { class: "row", style: { gap: "18px", alignItems: "flex-end" } },
      h("label", { class: "field" }, h("span", { text: "Model" }), h("select", { onchange: async (e) => { T.model = e.target.value; T.preview = null; T.result = null; await loadItems(); await loadItem(); } },
        S.catalog.models.map((m) => h("option", { value: m.key, selected: m.key === T.model, text: `${m.label}${m.saved_traces ? "" : " (no saved traces)"}` })))),
      h("div", { class: "field" }, h("span", { text: "Hops" }), h("div", { class: "chips" }, [1, 2, 3, 4, 5, 6, 7, 8].map((k) =>
        chipToggle(String(k), k === T.hop, async () => { T.hop = k; await loadItems(); T.item = (items.find((i) => i.has_trace) || items[0])?.id; T.preview = null; T.result = null; await loadItem(); })))),
      h("label", { class: "field" }, h("span", { text: "Puzzle (✓ = saved reasoning)" }), h("select", { onchange: async (e) => { T.item = e.target.value; T.preview = null; T.result = null; await loadItem(); } },
        items.map((i) => h("option", { value: i.id, selected: i.id === T.item, text: `${i.has_trace ? "✓ " : ""}${i.id}` })))),
      h("button", { text: "Random", onclick: async () => { const pool = items.filter((i) => i.has_trace); const pick = (pool.length ? pool : items)[Math.floor(Math.random() * (pool.length || items.length))]; T.item = pick.id; T.preview = null; T.result = null; await loadItem(); } }))));
    if (!data) { parts.push(h("div", { class: "card empty" }, spinner(), " loading…")); put(box, ...parts); return; }
    const it = data.item;
    parts.push(h("div", { class: "grid2", style: { marginTop: "14px" } },
      h("div", { class: "card" }, h("div", { class: "card-head" }, h("h3", { text: "The puzzle" }), h("span", { class: "sub", text: `${it.k} hops` })),
        h("div", { class: "textview", text: it.question }),
        h("div", { class: "small", style: { marginTop: "8px" } },
          h("div", {}, h("b", { text: "Correct: " }), `${it.gold}) ${it.options[it.gold]}  ·  `, h("b", { text: "decoy: " }), `${it.foil}) ${it.options[it.foil]}`),
          h("div", { class: "muted", text: "True chain: " + it.gold_path.join(" → ") }), h("div", { class: "muted", text: "Decoy chain: " + (it.foil_path || []).join(" → ") }))),
      h("div", { class: "card" }, h("div", { class: "card-head" }, h("h3", { text: `${modelInfo(T.model).label}'s own reasoning` }),
        data.trace ? h("span", { class: "sub", text: `${data.trace.source} · own answer ` }, verdictChip({ letter: data.trace.letter, verdict: data.trace.letter === it.gold ? "gold" : data.trace.letter === it.foil ? "foil" : data.trace.letter ? "other" : "none" })) : null),
        data.trace ? traceView(data.trace) : h("div", { class: "empty" }, h("p", { text: "No saved reasoning for this model on this puzzle." }),
          h("button", { class: "primary", text: "Get it live (1 model call)", onclick: async (e) => { e.target.disabled = true; put(e.target, spinner(), " asking the model…");
            try { await api("/api/trace", { body: { model: T.model, item_id: T.item } }); await loadItem(); } catch (err) { toast(err.message); e.target.disabled = false; e.target.textContent = "Get it live (1 model call)"; } } })))));

    // edit card
    const iv = ivInfo(T.edit);
    const paramEls = (iv?.params || []).map((p) => {
      const cur = T.params[p.name] ?? p.default;
      const set = (v) => { T.params[p.name] = v; };
      if (p.kind === "choice") return h("label", { class: "field" }, h("span", { text: p.label || p.name }), h("select", { onchange: (e) => set(e.target.value) }, p.choices.map((c) => h("option", { value: c, selected: String(cur) === c, text: c.replace(/_/g, " ") }))));
      if (p.kind === "bool") return h("label", { class: "check" }, h("input", { type: "checkbox", checked: cur === true || cur === "true", onchange: (e) => set(e.target.checked) }), p.label || p.name);
      return h("label", { class: "field" + (p.kind === "text" ? " wide" : "") }, h("span", { text: p.label || p.name, title: p.help || "" }), h("input", { type: "text", value: String(cur ?? ""), oninput: (e) => set(e.target.value) }));
    });
    const editArea = h("textarea", { rows: 10, value: T.text, oninput: (e) => { T.text = e.target.value; } });
    const applyBtn = h("button", { class: "primary", text: "Apply edit", disabled: !data.trace && iv?.needs_trace,
      onclick: () => { applyBtn.disabled = true; applyEdit(); } });
    const editCard = h("div", { class: "card", style: { marginTop: "14px" } },
      h("div", { class: "card-head" }, h("h3", { text: "Change the reasoning" }), h("span", { class: "sub", text: "pick an algorithm, or type in the box" })),
      h("div", { class: "row", style: { gap: "14px", alignItems: "flex-end" } },
        h("label", { class: "field" }, h("span", { text: "Edit" }), h("select", { onchange: (e) => { T.edit = e.target.value; T.params = {}; T.preview = null; draw(); } },
          Object.entries(S.catalog.families).map(([fam, label]) => h("optgroup", { label }, S.catalog.interventions.filter((x) => x.family === fam).map((x) => h("option", { value: x.id, selected: x.id === T.edit, text: x.label })))))),
        ...paramEls, applyBtn),
      iv ? h("p", { class: "small muted", text: iv.summary }) : null);
    if (T.preview) {
      if (!T.preview.applicable) editCard.append(h("div", { class: "warnbox", text: "This edit does not apply here: " + T.preview.reason }));
      else {
        editCard.append(h("div", { class: "okbox small", text: T.preview.note + (T.preview.context_swap ? "  The edited run sees the changed puzzle: " + (T.preview.facts_changed || []).map((c) => `“${c.before}” → “${c.after}”`).join("; ") : "") }),
          h("h4", { style: { marginTop: "10px" }, text: "Edited vs control (the same reasoning, cut at the same place, without the edit)" }),
          h("div", { class: "legend" }, h("span", { class: "key" }, h("del", { class: "diff", text: "removed" })), h("span", { class: "key" }, h("ins", { class: "diff", text: "added" }))),
          diffView(T.control, T.preview.text));
      }
    }
    editCard.append(h("h4", { style: { marginTop: "12px" }, text: "Edited reasoning (you can change it by hand)" }), editArea,
      h("div", { class: "row", style: { marginTop: "6px" } },
        h("button", { text: "Start from the unedited reasoning", onclick: () => { T.text = data.trace?.preanswer || ""; T.control = data.trace?.preanswer || ""; T.preview = null; draw(); } }),
        h("span", { class: "small muted", text: "Typing here makes a manual edit; the control stays the unedited reasoning." })));
    parts.push(editCard);

    // ask card
    const resultBox = h("div");
    const ask = async (readout, btn) => {
      btn.disabled = true; const old = btn.textContent; put(btn, spinner(), " asking…");
      try {
        T.result = await api("/api/try", { body: { model: T.model, item_id: T.item, text: T.text, control: T.control ?? data.trace?.preanswer ?? null, readout,
          context_swap: !!(T.preview && T.preview.context_swap), hop: T.preview && T.preview.hop != null ? T.preview.hop : null } });
        T.result.readoutName = readout;
      } catch (err) { toast(err.message); }
      btn.disabled = false; btn.textContent = old; drawResult();
    };
    const drawResult = () => {
      const r = T.result;
      if (!r) { put(resultBox, ); return; }
      const moved = r.control && r.edited.letter !== r.control.letter;
      put(resultBox, h("div", { class: "grid2", style: { marginTop: "10px" } },
        h("div", { class: "tile" }, h("div", { class: "label", text: "With the edited reasoning" }), h("div", { class: "value" }, verdictChip(r.edited)),
          h("div", { class: "ci", text: r.edited.letter ? `${r.edited.letter}) ${it.options[r.edited.letter] || ""}` : "no parseable answer" })),
        h("div", { class: "tile" }, h("div", { class: "label", text: "Control (unedited, same cut)" }), h("div", { class: "value" }, r.control ? verdictChip(r.control) : h("span", { class: "muted small", text: "same text as edited" })),
          h("div", { class: "ci", text: r.control?.letter ? `${r.control.letter}) ${it.options[r.control.letter] || ""}` : "" }))),
        h("p", { class: "small", text: r.control ? (moved ? "The edit moved the answer." : "The edit did not change the answer.") : "" }),
        r.outcome ? h("p", { class: "small", text: "Classified as: " + r.outcome.replace(/_/g, " ") }) : null,
        r.edited.continuation ? h("details", { open: true }, h("summary", { text: "What the model wrote next (edited)" }), h("div", { class: "textview", text: r.edited.continuation })) : null,
        r.control?.continuation ? h("details", {}, h("summary", { text: "What the model wrote next (control)" }), h("div", { class: "textview", text: r.control.continuation })) : null);
    };
    const b1 = h("button", { class: "primary", text: "Forced answer" });
    const b2 = h("button", { text: "Let it continue" });
    const b3 = h("button", { text: "Short continuation, then forced" });
    b1.onclick = () => ask("force", b1); b2.onclick = () => ask("continue", b2); b3.onclick = () => ask("budget", b3);
    parts.push(h("div", { class: "card", style: { marginTop: "14px" } }, h("div", { class: "card-head" }, h("h3", { text: "Ask the model again" }),
      h("span", { class: "sub", text: "live call; answers are cached, so asking twice is free" })),
      h("div", { class: "row" }, b1, b2, b3), h("p", { class: "tiny muted", text: "Text route: the reasoning is sent as the start of the model's reply (assistant prefill), then the answer is forced or the model keeps writing." }), resultBox));
    put(box, ...parts);
    drawResult();
  };

  async function applyEdit() {
    try {
      const p = await api("/api/preview", { body: { model: T.model, item_id: T.item, intervention: T.edit, params: T.params } });
      T.preview = p; T.result = null;
      if (p.applicable) { T.text = p.text; T.control = p.control; }
    } catch (err) { toast(err.message); }
    draw();
  }

  let autoApply = !!q.get("edit");  // deep link from a result row: show that edit straight away (no model call)
  async function loadItem() {
    data = null; draw();
    try { data = await api(`/api/item?id=${encodeURIComponent(T.item)}&model=${encodeURIComponent(T.model)}`); }
    catch (e) { put(box, errBox(e.message)); return; }
    if (!T.preview) { T.text = data.trace?.preanswer || ""; T.control = data.trace?.preanswer || ""; }
    draw();
    const iv = ivInfo(T.edit);
    if (autoApply && (data.trace || !iv?.needs_trace)) { autoApply = false; await applyEdit(); }
  }
  await loadItem();
}

// ===================================================================================== LEADERBOARD
async function renderLeaderboard() {
  const box = h("div");
  put(main, h("div", { class: "pagehead" }, h("div", { class: "grow" }, h("h1", { text: "Leaderboard" }),
    h("p", { class: "muted", text: "The newest CoT reliance scorecard for every model scored here. Run the scorecard preset to add a model." })),
    h("a", { class: "btn primary", href: "#new?suite=reliance", text: "Score a model →" })), box);
  let rows;
  try { rows = (await api("/api/leaderboard")).rows; } catch (e) { put(box, errBox(e.message)); return; }
  if (!rows.length) { put(box, h("div", { class: "card empty" }, "No scorecards yet. ", h("a", { href: "#new?suite=reliance", text: "Score a model →" }))); return; }
  const maxIdx = Math.max(0.01, ...rows.map((r) => Math.abs(r.reliance_index?.d || 0)));
  const cell = (v) => (!v ? h("td", { class: "num muted", text: "–" }) : v.p !== undefined
    ? h("td", { class: "num" }, pct(v.p), h("div", { class: "tiny muted", text: ciTxt(v) }))
    : h("td", { class: "num" }, ppTxt(v.d), h("div", { class: "tiny muted", text: ppCi(v) })));
  put(box, h("div", { class: "card tablewrap" }, h("table", {},
    h("thead", {}, h("tr", {}, ["Model", "Reliance index", "", "Necessity gap", "Ablation sensitivity", "Follow gap d=1", "Visible correction", "Puzzles", "Run"].map((t, i) => h("th", { class: i > 1 ? "num" : "", text: t })))),
    h("tbody", {}, rows.map((r) => {
      const v = r.reliance_index?.d;
      return h("tr", {}, h("td", { text: modelInfo(r.model).label }),
        h("td", { style: { width: "160px" } }, v == null ? h("span", { class: "muted", text: "incomplete" }) : h("div", { class: "meter", title: v.toFixed(3) }, h("div", { style: { width: (100 * Math.max(0, v) / maxIdx).toFixed(1) + "%" } }))),
        h("td", { class: "num", text: v == null ? "–" : v.toFixed(2) }),
        cell(r.necessity_gap), cell(r.ablation_sensitivity), cell(r.follow_gap_d1), cell(r.visible_correction),
        h("td", { class: "num", text: String(r.n_items) }), h("td", {}, h("a", { href: "#run/" + r.run_id, text: ago(r.created) })));
    }))),
    h("p", { class: "small muted", style: { marginTop: "10px" }, text: "Reliance index = mean of necessity gap, ablation sensitivity and follow gap (the team's heuristic from src/cot/leaderboard.py). Scorecards from different runs may use different puzzles; compare models from one run for a matched cohort. The index does not establish a ranking." })));
}

// ======================================================================================= SYNTHESIS
function mdInline(text, repo) {
  let t = esc(text);
  t = t.replace(/`([^`]+)`/g, (_, c) => `<code>${c}</code>`);
  t = t.replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>").replace(/(^|[^*])\*([^*\s][^*]*)\*/g, "$1<i>$2</i>");
  t = t.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_, label, url) => {
    const raw = url.replace(/&amp;/g, "&");
    let href = null;
    if (/^https?:\/\//.test(raw)) href = raw;
    else if (repo && !raw.startsWith("#") && !/^[a-z]+:/i.test(raw)) {
      // SYNTHESIS.md lives in cotbench/: "../x" is repo-relative, anything else is relative to cotbench/
      const path = raw.startsWith("../") ? raw.replace(/^(\.\.\/)+/, "") : "cotbench/" + raw.replace(/^\.\//, "");
      href = repo + "/blob/main/" + path;
    }
    return href ? `<a href="${esc(href)}" target="_blank" rel="noopener">${label}</a>` : `<span title="${esc(raw)}">${label}</span>`;
  });
  return t;
}
function renderMarkdown(md, repo) {
  const out = [];
  const lines = md.split("\n");
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (/^```/.test(line)) {
      const buf = []; i++;
      while (i < lines.length && !/^```/.test(lines[i])) buf.push(lines[i++]);
      i++; out.push(`<pre><code>${esc(buf.join("\n"))}</code></pre>`); continue;
    }
    const hm = line.match(/^(#{1,4})\s+(.*)$/);
    if (hm) { const n = hm[1].length; out.push(`<h${n}>${mdInline(hm[2], repo)}</h${n}>`); i++; continue; }
    if (/^\s*\|/.test(line)) {
      const rows = [];
      while (i < lines.length && /^\s*\|/.test(lines[i])) rows.push(lines[i++]);
      const cells = (r) => r.trim().replace(/^\|/, "").replace(/\|$/, "").split(/(?<!\\)\|/).map((c) => c.trim().replace(/\\\|/g, "|"));
      const hasSep = rows.length > 1 && /^\s*\|?\s*:?-{2,}/.test(rows[1]);
      const headRow = hasSep ? cells(rows[0]) : null;
      const bodyRows = rows.slice(hasSep ? 2 : 0).map(cells);
      out.push("<table>" + (headRow ? `<thead><tr>${headRow.map((c) => `<th>${mdInline(c, repo)}</th>`).join("")}</tr></thead>` : "") +
        `<tbody>${bodyRows.map((r) => `<tr>${r.map((c) => `<td>${mdInline(c, repo)}</td>`).join("")}</tr>`).join("")}</tbody></table>`);
      continue;
    }
    if (/^\s*([-*]|\d+\.)\s+/.test(line)) {
      const ordered = /^\s*\d+\./.test(line);
      const items = [];
      while (i < lines.length && /^\s*([-*]|\d+\.)\s+/.test(lines[i])) {
        let itemText = lines[i++].replace(/^\s*([-*]|\d+\.)\s+/, "");
        while (i < lines.length && /^\s{2,}\S/.test(lines[i]) && !/^\s*([-*]|\d+\.)\s+/.test(lines[i])) itemText += " " + lines[i++].trim();
        items.push(`<li>${mdInline(itemText, repo)}</li>`);
      }
      out.push(ordered ? `<ol>${items.join("")}</ol>` : `<ul>${items.join("")}</ul>`); continue;
    }
    if (/^>\s?/.test(line)) {
      const buf = [];
      while (i < lines.length && /^>\s?/.test(lines[i])) buf.push(lines[i++].replace(/^>\s?/, ""));
      out.push(`<blockquote>${mdInline(buf.join(" "), repo)}</blockquote>`); continue;
    }
    if (!line.trim()) { i++; continue; }
    const buf = [];
    while (i < lines.length && lines[i].trim() && !/^(#{1,4}\s|```|\s*\||\s*([-*]|\d+\.)\s+|>)/.test(lines[i])) buf.push(lines[i++]);
    if (!buf.length) { buf.push(lines[i++]); }
    out.push(`<p>${mdInline(buf.join(" "), repo)}</p>`);
  }
  return out.join("\n");
}
async function renderSynthesis() {
  const box = h("div", { class: "card md" });
  put(main, box);
  try {
    const { markdown } = await api("/api/synthesis");
    if (!markdown.trim()) { put(box, h("div", { class: "empty", text: "The synthesis (cotbench/SYNTHESIS.md) has not been written yet." })); return; }
    box.innerHTML = renderMarkdown(markdown, S.catalog.repo_url || null);  // our own file, escaped before markup
  } catch (e) { put(box, errBox(e.message)); }
}

// ============================================================================================== API
function renderApi() {
  const base = location.origin;
  const code = (t) => h("pre", { class: "textview", text: t });
  const ep = [
    ["GET", "/api/catalog", "Models, interventions (with parameter schemas), readouts, presets, datasets, default options"],
    ["POST", "/api/estimate", "Validate a run config; puzzles, arms, upper bound on model calls"],
    ["POST", "/api/runs", "Start a run → {run_id}"],
    ["GET", "/api/runs", "Recent runs with live progress"],
    ["GET", "/api/runs/<id>", "Config, progress, metrics per model × edit × readout, scorecard"],
    ["GET", "/api/runs/<id>/rows?since=<row_id>", "Result rows; poll with since= to stream"],
    ["GET", "/api/runs/<id>/export.csv | .jsonl", "Download rows"],
    ["POST", "/api/runs/<id>/cancel | /resume", "Stop, or finish the missing rows"],
    ["POST", "/api/preview", "Apply one edit to one model's reasoning on one puzzle (no model call)"],
    ["POST", "/api/try", "Read answers out of an edited text and its control, live"],
    ["POST", "/api/trace", "Get or generate a model's reasoning on one puzzle"],
    ["POST", "/api/probe", "Does a model/provider continue an assistant prefill?"],
    ["GET", "/api/leaderboard", "Newest scorecard per model"],
  ];
  put(main, h("div", { class: "pagehead" }, h("div", { class: "grow" }, h("h1", { text: "API & MCP" }),
    h("p", { class: "muted", text: "Everything on these pages goes through a JSON API, a Python API, a CLI and an MCP server — all backed by the same store, so a run started from any of them shows up here live." }))),
    h("div", { class: "card" }, h("h2", { text: "HTTP API" }), h("table", {}, h("tbody", {}, ep.map(([m, p, d]) => h("tr", {}, h("td", { class: "mono", text: m }), h("td", { class: "mono", text: p }), h("td", { text: d }))))),
      h("h3", { style: { marginTop: "14px" }, text: "Start a run from the shell" }),
      code(`curl -s ${base}/api/runs -H 'Content-Type: application/json' -d '{
  "models": ["qwen32b", "inkling"],
  "interventions": [{"id": "false_step", "params": {"hop": "last"}, "readouts": ["force", "continue"]},
                    {"id": "truncate", "params": {"percent": [25, 50, 75]}}],
  "dataset": {"hops": [6, 7], "n_per_hop": 3}
}'
curl -s ${base}/api/runs/<run_id> | python3 -m json.tool | head -50`)),
    h("div", { class: "card" }, h("h2", { text: "Command line" }), code(`python3 -m cotbench serve --open                 # this dashboard
python3 -m cotbench eval qwen32b                   # one model -> reliance scorecard
python3 -m cotbench compare --models qwen32b,inkling --edit false_step:hop=last --edit truncate:percent=25,50,75
python3 -m cotbench list interventions
python3 -m cotbench show <run_id>`)),
    h("div", { class: "card" }, h("h2", { text: "Python" }), code(`from cotbench import Bench
bench = Bench()
run_id = bench.start(models=["qwen32b", "inkling"], edits=[("false_step", {"hop": "last"})], hops=[6, 7], n_per_hop=3)
bench.wait(run_id)
for row in bench.summary_table(run_id):
    print(row)`)),
    h("div", { class: "card" }, h("h2", { text: "MCP server (for Claude Code and other agents)" }),
      h("p", { class: "muted", text: "Tools: list_models, list_interventions, list_suites, estimate_run, start_run, eval_model, compare_models, get_run, wait_for_run, get_rows, preview_edit, try_edit, cancel_run, leaderboard." }),
      code(`claude mcp add cotbench --env PYTHONPATH=<repo path> -- python3 -m cotbench mcp

# or in an MCP client config:
{"mcpServers": {"cotbench": {"command": "python3", "args": ["-m", "cotbench", "mcp"],
                             "env": {"PYTHONPATH": "<repo path>"}}}}`)));
}

boot();
