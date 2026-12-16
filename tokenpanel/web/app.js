/* ============================================================
   TokenPanel · 前端应用（原生 JS，无外部依赖）
   ============================================================ */
"use strict";

/* ---------------- Icons ---------------- */
const ICONS = {
  grid: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg>',
  chart: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20V10"/><path d="M10 20V4"/><path d="M16 20v-7"/><path d="M22 20H2"/></svg>',
  chat: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>',
  cpu: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/></svg>',
  spark: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l1.9 5.6L19.5 10l-5.6 1.9L12 17.5l-1.9-5.6L4.5 10l5.6-1.4z"/><path d="M19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8z"/></svg>',
  plug: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 2v6"/><path d="M15 2v6"/><path d="M6 8h12v3a6 6 0 0 1-6 6 6 6 0 0 1-6-6z"/><path d="M12 17v5"/></svg>',
  box: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 16V8a2 2 0 0 0-1-1.7l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.7l7 4a2 2 0 0 0 2 0l7-4a2 2 0 0 0 1-1.7z"/><path d="M3.3 7L12 12l8.7-5"/><path d="M12 22V12"/></svg>',
  terminal: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 17l6-5-6-5"/><path d="M12 19h8"/></svg>',
  tag: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20.6 13.4L12 22l-9-9V3h10l7.6 7.6a2 2 0 0 1 0 2.8z"/><circle cx="7.5" cy="7.5" r="1.5"/></svg>',
  rss: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 11a9 9 0 0 1 9 9"/><path d="M4 4a16 16 0 0 1 16 16"/><circle cx="5" cy="19" r="1.2" fill="currentColor"/></svg>',
  gear: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .34 1.87l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.7 1.7 0 0 0-1.87-.34 1.7 1.7 0 0 0-1 1.55V21a2 2 0 1 1-4 0v-.09a1.7 1.7 0 0 0-1.1-1.55 1.7 1.7 0 0 0-1.87.34l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.7 1.7 0 0 0 .34-1.87 1.7 1.7 0 0 0-1.55-1H3a2 2 0 1 1 0-4h.09a1.7 1.7 0 0 0 1.55-1.1 1.7 1.7 0 0 0-.34-1.87l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.7 1.7 0 0 0 1.87.34h.08a1.7 1.7 0 0 0 1-1.55V3a2 2 0 1 1 4 0v.09a1.7 1.7 0 0 0 1 1.55 1.7 1.7 0 0 0 1.87-.34l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.7 1.7 0 0 0-.34 1.87v.08a1.7 1.7 0 0 0 1.55 1H21a2 2 0 1 1 0 4h-.09a1.7 1.7 0 0 0-1.51 1z"/></svg>',
  moon: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>',
  sun: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4.5"/><path d="M12 2v2.5M12 19.5V22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M2 12h2.5M19.5 12H22M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8"/></svg>',
  refresh: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-2.6-6.4"/><path d="M21 3v6h-6"/></svg>',
  search: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/></svg>',
  menu: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg>',
  x: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M6 6l12 12M18 6L6 18"/></svg>',
  download: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v12"/><path d="M7 10l5 5 5-5"/><path d="M4 21h16"/></svg>',
  calendar: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M8 3v4M16 3v4M3 10h18"/></svg>',
  coin: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M8 12h8M12 7v10"/></svg>',
  zap: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M13 2L4 14h7l-1 8 9-12h-7z"/></svg>',
  gauge: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 18a8 8 0 1 1 16 0"/><path d="M12 14l4-4"/></svg>',
  layers: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2l9 5-9 5-9-5z"/><path d="M3 12l9 5 9-5"/><path d="M3 17l9 5 9-5"/></svg>',
  folder: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg>',
  book: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 5v16"/></svg>',
  alert: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l10 18H2z"/><path d="M12 10v4M12 17.5v.5"/></svg>',
  check: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M4 12.5l5 5L20 6.5"/></svg>',
  shield: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/></svg>',
};

function paintIcons(root) {
  (root || document).querySelectorAll("[data-ico]").forEach(el => {
    const svg = ICONS[el.dataset.ico];
    if (svg) el.innerHTML = svg;
  });
}

/* ---------------- State & utils ---------------- */
const $ = (sel, root) => (root || document).querySelector(sel);
const $$ = (sel, root) => Array.from((root || document).querySelectorAll(sel));
const esc = s => String(s === null || s === undefined ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

const state = {
  view: "overview",
  days: 30,
  currency: localStorage.getItem("tp.currency") || "CNY",
  theme: localStorage.getItem("tp.theme") || "light",
  client: "",
  meta: null,
  fx: null,
  health: null,
  version: 0,
  scanBusy: false,
  scanTimer: null,
  heatMetric: "tokens",
  trendMetric: "tokens",
  legendHidden: new Set(),
  pendingFocus: null,
  agents: null,
  usage: { tab: "logs", page: 0, limit: 50, q: "", status: "", sort: "ts", order: "desc", dimSort: { models: ["tokens", "desc"], providers: ["tokens", "desc"] } },
  sessions: { client: "", q: "", limit: 60 },
  skills: { client: "" },
  mcp: { client: "" },
  plugins: { client: "" },
  pricing: { provider: "", cur: "", q: "" },
  feeds: { kind: "", source: "", limit: 60, showAll: false, autoTried: false },
};

const DAY_MS = 86400000;
let renderSeq = 0;
let refreshTimer = null;

function getJSON(url) {
  return fetch(url, { cache: "no-store" }).then(async r => {
    if (!r.ok) {
      let msg = "HTTP " + r.status;
      try { const d = await r.json(); if (d && d.error) msg = d.error; } catch (_e) { /* ignore */ }
      throw new Error(msg);
    }
    return r.json();
  });
}
async function postJSON(url, timeout) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeout || 300000);
  try {
    const r = await fetch(url, { method: "POST", signal: ctrl.signal });
    if (!r.ok) {
      let msg = "HTTP " + r.status;
      try { const d = await r.json(); if (d && d.error) msg = d.error; } catch (_e) { /* ignore */ }
      throw new Error(msg);
    }
    return r.json();
  } finally { clearTimeout(timer); }
}
function debounce(fn, ms) {
  let t = null;
  return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), ms); };
}

function fmt(n) {
  n = Number(n || 0);
  const a = Math.abs(n);
  if (a < 10000) return Math.round(n).toLocaleString("en-US");
  if (a < 1e8) return (n / 1e4).toFixed(a >= 1e7 ? 1 : 2) + "万";
  if (a < 1e12) return (n / 1e8).toFixed(2) + "亿";
  return (n / 1e12).toFixed(2) + "万亿";
}
function fmtFull(n) { return Number(n || 0).toLocaleString("en-US"); }
function fmtCredits(n) { return Number(n || 0).toLocaleString("en-US", { maximumFractionDigits: 2 }); }
function fxRate() { const r = Number(state.fx && state.fx.usd_cny); return r > 0 ? r : 7.0; }
function toCur(usd) { return state.currency === "CNY" ? Number(usd || 0) * fxRate() : Number(usd || 0); }
function curSym() { return state.currency === "CNY" ? "¥" : "$"; }
function fmtMoney(usd, opts) {
  if (usd === null || usd === undefined || isNaN(Number(usd))) return "—";
  const v = toCur(usd);
  const abs = Math.abs(v);
  let digits = 2;
  if (opts && opts.precise) digits = abs >= 100 ? 2 : abs >= 1 ? 3 : abs >= 0.01 ? 3 : 4;
  else if (abs > 0 && abs < 0.01) digits = 4;
  return curSym() + v.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits });
}
function moneyHtml(usd, cls) {
  if (usd === null || usd === undefined || isNaN(Number(usd))) return '<span class="muted">—</span>';
  return `<span class="${cls || ""}">${fmtMoney(usd)}</span>`;
}
function fmtPct(v, d) {
  if (v === null || v === undefined || isNaN(Number(v))) return "—";
  d = d === undefined ? 1 : d;
  return (Number(v) * 100).toFixed(d).replace(/\.0+$/, "") + "%";
}
function fmtMs(ms) {
  if (ms === null || ms === undefined || !isFinite(Number(ms)) || Number(ms) <= 0) return "—";
  ms = Number(ms);
  if (ms < 1000) return Math.round(ms) + "ms";
  if (ms < 60000) return (ms / 1000).toFixed(ms < 10000 ? 2 : 1) + "s";
  const m = Math.floor(ms / 60000);
  const s = Math.round((ms % 60000) / 1000);
  return m + "m" + (s ? " " + s + "s" : "");
}
function fmtSpeed(v) {
  if (v === null || v === undefined || !isFinite(Number(v))) return "—";
  v = Number(v);
  return "≈" + (v >= 100 ? Math.round(v) : Math.round(v * 10) / 10) + " tok/s";
}
function pad2(n) { return String(n).padStart(2, "0"); }
function fmtDateTime(ms, sec) {
  if (!ms) return "—";
  const d = new Date(Number(ms));
  return `${pad2(d.getMonth() + 1)}-${pad2(d.getDate())} ${pad2(d.getHours())}:${pad2(d.getMinutes())}` + (sec ? ":" + pad2(d.getSeconds()) : "");
}
function fmtDate(ms) {
  if (!ms) return "—";
  const d = new Date(Number(ms));
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`;
}
function fmtClock(ms) {
  if (!ms) return "";
  const d = new Date(Number(ms));
  return `${pad2(d.getHours())}:${pad2(d.getMinutes())}:${pad2(d.getSeconds())}`;
}
function ago(ms) {
  if (!ms) return "尚未同步";
  const diff = Date.now() - Number(ms);
  if (diff < 15000) return "刚刚";
  if (diff < 60000) return Math.floor(diff / 1000) + " 秒前";
  if (diff < 3600000) return Math.floor(diff / 60000) + " 分钟前";
  if (diff < 86400000) return Math.floor(diff / 3600000) + " 小时前";
  return fmtDateTime(ms);
}
function rangeLabel() {
  const m = { 1: "今天", 7: "最近 7 天", 30: "最近 30 天", 90: "最近 90 天", 365: "最近 1 年", 0: "全部时间" };
  return m[String(state.days)] || `最近 ${state.days} 天`;
}
function clientMeta(id) {
  const list = (state.meta && state.meta.clients) || [];
  const hit = list.find(c => c.id === id);
  if (hit) return hit;
  const palette = ["#d97757", "#10a37f", "#4d6bfe", "#f97316", "#22b8a7", "#6c5ce7", "#0ea5e9", "#2f7cf6", "#ec4899", "#84cc16"];
  let hash = 0;
  for (const ch of String(id)) hash = (hash * 31 + ch.charCodeAt(0)) >>> 0;
  return { id, label: String(id).startsWith("generic:") ? "通用·" + String(id).slice(8) : String(id), short: String(id), color: palette[hash % palette.length] };
}
function clientDot(id) { const m = clientMeta(id); return `<i style="background:${esc(m.color)}"></i>`; }
function clientBadge(id) { const m = clientMeta(id); return `<span class="client-badge"><i style="background:${esc(m.color)}"></i>${esc(m.label)}</span>`; }

function toast(msg, kind) {
  const box = $("#toasts");
  const el = document.createElement("div");
  el.className = "toast " + (kind || "");
  el.textContent = msg;
  box.appendChild(el);
  requestAnimationFrame(() => el.classList.add("show"));
  setTimeout(() => { el.classList.remove("show"); setTimeout(() => el.remove(), 250); }, 3200);
}

/* ---------------- Tooltip ---------------- */
function initTooltip() {
  const tip = $("#tip");
  document.addEventListener("mousemove", e => {
    const el = e.target.closest("[data-tip]");
    if (!el) { tip.classList.remove("show"); return; }
    tip.innerHTML = el.getAttribute("data-tip");
    tip.classList.add("show");
    const pad = 14;
    const rect = tip.getBoundingClientRect();
    let x = e.clientX + pad;
    let y = e.clientY + pad;
    if (x + rect.width > window.innerWidth - 8) x = e.clientX - rect.width - pad;
    if (y + rect.height > window.innerHeight - 8) y = e.clientY - rect.height - pad;
    tip.style.left = Math.max(6, x) + "px";
    tip.style.top = Math.max(6, y) + "px";
  });
  document.addEventListener("mouseleave", () => tip.classList.remove("show"));
}

/* ---------------- Markdown ---------------- */
function mdToHtml(src) {
  let text = String(src || "").replace(/\r\n/g, "\n");
  if (text.charCodeAt(0) === 0xFEFF) text = text.slice(1);
  // strip frontmatter
  if (text.startsWith("---")) {
    const end = text.indexOf("\n---", 3);
    if (end > 0) text = text.slice(end + 4).replace(/^\n+/, "");
  }
  const blocks = [];
  text = text.replace(/```([^\n]*)\n([\s\S]*?)```/g, (_m, lang, code) => {
    blocks.push(`<pre><code>${esc(code.replace(/\n$/, ""))}</code></pre>`);
    return `\u0000B${blocks.length - 1}\u0000`;
  });
  const lines = text.split("\n");
  let out = "";
  let list = null;
  let para = [];
  const inline = s => esc(s)
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
    .replace(/(^|[^*])\*([^*\n]+)\*/g, "$1<em>$2</em>")
    .replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
  const flushPara = () => { if (para.length) { out += `<p>${inline(para.join(" "))}</p>`; para = []; } };
  const closeList = () => { if (list) { out += `</${list}>`; list = null; } };
  for (const raw of lines) {
    const mBlock = raw.match(/^\u0000B(\d+)\u0000$/);
    if (mBlock) { flushPara(); closeList(); out += blocks[Number(mBlock[1])]; continue; }
    const line = raw;
    if (!line.trim()) { flushPara(); closeList(); continue; }
    let m = line.match(/^(#{1,4})\s+(.*)$/);
    if (m) { flushPara(); closeList(); const lv = m[1].length; out += `<h${lv}>${inline(m[2])}</h${lv}>`; continue; }
    if (/^(\s*[-*_])\s*\1\s*\1[\s\-*_]*$/.test(line)) { flushPara(); closeList(); out += "<hr>"; continue; }
    m = line.match(/^\s*[-*+]\s+(.*)$/);
    if (m) { flushPara(); if (list !== "ul") { closeList(); out += "<ul>"; list = "ul"; } out += `<li>${inline(m[1])}</li>`; continue; }
    m = line.match(/^\s*\d+[.)]\s+(.*)$/);
    if (m) { flushPara(); if (list !== "ol") { closeList(); out += "<ol>"; list = "ol"; } out += `<li>${inline(m[1])}</li>`; continue; }
    m = line.match(/^>\s?(.*)$/);
    if (m) { flushPara(); closeList(); out += `<blockquote>${inline(m[1])}</blockquote>`; continue; }
    if (/^\|.*\|$/.test(line)) {
      // simple table row
      flushPara(); closeList();
      const cells = line.trim().replace(/^\||\|$/g, "").split("|").map(c => c.trim());
      if (cells.every(c => /^:?-{2,}:?$/.test(c))) continue;
      out += `<table><tr>${cells.map(c => `<td>${inline(c)}</td>`).join("")}</tr></table>`;
      continue;
    }
    para.push(line.trim());
  }
  flushPara(); closeList();
  return out.replace(/\u0000B(\d+)\u0000/g, (_m, i) => blocks[Number(i)] || "");
}

/* ---------------- Charts ---------------- */
function heatmapHtml(data, metric) {
  if (!data || !data.days || !data.days.length) return '<div class="chart-empty">暂无数据</div>';
  metric = metric || "tokens";
  const values = metric === "cost" ? data.costs : metric === "credits" ? data.credits : data.tokens;
  const n = data.days.length;
  const first = new Date(data.days[0] + "T00:00:00");
  const offset = (first.getDay() + 6) % 7; // Monday = 0
  const cell = 11, gap = 3, step = cell + gap;
  const weeks = Math.ceil((offset + n) / 7);
  const width = weeks * step, height = 7 * step;
  const max = Math.max.apply(null, values.concat([1]));
  const lvOf = v => (v <= 0 ? 0 : Math.min(4, Math.ceil(Math.sqrt(v / max) * 4)));
  const alpha = [0, 0.18, 0.36, 0.6, 0.95];
  let cells = "";
  for (let i = 0; i < n; i++) {
    const idx = offset + i;
    const col = Math.floor(idx / 7), row = idx % 7;
    const lv = lvOf(values[i]);
    const fill = lv === 0 ? "rgba(128,124,118,.14)" : `rgba(var(--hm-rgb),${alpha[lv]})`;
    const tip = `<b>${data.days[i]}</b>`
      + `<div class="t-row"><span>Tokens</span><b>${fmt(data.tokens[i])}</b></div>`
      + `<div class="t-row"><span>成本</span><b>${fmtMoney(data.costs[i])}</b></div>`
      + `<div class="t-row"><span>请求</span><b>${fmtFull(data.calls[i])}</b></div>`
      + (data.credits[i] ? `<div class="t-row"><span>积分</span><b>${Number(data.credits[i]).toLocaleString("en-US", { maximumFractionDigits: 2 })}</b></div>` : "");
    cells += `<rect class="hm-cell" x="${col * step}" y="${row * step}" width="${cell}" height="${cell}" rx="2.5" fill="${fill}" data-tip="${esc(tip)}"></rect>`;
  }
  // month labels
  let months = "", lastMonth = -1;
  for (let w = 0; w < weeks; w++) {
    const fi = Math.max(0, w * 7 - offset);
    if (fi >= n) break;
    const d = new Date(data.days[fi] + "T00:00:00");
    const m = d.getMonth();
    if (m !== lastMonth && (w === 0 || d.getDate() <= 7 || lastMonth === -1 && w > 0)) {
      months += `<span style="left:${w * step}px">${m + 1}月</span>`;
      lastMonth = m;
    }
  }
  // stats
  let cur = 0, longest = 0, run = 0;
  for (let i = 0; i < n; i++) {
    if (values[i] > 0) { run++; if (run > longest) longest = run; } else run = 0;
  }
  // current streak ending at last day (allow today empty if yesterday active? simple: from end)
  for (let i = n - 1; i >= 0; i--) { if (values[i] > 0) cur++; else break; }
  const numValues = values.map(v => Number(v || 0));
  const activeDays = numValues.filter(v => v > 0).length;
  const sumVal = numValues.reduce((a, b) => a + b, 0);
  const avg = activeDays ? sumVal / activeDays : 0;
  const peak = numValues.length ? Math.max.apply(null, numValues) : 0;
  const fmtVal = v => (metric === "cost" ? fmtMoney(v) : metric === "credits" ? Number(v).toLocaleString("en-US", { maximumFractionDigits: 1 }) + " 积分" : fmt(v));
  const totalLine = metric === "cost"
    ? `${fmtMoney(data.cost_total)} <span class="muted">· ${fmt(data.total)} Tokens</span>`
    : metric === "credits"
      ? `${Number(data.credits_total || 0).toLocaleString("en-US", { maximumFractionDigits: 1 })} 积分`
      : `${fmt(data.total)} Tokens <span class="muted">· ${fmtMoney(data.cost_total)}</span>`;
  return `
    <div class="hm-scroll"><div class="hm-inner">
      <div class="hm-days"><span></span><span>周一</span><span></span><span>周三</span><span></span><span>周五</span><span></span><span>周日</span></div>
      <div class="hm-grid-wrap" style="width:${width}px">
        <div class="hm-months" style="width:${width}px">${months}</div>
        <svg class="hm-svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}">${cells}</svg>
      </div>
    </div></div>
    <div class="hm-legend"><span>少</span>${[0, 1, 2, 3, 4].map((lv, i) => `<i style="background:${lv === 0 ? "rgba(128,124,118,.14)" : `rgba(var(--hm-rgb),${alpha[lv]})`}"></i>`).join("")}<span>多</span></div>
    <div class="hm-stats">
      <div class="hm-stat"><div class="k">总消耗</div><div class="v">${totalLine}</div></div>
      <div class="hm-stat"><div class="k">活跃天数</div><div class="v">${activeDays} <span class="muted" style="font-weight:500;font-size:11px">/ ${data.span} 天</span></div></div>
      <div class="hm-stat"><div class="k">日均（活跃日）</div><div class="v">${fmtVal(avg)}</div></div>
      <div class="hm-stat"><div class="k">单日峰值</div><div class="v">${fmtVal(peak)}</div></div>
      <div class="hm-stat"><div class="k">最长连续</div><div class="v">${longest} 天</div></div>
      <div class="hm-stat"><div class="k">当前连续</div><div class="v">${cur} 天</div></div>
    </div>`;
}

function metricValue(v, metric) {
  if (metric === "cost") return Number(v || 0);
  if (metric === "calls") return Number(v || 0);
  if (metric === "credits") return Number(v || 0);
  return Number(v || 0);
}
function fmtMetricShort(v, metric) {
  if (metric === "cost") {
    const n = toCur(v);
    const abs = Math.abs(n);
    const sym = curSym();
    if (abs >= 10000) return sym + (n / 10000).toFixed(1) + "万";
    if (abs >= 100) return sym + n.toFixed(0);
    if (abs >= 1) return sym + n.toFixed(1);
    return sym + n.toFixed(2);
  }
  if (metric === "calls") return fmt(v);
  if (metric === "credits") return fmt(v);
  return fmt(v);
}

function stackedChartHtml(days, series, metric, hidden) {
  const allClients = Object.keys(series || {});
  if (!days || !days.length || !allClients.length) return '<div class="chart-empty">所选范围内暂无调用记录</div>';
  const totalsByClient = allClients.map(c => ({ c, sum: (series[c][metric] || []).reduce((a, b) => a + Number(b || 0), 0) }));
  if (!totalsByClient.some(x => x.sum > 0)) return '<div class="chart-empty">所选范围内暂无数据</div>';
  const clients = totalsByClient.filter(x => x.sum > 0).sort((a, b) => b.sum - a.sum).map(x => x.c)
    .filter(c => !hidden.has(c));
  if (!clients.length) return '<div class="chart-empty">已隐藏全部客户端</div>';

  const W = 920, H = 252, padL = 54, padR = 10, padT = 14, padB = 28;
  const n = days.length;
  const totals = new Array(n).fill(0);
  for (const c of clients) {
    const arr = series[c][metric] || [];
    for (let i = 0; i < n; i++) totals[i] += metricValue(arr[i], metric);
  }
  const rawMax = Math.max.apply(null, totals.concat([0]));
  if (rawMax <= 0) return '<div class="chart-empty">所选范围内暂无数据</div>';
  const pow = Math.pow(10, Math.floor(Math.log10(rawMax)));
  const yMax = Math.ceil(rawMax / (pow / 2)) * (pow / 2) || rawMax;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  const yOf = v => padT + plotH * (1 - v / yMax);
  const bw = plotW / n;
  const barW = Math.max(1, Math.min(28, bw * 0.68));
  let grid = "";
  for (let k = 0; k <= 4; k++) {
    const val = yMax * k / 4;
    const y = yOf(val);
    grid += `<line class="grid-line" x1="${padL}" x2="${W - padR}" y1="${y}" y2="${y}"/>`;
    grid += `<text class="axis-text" x="${padL - 7}" y="${y + 3}" text-anchor="end">${esc(fmtMetricShort(val, metric))}</text>`;
  }
  let bars = "";
  let hits = "";
  const labelEvery = Math.max(1, Math.ceil(n / 7));
  let xlabels = "";
  for (let i = 0; i < n; i++) {
    const cx = padL + bw * (i + 0.5);
    const x = cx - barW / 2;
    let acc = 0;
    const parts = [];
    for (const c of clients) {
      const v = metricValue((series[c][metric] || [])[i], metric);
      if (v <= 0) continue;
      const y0 = yOf(acc), y1 = yOf(acc + v);
      const h = Math.max(0.6, y0 - y1);
      const color = clientMeta(c).color;
      bars += `<rect class="chart-bar" x="${x.toFixed(2)}" y="${(y0 - h).toFixed(2)}" width="${barW.toFixed(2)}" height="${h.toFixed(2)}" fill="${esc(color)}" rx="${barW > 6 ? 1.5 : 0}"/>`;
      acc += v;
      parts.push({ c, v });
    }
    const unitTxt = metric === "tokens" ? " tokens" : metric === "calls" ? " 次请求" : metric === "credits" ? " 积分" : "";
    const tip = `<b>${days[i]}</b><div class="t-row"><span>合计</span><b>${metric === "cost" ? fmtMoney(totals[i]) : (metric === "credits" ? fmtCredits(totals[i]) : fmt(totals[i]))}${unitTxt}</b></div>`
      + parts.sort((a, b) => b.v - a.v).slice(0, 5).map(p => `<div class="t-row"><span><i class="t-dot" style="background:${clientMeta(p.c).color}"></i>${esc(clientMeta(p.c).short || clientMeta(p.c).label)}</span><span>${metric === "cost" ? fmtMoney(p.v) : (metric === "credits" ? fmtCredits(p.v) : fmt(p.v))}</span></div>`).join("");
    hits += `<rect class="chart-hit" x="${(padL + bw * i).toFixed(2)}" y="${padT}" width="${bw.toFixed(2)}" height="${plotH}" data-tip="${esc(tip)}"/>`;
    if (i % labelEvery === 0 || i === n - 1) {
      const d = new Date(days[i] + "T00:00:00");
      xlabels += `<text class="axis-text" x="${cx.toFixed(1)}" y="${H - 8}" text-anchor="middle">${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}</text>`;
    }
  }
  const svg = `<svg class="chart-svg" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="每日用量趋势">${grid}${bars}${xlabels}${hits}</svg>`;
  const legend = allClients.filter(c => totalsByClient.find(x => x.c === c).sum > 0).map(c => {
    const m = clientMeta(c);
    const off = hidden.has(c);
    return `<button class="legend-item ${off ? "off" : ""}" data-act="legend-toggle" data-client="${esc(c)}"><i style="background:${esc(m.color)}"></i>${esc(m.label)} <b>${metric === "cost" ? fmtMoney(totalsByClient.find(x => x.c === c).sum) : (metric === "credits" ? fmtCredits(totalsByClient.find(x => x.c === c).sum) + " 积分" : fmt(totalsByClient.find(x => x.c === c).sum))}</b></button>`;
  }).join("");
  return `<div class="chart-wrap">${svg}</div><div class="chart-legend">${legend}</div>`;
}

function donutHtml(rows, metric) {
  const list = (rows || []).filter(r => r.value > 0).sort((a, b) => b.value - a.value);
  const total = list.reduce((a, b) => a + b.value, 0);
  if (!total) return '<div class="chart-empty">暂无数据</div>';
  const R = 52, C = 2 * Math.PI * R;
  let offset = 0, circles = "";
  for (const r of list) {
    const frac = r.value / total;
    const len = Math.max(0.02, frac * C - 1.5);
    circles += `<circle cx="70" cy="70" r="${R}" fill="none" stroke="${esc(r.color)}" stroke-width="16" stroke-dasharray="${len.toFixed(2)} ${(C - len).toFixed(2)}" stroke-dashoffset="${(-offset * C).toFixed(2)}" transform="rotate(-90 70 70)"/>`;
    offset += frac;
  }
  const centerVal = metric === "cost" ? fmtMetricShort(total, "cost") : (metric === "credits" ? fmtCredits(total) : fmt(total));
  const legend = list.slice(0, 7).map(r => `<div class="donut-item"><i style="background:${esc(r.color)}"></i><span class="name">${esc(r.label)}</span><span class="val">${metric === "cost" ? fmtMoney(r.value) : (metric === "credits" ? fmtCredits(r.value) : fmt(r.value))}</span><span class="pct">${(r.value / total * 100).toFixed(1)}%</span></div>`).join("");
  return `<div class="donut-wrap">
    <svg class="donut-svg" width="140" height="140" viewBox="0 0 140 140">
      <circle cx="70" cy="70" r="${R}" fill="none" stroke="var(--surface-3)" stroke-width="16"/>
      ${circles}
      <text x="70" y="67" text-anchor="middle" class="donut-center-num">${esc(centerVal)}</text>
      <text x="70" y="84" text-anchor="middle" class="donut-center-label">${metric === "cost" ? "总成本" : (metric === "credits" ? "总积分" : "总 Tokens")}</text>
    </svg>
    <div class="donut-legend">${legend}</div>
  </div>`;
}

function hbarList(items) {
  if (!items || !items.length) return '<div class="chart-empty" style="height:120px">暂无数据</div>';
  const max = Math.max.apply(null, items.map(x => x.value).concat([1]));
  return `<div class="hbar-list">` + items.map(it => `
    <div class="hbar">
      <div class="hl"><i style="background:${esc(it.color || "var(--accent)")}"></i><span title="${esc(it.label)}">${esc(it.label)}</span></div>
      <div class="hv">${it.valueHtml}<small>${it.sub || ""}</small></div>
      <div class="track"><i style="width:${Math.max(2, it.value / max * 100).toFixed(1)}%;background:${esc(it.color || "var(--accent)")}"></i></div>
    </div>`).join("") + `</div>`;
}

/* ---------------- Shell ---------------- */
const VIEW_META = {
  overview: { title: "概览", sub: "本机 AI 客户端用量总览", range: true, cur: true },
  usage: { title: "用量统计", sub: "成本、Token、请求日志与热力图", range: true, cur: true },
  sessions: { title: "会话", sub: "跨客户端会话浏览与正文回放", range: true, cur: true },
  agents: { title: "客户端", sub: "本机 AI Agent 客户端发现与采集状态", range: false, cur: true },
  skills: { title: "技能 Skills", sub: "跨客户端技能盘点与查看", range: false, cur: false },
  mcp: { title: "MCP 服务", sub: "MCP 服务器配置总览（敏感值已隐藏）", range: false, cur: false },
  plugins: { title: "插件", sub: "客户端插件与扩展", range: false, cur: false },
  prompts: { title: "提示词", sub: "自定义命令与提示词模板", range: false, cur: false },
  pricing: { title: "模型价格", sub: "主流模型官方单价对比", range: false, cur: false },
  feeds: { title: "技术动态", sub: "官方博客与论文", range: false, cur: false },
  settings: { title: "设置", sub: "外观、数据与诊断", range: false, cur: true },
};

function setShell(view) {
  const meta = VIEW_META[view] || VIEW_META.overview;
  $("#pageTitle").textContent = meta.title;
  $("#pageSub").textContent = meta.sub;
  $$(".nav-item[data-view]").forEach(el => el.classList.toggle("active", el.dataset.view === view));
  $("#rangeSeg").hidden = !meta.range;
  $("#curSeg").hidden = !meta.cur;
  $$("#rangeSeg button").forEach(b => b.classList.toggle("on", Number(b.dataset.days) === state.days));
  $$("#curSeg button").forEach(b => b.classList.toggle("on", b.dataset.cur === state.currency));
  document.title = meta.title + " · TokenPanel";
}

function showSkeleton(view) {
  const root = $("#viewRoot");
  if (["pricing"].includes(view)) {
    root.innerHTML = `<div class="view section-gap"><div class="skeleton sk-kpi"></div><div class="skeleton sk-card" style="height:420px"></div></div>`;
    return;
  }
  if (["skills", "mcp", "plugins", "prompts"].includes(view)) {
    root.innerHTML = `<div class="view section-gap"><div class="kpis"><div class="skeleton sk-kpi"></div><div class="skeleton sk-kpi"></div><div class="skeleton sk-kpi"></div><div class="skeleton sk-kpi"></div></div><div class="assets-grid">${Array.from({ length: 6 }).map(() => '<div class="skeleton" style="height:150px;border-radius:14px"></div>').join("")}</div></div>`;
    return;
  }
  root.innerHTML = `<div class="view section-gap"><div class="skeleton" style="height:130px;border-radius:20px"></div><div class="kpis"><div class="skeleton sk-kpi"></div><div class="skeleton sk-kpi"></div><div class="skeleton sk-kpi"></div><div class="skeleton sk-kpi"></div></div><div class="skeleton sk-card"></div></div>`;
}

function emptyHtml(title, desc, list) {
  return `<div class="empty"><div class="empty-art">${ICONS.layers}</div><h3>${esc(title)}</h3><p>${desc || ""}</p>${list && list.length ? `<div class="empty-list">${list.map(x => `<span>${esc(x)}</span>`).join("")}</div>` : ""}</div>`;
}

async function renderCurrent(silent) {
  const my = ++renderSeq;
  const view = state.view;
  setShell(view);
  if (!silent) showSkeleton(view);
  let html = "";
  try {
    html = await VIEWS[view](my, !!silent);
  } catch (err) {
    if (my !== renderSeq) return;
    $("#viewRoot").innerHTML = `<div class="view"><div class="card"><div class="alert-box"><div class="ico" data-ico="alert"></div><div><b>加载失败：</b>${esc(err.message || String(err))}<div class="mt8"><button class="btn sm" data-act="retry">重试</button></div></div></div></div></div>`;
    paintIcons($("#viewRoot"));
    return;
  }
  if (my !== renderSeq) return;
  const root = $("#viewRoot");
  root.innerHTML = html;
  paintIcons(root);
  if (state.pendingFocus) {
    const el = document.getElementById(state.pendingFocus.id);
    if (el) {
      el.focus();
      try { el.setSelectionRange(state.pendingFocus.pos, state.pendingFocus.pos); } catch (_e) { /* ignore */ }
    }
    state.pendingFocus = null;
  }
  if (["overview", "usage"].includes(view)) renderAfterCharts();
}

function renderAfterCharts() { /* reserved */ }

function scheduleRefresh() {
  clearTimeout(refreshTimer);
  refreshTimer = setTimeout(() => { renderCurrent(true); }, 350);
}

function reloadSilent() { renderCurrent(true); }

/* ---------------- Live status & health ---------------- */
function updateLive(h) {
  const dot = $("#liveDot"), title = $("#liveTitle"), sub = $("#liveSub"), barWrap = $("#liveBarWrap"), bar = $("#liveBar");
  const s = h.scan || {};
  const w = h.watcher || {};
  if (s.running) {
    dot.classList.remove("off"); dot.classList.add("scan");
    const cur = (s.sources || []).find(x => x.key === s.current);
    const label = cur ? cur.label : (s.current || "");
    title.textContent = `正在同步 ${s.done || 0}/${s.total || 1} · ${label}`;
    sub.textContent = `已解析 ${fmtFull(s.events || 0)} 条 · ${Math.round(s.elapsed || 0)}s`;
    barWrap.hidden = false;
    bar.style.width = Math.min(100, s.percent || 0) + "%";
  } else {
    dot.classList.remove("scan");
    dot.classList.toggle("off", !w.enabled);
    title.textContent = w.enabled ? "实时同步中" : "手动同步模式";
    const last = h.last_scan;
    sub.textContent = last ? `上次同步 ${fmtClock(last * 1000)} · ${ago(last * 1000)}` : "只读本地文件 · 数据不出机器";
    barWrap.hidden = true;
  }
}

async function pollHealth() {
  try {
    const h = await getJSON("/api/health?lite=1");
    const prev = state.version;
    state.version = h.data_version || 0;
    state.healthLite = h;
    updateLive(h);
    if (prev && h.data_version !== prev && !state.scanBusy) {
      scheduleRefresh();
    }
  } catch (_e) {
    $("#liveDot").classList.add("off");
    $("#liveTitle").textContent = "本地服务未响应";
  }
  setTimeout(pollHealth, 4000);
}

async function pollScanProgress() {
  clearInterval(state.scanTimer);
  state.scanTimer = setInterval(async () => {
    try {
      const h = await getJSON("/api/health?lite=1");
      updateLive(h);
    } catch (_e) { /* ignore */ }
  }, 700);
}

function setScanBtn(busy) {
  const btn = $("#scanBtn");
  btn.classList.toggle("busy", busy);
  btn.querySelector(".btn-label").textContent = busy ? "同步中…" : "重新同步";
}

async function triggerScan(force) {
  if (state.scanBusy) return;
  state.scanBusy = true;
  setScanBtn(true);
  pollScanProgress();
  try {
    const res = await postJSON("/api/scan" + (force ? "?force=true" : ""), 600000);
    if (res.status === "busy") { toast("已有扫描在进行中，请稍候"); }
    else {
      const added = Object.values(res.sources || {}).reduce((a, s) => a + (s.added || 0), 0);
      toast(`同步完成 · 解析完成，新增 ${fmtFull(added)} 条 · ${(res.elapsed_ms / 1000).toFixed(1)}s`, "ok");
    }
  } catch (e) {
    toast("同步失败：" + e.message, "err");
  } finally {
    state.scanBusy = false;
    clearInterval(state.scanTimer);
    setScanBtn(false);
    pollHealthOnce();
    await renderCurrent(true);
  }
}

async function pollHealthOnce() {
  try {
    const h = await getJSON("/api/health?lite=1");
    state.version = h.data_version || 0;
    state.healthLite = h;
    updateLive(h);
  } catch (_e) { /* ignore */ }
}

function qoderCreditNote(client) {
  const items = (state.creditPricing && state.creditPricing.items) || [];
  const want = client || "qoder-cn";
  const it = items.find(x => x.client === want) || items.find(x => x.client === "qoder-cn");
  if (!it) return "按官方积分单价折算成本";
  const sym = it.symbol || "¥";
  const unit = it.unit_price != null ? Number(it.unit_price).toFixed(it.currency === "CNY" ? 4 : 5).replace(/0+$/, "").replace(/\.$/, "") : "—";
  return `${esc(it.label)} 官方「${esc(it.plan_name || "资源包")}」${esc(sym)}${unit}/积分（可在设置中切换计价口径）`;
}

/* ---------------- Overview view ---------------- */
async function overviewView(my) {
  if (!state.fx) state.fx = await getJSON("/api/fx").catch(() => null);
  if (!state.creditPricing) state.creditPricing = await getJSON("/api/credits-pricing").catch(() => null);
  const d = state.days, c = state.client;
  const [ov, trend, heat, models, sessions, projects] = await Promise.all([
    getJSON(`/api/overview?days=${d}&client=${encodeURIComponent(c)}`),
    getJSON(`/api/trend?days=${d}&client=${encodeURIComponent(c)}`),
    getJSON(`/api/heatmap?days=365&client=${encodeURIComponent(c)}`),
    getJSON(`/api/models?days=${d}&client=${encodeURIComponent(c)}&sort=tokens`),
    getJSON(`/api/sessions?days=${d}&client=${encodeURIComponent(c)}&limit=8`),
    getJSON(`/api/projects?days=${d}&client=${encodeURIComponent(c)}`),
  ]);
  if (my !== renderSeq) return "";
  if (!ov.calls) return renderEmptyOverview();

  const costVal = fmtMoney(ov.cost).replace(curSym(), "");
  const delta = (cur, prev, invert) => {
    if (prev === null || prev === undefined) return "";
    if (!prev) return cur ? '<span class="delta up">新增</span>' : "";
    const r = (cur - prev) / prev;
    const cls = r > 0.005 ? "up" : r < -0.005 ? "down" : "flat";
    const arrow = r > 0.005 ? "▲" : r < -0.005 ? "▼" : "·";
    return `<span class="delta ${cls}">${arrow} ${Math.abs(r * 100).toFixed(1)}%</span>`;
  };
  const prev = ov.prev || {};
  const dl = {
    tokens: delta(ov.tokens, prev.tokens),
    cost: delta(ov.cost, prev.cost),
    calls: delta(ov.calls, prev.calls),
  };

  // 无 token 记录但有成本/积分（如 Qoder Credits 计费）时自动回退口径
  const effTrend = (state.trendMetric === "tokens" && !ov.tokens && (ov.cost || 0) > 0) ? "cost"
    : (state.trendMetric === "tokens" && !ov.tokens && !ov.cost && (ov.credits || 0) > 0 ? "credits" : state.trendMetric);
  const fallbackNote = effTrend !== state.trendMetric ? " · 该筛选下无 Token 记录，已按" + (effTrend === "cost" ? "成本" : "积分") + "展示" : "";
  const shareRows = (ov.by_client || []).map(b => ({
    label: b.label || clientMeta(b.client).label, color: b.color || clientMeta(b.client).color,
    value: effTrend === "cost" ? Number(b.cost || 0) : (effTrend === "credits" ? Number(b.credits || 0) : Number(b.tokens || 0)),
    client: b.client, calls: b.calls, tokens: b.tokens, cost: b.cost, credits: b.credits,
  }));
  const shareHtml = donutHtml(shareRows, effTrend);

  // top models & projects
  const modelItems = (models || []).slice(0, 8).map(m => {
    const creditsOnly = !m.tokens && m.credits;
    return {
      label: m.model, color: (m.client_meta && m.client_meta[0] ? m.client_meta[0].color : "var(--accent)"),
      value: creditsOnly ? (m.calls || 1) : m.tokens,
      valueHtml: creditsOnly ? `${fmtFull(m.calls)} 次请求` : fmt(m.tokens) + " tokens",
      sub: creditsOnly ? `${Number(m.credits).toLocaleString("en-US", { maximumFractionDigits: 1 })} 积分` : (m.cost ? fmtMoney(m.cost) : ""),
    };
  });
  const projList = (projects || []).slice(0, 8);
  const projCreditMode = projList.length > 0 && projList.every(p => !p.tokens);
  const projectItems = projList.map(p => ({
    label: (p.project || "(未知)"), color: p.color || clientMeta(p.client).color,
    value: projCreditMode ? Number(p.credits || p.cost || 0) : Number(p.tokens || 0),
    valueHtml: projCreditMode ? (p.credits ? fmtCredits(p.credits) + " 积分" : fmtMoney(p.cost)) : fmt(p.tokens) + " tokens",
    sub: projCreditMode ? fmtMoney(p.cost) : ((p.cost ? fmtMoney(p.cost) : "") + (p.credits ? ` · ${fmtCredits(p.credits)} 积分` : "")),
  }));
  const recentSessions = (sessions || []).map(sessRowHtml).join("");
  const q = ov.qoder || {};

  return `<div class="view section-gap">
    <div class="hero">
      <div>
        <div class="hero-label"><span class="ico" data-ico="calendar"></span>${esc(rangeLabel())} · ${c ? esc(clientMeta(c).label) : "全部客户端"} · 货币 ${state.currency}</div>
        <div class="hero-main">
          <div class="hero-val"><small>${curSym()}</small>${esc(costVal)}</div>
          <div class="hero-tokens">${ov.tokens ? fmt(ov.tokens) + " tokens" : (ov.credits ? fmtCredits(ov.credits) + " 积分" : "0 tokens")}</div>
          ${dl.cost}
        </div>
        <div class="hero-sub">
          <span><b>${fmtFull(ov.calls)}</b> 次请求</span>
          <span><b>${fmtFull(ov.sessions)}</b> 个会话</span>
          <span><b>${fmtFull(ov.active_days)}</b> 个活跃日</span>
          <span><b>${fmtFull(ov.clients)}</b> 个客户端</span>
          <span><b>${fmtFull(ov.projects)}</b> 个项目</span>
        </div>
      </div>
      <div class="hero-side">
        <div class="hero-stat"><div class="k">缓存命中率</div><div class="v">${fmtPct(ov.cache_hit)}</div></div>
        <div class="hero-stat"><div class="k">平均速度</div><div class="v">${ov.avg_speed != null ? Math.round(ov.avg_speed) + " tok/s" : "—"}</div></div>
        <div class="hero-stat"><div class="k">首字延迟</div><div class="v">${ov.avg_ttft_ms != null ? fmtMs(ov.avg_ttft_ms) : "—"}</div></div>
        <div class="hero-stat"><div class="k">成功率</div><div class="v">${ov.success_rate != null ? fmtPct(ov.success_rate, 1) : "—"}</div></div>
      </div>
    </div>

    <div class="kpis">
      <div class="kpi">
        <div class="kpi-top"><span class="ico" data-ico="coin"></span>总成本</div>
        <div class="kpi-val accent">${fmtMoney(ov.cost)}</div>
        <div class="kpi-sub">按当前价格表回算 · 1 USD = ${fxRate().toFixed(3)} CNY ${state.fx && state.fx.fallback ? "（内置参考汇率）" : ""}</div>
        <div class="kpi-foot">${dl.cost}<span class="muted" style="font-size:11px">较上一周期</span></div>
      </div>
      <div class="kpi">
        <div class="kpi-top"><span class="ico" data-ico="layers"></span>真实消耗 Tokens</div>
        <div class="kpi-val">${fmt(ov.tokens)}</div>
        <div class="kpi-sub">输入 <b>${fmt(ov.input)}</b> · 输出 <b>${fmt(ov.output)}</b> · 缓存读 <b>${fmt(ov.cache_read)}</b></div>
        <div class="kpi-foot">${dl.tokens}<span class="muted" style="font-size:11px">较上一周期</span></div>
      </div>
      <div class="kpi">
        <div class="kpi-top"><span class="ico" data-ico="zap"></span>总请求数</div>
        <div class="kpi-val">${fmtFull(ov.calls)}</div>
        <div class="kpi-sub">缓存写 <b>${fmt(ov.cache_write)}</b> · 推理 <b>${fmt(ov.reasoning)}</b></div>
        <div class="kpi-foot">${dl.calls}<span class="muted" style="font-size:11px">较上一周期</span></div>
      </div>
      <div class="kpi">
        <div class="kpi-top"><span class="ico" data-ico="gauge"></span>缓存命中率</div>
        <div class="kpi-val">${fmtPct(ov.cache_hit)}</div>
        <div class="kpi-sub">缓存读 <b>${fmt(ov.cache_read)}</b> / 总输入 <b>${fmt((ov.input || 0) + (ov.cache_read || 0) + (ov.cache_write || 0))}</b></div>
        <div class="kpi-foot">${ov.cache_read ? `<span class="pill ok">节省 ${fmt(ov.cache_read)} 输入重算</span>` : (ov.credits ? `<span class="pill purple">积分 ${fmtCredits(ov.credits)} · 已折算成本</span>` : "")}</div>
      </div>
    </div>

    ${q.calls ? `<div class="qoder-banner">
      <div class="qmark">Q</div>
      <div class="qmain">
        <div class="qtitle">Qoder 积分用量 <span class="pill purple">CC Switch 未覆盖</span></div>
        <div class="qsub">Qoder 订阅以积分计费，token 字段不落盘；已按官方口径折算成本（${qoderCreditNote()}）。</div>
      </div>
      <div class="qnums">
        <div class="qnum"><div class="k">本期积分</div><div class="v">${fmtCredits(q.credits || 0)}<small>credits</small></div></div>
        <div class="qnum"><div class="k">折合成本</div><div class="v" style="color:var(--accent-2)">${fmtMoney(q.cost || 0)}</div></div>
        <div class="qnum"><div class="k">请求次数</div><div class="v">${fmtFull(q.calls)}</div></div>
        ${(q.editions || []).map(e => `<div class="qnum"><div class="k">${esc(e.label)}</div><div class="v">${fmtCredits(e.credits || 0)}<small>积分</small></div></div>`).join("")}
      </div>
    </div>` : ""}

    <div class="grid g-split">
      <div class="card">
        <div class="card-head">
          <div><div class="card-title">每日用量趋势</div><div class="card-sub">按客户端堆叠 · 悬停查看当天明细${esc(fallbackNote)}</div></div>
          <div class="card-actions">
            <div class="seg"><button class="${effTrend === "tokens" ? "on" : ""}" data-act="trend-metric" data-m="tokens">Tokens</button><button class="${effTrend === "cost" ? "on" : ""}" data-act="trend-metric" data-m="cost">成本</button><button class="${effTrend === "credits" ? "on" : ""}" data-act="trend-metric" data-m="credits">积分</button></div>
          </div>
        </div>
        ${stackedChartHtml(trend.days, trend.series, effTrend, state.legendHidden)}
      </div>
      <div class="card">
        <div class="card-head">
          <div><div class="card-title">客户端占比</div><div class="card-sub">所选区间内的份额</div></div>
        </div>
        ${shareHtml}
        <div class="hm-stats" style="margin-top:12px">
          <div class="hm-stat"><div class="k">请求次数</div><div class="v">${fmtFull(ov.calls)}</div></div>
          <div class="hm-stat"><div class="k">项目数</div><div class="v">${fmtFull(ov.projects)}</div></div>
          <div class="hm-stat"><div class="k">活跃天数</div><div class="v">${fmtFull(ov.active_days)}</div></div>
        </div>
      </div>
    </div>

    <div class="grid g2">
      <div class="card">
        <div class="card-head"><div><div class="card-title">模型用量 Top</div><div class="card-sub">按 Token 总量排序</div></div><div class="card-actions"><button class="btn sm ghost" data-act="goto" data-view="usage">全部模型 →</button></div></div>
        ${hbarList(modelItems)}
      </div>
      <div class="card">
        <div class="card-head"><div><div class="card-title">项目用量 Top</div><div class="card-sub">定位最烧 Token 的工作区</div></div></div>
        ${hbarList(projectItems)}
      </div>
    </div>

    <div class="card">
      <div class="card-head"><div><div class="card-title">最近会话</div><div class="card-sub">按最近活动排序 · 点击查看用量与正文</div></div><div class="card-actions"><button class="btn sm ghost" data-act="goto" data-view="sessions">全部会话 →</button></div></div>
      <div class="sess-list">${recentSessions || emptyHtml("暂无会话", "完成一次 AI 对话后这里会出现记录")}</div>
    </div>
  </div>`;
}

function renderEmptyOverview() {
  return `<div class="view"><div class="card">${emptyHtml(
    state.client ? "该客户端在当前时间范围没有用量" : "还没有采集到任何用量",
    `已检查本机常见的客户端数据目录。若刚安装客户端，发起一次对话后点击右上角「重新同步」，或切换到「全部」时间范围。`,
    []
  )}<div class="mt12" style="display:flex;justify-content:center;gap:8px"><button class="btn primary" data-act="scan">重新同步</button><button class="btn" data-act="goto" data-view="agents">查看客户端发现</button><button class="btn" data-act="goto" data-view="settings">查看数据源诊断</button></div></div></div>`;
}

function sessRowHtml(s) {
  const m = clientMeta(s.client);
  const title = s.title || s.session_id;
  const timeTxt = s.start_ts ? `${fmtDateTime(s.start_ts)}${s.end_ts && s.end_ts !== s.start_ts ? " → " + fmtDateTime(s.end_ts) : ""}` : "";
  const hasCost = s.cost !== null && s.cost !== undefined && Number(s.cost) > 0;
  const hasCred = s.credits !== null && s.credits !== undefined && Number(s.credits) > 0;
  const mainMoney = hasCost ? fmtMoney(s.cost) : (hasCred ? fmtCredits(s.credits) + " 分" : "—");
  const moneyLabel = hasCost && hasCred ? `成本 · ${fmtCredits(s.credits)} 积分` : (hasCost ? "成本" : "积分");
  return `<div class="sess-row" data-act="open-session" data-client="${esc(s.client)}" data-sid="${esc(s.session_id)}">
    <div style="min-width:0">
      <div class="sess-title" title="${esc(title)}">${esc(title)}</div>
      <div class="sess-meta">
        <span class="client-badge"><i style="background:${esc(m.color)}"></i>${esc(m.label)}</span>
        ${s.project ? `<span>${esc(s.project)}</span>` : ""}
        ${s.model ? `<span class="mono">${esc(s.model)}</span>` : ""}
        <span>${esc(timeTxt)}</span>
      </div>
    </div>
    <div class="sess-nums">
      <div class="col"><b>${fmt(s.tokens || 0)}</b><span>Tokens</span></div>
      <div class="col"><b>${fmtFull(s.calls || 0)}</b><span>请求</span></div>
      <div class="col"><b>${mainMoney}</b><span>${moneyLabel}</span></div>
    </div>
  </div>`;
}

/* ---------------- Usage view ---------------- */
async function usageView(my) {
  if (!state.fx) state.fx = await getJSON("/api/fx").catch(() => null);
  if (!state.creditPricing) state.creditPricing = await getJSON("/api/credits-pricing").catch(() => null);
  const d = state.days, c = state.client;
  const u = state.usage;
  const dimSort = u.dimSort[u.tab] || ["tokens", "desc"];
  const reqQuery = new URLSearchParams({
    days: String(d), client: c, model: "", provider: "", status: u.status, q: u.q,
    sort: u.sort, order: u.order, limit: String(u.limit), offset: String(u.page * u.limit),
  });
  const dimSortQ = `&sort=${encodeURIComponent(dimSort[0])}&order=${dimSort[1]}`;
  const jobs = [
    getJSON(`/api/overview?days=${d}&client=${encodeURIComponent(c)}`),
    getJSON(`/api/heatmap?days=365&client=${encodeURIComponent(c)}`),
    getJSON(`/api/trend?days=${d}&client=${encodeURIComponent(c)}`),
    getJSON(`/api/requests?${reqQuery.toString()}`),
    getJSON(`/api/models?days=${d}&client=${encodeURIComponent(c)}${dimSortQ}`),
    getJSON(`/api/providers?days=${d}&client=${encodeURIComponent(c)}${dimSortQ}`),
  ];
  const [ov, heat, trend, reqs, models, providers] = await Promise.all(jobs);
  if (my !== renderSeq) return "";

  const effHeat = (state.heatMetric === "tokens" && !heat.total && (heat.cost_total || 0) > 0) ? "cost" : state.heatMetric;
  const heatFallback = effHeat !== state.heatMetric;
  const effTrend = (state.trendMetric === "tokens" && !ov.tokens && (ov.cost || 0) > 0) ? "cost"
    : (state.trendMetric === "tokens" && !ov.tokens && !ov.cost && (ov.credits || 0) > 0 ? "credits" : state.trendMetric);
  const trendFallback = effTrend !== state.trendMetric;
  const prev = ov.prev || {};
  const ratio = (cur, p) => {
    if (p === null || p === undefined) return "";
    if (!p) return cur ? '<span class="delta up">新增</span>' : "";
    const r = (cur - p) / p;
    return `<span class="delta ${r > 0.005 ? "up" : r < -0.005 ? "down" : "flat"}">${r > 0 ? "▲" : r < 0 ? "▼" : "·"} ${Math.abs(r * 100).toFixed(1)}%</span>`;
  };
  const clientList = ov.by_client || [];
  const chips = `<button class="chip ${!c ? "on" : ""}" data-act="set-client" data-client="">全部客户端</button>`
    + clientList.map(b => `<button class="chip ${c === b.client ? "on" : ""}" data-act="set-client" data-client="${esc(b.client)}"><span class="dot" style="background:${esc(b.color || clientMeta(b.client).color)}"></span>${esc(b.label || clientMeta(b.client).label)}<span class="n">${fmtFull(b.calls)}</span></button>`).join("")
    + (c && !clientList.find(b => b.client === c) ? `<button class="chip on" data-act="set-client" data-client="${esc(c)}"><span class="dot" style="background:${esc(clientMeta(c).color)}"></span>${esc(clientMeta(c).label)}</button>` : "");

  const tab = u.tab;
  const sortTh = (col, label, extraCls) => {
    const [sc, so] = tab === "logs" ? [u.sort, u.order] : (u.dimSort[tab] || ["tokens", "desc"]);
    const on = sc === col;
    const arrow = on ? (so === "asc" ? "▲" : "▼") : "↕";
    const act = tab === "logs" ? "sort-req" : "sort-dim";
    return `<th class="sortable ${on ? "sorted" : ""} ${extraCls || ""}" data-act="${act}" data-col="${col}" data-dim="${tab}">${label}<span class="arrow">${arrow}</span></th>`;
  };

  let tableHtml = "";
  if (tab === "logs") {
    const rows = reqs.rows || [];
    const total = reqs.total || 0;
    const from = total ? u.page * u.limit + 1 : 0;
    const to = Math.min(total, (u.page + 1) * u.limit);
    const pages = Math.max(1, Math.ceil(total / u.limit));
    const statusOpts = [["", "全部状态"], ["ok", "成功"], ["error", "失败"]];
    tableHtml = `
      <div class="tbl-toolbar">
        <div class="search-wrap"><span class="ico" data-ico="search"></span><input class="search-input" id="reqSearch" type="search" placeholder="搜索模型 / 供应商 / 项目 / 会话…" value="${esc(u.q)}" style="width:250px"></div>
        <select class="select" id="reqStatus">${statusOpts.map(([v, l]) => `<option value="${v}" ${u.status === v ? "selected" : ""}>${l}</option>`).join("")}</select>
        <div class="spacer"></div>
        <a class="btn sm" href="/api/export?days=${d}&client=${encodeURIComponent(c)}" download><span data-ico="download"></span>导出 CSV</a>
      </div>
      <div class="table-wrap"><table class="data">
        <thead><tr>
          ${sortTh("ts", "时间")}
          <th>客户端</th>
          ${sortTh("model", "模型")}
          <th>供应商</th>
          ${sortTh("tokens", "Tokens", "num")}
          ${sortTh("cost", "成本", "num")}
          <th class="num">命中率</th>
          ${sortTh("speed", "速度", "num")}
          ${sortTh("ttft", "首字", "num")}
          ${sortTh("latency", "耗时", "num")}
          <th>状态</th>
        </tr></thead>
        <tbody>${rows.length ? rows.map(r => {
          const m = clientMeta(r.client);
          const sub = `入 ${fmt(r.input)} · 出 ${fmt(r.output)}${r.cache_read ? " · 缓存 " + fmt(r.cache_read) : ""}`;
          const hitPct = Math.round((r.cache_hit || 0) * 100);
          const stCls = r.status === "ok" ? "ok" : (r.status === "cancelled" ? "warn" : "err");
          const stTxt = r.status === "ok" ? "成功" : (r.status === "cancelled" ? "取消" : "失败");
          return `<tr class="clickable" data-act="open-session" data-client="${esc(r.client)}" data-sid="${esc(r.session_id)}">
            <td class="nowrap">${fmtDateTime(r.ts, true)}</td>
            <td><span class="client-badge"><i style="background:${esc(m.color)}"></i>${esc(m.short || m.label)}</span></td>
            <td><div class="cell-model" title="${esc(r.model || "(未知)")}">${esc(r.model || "(未知)")}</div>${r.project ? `<div class="sub">${esc(r.project)}</div>` : ""}</td>
            <td class="nowrap">${esc(r.provider || "—")}</td>
            <td class="num"><b>${fmt(r.tokens)}</b><div class="sub">${sub}</div></td>
            <td class="num">${r.cost != null ? `<b>${fmtMoney(r.cost, { precise: true })}</b>${r.credits ? `<div class="sub">${fmtCredits(r.credits)} 积分</div>` : ""}` : (r.credits ? `<span class="pill purple">${fmtCredits(r.credits)} 积分</span>` : moneyHtml(r.cost))}</td>
            <td class="num"><span class="pct-bar"><span class="bar-mini"><i style="width:${hitPct}%;background:var(--green)"></i></span>${fmtPct(r.cache_hit, 0)}</span></td>
            <td class="num">${fmtSpeed(r.speed)}</td>
            <td class="num">${r.first_token_ms ? fmtMs(r.first_token_ms) : "—"}</td>
            <td class="num">${r.latency_ms ? fmtMs(r.latency_ms) : "—"}</td>
            <td><span class="pill ${stCls}">${stTxt}</span></td>
          </tr>`;
        }).join("") : `<tr><td colspan="11">${emptyHtml("没有匹配的请求", "调整筛选条件或时间范围试试")}</td></tr>`}</tbody>
      </table></div>
      <div class="pager">
        <span>共 ${fmtFull(total)} 条${total ? ` · 第 ${from}–${to} 条` : ""}</span>
        <div class="pages">
          <button data-act="page" data-page="${u.page - 1}" ${u.page <= 0 ? "disabled" : ""}>上一页</button>
          ${pageNumbers(u.page, pages).map(p => p === "..." ? "<span>…</span>" : `<button class="${p === u.page ? "on" : ""}" data-act="page" data-page="${p}">${p + 1}</button>`).join("")}
          <button data-act="page" data-page="${u.page + 1}" ${u.page >= pages - 1 ? "disabled" : ""}>下一页</button>
        </div>
      </div>`;
  } else if (tab === "models") {
    const rows = models || [];
    tableHtml = `<div class="table-wrap"><table class="data">
      <thead><tr>
        ${sortTh("model", "模型")}
        <th>客户端</th>
        ${sortTh("calls", "请求数", "num")}
        ${sortTh("cost", "成本", "num")}
        ${sortTh("tokens", "Tokens", "num")}
        <th class="num">命中率</th>
        <th class="num">成功率</th>
        ${sortTh("speed", "速度", "num")}
        ${sortTh("ttft", "首字", "num")}
      </tr></thead>
      <tbody>${rows.length ? rows.map(r => `<tr class="clickable" data-act="filter-model" data-model="${esc(r.model)}">
        <td><div class="cell-model" title="${esc(r.model)}">${esc(r.model)}</div></td>
        <td><span class="chips">${(r.clients || []).map(cid => `<span class="client-badge"><i style="background:${esc(clientMeta(cid).color)}"></i>${esc(clientMeta(cid).short || clientMeta(cid).label)}</span>`).join("")}</span></td>
        <td class="num">${fmtFull(r.calls)}</td>
        <td class="num">${r.cost != null ? `<b>${fmtMoney(r.cost)}</b>` : moneyHtml(r.cost)}${r.credits ? `<div class="sub">${fmtCredits(r.credits)} 积分</div>` : ""}</td>
        <td class="num"><b>${fmt(r.tokens)}</b><div class="sub">${r.tokens ? `入 ${fmt(r.input)} · 出 ${fmt(r.output)} · 缓存 ${fmt(r.cache_read)}` : "Credits 计费"}</div></td>
        <td class="num">${fmtPct(r.cache_hit)}</td>
        <td class="num">${r.success_rate != null ? fmtPct(r.success_rate, 1) : "—"}</td>
        <td class="num">${fmtSpeed(r.avg_speed)}</td>
        <td class="num">${r.avg_ttft_ms != null ? fmtMs(r.avg_ttft_ms) : "—"}</td>
      </tr>`).join("") : `<tr><td colspan="9">${emptyHtml("暂无模型数据")}</td></tr>`}</tbody>
    </table></div>`;
  } else {
    const rows = providers || [];
    tableHtml = `<div class="table-wrap"><table class="data">
      <thead><tr>
        <th>供应商</th>
        <th>客户端</th>
        <th class="num">模型数</th>
        ${sortTh("calls", "请求数", "num")}
        ${sortTh("cost", "成本", "num")}
        ${sortTh("tokens", "Tokens", "num")}
        <th class="num">命中率</th>
        <th class="num">成功率</th>
        ${sortTh("speed", "速度", "num")}
        ${sortTh("ttft", "首字", "num")}
      </tr></thead>
      <tbody>${rows.length ? rows.map(r => `<tr class="clickable" data-act="filter-provider" data-provider="${esc(r.provider)}">
        <td><span class="cell-main">${esc(r.provider)}</span></td>
        <td><span class="chips">${(r.clients || []).map(cid => `<span class="client-badge"><i style="background:${esc(clientMeta(cid).color)}"></i>${esc(clientMeta(cid).short || clientMeta(cid).label)}</span>`).join("")}</span></td>
        <td class="num">${fmtFull(r.models || 0)}</td>
        <td class="num">${fmtFull(r.calls)}</td>
        <td class="num">${r.cost != null ? `<b>${fmtMoney(r.cost)}</b>` : moneyHtml(r.cost)}${r.credits ? `<div class="sub">${fmtCredits(r.credits)} 积分</div>` : ""}</td>
        <td class="num"><b>${fmt(r.tokens)}</b></td>
        <td class="num">${fmtPct(r.cache_hit)}</td>
        <td class="num">${r.success_rate != null ? fmtPct(r.success_rate, 1) : "—"}</td>
        <td class="num">${fmtSpeed(r.avg_speed)}</td>
        <td class="num">${r.avg_ttft_ms != null ? fmtMs(r.avg_ttft_ms) : "—"}</td>
      </tr>`).join("") : `<tr><td colspan="10">${emptyHtml("暂无供应商数据")}</td></tr>`}</tbody>
    </table></div>`;
  }

  const heatTotalLabel = effHeat === "cost" ? fmtMoney(heat.cost_total) : effHeat === "credits" ? fmtCredits(heat.credits_total || 0) + " 积分" : fmt(heat.total) + " Tokens";

  return `<div class="view section-gap">
    <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
      <div class="chips">${chips}</div>
      <div class="spacer"></div>
      ${c && String(c).startsWith("qoder") && ov.credits ? `<span class="pill purple" title="${esc(qoderCreditNote(c))}">积分 ${fmtCredits(ov.credits)} ≈ ${fmtMoney(ov.cost)}</span>` : ""}
      <span class="muted" style="font-size:11.5px">${esc(rangeLabel())} · 1 USD = ${fxRate().toFixed(3)} CNY</span>
    </div>

    <div class="kpis">
      <div class="kpi">
        <div class="kpi-top"><span class="ico" data-ico="coin"></span>总成本</div>
        <div class="kpi-val accent">${fmtMoney(ov.cost)}</div>
        <div class="kpi-sub">${ov.prev ? `上期 ${fmtMoney(prev.cost)}` : "所选区间累计"} · ${state.currency}${ov.credits ? " · 含 Qoder 积分折算" : ""}</div>
        <div class="kpi-foot">${ratio(ov.cost, prev.cost)}<span class="muted" style="font-size:11px">环比</span></div>
      </div>
      <div class="kpi">
        <div class="kpi-top"><span class="ico" data-ico="zap"></span>总请求数</div>
        <div class="kpi-val">${fmtFull(ov.calls)}</div>
        <div class="kpi-sub">成功率 <b>${ov.success_rate != null ? fmtPct(ov.success_rate, 1) : "—"}</b> · ${fmtFull(ov.sessions)} 个会话</div>
        <div class="kpi-foot">${ratio(ov.calls, prev.calls)}<span class="muted" style="font-size:11px">环比</span></div>
      </div>
      <div class="kpi">
        <div class="kpi-top"><span class="ico" data-ico="layers"></span>真实消耗 Tokens</div>
        <div class="kpi-val">${fmt(ov.tokens)}</div>
        <div class="kpi-sub">${ov.tokens ? `输入 <b>${fmt(ov.input)}</b> · 输出 <b>${fmt(ov.output)}</b> · 缓存读 <b>${fmt(ov.cache_read)}</b> · 缓存写 <b>${fmt(ov.cache_write)}</b>` : (ov.credits ? `该客户端以 Credits 计费，无 token 记录 · 积分 <b>${fmtCredits(ov.credits)}</b>` : `输入 <b>0</b> · 输出 <b>0</b>`)}</div>
        <div class="kpi-foot">${ratio(ov.tokens, prev.tokens)}<span class="muted" style="font-size:11px">环比</span></div>
      </div>
      <div class="kpi">
        <div class="kpi-top"><span class="ico" data-ico="gauge"></span>缓存命中率</div>
        <div class="kpi-val">${fmtPct(ov.cache_hit)}</div>
        <div class="kpi-sub">平均速度 <b>${ov.avg_speed != null ? Math.round(ov.avg_speed) + " tok/s" : "—"}</b> · 首字 <b>${ov.avg_ttft_ms != null ? fmtMs(ov.avg_ttft_ms) : "—"}</b> · 耗时 <b>${ov.avg_latency_ms != null ? fmtMs(ov.avg_latency_ms) : "—"}</b></div>
        <div class="kpi-foot"><span class="pill ok">${fmt(ov.cache_read)} 缓存读取</span>${ov.credits ? `<span class="pill purple">积分 ${Number(ov.credits).toLocaleString("en-US", { maximumFractionDigits: 1 })}</span>` : ""}</div>
      </div>
    </div>

    <div class="card hm-card">
      <div class="card-head">
        <div>
          <div class="card-title">用量热力图</div>
          <div class="card-sub">最近 53 周的每日用量 · 颜色越深消耗越高 · ${esc(heatTotalLabel)}${heatFallback ? " · 该筛选下无 Token 记录，已按成本展示" : ""}</div>
        </div>
        <div class="card-actions">
          <div class="seg">
            <button class="${effHeat === "tokens" ? "on" : ""}" data-act="heat-metric" data-m="tokens">Tokens</button>
            <button class="${effHeat === "cost" ? "on" : ""}" data-act="heat-metric" data-m="cost">成本</button>
            <button class="${effHeat === "credits" ? "on" : ""}" data-act="heat-metric" data-m="credits">积分</button>
          </div>
        </div>
      </div>
      ${heatmapHtml(heat, effHeat)}
    </div>

    <div class="card">
      <div class="card-head">
        <div><div class="card-title">用量趋势</div><div class="card-sub">${esc(rangeLabel())} · 按客户端堆叠${trendFallback ? ` · 该筛选下无 Token 记录，已按${effTrend === "cost" ? "成本" : "积分"}展示` : ""}</div></div>
        <div class="card-actions">
          <div class="seg"><button class="${effTrend === "tokens" ? "on" : ""}" data-act="trend-metric" data-m="tokens">Tokens</button><button class="${effTrend === "cost" ? "on" : ""}" data-act="trend-metric" data-m="cost">成本</button><button class="${effTrend === "credits" ? "on" : ""}" data-act="trend-metric" data-m="credits">积分</button></div>
        </div>
      </div>
      ${stackedChartHtml(trend.days, trend.series, effTrend, state.legendHidden)}
    </div>

    <div class="card">
      <div class="tabs">
        <button class="${tab === "logs" ? "on" : ""}" data-act="usage-tab" data-tab="logs">请求日志 <span class="n">${fmtFull(reqs.total)}</span></button>
        <button class="${tab === "providers" ? "on" : ""}" data-act="usage-tab" data-tab="providers">供应商 <span class="n">${(providers || []).length}</span></button>
        <button class="${tab === "models" ? "on" : ""}" data-act="usage-tab" data-tab="models">模型 <span class="n">${(models || []).length}</span></button>
      </div>
      ${tableHtml}
    </div>
  </div>`;
}

function pageNumbers(cur, total) {
  const out = [];
  const push = p => { if (!out.includes(p)) out.push(p); };
  push(0);
  for (let p = Math.max(1, cur - 1); p <= Math.min(total - 2, cur + 1); p++) push(p);
  if (total > 1) push(total - 1);
  out.sort((a, b) => a - b);
  const res = [];
  for (let i = 0; i < out.length; i++) {
    if (i && out[i] - out[i - 1] > 1) res.push("...");
    res.push(out[i]);
  }
  return res;
}

/* ---------------- Sessions view ---------------- */
async function sessionsView(my) {
  const s = state.sessions;
  const [ov, rows] = await Promise.all([
    getJSON(`/api/overview?days=${state.days}&client=`),
    getJSON(`/api/sessions?days=${state.days}&client=${encodeURIComponent(s.client)}&q=${encodeURIComponent(s.q)}&limit=${s.limit}`),
  ]);
  if (my !== renderSeq) return "";
  const clients = ov.by_client || [];
  const chips = `<button class="chip ${!s.client ? "on" : ""}" data-act="sess-client" data-client="">全部客户端</button>`
    + clients.map(b => `<button class="chip ${s.client === b.client ? "on" : ""}" data-act="sess-client" data-client="${esc(b.client)}"><span class="dot" style="background:${esc(b.color || clientMeta(b.client).color)}"></span>${esc(b.label || clientMeta(b.client).label)}<span class="n">${fmtFull(b.calls)}</span></button>`).join("");
  return `<div class="view section-gap">
    <div class="card">
      <div class="tbl-toolbar" style="margin-bottom:0">
        <div class="search-wrap"><span class="ico" data-ico="search"></span><input class="search-input" id="sessSearch" type="search" placeholder="搜索会话标题 / 项目 / 模型…" value="${esc(s.q)}" style="width:280px"></div>
        <div class="spacer"></div>
        <span class="muted" style="font-size:11.5px">${esc(rangeLabel())} · 共 ${fmtFull(rows.length)} 个会话${rows.length >= s.limit ? "+" : ""}</span>
      </div>
      <div class="chips mt12">${chips}</div>
    </div>
    <div class="card">
      <div class="sess-list">${rows.length ? rows.map(sessRowHtml).join("") : emptyHtml("暂无会话", "在所选时间范围与筛选条件下没有会话记录")}</div>
      ${rows.length >= s.limit ? `<div class="mt12" style="display:flex;justify-content:center"><button class="btn" data-act="sess-more">加载更多</button></div>` : ""}
    </div>
  </div>`;
}

/* ---------------- Agents view ---------------- */
async function agentsView(my) {
  const [ag, health] = await Promise.all([getJSON("/api/agents"), getJSON("/api/health")]);
  if (my !== renderSeq) return "";
  state.agents = ag;
  paintCounts(ag);
  const sm = ag.summary || {};
  const installed = (ag.clients || []).filter(c => c.installed && c.status !== "detected" || c.status === "active");
  const active = installed.filter(c => c.status === "active");
  const idle = installed.filter(c => c.status !== "active");
  const detected = (ag.clients || []).filter(c => c.status === "detected" || !c.installed);
  const statusLabel = st => st === "active" ? ["ok", "采集中"] : st === "idle" ? ["info", "已检测 · 暂无用量"] : st === "detected" ? ["warn", "仅发现"] : ["muted", "未安装"];
  const capsLabel = { usage: "用量", sessions: "会话", skills: "技能", mcp: "MCP", plugins: "插件", prompts: "提示词" };
  const card = c => {
    const [cls, txt] = statusLabel(c.status);
    const u = c.usage || {}, n = c.counts || {};
    const monogram = (c.short || c.label || "?").replace(/[^A-Za-z0-9\u4e00-\u9fa5]/g, "").slice(0, 2).toUpperCase();
    return `<div class="agent-card ${c.status === "active" ? "" : "dim"}" style="--c:${esc(c.color)}">
      <div class="agent-head">
        <div class="agent-logo">${esc(monogram)}</div>
        <div class="agent-name"><strong>${esc(c.label)}</strong><span>${esc(c.vendor || "")}${c.note ? " · " + esc(c.note) : ""}</span></div>
        <span class="pill ${cls}">${txt}</span>
      </div>
      <div class="agent-stats">
        <div class="agent-stat"><div class="k">请求</div><div class="v">${fmtFull(u.calls || 0)}</div></div>
        <div class="agent-stat"><div class="k">Tokens</div><div class="v">${fmt(u.tokens || 0)}</div></div>
        <div class="agent-stat"><div class="k">成本</div><div class="v">${fmtMoney(u.cost || 0)}</div></div>
        <div class="agent-stat"><div class="k">会话</div><div class="v">${fmtFull(n.sessions || 0)}</div></div>
      </div>
      <div class="cap-list">
        ${(c.capabilities || []).map(cap => `<span class="cap ${cap === "usage" ? "hot" : ""}">${esc(capsLabel[cap] || cap)}</span>`).join("")}
        ${n.skills ? `<span class="cap">技能 ${n.skills}</span>` : ""}
        ${n.mcp ? `<span class="cap">MCP ${n.mcp}</span>` : ""}
        ${n.plugins ? `<span class="cap">插件 ${n.plugins}</span>` : ""}
        ${n.prompts ? `<span class="cap">提示词 ${n.prompts}</span>` : ""}
        ${u.credits ? `<span class="cap" style="background:var(--purple-soft);color:var(--purple)">积分 ${fmtCredits(u.credits)}</span>` : ""}
      </div>
      <div class="agent-foot">
        <span class="agent-path" title="${esc(c.path || "")}">${esc(c.path || "—")}</span>
        ${c.status === "active" || u.calls ? `<button class="btn sm" data-act="agent-usage" data-client="${esc(c.id)}">查看用量</button>` : ""}
        ${u.calls ? `<button class="btn sm ghost" data-act="agent-sessions" data-client="${esc(c.id)}">会话</button>` : ""}
      </div>
    </div>`;
  };
  const sources = (health.sources || []).map(s => `<tr><td><span class="tag">${esc(s.client || "-")}</span></td><td class="num">${fmtFull(s.files || 0)}</td><td class="num">${fmtFull(s.events || 0)}</td><td class="num">${s.ts ? ago(s.ts * 1000) : "—"}</td></tr>`).join("");
  const errors = (health.recent_errors || []).map(e => `<div class="sub-line" style="font-size:11.5px;color:var(--muted)"><span class="tag">${esc(e.client || "")}</span> ${esc(e.errors || "")}</div>`).join("");
  return `<div class="view section-gap">
    <div class="kpis five">
      <div class="kpi"><div class="kpi-top"><span class="ico" data-ico="cpu"></span>已发现客户端</div><div class="kpi-val">${sm.clients_installed || 0}<small> / ${sm.clients_total || 0}</small></div><div class="kpi-sub">本机已检测到 ${sm.clients_active || 0} 个正在产出用量</div></div>
      <div class="kpi"><div class="kpi-top"><span class="ico" data-ico="zap"></span>累计请求</div><div class="kpi-val">${fmt(sm.calls || 0)}</div><div class="kpi-sub">全部客户端历史累计</div></div>
      <div class="kpi"><div class="kpi-top"><span class="ico" data-ico="spark"></span>技能 Skills</div><div class="kpi-val">${sm.skills || 0}</div><div class="kpi-sub">跨客户端去重后的技能数</div></div>
      <div class="kpi"><div class="kpi-top"><span class="ico" data-ico="plug"></span>MCP 服务</div><div class="kpi-val">${sm.mcp || 0}</div><div class="kpi-sub">插件 ${sm.plugins || 0} · 提示词 ${sm.prompts || 0}</div></div>
      <div class="kpi"><div class="kpi-top"><span class="ico" data-ico="coin"></span>累计成本 / 积分</div><div class="kpi-val">${fmtMoney(sm.cost || 0)}</div><div class="kpi-sub">积分 <b>${Number(sm.credits || 0).toLocaleString("en-US", { maximumFractionDigits: 1 })}</b></div></div>
    </div>

    <div>
      <div class="section-title">正在产出用量的客户端 <span class="muted">${active.length} 个 · 点击查看对应用量</span></div>
      <div class="agents-grid">${active.map(card).join("") || emptyHtml("尚未采集到用量", "发起一次 AI 对话后会自动出现在这里")}</div>
    </div>

    ${idle.length ? `<div>
      <div class="section-title">已安装 · 暂无用量记录 <span class="muted">${idle.length} 个</span></div>
      <div class="agents-grid">${idle.map(card).join("")}</div>
    </div>` : ""}

    ${detected.length ? `<div>
      <div class="section-title">未接入 / 仅发现 <span class="muted">${detected.length} 个</span></div>
      <div class="agents-grid">${detected.map(card).join("")}</div>
    </div>` : ""}

    <div class="grid g2">
      <div class="card">
        <div class="card-head"><div><div class="card-title">采集源状态</div><div class="card-sub">每个数据源最近一次落库的文件数、事件数与时间</div></div></div>
        <div class="table-wrap"><table class="data compact"><thead><tr><th>来源</th><th class="num">文件</th><th class="num">事件</th><th class="num">最近扫描</th></tr></thead>
          <tbody>${sources || `<tr><td colspan="4">${emptyHtml("尚未扫描", "点击右上角「重新同步」开始采集")}</td></tr>`}</tbody></table></div>
        ${errors ? `<div class="mt12"><div class="card-sub mb8">最近的采集告警</div>${errors}</div>` : ""}
      </div>
      <div class="card">
        <div class="card-head"><div><div class="card-title">检查过的数据位置</div><div class="card-sub">启动时会自动探测这些路径</div></div></div>
        <div class="kv-list">${(ag.checked || []).map(c => `<div class="kv"><span>${esc(clientMeta(c.client).label)}</span><span style="color:${c.exists ? "var(--green)" : "var(--muted)"}">${c.exists ? "✓ " : "· "}${esc(c.path)}</span></div>`).join("")}</div>
      </div>
    </div>
  </div>`;
}

/* ---------------- Assets views ---------------- */
function assetSummary(items, key) {
  /* reserved for future */
  return "";
}

async function skillsView(my) {
  const c = state.skills.client;
  const data = await getJSON(`/api/skills${c ? "?client=" + encodeURIComponent(c) : ""}`);
  if (my !== renderSeq) return "";
  const items = data.items || [];
  const by = data.by_client || {};
  const clients = Object.keys(by);
  const shared = items.filter(i => (i.clients || []).length > 1).length;
  const allClients = (state.meta && state.meta.clients) || [];
  const chips = `<button class="chip ${!c ? "on" : ""}" data-act="skills-client" data-client="">全部</button>`
    + clients.sort().map(cid => `<button class="chip ${c === cid ? "on" : ""}" data-act="skills-client" data-client="${esc(cid)}"><span class="dot" style="background:${esc(clientMeta(cid).color)}"></span>${esc(clientMeta(cid).label)}<span class="n">${by[cid]}</span></button>`).join("");
  const cat = items.map(it => {
    const inst = it.installs || [];
    const first = inst[0] || {};
    return `<div class="asset-card" data-act="open-skill" data-path="${esc(first.path || "")}" data-name="${esc(it.name)}">
      <div class="asset-top">
        <div class="asset-icon" style="color:var(--accent-2)">${ICONS.spark}</div>
        <div class="asset-title" title="${esc(it.name)}">${esc(it.name)}</div>
        ${it.version ? `<span class="tag">v${esc(it.version)}</span>` : ""}
      </div>
      <div class="asset-desc">${esc(it.description || "（这个技能没有写 description）")}</div>
      <div class="asset-meta">
        ${(it.clients || []).map(cid => `<span class="pill muted" style="background:color-mix(in srgb, ${esc(clientMeta(cid).color)} 14%, transparent);color:${esc(clientMeta(cid).color)}">${esc(clientMeta(cid).label)}</span>`).join("")}
        ${inst.length > 1 ? `<span class="tag">${inst.length} 份副本</span>` : ""}
        <span class="muted" style="font-size:10.5px;margin-left:auto">${first.modified ? fmtDate(first.modified * 1000) : ""}</span>
      </div>
      <div class="asset-path" title="${esc(first.path || "")}">${esc(first.path || "")}</div>
    </div>`;
  }).join("");
  return `<div class="view section-gap">
    <div class="kpis">
      <div class="kpi"><div class="kpi-top"><span class="ico" data-ico="spark"></span>技能总数</div><div class="kpi-val">${data.count || 0}</div><div class="kpi-sub">按名称去重后的技能</div></div>
      <div class="kpi"><div class="kpi-top"><span class="ico" data-ico="layers"></span>安装副本</div><div class="kpi-val">${data.installs || 0}</div><div class="kpi-sub">分布在 ${clients.length} 个客户端目录</div></div>
      <div class="kpi"><div class="kpi-top"><span class="ico" data-ico="cpu"></span>覆盖客户端</div><div class="kpi-val">${clients.length}<small> / ${allClients.length}</small></div><div class="kpi-sub">Claude · Qoder · dsh · WorkBuddy · Codex…</div></div>
      <div class="kpi"><div class="kpi-top"><span class="ico" data-ico="check"></span>跨客户端共享</div><div class="kpi-val">${shared}</div><div class="kpi-sub">同时在 2 个及以上客户端安装</div></div>
    </div>
    <div class="card" style="padding:12px 14px">
      <div class="chips">${chips}<span class="muted" style="margin-left:auto;font-size:11.5px">点击技能卡片查看完整 SKILL.md</span></div>
    </div>
    <div class="assets-grid">${cat || emptyHtml("尚未发现技能", "在 ~/.claude/skills、~/.qoder-cn/skills、~/.dsh/skills 等目录放入含 SKILL.md 的技能文件夹即可自动出现")}</div>
  </div>`;
}

async function mcpView(my) {
  const c = state.mcp.client;
  const data = await getJSON(`/api/mcp${c ? "?client=" + encodeURIComponent(c) : ""}`);
  if (my !== renderSeq) return "";
  const items = data.items || [];
  const by = data.by_client || {};
  const clients = Object.keys(by);
  const httpCount = items.filter(it => (it.transports || []).some(t => t !== "stdio")).length;
  const chips = `<button class="chip ${!c ? "on" : ""}" data-act="mcp-client" data-client="">全部</button>`
    + clients.map(cid => `<button class="chip ${c === cid ? "on" : ""}" data-act="mcp-client" data-client="${esc(cid)}"><span class="dot" style="background:${esc(clientMeta(cid).color)}"></span>${esc(clientMeta(cid).label)}<span class="n">${by[cid]}</span></button>`).join("");
  const cards = items.map(it => {
    const entries = (it.entries || []).map(e => {
      let body = "";
      if (e.command) body += `<div><span class="k">命令</span><b>${esc(e.command)}</b> ${(e.args || []).map(a => esc(a)).join(" ")}</div>`;
      if (e.url) body += `<div><span class="k">地址</span>${esc(e.url)}</div>`;
      if ((e.env_keys || []).length) body += `<div><span class="k">环境变量</span>${e.env_keys.map(k => `<span class="tag">${esc(k)}</span>`).join(" ")}</div>`;
      if ((e.header_keys || []).length) body += `<div><span class="k">请求头</span>${e.header_keys.map(k => `<span class="tag">${esc(k)}</span>`).join(" ")}</div>`;
      return `<div class="mcp-entry">
        <div class="row1">
          <span class="client-badge"><i style="background:${esc(clientMeta(e.client).color)}"></i>${esc(clientMeta(e.client).label)}</span>
          <span class="pill ${e.transport === "stdio" ? "info" : "purple"}">${esc(e.transport || "unknown")}</span>
          ${e.enabled ? '<span class="pill ok">启用</span>' : '<span class="pill muted">禁用</span>'}
          <span class="asset-path" style="margin-left:auto" title="${esc(e.source || "")}">${esc((e.source || "").split(/[\\/]/).slice(-2).join("/"))}</span>
        </div>
        ${body ? `<div class="mcp-cmd">${body}</div>` : ""}
      </div>`;
    }).join("");
    return `<div class="asset-card static">
      <div class="asset-top">
        <div class="asset-icon" style="color:var(--blue)">${ICONS.plug}</div>
        <div class="asset-title" title="${esc(it.name)}">${esc(it.name)}</div>
        <span class="tag">${(it.transports || []).join(" / ")}</span>
      </div>
      ${it.description ? `<div class="asset-desc">${esc(it.description)}</div>` : ""}
      ${entries}
    </div>`;
  }).join("");
  return `<div class="view section-gap">
    <div class="kpis">
      <div class="kpi"><div class="kpi-top"><span class="ico" data-ico="plug"></span>MCP 服务</div><div class="kpi-val">${data.count || 0}</div><div class="kpi-sub">跨客户端去重后的服务数</div></div>
      <div class="kpi"><div class="kpi-top"><span class="ico" data-ico="cpu"></span>覆盖客户端</div><div class="kpi-val">${clients.length}</div><div class="kpi-sub">${esc(clients.map(cid => clientMeta(cid).label).join(" · ") || "—")}</div></div>
      <div class="kpi"><div class="kpi-top"><span class="ico" data-ico="zap"></span>远程服务</div><div class="kpi-val">${httpCount}</div><div class="kpi-sub">HTTP / SSE 传输</div></div>
      <div class="kpi"><div class="kpi-top"><span class="ico" data-ico="shield"></span>隐私保护</div><div class="kpi-val">只读</div><div class="kpi-sub">环境变量与请求头仅展示键名</div></div>
    </div>
    <div class="warn-banner"><span class="ico" data-ico="shield" style="margin-top:1px"></span><div>MCP 配置从各客户端的 <b>mcp.json / settings.json / config.toml</b> 只读汇总。<b>环境变量、请求头、URL 中的敏感参数只显示名称或打码</b>，密钥不会出现在面板与接口里。</div></div>
    <div class="card" style="padding:12px 14px"><div class="chips">${chips}</div></div>
    <div class="assets-grid">${cards || emptyHtml("尚未发现 MCP 服务", "在 ~/.claude.json、~/.qoder-cn/settings.json、~/.workbuddy/mcp.json、~/.codex/config.toml 等位置配置 mcpServers 后会自动出现")}</div>
  </div>`;
}

async function pluginsView(my) {
  const c = state.plugins.client;
  const data = await getJSON(`/api/plugins${c ? "?client=" + encodeURIComponent(c) : ""}`);
  if (my !== renderSeq) return "";
  const items = data.items || [];
  const by = data.by_client || {};
  const clients = Object.keys(by);
  const enabled = items.filter(i => i.enabled).length;
  const chips = `<button class="chip ${!c ? "on" : ""}" data-act="plugins-client" data-client="">全部</button>`
    + clients.map(cid => `<button class="chip ${c === cid ? "on" : ""}" data-act="plugins-client" data-client="${esc(cid)}"><span class="dot" style="background:${esc(clientMeta(cid).color)}"></span>${esc(clientMeta(cid).label)}<span class="n">${by[cid]}</span></button>`).join("");
  const rows = items.map(it => `<tr>
    <td><div class="cell-main">${esc(it.name)}</div><div class="sub mono">${esc(it.id)}</div></td>
    <td><span class="chips">${(it.clients || []).map(cid => `<span class="client-badge"><i style="background:${esc(clientMeta(cid).color)}"></i>${esc(clientMeta(cid).label)}</span>`).join("")}</span></td>
    <td>${it.enabled ? '<span class="pill ok">已启用</span>' : '<span class="pill muted">未启用</span>'}</td>
    <td class="num">${esc(it.version ? "v" + it.version : "—")}</td>
    <td class="nowrap">${esc(it.marketplace || "—")}</td>
    <td><div class="asset-path" title="${esc((it.installs[0] || {}).install_path || "")}">${esc((it.installs[0] || {}).install_path || "—")}</div></td>
  </tr>`).join("");
  return `<div class="view section-gap">
    <div class="kpis">
      <div class="kpi"><div class="kpi-top"><span class="ico" data-ico="box"></span>插件总数</div><div class="kpi-val">${data.count || 0}</div><div class="kpi-sub">按插件 ID 去重</div></div>
      <div class="kpi"><div class="kpi-top"><span class="ico" data-ico="check"></span>已启用</div><div class="kpi-val">${enabled}</div><div class="kpi-sub">在至少一个客户端启用</div></div>
      <div class="kpi"><div class="kpi-top"><span class="ico" data-ico="cpu"></span>覆盖客户端</div><div class="kpi-val">${clients.length}</div><div class="kpi-sub">${esc(clients.map(cid => clientMeta(cid).label).join(" · ") || "—")}</div></div>
      <div class="kpi"><div class="kpi-top"><span class="ico" data-ico="shield"></span>只读盘点</div><div class="kpi-val">安全</div><div class="kpi-sub">不修改任何客户端插件配置</div></div>
    </div>
    <div class="card" style="padding:12px 14px"><div class="chips">${chips}</div></div>
    <div class="card" style="padding:8px">
      <div class="table-wrap" style="border:0">
        <table class="data compact"><thead><tr><th>插件</th><th>客户端</th><th>状态</th><th class="num">版本</th><th>市场</th><th>安装路径</th></tr></thead>
        <tbody>${rows || `<tr><td colspan="6">${emptyHtml("尚未发现插件", "在 Qoder 插件市场、ZCode、Claude、Codex 中安装插件后会自动同步列出")}</td></tr>`}</tbody></table>
      </div>
    </div>
  </div>`;
}

async function promptsView(my) {
  const data = await getJSON("/api/prompts");
  if (my !== renderSeq) return "";
  const items = data.items || [];
  const by = data.by_client || {};
  const clients = Object.keys(by);
  const cards = items.map(it => `<div class="asset-card" data-act="open-prompt" data-path="${esc(it.path)}" data-name="${esc(it.name)}">
    <div class="asset-top">
      <div class="asset-icon" style="color:var(--teal)">${ICONS.terminal}</div>
      <div class="asset-title" title="${esc(it.name)}">${esc(it.name)}</div>
      <span class="tag">${esc(it.command)}</span>
    </div>
    <div class="asset-desc">${esc(it.description || it.preview || "（没有描述）")}</div>
    <div class="asset-meta"><span class="client-badge"><i style="background:${esc(clientMeta(it.client).color)}"></i>${esc(it.client_label)}</span><span class="muted" style="font-size:10.5px;margin-left:auto">${fmtDate(it.modified * 1000)}</span></div>
    <div class="asset-path" title="${esc(it.path)}">${esc(it.path)}</div>
  </div>`).join("");
  return `<div class="view section-gap">
    <div class="kpis">
      <div class="kpi"><div class="kpi-top"><span class="ico" data-ico="terminal"></span>提示词 / 命令</div><div class="kpi-val">${data.count || 0}</div><div class="kpi-sub">自定义斜杠命令与提示词模板</div></div>
      <div class="kpi"><div class="kpi-top"><span class="ico" data-ico="cpu"></span>覆盖客户端</div><div class="kpi-val">${clients.length}</div><div class="kpi-sub">${esc(clients.map(cid => clientMeta(cid).label).join(" · ") || "—")}</div></div>
      <div class="kpi"><div class="kpi-top"><span class="ico" data-ico="book"></span>存放位置</div><div class="kpi-val" style="font-size:15px">commands / prompts</div><div class="kpi-sub">~/.claude/commands · ~/.codex/prompts · ~/.qoder/commands</div></div>
      <div class="kpi"><div class="kpi-top"><span class="ico" data-ico="shield"></span>只读盘点</div><div class="kpi-val">安全</div><div class="kpi-sub">不修改任何提示词文件</div></div>
    </div>
    <div class="assets-grid">${cards || emptyHtml("尚未发现自定义提示词", "把 Markdown 文件放进 <b>~/.claude/commands</b>、<b>~/.codex/prompts</b>、<b>~/.qoder/commands</b> 等目录后会自动出现在这里。")}</div>
  </div>`;
}

/* ---------------- Pricing view ---------------- */
function priceColor(id) {
  const palette = ["#d9542b", "#2f6fd0", "#0f8f84", "#6c5ce7", "#b7791f", "#c0392b", "#1f8a5b", "#8b5cf6", "#0ea5e9", "#f97316"];
  let h = 0;
  for (const ch of String(id || "")) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return palette[h % palette.length];
}
function priceMoney(v, symbol) {
  if (v === null || v === undefined) return '<span class="price-cell na">—</span>';
  const n = Number(v);
  let txt;
  if (n >= 1000) txt = n.toLocaleString("en-US");
  else if (Number.isInteger(n)) txt = String(n);
  else if (n >= 1) txt = n.toFixed(2).replace(/0+$/, "").replace(/\.$/, "");
  else txt = n.toFixed(4).replace(/0+$/, "").replace(/\.$/, "");
  return `<span class="price-cell">${esc(symbol)}${txt}</span>`;
}
function altPrice(v, currency) {
  const rate = state.fx && Number(state.fx.usd_cny);
  if (v === null || v === undefined || !rate) return "";
  const isUSD = currency === "USD";
  const conv = isUSD ? Number(v) * rate : Number(v) / rate;
  const symbol = isUSD ? "¥" : "$";
  let txt;
  if (conv >= 1000) txt = conv.toFixed(0);
  else if (conv >= 1) txt = conv.toFixed(2);
  else if (conv >= 0.01) txt = conv.toFixed(3);
  else txt = conv.toFixed(4);
  txt = txt.replace(/(\.\d*?)0+$/, "$1").replace(/\.$/, "");
  return `<span class="alt">≈ ${symbol}${txt}</span>`;
}
async function pricingView(my) {
  const [cat] = await Promise.all([getJSON("/api/catalog"), state.fx ? null : getJSON("/api/fx").catch(() => null)]);
  if (my !== renderSeq) return "";
  state.pricing.data = cat;
  return renderPricingHtml(cat);
}
function renderPricingHtml(d) {
  const sum = d.summary || {};
  const provs = d.providers || [];
  const st = state.pricing;
  const q = (st.q || "").toLowerCase();
  const rows = (d.models || []).filter(r =>
    (!st.provider || r.provider_id === st.provider) &&
    (!st.cur || r.currency === st.cur) &&
    (!q || (r.model + " " + r.model_id + " " + r.provider).toLowerCase().includes(q))
  );
  const trs = rows.map(r => {
    const badge = r.verified ? '<span class="pill ok">已核实</span>' : '<span class="pill warn">待核对</span>';
    return `<tr>
      <td><span class="client-badge"><i style="background:${priceColor(r.provider_id)}"></i>${esc(r.provider)}</span></td>
      <td><div class="cell-model">${esc(r.model)}</div><div class="sub mono">${esc(r.model_id)}</div></td>
      <td class="mono">${esc(r.context)}</td>
      <td class="num">${priceMoney(r.input, r.symbol)}${altPrice(r.input, r.currency)}</td>
      <td class="num">${priceMoney(r.output, r.symbol)}${altPrice(r.output, r.currency)}</td>
      <td class="num">${priceMoney(r.cache_read, r.symbol)}${altPrice(r.cache_read, r.currency)}</td>
      <td>${badge}${r.note ? `<div class="sub">${esc(r.note)}</div>` : ""}</td>
      <td>${r.pricing_url ? `<a class="src-link" href="${esc(r.pricing_url)}" target="_blank" rel="noopener">官网 ↗</a>` : "—"}</td>
    </tr>`;
  }).join("");
  const f = state.fx;
  let fxLine = "";
  if (f) {
    let when = "";
    if (f.as_of) { const dt = new Date(f.as_of); when = isNaN(dt.getTime()) ? String(f.as_of) : dt.toLocaleString("zh-CN", { hour12: false }); }
    const flag = f.fallback ? "（内置参考值）" : (f.stale ? "（沿用上次缓存）" : "");
    fxLine = `<span class="fx-note">汇率 1 USD = <b>${Number(f.usd_cny).toFixed(4)}</b> CNY · ${esc(f.source || "")}${flag}${when ? " · " + esc(when) : ""} <button data-act="fx-refresh">刷新汇率</button></span>`;
  }
  const meta = d.meta || {};
  return `<div class="view section-gap">
    <div class="kpis">
      <div class="kpi"><div class="kpi-top"><span class="ico" data-ico="cpu"></span>平台</div><div class="kpi-val">${sum.providers || 0}</div><div class="kpi-sub">官方定价页来源</div></div>
      <div class="kpi"><div class="kpi-top"><span class="ico" data-ico="tag"></span>型号</div><div class="kpi-val">${sum.models || 0}</div><div class="kpi-sub">已录入单价的型号</div></div>
      <div class="kpi"><div class="kpi-top"><span class="ico" data-ico="check"></span>已核实</div><div class="kpi-val">${sum.verified_models || 0}</div><div class="kpi-sub">直接读取官网页面</div></div>
      <div class="kpi"><div class="kpi-top"><span class="ico" data-ico="alert"></span>待核对</div><div class="kpi-val">${sum.pending_models || 0}</div><div class="kpi-sub">网络受限时为上次已知值</div></div>
    </div>
    <div class="card">
      <div class="tbl-toolbar">
        <div class="search-wrap"><span class="ico" data-ico="search"></span><input class="search-input" id="priceSearch" type="search" placeholder="搜索平台 / 型号…" value="${esc(st.q)}" style="width:230px"></div>
        <div class="chips" id="providerChips">
          <button class="chip ${!st.provider ? "on" : ""}" data-act="price-prov" data-prov="">全部平台</button>
          ${provs.map(p => `<button class="chip ${st.provider === p.id ? "on" : ""}" data-act="price-prov" data-prov="${esc(p.id)}">${esc(p.name)}<span class="n">${p.models}</span></button>`).join("")}
        </div>
        <div class="spacer"></div>
        <div class="seg"><button class="${!st.cur ? "on" : ""}" data-act="price-cur" data-cur="">全部</button><button class="${st.cur === "USD" ? "on" : ""}" data-act="price-cur" data-cur="USD">USD</button><button class="${st.cur === "CNY" ? "on" : ""}" data-act="price-cur" data-cur="CNY">CNY</button></div>
      </div>
      <div class="table-wrap"><table class="data">
        <thead><tr><th>平台</th><th>模型</th><th>上下文</th><th class="num">输入 / 1M</th><th class="num">输出 / 1M</th><th class="num">缓存命中 / 1M</th><th>核实状态</th><th>来源</th></tr></thead>
        <tbody>${trs || `<tr><td colspan="8">${emptyHtml("没有匹配的型号", "换一个关键词或平台筛选试试")}</td></tr>`}</tbody>
      </table></div>
      <div class="price-meta mt12">${fxLine}<br>${esc(meta.note || "")}${meta.updated ? `<br>数据整理于 ${esc(meta.updated)}` : ""}</div>
    </div>
  </div>`;
}

/* ---------------- Feeds view ---------------- */
const SRC_COLOR = {
  anthropic: "#c4633f", kimi: "#3f5fd8", minimax: "#6b4fd8", deepseek: "#2f5fd0",
  openai: "#0f8f78", qwen: "#5a52d5", nvidia: "#5f9c00", msr: "#0b6bcb",
  together: "#0f5fd0", mit: "#a31f34", apple: "#3a3a3a",
  "arxiv-cl": "#b31b1b", "arxiv-lg": "#b31b1b", "models-cn": "#b31b1b", "models-en": "#b31b1b",
  deepmind: "#2b6fd4", googleai: "#2b6fd4", meta: "#0b5fd8", mistral: "#d9540f",
  xai: "#3a3a3a", cohere: "#2f6f5c", hf: "#c98a00", "hf-papers": "#c98a00",
  perplexity: "#12707c", tensorflow: "#d96a00", "aws-ml": "#c47f00",
};
function srcColor(id) { return SRC_COLOR[id] || "#a8422a"; }

async function feedsView(my) {
  const f = state.feeds;
  const d = await getJSON("/api/blogs");
  if (my !== renderSeq) return "";
  f.data = d;
  if (!d || !d.count) {
    if (!f.autoTried && !d.fetched_at) { f.autoTried = true; setTimeout(() => { refreshFeeds(true); }, 100); }
    return `<div class="view section-gap">
      <div class="card">${emptyHtml("还没有技术动态缓存", "点击下方按钮抓取 26 个官方源（厂商博客 + arXiv 论文），约需 20 秒；抓取失败也会保留上次内容。")}
      <div class="mt12" style="display:flex;justify-content:center"><button class="btn primary" data-act="feeds-refresh" ${f.refreshing ? "disabled" : ""}>${f.refreshing ? "正在抓取…" : "抓取最新动态"}</button></div></div>
    </div>`;
  }
  return renderFeedsHtml(d);
}

async function refreshFeeds(force) {
  if (state.feeds.refreshing) return;
  state.feeds.refreshing = true;
  if (state.view === "feeds") renderCurrent(true);
  try {
    const d = await postJSON("/api/blogs/refresh", 90000);
    state.feeds.data = d;
    const st = d.stats || {};
    toast(d.count ? `已更新 ${d.count} 条 · ${st.sources_ok || 0}/${st.sources || 0} 个来源在线` : "未获取到内容");
  } catch (e) {
    toast("抓取失败：" + e.message + " · 请检查网络后重试", "err");
  } finally {
    state.feeds.refreshing = false;
    if (state.view === "feeds") renderCurrent(true);
  }
}

function renderFeedsHtml(d) {
  const f = state.feeds;
  const posts = d.posts || [];
  const feeds = d.feeds || [];
  const stats = d.stats || {};
  const online = feeds.filter(x => x.ok).length;
  const papers = stats.papers != null ? stats.papers : posts.filter(p => p.kind === "paper").length;
  const blogs = stats.blogs != null ? stats.blogs : posts.length - papers;
  const fetchedTxt = d.fetched_at ? `上次抓取 ${new Date(d.fetched_at * 1000).toLocaleString("zh-CN", { hour12: false })}` : "尚未抓取";
  const CORE = ["anthropic", "kimi", "minimax", "deepseek", "openai", "qwen"];
  const TECH = /claude|model|agent|api|bench|context|reason|safety|coding|research|mcp|sonnet|opus|haiku|k2|k3|m2|m3|v3|v4|qwen|turbo|thinking/i;
  const focus = [];
  CORE.forEach(id => {
    const list = posts.filter(p => p.source_id === id && p.kind === "blog");
    if (list.length) focus.push(list.find(p => TECH.test(p.title)) || list[0]);
  });
  const showFocus = !f.kind && !f.source && focus.length >= 3;
  const focusHtml = showFocus ? `<div class="feed-focus">${focus.map(p => {
    const when = p.published ? new Date(p.published * 1000).toLocaleDateString("zh-CN", { month: "2-digit", day: "2-digit" }) : "";
    return `<a class="fcard" href="${esc(p.url)}" target="_blank" rel="noopener" style="--c:${srcColor(p.source_id)}">
      <span class="top"><i></i><b>${esc(p.source)}</b><span>${when}</span></span>
      <h5>${esc(p.title)}</h5>
    </a>`;
  }).join("")}</div>` : "";
  const counts = {};
  posts.forEach(p => { counts[p.source_id] = (counts[p.source_id] || 0) + 1; });
  const active = feeds.filter(x => x.ok || counts[x.id]).sort((a, b) => (a.order == null ? 99 : a.order) - (b.order == null ? 99 : b.order));
  const idle = feeds.filter(x => !x.ok && !counts[x.id]);
  const shownFeeds = f.showAll ? active : active.slice(0, 12);
  let chips = `<button class="fchip ${!f.source ? "on" : ""}" data-act="feed-source" data-src="">全部<span class="n">${posts.length} 篇</span></button>`;
  chips += shownFeeds.map(x => `<button class="fchip ${f.source === x.id ? "on" : ""} ${x.ok ? "" : "bad"}" data-act="feed-source" data-src="${esc(x.id)}" title="${esc(x.error || x.home || "")}"><i class="d" style="background:${srcColor(x.id)}"></i>${esc(x.name)}<span class="n">${counts[x.id] ? counts[x.id] + " 篇" : (x.ok ? "0 篇" : "离线")}</span></button>`).join("");
  if (active.length > 12) chips += `<button class="fchip more" data-act="feed-more-sources">${f.showAll ? "收起" : `展开全部 ${active.length} 个来源`}</button>`;
  if (idle.length) chips += `<span class="fchip bad" title="当前网络下不可达：${esc(idle.map(x => x.name).join("、"))}"><i class="d" style="background:var(--muted)"></i>另有 ${idle.length} 个海外源离线</span>`;
  let shown = posts;
  if (f.kind) shown = shown.filter(p => p.kind === f.kind);
  if (f.source) shown = shown.filter(p => p.source_id === f.source);
  const pageData = shown.slice(0, f.limit);
  const cards = pageData.map(p => {
    const when = p.published ? new Date(p.published * 1000).toLocaleDateString("zh-CN") : "";
    const isPaper = p.kind === "paper";
    return `<a class="bcard" href="${esc(p.url)}" target="_blank" rel="noopener">
      <div class="meta"><span class="badge" style="--c:${srcColor(p.source_id)}">${esc(p.source)}</span><span class="kind ${isPaper ? "paper" : ""}">${isPaper ? "PAPER" : "BLOG"}</span>${p.org ? `<span class="org">${esc(p.org)}</span>` : ""}${when ? `<span>${when}</span>` : ""}</div>
      <h4>${esc(p.title)}</h4>
      ${p.summary ? `<p>${esc(p.summary)}</p>` : ""}
    </a>`;
  }).join("");
  const rest = shown.length - pageData.length;
  return `<div class="view section-gap">
    <div class="card">
      <div class="tbl-toolbar" style="margin-bottom:10px">
        <div class="feed-stats">
          <div class="it"><span class="k">总条目</span><span class="v">${posts.length}<small>篇</small></span></div>
          <div class="it"><span class="k">官方博客</span><span class="v">${blogs}<small>篇</small></span></div>
          <div class="it"><span class="k">论文</span><span class="v">${papers}<small>篇</small></span></div>
          <div class="it"><span class="k">来源在线</span><span class="v">${online}<small>/ ${feeds.length}</small></span></div>
        </div>
        <div class="spacer"></div>
        <span class="muted" style="font-size:11.5px">${esc(fetchedTxt)}</span>
        <button class="btn primary sm ${f.refreshing ? "busy" : ""}" data-act="feeds-refresh"><span data-ico="refresh"></span>${f.refreshing ? "抓取中…" : "抓取最新"}</button>
      </div>
      <div class="seg">
        <button class="${!f.kind ? "on" : ""}" data-act="feed-kind" data-kind="">全部 ${posts.length}</button>
        <button class="${f.kind === "blog" ? "on" : ""}" data-act="feed-kind" data-kind="blog">博客 ${blogs}</button>
        <button class="${f.kind === "paper" ? "on" : ""}" data-act="feed-kind" data-kind="paper">论文 ${papers}</button>
      </div>
    </div>
    ${focusHtml}
    <div class="feed-chips">${chips}</div>
    <div class="feed-grid">${cards || `<div class="card" style="grid-column:1/-1">${emptyHtml("这个筛选下没有内容", "换一个类型或来源看看")}</div>`}</div>
    ${rest > 0 ? `<div style="display:flex;justify-content:center"><button class="btn" data-act="feed-more">加载更多（还有 ${rest} 条）</button></div>` : ""}
  </div>`;
}

/* ---------------- Settings view ---------------- */
function creditPricingHtml(cp) {
  if (!cp || !(cp.items || []).length) return "";
  const cards = cp.items.map(it => {
    const sym = it.symbol || (it.currency === "CNY" ? "¥" : "$");
    const unit = it.unit_price != null ? Number(it.unit_price).toFixed(it.currency === "CNY" ? 4 : 5).replace(/0+$/, "").replace(/\.$/, "") : "—";
    const plans = (it.plans || []).map(pl => {
      const u = pl.unit_price != null ? Number(pl.unit_price).toFixed(it.currency === "CNY" ? 4 : 5).replace(/0+$/, "").replace(/\.$/, "") : "—";
      return `<button class="credit-plan ${pl.selected ? "on" : ""}" data-act="credit-plan" data-client="${esc(it.client)}" data-plan="${esc(pl.id)}" title="${esc(pl.note || "")}">
        <b>${esc(pl.name)}</b>
        <span>${sym}${pl.price % 1 === 0 ? pl.price : pl.price} / ${fmtFull(pl.credits)} Credits</span>
        <em>折合 ${sym}${u} / 积分</em>
      </button>`;
    }).join("");
    const customOn = it.plan === "custom";
    const sources = (it.sources || []).map(src => `<a class="link" href="${esc(src.url)}" target="_blank" rel="noopener">${esc(src.name)} ↗</a>`).join(" · ");
    return `<div class="credit-block">
      <div class="credit-head">
        <div>
          <div class="credit-title">${esc(it.label)} <span class="pill purple">${esc(it.plan_name || "未选择")}</span></div>
          <div class="card-sub">当前口径：${sym}${unit} / 积分${it.unit_price_cny != null && it.currency !== "CNY" ? `（≈ ¥${Number(it.unit_price_cny).toFixed(4)} / 积分）` : ""}${it.currency === "CNY" && it.unit_price_usd != null ? `（≈ $${Number(it.unit_price_usd).toFixed(5)} / 积分）` : ""} · 汇率 1 USD = ${Number(cp.fx_usd_cny || 7).toFixed(4)} CNY</div>
        </div>
      </div>
      <div class="credit-plans">
        ${plans}
        <div class="credit-plan custom ${customOn ? "on" : ""}">
          <b>自定义单价</b>
          <div class="credit-custom-row">
            <span>${sym}</span><input class="search-input" id="creditCustom-${esc(it.client)}" type="number" step="0.0001" min="0" placeholder="每积分原币价格" value="${it.custom_price != null ? esc(it.custom_price) : ""}" style="width:120px">
            <span>/ 积分</span>
            <button class="btn sm" data-act="credit-custom" data-client="${esc(it.client)}">应用</button>
          </div>
          <em>${customOn ? "当前使用自定义单价" : "按你的实际账单填写"}</em>
        </div>
      </div>
      <div class="card-sub mt8">${esc(it.note || "")}<br>官方来源：${sources || "—"} · 数据整理于 ${esc(it.updated || "—")}</div>
    </div>`;
  }).join("");
  return `<div class="card" style="grid-column:1/-1">
    <div class="card-head">
      <div><div class="card-title">Qoder 积分计价（官方口径）</div><div class="card-sub">Qoder 订阅用 Credits 计费而不是 token；这里配置 1 积分折合多少人民币 / 美元，切换后立即重算全部历史成本</div></div>
      <div class="card-actions"><span class="pill info">官方数据</span></div>
    </div>
    ${cards}
    <div class="card-sub mt12">${esc(cp.note || "")}</div>
  </div>`;
}

async function settingsView(my) {
  const [health, ver] = await Promise.all([getJSON("/api/health"), getJSON("/api/version")]);
  if (my !== renderSeq) return "";
  if (!state.fx) state.fx = await getJSON("/api/fx").catch(() => null);
  if (!state.creditPricing) state.creditPricing = await getJSON("/api/credits-pricing").catch(() => null);
  state.health = health;
  const w = health.watcher || {};
  const deps = health.deps || {};
  const unpriced = health.unpriced_models || [];
  const f = state.fx || {};
  return `<div class="view section-gap">
    <div class="settings-grid">
      <div class="card">
        <div class="card-head"><div><div class="card-title">外观与显示</div><div class="card-sub">立即生效，保存在本机浏览器设置中</div></div></div>
        <div class="setting-row"><div class="lab"><b>主题</b><span>浅色、深色或跟随系统</span></div><div class="seg">
          ${[["light", "浅色"], ["dark", "深色"], ["auto", "跟随系统"]].map(([v, l]) => `<button class="${state.themePref === v ? "on" : ""}" data-act="set-theme" data-theme="${v}">${l}</button>`).join("")}
        </div></div>
        <div class="setting-row"><div class="lab"><b>显示货币</b><span>成本按当前汇率折算；原始单价始终以 USD 存储</span></div><div class="seg">
          <button class="${state.currency === "CNY" ? "on" : ""}" data-act="set-cur" data-cur="CNY">¥ CNY</button><button class="${state.currency === "USD" ? "on" : ""}" data-act="set-cur" data-cur="USD">$ USD</button>
        </div></div>
        <div class="setting-row"><div class="lab"><b>汇率</b><span>1 USD = ${Number(f.usd_cny || 7).toFixed(4)} CNY · 来源 ${esc(f.source || "内置参考值")}${f.fallback ? "（兜底值）" : ""}${f.stale ? "（缓存）" : ""}</span></div><button class="btn sm" data-act="fx-refresh">刷新汇率</button></div>
        <div class="setting-row"><div class="lab"><b>默认时间范围</b><span>全局筛选：当前 ${esc(rangeLabel())}</span></div><div class="seg">${[[7, "7天"], [30, "30天"], [90, "90天"], [0, "全部"]].map(([v, l]) => `<button class="${state.days === v ? "on" : ""}" data-act="set-days" data-days="${v}">${l}</button>`).join("")}</div></div>
      </div>

      <div class="card">
        <div class="card-head"><div><div class="card-title">数据与实时同步</div><div class="card-sub">只读本地文件，不上传任何数据</div></div><button class="btn primary sm" data-act="scan"><span data-ico="refresh"></span>立即同步</button></div>
        <div class="kv-list">
          <div class="kv"><span>数据库</span><span>${esc((health.config || {}).db || "—")}</span></div>
          <div class="kv"><span>事件总数</span><span>${fmtFull(health.events || 0)} 条</span></div>
          <div class="kv"><span>实时同步</span><span>${w.enabled ? `运行中 · 每 ${w.interval || 5}s 检查一次` : "未启用"}</span></div>
          <div class="kv"><span>上次同步</span><span>${w.last_sync ? new Date(w.last_sync * 1000).toLocaleString("zh-CN", { hour12: false }) + ` · 已触发 ${w.triggers || 0} 次` : "—"}</span></div>
          <div class="kv"><span>数据版本</span><span>v${health.data_version || 0}</span></div>
        </div>
        <div class="chips mt12">
          <button class="btn sm" data-act="force-scan"><span data-ico="refresh"></span>全量重扫</button>
          <a class="btn sm" href="/api/export?days=${state.days}&client=${encodeURIComponent(state.client)}" download><span data-ico="download"></span>导出 CSV（${esc(rangeLabel())}）</a>
          <a class="btn sm" href="/api/diagnostics" download><span data-ico="shield"></span>导出诊断包</a>
        </div>
        <div class="card-sub mt12">实时同步会盯住各客户端的会话目录与数据库 WAL 文件，检测到新写入后自动增量采集；页面也会在数据版本变化时自动刷新。</div>
      </div>

      ${creditPricingHtml(state.creditPricing)}

      <div class="card">
        <div class="card-head"><div><div class="card-title">运行状态</div><div class="card-sub">依赖、未定价模型与采集告警</div></div></div>
        <div class="chips mb12">
          <span class="pill ${deps.zstandard ? "ok" : "err"}">zstandard ${deps.zstandard ? "✓" : "缺失"}</span>
          <span class="pill ${deps.fastapi ? "ok" : "muted"}">fastapi ${deps.fastapi ? "✓" : "未安装（用标准库服务）"}</span>
          <span class="pill ${deps.uvicorn ? "ok" : "muted"}">uvicorn ${deps.uvicorn ? "✓" : "未安装"}</span>
          <span class="pill info">${fmtFull(health.events || 0)} 条事件</span>
        </div>
        ${health.unnamed && health.unnamed.count ? `<div class="warn-banner mb12"><span class="ico" data-ico="alert"></span><div><b>${health.unnamed.count}</b> 条记录缺少模型名（${fmt(health.unnamed.tokens)} tokens），无法按价格表计价。</div></div>` : ""}
        ${unpriced.length ? `<div class="card-sub mb8">未在 pricing.json 命中的模型（成本显示为 —）</div><div class="chips mb12">${unpriced.slice(0, 24).map(m => `<span class="tag">${esc(m)}</span>`).join("")}${unpriced.length > 24 ? `<span class="muted">等 ${unpriced.length} 个</span>` : ""}</div>` : `<div class="pill ok mb12" style="display:inline-flex">全部模型均已定价</div>`}
        ${(health.recent_errors || []).length ? `<div class="card-sub mb8">最近采集告警</div>${health.recent_errors.map(e => `<div class="alert-box mb8"><span class="ico" data-ico="alert"></span><div><span class="tag">${esc(e.client || "")}</span> ${esc(e.errors || "")}</div></div>`).join("")}` : ""}
        <div class="card-sub">各采集源状态见「客户端」页底部。</div>
      </div>

      <div class="card">
        <div class="card-head"><div><div class="card-title">关于 TokenPanel</div><div class="card-sub">本地优先 · 零上报 · 开源 MIT</div></div></div>
        <div class="kv-list">
          <div class="kv"><span>版本</span><span>v${esc(ver.version || "—")}</span></div>
          <div class="kv"><span>运行环境</span><span>Python ${esc(ver.python || "—")}${ver.frozen ? " · 打包版" : " · 源码运行"}</span></div>
          <div class="kv"><span>项目主页</span><span><a class="link" href="https://github.com/hhxpoint/tokenpanel" target="_blank" rel="noopener">github.com/hhxpoint/tokenpanel</a></span></div>
          <div class="kv"><span>产品官网</span><span><a class="link" href="https://hhxpoint.github.io/tokenpanel/" target="_blank" rel="noopener">hhxpoint.github.io/tokenpanel</a></span></div>
        </div>
        <div class="mt12" style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
          <button class="btn sm" data-act="check-update"><span data-ico="refresh"></span>检查更新</button>
          <span id="updateResult" class="muted" style="font-size:12px">${esc(state.updateResult || "仅在点击时访问 GitHub 查询最新版本")}</span>
        </div>
        <div class="card-sub mt12">面板只读取本机 AI 客户端的会话日志与配置文件，不修改任何客户端文件；MCP 密钥、环境变量值不会出现在界面和接口中。</div>
      </div>
    </div>
  </div>`;
}

/* ---------------- Drawer: session detail ---------------- */
function closeOverlays() {
  const dm = $("#drawerRoot"), mm = $("#modalRoot");
  dm.querySelectorAll(".drawer-mask,.drawer").forEach(el => el.classList.remove("open"));
  mm.querySelectorAll(".modal-mask,.modal").forEach(el => el.classList.remove("open"));
  clearTimeout(closeOverlays._t);
  closeOverlays._t = setTimeout(() => { if (!dm.querySelector(".drawer.open")) dm.innerHTML = ""; if (!mm.querySelector(".modal.open")) mm.innerHTML = ""; }, 300);
}

async function openSession(client, sessionId) {
  const root = $("#drawerRoot");
  root.innerHTML = `<div class="drawer-mask open" data-act="close-overlay"></div>
    <aside class="drawer open" role="dialog" aria-label="会话详情">
      <div class="drawer-head"><div style="min-width:0"><h3>${esc(sessionId)}</h3><div class="sub">${esc(clientMeta(client).label)} · 正在加载…</div></div><button class="drawer-close" data-act="close-overlay" aria-label="关闭">${ICONS.x}</button></div>
      <div class="drawer-body"><div class="skeleton sk-line" style="width:40%"></div><div class="skeleton" style="height:120px;margin-top:12px"></div><div class="skeleton" style="height:240px;margin-top:12px"></div></div>
    </aside>`;
  let detail, transcript;
  try {
    [detail, transcript] = await Promise.all([
      getJSON(`/api/session?client=${encodeURIComponent(client)}&id=${encodeURIComponent(sessionId)}&limit=200`),
      getJSON(`/api/transcript?client=${encodeURIComponent(client)}&id=${encodeURIComponent(sessionId)}&limit=160`).catch(() => ({ messages: [] })),
    ]);
  } catch (err) {
    const body = root.querySelector(".drawer-body");
    if (body) body.innerHTML = `<div class="alert-box"><div class="ico" data-ico="alert"></div><div>加载会话失败：${esc(err.message)}</div></div>`;
    return;
  }
  if (!root.querySelector(".drawer.open")) return;
  const m = clientMeta(detail.client);
  const isQoder = String(detail.client).startsWith("qoder");
  const tabs = state._sessTab || "transcript";
  const msgs = transcript.messages || [];
  const msgHtml = msgs.length ? msgs.map(x => {
    const roleLabel = { user: "用户", assistant: "助手", tool: "工具调用", thinking: "思考" }[x.role] || x.role;
    const roleCls = ["user", "assistant", "tool", "thinking"].includes(x.role) ? x.role : "";
    return `<div class="msg ${roleCls}">
      <div class="msg-head"><b>${roleLabel}</b>${x.ts ? `<span>${fmtDateTime(x.ts, true)}</span>` : ""}${x.model ? `<span class="tag">${esc(x.model)}</span>` : ""}${x.tokens ? `<span>${fmt(x.tokens)} tok</span>` : ""}</div>
      ${x.text ? `<div class="msg-body">${esc(x.text)}${x.truncated ? "…" : ""}</div>` : ""}
      ${(x.tools || []).length ? `<div class="msg-tools">${x.tools.map(t => `<span class="tag">${esc(t)}</span>`).join("")}</div>` : ""}
    </div>`;
  }).join("") : `<div class="empty"><div class="empty-art">${ICONS.chat}</div><h3>暂无正文</h3><p>${esc(transcript.error || "该客户端仅提供用量聚合，或原始会话文件已不在本地。")}</p></div>`;
  const eventsHtml = (detail.events || []).map(r => `<tr>
    <td class="nowrap">${fmtDateTime(r.ts, true)}</td>
    <td><div class="cell-model">${esc(r.model || "(未知)")}</div><div class="sub">${esc(r.provider || "")}</div></td>
    <td class="num">${fmt(r.tokens)}</td>
    <td class="num">${r.cost != null ? `<b>${fmtMoney(r.cost, { precise: true })}</b>${r.credits ? `<div class="sub">${fmtCredits(r.credits)} 积分</div>` : ""}` : (r.credits ? fmtCredits(r.credits) + " 分" : moneyHtml(r.cost))}</td>
    <td class="num">${fmtPct(r.cache_hit, 0)}</td>
    <td class="num">${r.latency_ms ? fmtMs(r.latency_ms) : "—"}</td>
    <td><span class="pill ${r.status === "ok" ? "ok" : "err"}">${r.status === "ok" ? "成功" : "异常"}</span></td>
  </tr>`).join("");
  const body = root.querySelector(".drawer-body");
  root.querySelector(".drawer-head").innerHTML = `<div style="min-width:0">
      <h3>${esc(detail.title || detail.session_id)}</h3>
      <div class="sub">${esc(m.label)} · ${esc(detail.session_id)}</div>
    </div><button class="drawer-close" data-act="close-overlay" aria-label="关闭">${ICONS.x}</button>`;
  body.innerHTML = `
    <div class="stat-strip">
      <div class="stat-box"><div class="k">请求数</div><div class="v">${fmtFull(detail.calls)}</div></div>
      <div class="stat-box"><div class="k">Tokens</div><div class="v" title="${fmtFull(detail.tokens)}">${fmt(detail.tokens)}</div></div>
      <div class="stat-box"><div class="k">${detail.cost != null && Number(detail.cost) > 0 ? (detail.credits ? "成本 · 积分" : "成本") : "积分"}</div><div class="v">${detail.cost != null && Number(detail.cost) > 0 ? fmtMoney(detail.cost) : (detail.credits ? fmtCredits(detail.credits) + " 分" : fmtMoney(detail.cost))}</div></div>
      <div class="stat-box"><div class="k">缓存命中率</div><div class="v">${fmtPct(detail.cache_hit)}</div></div>
    </div>
    <div class="chips mt12">
      <span class="client-badge"><i style="background:${esc(m.color)}"></i>${esc(m.label)}</span>
      ${detail.project ? `<span class="tag">${esc(detail.project)}</span>` : ""}
      ${detail.model ? `<span class="tag">${esc(detail.model)}</span>` : ""}
      <span class="muted" style="font-size:11.5px">${fmtDateTime(detail.start_ts)} → ${fmtDateTime(detail.end_ts)} · 历时 ${fmtMs((detail.end_ts || 0) - (detail.start_ts || 0))}</span>
      ${detail.credits ? `<span class="pill purple">积分 ${fmtCredits(detail.credits)}</span>` : ""}
      ${detail.path ? `<button class="btn sm ghost" data-act="copy-path" data-path="${esc(detail.path)}">复制文件路径</button>` : ""}
    </div>
    ${(detail.models || []).length > 1 ? `<div class="card-sub mt12 mb8">按模型拆分</div><div class="chips">${detail.models.map(x => `<span class="tag">${esc(x.model)} · ${fmtFull(x.calls)} 次 · ${fmt(x.tokens)} tok</span>`).join("")}</div>` : ""}
    <div class="tabs mt16">
      <button class="${tabs === "transcript" ? "on" : ""}" data-act="sess-tab" data-tab="transcript">会话正文 <span class="n">${msgs.length}${transcript.truncated ? "+" : ""}</span></button>
      <button class="${tabs === "events" ? "on" : ""}" data-act="sess-tab" data-tab="events">请求记录 <span class="n">${(detail.events || []).length}</span></button>
    </div>
    <div id="sessTabBody">
      ${tabs === "transcript"
        ? (msgs.length ? `<div class="messages">${msgHtml}</div>` : msgHtml)
        : `<div class="table-wrap"><table class="data compact"><thead><tr><th>时间</th><th>模型 / 供应商</th><th class="num">Tokens</th><th class="num">成本/积分</th><th class="num">命中</th><th class="num">耗时</th><th>状态</th></tr></thead><tbody>${eventsHtml}</tbody></table></div>`}
    </div>`;
  paintIcons(root);
  state._sessDetail = detail;
  state._sessTranscript = transcript;
}

function repaintSessionTab() {
  const detail = state._sessDetail;
  if (!detail) return;
  const wrap = $("#sessTabBody");
  if (!wrap) return;
  const tab = state._sessTab || "transcript";
  const root = $("#drawerRoot");
  root.querySelectorAll(".tabs button").forEach(b => b.classList.toggle("on", b.dataset.tab === tab));
  if (tab === "transcript") {
    const t = state._sessTranscript || {};
    const msgs = t.messages || [];
    if (!msgs.length) { wrap.innerHTML = `<div class="empty"><div class="empty-art">${ICONS.chat}</div><h3>暂无正文</h3><p>${esc(t.error || "该客户端仅提供用量聚合，或原始会话文件已不在本地。")}</p></div>`; return; }
    wrap.innerHTML = `<div class="messages">${msgs.map(x => {
      const roleLabel = { user: "用户", assistant: "助手", tool: "工具调用", thinking: "思考" }[x.role] || x.role;
      const roleCls = ["user", "assistant", "tool", "thinking"].includes(x.role) ? x.role : "";
      return `<div class="msg ${roleCls}"><div class="msg-head"><b>${roleLabel}</b>${x.ts ? `<span>${fmtDateTime(x.ts, true)}</span>` : ""}${x.model ? `<span class="tag">${esc(x.model)}</span>` : ""}${x.tokens ? `<span>${fmt(x.tokens)} tok</span>` : ""}</div>${x.text ? `<div class="msg-body">${esc(x.text)}${x.truncated ? "…" : ""}</div>` : ""}${(x.tools || []).length ? `<div class="msg-tools">${x.tools.map(tt => `<span class="tag">${esc(tt)}</span>`).join("")}</div>` : ""}</div>`;
    }).join("")}</div>`;
  } else {
    wrap.innerHTML = `<div class="table-wrap"><table class="data compact"><thead><tr><th>时间</th><th>模型 / 供应商</th><th class="num">Tokens</th><th class="num">成本/积分</th><th class="num">命中</th><th class="num">耗时</th><th>状态</th></tr></thead><tbody>${(detail.events || []).map(r => `<tr><td class="nowrap">${fmtDateTime(r.ts, true)}</td><td><div class="cell-model">${esc(r.model || "(未知)")}</div><div class="sub">${esc(r.provider || "")}</div></td><td class="num">${fmt(r.tokens)}</td><td class="num">${r.cost != null ? `<b>${fmtMoney(r.cost, { precise: true })}</b>${r.credits ? `<div class="sub">${fmtCredits(r.credits)} 积分</div>` : ""}` : (r.credits ? fmtCredits(r.credits) + " 分" : moneyHtml(r.cost))}</td><td class="num">${fmtPct(r.cache_hit, 0)}</td><td class="num">${r.latency_ms ? fmtMs(r.latency_ms) : "—"}</td><td><span class="pill ${r.status === "ok" ? "ok" : "err"}">${r.status === "ok" ? "成功" : "异常"}</span></td></tr>`).join("")}</tbody></table></div>`;
  }
}

/* ---------------- Modal: documents ---------------- */
async function openDoc(url, title) {
  const root = $("#modalRoot");
  root.innerHTML = `<div class="modal-mask open" data-act="close-overlay"></div>
    <div class="modal open" role="dialog" aria-label="${esc(title || "文档")}">
      <div class="modal-head"><div style="min-width:0"><h3>${esc(title || "加载中…")}</h3><div class="sub">正在读取…</div></div><button class="modal-close" data-act="close-overlay" aria-label="关闭">${ICONS.x}</button></div>
      <div class="modal-body"><div class="skeleton sk-line" style="width:35%"></div><div class="skeleton" style="height:200px;margin-top:12px"></div></div>
    </div>`;
  try {
    const data = await getJSON(url);
    if (!root.querySelector(".modal.open")) return;
    const head = root.querySelector(".modal-head");
    head.innerHTML = `<div style="min-width:0"><h3>${esc(data.name || title || "文档")}</h3>${data.description ? `<div class="card-sub" style="margin-top:4px">${esc(data.description)}</div>` : ""}<div class="sub">${esc(data.path || "")}</div></div><button class="modal-close" data-act="close-overlay" aria-label="关闭">${ICONS.x}</button>`;
    root.querySelector(".modal-body").innerHTML = `<div class="md">${mdToHtml(data.content || data.body || "")}</div>${data.truncated ? '<div class="card-sub mt12">内容过长，已截断显示。</div>' : ""}`;
  } catch (err) {
    const body = root.querySelector(".modal-body");
    if (body) body.innerHTML = `<div class="alert-box"><div class="ico" data-ico="alert"></div><div>读取失败：${esc(err.message)}</div></div>`;
  }
}

/* ---------------- Theme & FX ---------------- */
function applyTheme() {
  let pref = state.themePref || localStorage.getItem("tp.themePref") || "light";
  state.themePref = pref;
  let theme = pref;
  if (pref === "auto") theme = (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) ? "dark" : "light";
  state.theme = theme;
  document.documentElement.setAttribute("data-theme", theme);
  const toggle = $("#themeToggleTop");
  if (toggle) { toggle.innerHTML = `<span data-ico="${theme === "dark" ? "sun" : "moon"}"></span>`; paintIcons(toggle); }
}
function toggleTheme() {
  state.themePref = state.theme === "dark" ? "light" : "dark";
  localStorage.setItem("tp.themePref", state.themePref);
  applyTheme();
  if (state.view === "settings") renderCurrent(true);
}
function setCurrency(cur) {
  state.currency = cur === "USD" ? "USD" : "CNY";
  localStorage.setItem("tp.currency", state.currency);
  $$("#curSeg button").forEach(b => b.classList.toggle("on", b.dataset.cur === state.currency));
  renderCurrent(true);
}
async function setCreditPlan(client, plan, custom) {
  try {
    const q = `client=${encodeURIComponent(client)}&plan=${encodeURIComponent(plan)}${custom ? "&custom=" + encodeURIComponent(custom) : ""}`;
    const res = await postJSON(`/api/credits-plan?${q}`, 60000);
    state.creditPricing = res.pricing;
    const info = res.info || {};
    toast(`已切换为「${info.plan_name || plan}」· ${info.symbol || ""}${info.unit_price != null ? Number(info.unit_price).toFixed(5).replace(/0+$/, "").replace(/\.$/, "") : ""} / 积分，历史成本已重算`, "ok");
    renderCurrent(true);
  } catch (e) { toast("切换失败：" + e.message, "err"); }
}

async function refreshFx() {
  try {
    const rate = await getJSON("/api/fx?refresh=true");
    state.fx = rate;
    toast(`汇率已更新：1 USD = ${Number(rate.usd_cny).toFixed(4)} CNY`, "ok");
    renderCurrent(true);
  } catch (e) { toast("汇率刷新失败：" + e.message, "err"); }
}

/* ---------------- Navigation ---------------- */
function go(view) {
  if (!VIEWS[view]) view = "overview";
  if (state.view !== view) state._sessTab = null;
  state.view = view;
  if (location.hash.slice(1) !== view) { history.replaceState(null, "", "#" + view); }
  window.scrollTo({ top: 0, behavior: "instant" in window ? "instant" : "auto" });
  renderCurrent(false);
}

function paintCounts(ag) {
  if (!ag) return;
  const s = ag.summary || {};
  const set = (id, v) => { const el = $(id); if (el) el.textContent = v ? String(v) : ""; };
  set("#cntAgents", s.clients_installed || "");
  set("#cntSkills", s.skills || "");
  set("#cntMcp", s.mcp || "");
  set("#cntPlugins", s.plugins || "");
  set("#cntPrompts", s.prompts || "");
}

const VIEWS = {
  overview: overviewView,
  usage: usageView,
  sessions: sessionsView,
  agents: agentsView,
  skills: skillsView,
  mcp: mcpView,
  plugins: pluginsView,
  prompts: promptsView,
  pricing: pricingView,
  feeds: feedsView,
  settings: settingsView,
};

/* ---------------- Event wiring ---------------- */
function wireEvents() {
  // topbar buttons
  $("#rangeSeg").addEventListener("click", e => {
    const b = e.target.closest("button[data-days]");
    if (!b) return;
    state.days = Number(b.dataset.days);
    state.usage.page = 0;
    renderCurrent(false);
  });
  $("#curSeg").addEventListener("click", e => {
    const b = e.target.closest("button[data-cur]");
    if (b) setCurrency(b.dataset.cur);
  });
  $("#scanBtn").addEventListener("click", () => triggerScan(false));
  $("#themeToggleTop").addEventListener("click", toggleTheme);
  $("#menuBtn").addEventListener("click", () => { $("#sidebar").classList.toggle("open"); $("#sideMask").classList.toggle("open"); });
  $("#sideMask").addEventListener("click", () => { $("#sidebar").classList.remove("open"); $("#sideMask").classList.remove("open"); });
  $$(".nav-item[data-view]").forEach(a => a.addEventListener("click", () => { $("#sidebar").classList.remove("open"); $("#sideMask").classList.remove("open"); }));
  window.addEventListener("hashchange", () => {
    const parsed = parseHash();
    if (parsed.params.has("client")) state.client = parsed.params.get("client") || "";
    if (parsed.params.has("days")) state.days = Number(parsed.params.get("days")) || 0;
    if (parsed.view !== state.view || parsed.params.has("client")) { state.view = parsed.view; renderCurrent(false); }
  });
  window.addEventListener("scroll", () => { $(".topbar").classList.toggle("scrolled", window.scrollY > 4); }, { passive: true });

  // delegated actions
  document.addEventListener("click", e => {
    const el = e.target.closest("[data-act]");
    if (!el) return;
    const act = el.dataset.act;
    if (act === "close-overlay") { closeOverlays(); return; }
    if (act === "goto") { go(el.dataset.view); return; }
    if (act === "retry") { renderCurrent(false); return; }
    if (act === "scan") { triggerScan(false); return; }
    if (act === "force-scan") { triggerScan(true); return; }
    if (act === "set-client") { state.client = el.dataset.client || ""; state.usage.page = 0; renderCurrent(true); return; }
    if (act === "set-cur") { setCurrency(el.dataset.cur); return; }
    if (act === "set-theme") { state.themePref = el.dataset.theme; localStorage.setItem("tp.themePref", state.themePref); applyTheme(); renderCurrent(true); return; }
    if (act === "set-days") { state.days = Number(el.dataset.days); renderCurrent(true); return; }
    if (act === "fx-refresh") { refreshFx(); return; }
    if (act === "credit-plan") { setCreditPlan(el.dataset.client, el.dataset.plan, null); return; }
    if (act === "credit-custom") {
      const input = document.getElementById("creditCustom-" + el.dataset.client);
      const val = input ? input.value.trim() : "";
      if (!val || !(Number(val) > 0)) { toast("请输入大于 0 的每积分单价", "err"); return; }
      setCreditPlan(el.dataset.client, "custom", val);
      return;
    }

    // charts
    if (act === "trend-metric") { state.trendMetric = el.dataset.m || "tokens"; renderCurrent(true); return; }
    if (act === "heat-metric") { state.heatMetric = el.dataset.m || "tokens"; renderCurrent(true); return; }
    if (act === "legend-toggle") {
      const c = el.dataset.client;
      if (state.legendHidden.has(c)) state.legendHidden.delete(c); else state.legendHidden.add(c);
      renderCurrent(true); return;
    }

    // usage tables
    if (act === "usage-tab") { state.usage.tab = el.dataset.tab; state.usage.page = 0; renderCurrent(true); return; }
    if (act === "sort-req") {
      const col = el.dataset.col;
      if (state.usage.sort === col) state.usage.order = state.usage.order === "desc" ? "asc" : "desc";
      else { state.usage.sort = col; state.usage.order = "desc"; }
      state.usage.page = 0; renderCurrent(true); return;
    }
    if (act === "sort-dim") {
      const dim = el.dataset.dim, col = el.dataset.col;
      const cur = state.usage.dimSort[dim] || ["tokens", "desc"];
      state.usage.dimSort[dim] = cur[0] === col ? [col, cur[1] === "desc" ? "asc" : "desc"] : [col, "desc"];
      renderCurrent(true); return;
    }
    if (act === "page") {
      const p = Number(el.dataset.page);
      if (Number.isFinite(p) && p >= 0) { state.usage.page = p; renderCurrent(true); }
      return;
    }
    if (act === "filter-model") {
      state.usage.tab = "logs"; state.usage.q = el.dataset.model || ""; state.usage.page = 0; renderCurrent(true); return;
    }
    if (act === "filter-provider") {
      state.usage.tab = "logs"; state.usage.q = el.dataset.provider || ""; state.usage.page = 0; renderCurrent(true); return;
    }

    // sessions
    if (act === "open-session") { openSession(el.dataset.client, el.dataset.sid); return; }
    if (act === "sess-tab") { state._sessTab = el.dataset.tab; repaintSessionTab(); return; }
    if (act === "copy-path") {
      const p = el.dataset.path || "";
      if (navigator.clipboard && p) navigator.clipboard.writeText(p).then(() => toast("已复制文件路径", "ok")).catch(() => toast("复制失败", "err"));
      return;
    }
    if (act === "sess-client") { state.sessions.client = el.dataset.client || ""; state.sessions.limit = 60; renderCurrent(true); return; }
    if (act === "sess-more") { state.sessions.limit += 60; renderCurrent(true); return; }

    // agents
    if (act === "agent-usage") { state.client = el.dataset.client; state.usage.page = 0; go("usage"); return; }
    if (act === "agent-sessions") { state.sessions.client = el.dataset.client; state.sessions.limit = 60; go("sessions"); return; }

    // assets
    if (act === "skills-client") { state.skills.client = el.dataset.client || ""; renderCurrent(true); return; }
    if (act === "mcp-client") { state.mcp.client = el.dataset.client || ""; renderCurrent(true); return; }
    if (act === "plugins-client") { state.plugins.client = el.dataset.client || ""; renderCurrent(true); return; }
    if (act === "open-skill") {
      const p = el.dataset.path;
      if (p) openDoc(`/api/skill?path=${encodeURIComponent(p)}`, el.dataset.name || "Skill");
      return;
    }
    if (act === "open-prompt") {
      const p = el.dataset.path;
      if (p) openDoc(`/api/prompt?path=${encodeURIComponent(p)}`, el.dataset.name || "Prompt");
      return;
    }

    // pricing
    if (act === "price-prov") { state.pricing.provider = el.dataset.prov || ""; paintCatalog(); return; }
    if (act === "price-cur") { state.pricing.cur = el.dataset.cur || ""; paintCatalog(); return; }

    // feeds
    if (act === "feeds-refresh") { refreshFeeds(true); return; }
    if (act === "feed-kind") { state.feeds.kind = el.dataset.kind || ""; state.feeds.limit = 60; renderCurrent(true); return; }
    if (act === "feed-source") { state.feeds.source = el.dataset.src || ""; state.feeds.limit = 60; renderCurrent(true); return; }
    if (act === "feed-more") { state.feeds.limit += 60; renderCurrent(true); return; }
    if (act === "feed-more-sources") { state.feeds.showAll = !state.feeds.showAll; renderCurrent(true); return; }

    // settings
    if (act === "check-update") {
      const out = $("#updateResult");
      if (out) out.textContent = "正在检查…";
      getJSON("/api/update").then(d => {
        if (d.has_update) { state.updateResult = `发现新版本 v${d.latest}（当前 v${d.current}）`; toast(`发现新版本 v${d.latest}`, "ok"); if (out) out.innerHTML = `<a class="link" href="${esc(d.url)}" target="_blank" rel="noopener">发现新版本 v${esc(d.latest)}，前往下载 ↗</a>`; }
        else if (d.checked) { state.updateResult = `已是最新版本（v${d.current}）`; if (out) out.textContent = state.updateResult; }
        else { state.updateResult = `检查失败：${d.error || "网络不可用"}`; if (out) out.textContent = state.updateResult; }
      }).catch(err => { state.updateResult = "检查失败：" + err.message; if (out) out.textContent = state.updateResult; });
      return;
    }
  });

  // input events (delegated)
  document.addEventListener("input", e => {
    const t = e.target;
    if (!t || !t.id) return;
    if (t.id === "reqSearch") {
      state.pendingFocus = { id: t.id, pos: t.selectionStart };
      state.usage.q = t.value; state.usage.page = 0;
      debouncedUsageSearch();
    } else if (t.id === "sessSearch") {
      state.pendingFocus = { id: t.id, pos: t.selectionStart };
      state.sessions.q = t.value; state.sessions.limit = 60;
      debouncedSessSearch();
    } else if (t.id === "priceSearch") {
      state.pricing.q = t.value;
      paintCatalog();
      const el = $("#priceSearch"); if (el) { el.focus(); try { el.setSelectionRange(t.value.length, t.value.length); } catch (_e) { /* ignore */ } }
    }
  });
  document.addEventListener("change", e => {
    if (e.target && e.target.id === "reqStatus") {
      state.usage.status = e.target.value; state.usage.page = 0; renderCurrent(true);
    }
  });
  document.addEventListener("keydown", e => {
    if (e.key === "Escape") closeOverlays();
  });
}
const debouncedUsageSearch = debounce(() => renderCurrent(true), 320);
const debouncedSessSearch = debounce(() => renderCurrent(true), 320);

function paintCatalog() {
  const root = $("#viewRoot");
  if (state.pricing.data && state.view === "pricing") {
    root.innerHTML = renderPricingHtml(state.pricing.data);
    paintIcons(root);
  }
}

function parseHash() {
  const raw = location.hash.slice(1) || "overview";
  const idx = raw.indexOf("?");
  const v = idx >= 0 ? raw.slice(0, idx) : raw;
  const params = new URLSearchParams(idx >= 0 ? raw.slice(idx + 1) : "");
  return { view: VIEWS[v] ? v : "overview", params };
}

/* ---------------- Boot ---------------- */
async function boot() {
  // theme before paint
  state.themePref = localStorage.getItem("tp.themePref") || (localStorage.getItem("tp.theme") || "light");
  applyTheme();
  paintIcons();
  initTooltip();
  wireEvents();
  if (window.matchMedia) {
    try { window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { if (state.themePref === "auto") applyTheme(); }); } catch (_e) { /* ignore */ }
  }
  const parsed = parseHash();
  state.view = parsed.view;
  if (parsed.params.has("client")) state.client = parsed.params.get("client") || "";
  if (parsed.params.has("days")) state.days = Number(parsed.params.get("days")) || state.days;
  try {
    const [meta, fx] = await Promise.all([getJSON("/api/meta"), getJSON("/api/fx").catch(() => null)]);
    state.meta = meta;
    state.fx = fx;
    const bv = $("#brandVersion"); if (bv) bv.textContent = "v" + meta.version;
    $$("#curSeg button").forEach(b => b.classList.toggle("on", b.dataset.cur === state.currency));
  } catch (_e) { /* continue */ }
  await renderCurrent(false);
  pollHealth();
  // 侧边栏计数（不阻塞首屏）
  getJSON("/api/agents").then(ag => { state.agents = ag; paintCounts(ag); }).catch(() => null);
}

if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
else boot();
