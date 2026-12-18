const state = { horizon: "All", band: "All", outcome: "All", cross: null, search: "", sortKey: "statement_id", sortDir: 1 };
let rows = [];
let insights = {};

function pct(value) { return (value * 100).toFixed(1) + "%"; }
function num(value) { return value === null || value === undefined ? "" : Number(value).toFixed(3); }
function theme() {
  const saved = localStorage.getItem("polish-theme") || "light";
  document.documentElement.setAttribute("data-theme", saved);
  const button = document.getElementById("theme");
  if (button) button.textContent = saved === "dark" ? "Light mode" : "Dark mode";
}
function fillSelect(id, values) {
  const el = document.getElementById(id);
  if (!el) return;
  el.innerHTML = ["All", ...values].map((value) => `<option>${value}</option>`).join("");
}
function filtered() {
  return rows.filter((row) => {
    if (state.horizon !== "All" && row.horizon !== state.horizon) return false;
    if (state.band !== "All" && row.leverage_band !== state.band) return false;
    if (state.outcome === "Bankrupt" && row.bankrupt !== 1) return false;
    if (state.outcome === "Operating" && row.bankrupt !== 0) return false;
    if (state.cross && String(row[state.cross.field]) !== String(state.cross.value)) return false;
    if (state.search && !`${row.statement_id} ${row.horizon}`.toLowerCase().includes(state.search)) return false;
    return true;
  });
}
function rate(list) { return list.length ? list.filter((row) => row.bankrupt === 1).length / list.length : 0; }
function median(list, key) {
  const values = list.map((row) => row[key]).filter((value) => value !== null && value !== undefined).sort((a, b) => a - b);
  if (!values.length) return 0;
  const mid = Math.floor(values.length / 2);
  return values.length % 2 ? values[mid] : (values[mid - 1] + values[mid]) / 2;
}
function renderKpis(list) {
  const host = document.getElementById("kpis");
  if (!host) return;
  const near = rows.filter((row) => row.horizon === "1 year" && (state.band === "All" || row.leverage_band === state.band));
  const far = rows.filter((row) => row.horizon === "5 years" && (state.band === "All" || row.leverage_band === state.band));
  const gap = rate(near) - rate(far);
  const items = [
    ["Statements", list.length.toLocaleString(), "Filtered statements"],
    ["Bankruptcy rate", pct(rate(list)), `1 year vs 5 years ${gap >= 0 ? "+" : ""}${(gap * 100).toFixed(1)} pts`],
    ["Bankrupt firms", list.filter((row) => row.bankrupt === 1).length.toLocaleString(), "Labelled bankrupt"],
    ["Median leverage", median(list, "A2").toFixed(2), "Liabilities / assets"],
  ];
  host.innerHTML = items.map(([label, value, delta]) => `<article class="card kpi"><div class="label">${label}</div><div class="value">${value}</div><div class="delta">${delta}</div></article>`).join("");
}
function plot(id, data, layout) {
  const node = document.getElementById(id);
  if (!node || !window.Plotly) return;
  const dark = document.documentElement.getAttribute("data-theme") === "dark";
  Plotly.react(node, data, { paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)", font: { color: dark ? "#eef3f6" : "#1b242c", family: "Segoe UI" }, margin: { t: 36, r: 16, b: 80, l: 64 }, ...layout }, { displayModeBar: false, responsive: true });
  if (!node.dataset.bound) {
    node.dataset.bound = "1";
    node.on("plotly_click", (event) => {
      const point = event.points && event.points[0];
      if (!point || !node.dataset.field) return;
      const value = node.dataset.axis === "x" ? point.x : point.y;
      if (state.cross && state.cross.field === node.dataset.field && String(state.cross.value) === String(value)) state.cross = null;
      else state.cross = { field: node.dataset.field, value };
      render();
    });
  }
}
function group(list, key) {
  const map = new Map();
  list.forEach((row) => {
    const item = map.get(row[key]) || [];
    item.push(row);
    map.set(row[key], item);
  });
  return map;
}
function renderCharts(list) {
  const order = ["5 years", "4 years", "3 years", "2 years", "1 year"];
  const horizonNode = document.getElementById("horizonChart");
  if (horizonNode) {
    horizonNode.dataset.field = "horizon";
    horizonNode.dataset.axis = "x";
    plot("horizonChart", [{ type: "bar", x: order, y: order.map((key) => rate(list.filter((row) => row.horizon === key))), marker: { color: "#243B53" }, hovertemplate: "%{x}<br>%{y:.1%}<extra></extra>" }], { title: "Bankruptcy rate by horizon", yaxis: { tickformat: ".0%" } });
  }
  const bandNode = document.getElementById("bandChart");
  if (bandNode) {
    const map = group(list, "leverage_band");
    const labels = [...map.keys()].sort();
    bandNode.dataset.field = "leverage_band";
    bandNode.dataset.axis = "y";
    plot("bandChart", [{ type: "bar", orientation: "h", y: labels, x: labels.map((key) => rate(map.get(key))), marker: { color: "#B45309" }, hovertemplate: "%{y}<br>%{x:.1%}<extra></extra>" }], { title: "Bankruptcy rate by leverage", margin: { t: 36, r: 16, b: 48, l: 210 }, xaxis: { tickformat: ".0%" } });
  }
  const ebitNode = document.getElementById("ebitChart");
  if (ebitNode) {
    plot("ebitChart", [{ type: "bar", x: ["Operating", "Bankrupt"], y: [median(list.filter((row) => row.bankrupt === 0), "A7"), median(list.filter((row) => row.bankrupt === 1), "A7")], marker: { color: "#0F6E56" }, hovertemplate: "%{x}<br>%{y:.3f}<extra></extra>" }], { title: "Median EBIT / assets" });
  }
  const levRate = document.getElementById("levRateChart");
  if (levRate) {
    const map = group(list, "leverage_band");
    const labels = [...map.keys()].sort();
    levRate.dataset.field = "leverage_band";
    levRate.dataset.axis = "x";
    plot("levRateChart", [{ type: "bar", x: labels, y: labels.map((key) => rate(map.get(key))), marker: { color: "#243B53" }, hovertemplate: "%{x}<br>%{y:.1%}<extra></extra>" }], { title: "Bankruptcy rate by leverage band", yaxis: { tickformat: ".0%" } });
  }
  const profitNode = document.getElementById("profitChart");
  if (profitNode) {
    const bands = [["Loss", -100, 0], ["0 to 0.05", 0, 0.05], ["Above 0.05", 0.05, 100]];
    plot("profitChart", [{ type: "bar", x: bands.map((band) => band[0]), y: bands.map((band) => rate(list.filter((row) => row.A1 !== null && row.A1 >= band[1] && row.A1 < band[2]))), marker: { color: "#9B2226" }, hovertemplate: "%{x}<br>%{y:.1%}<extra></extra>" }], { title: "Bankruptcy rate by net profit / assets", yaxis: { tickformat: ".0%" } });
  }
}
function renderInsights() {
  const host = document.getElementById("insights");
  if (!host) return;
  host.innerHTML = `<h2>Key insights</h2>
    <p>${insights.rows.toLocaleString()} statements. ${insights.bankrupt.toLocaleString()} are labelled bankrupt. The rate is ${pct(insights.rate)}.</p>
    <p>The 1-year file has a bankruptcy rate of ${pct(insights.near_rate)} across ${insights.near_rows.toLocaleString()} statements. The 5-year file has a rate of ${pct(insights.far_rate)} across ${insights.far_rows.toLocaleString()} statements.</p>
    <p>In the 1-year file, bankrupt firms have median leverage of ${insights.leverage_bankrupt.toFixed(2)}. Operating firms have median leverage of ${insights.leverage_ok.toFixed(2)}.</p>
    <p>Median EBIT / assets is ${insights.ebit_bankrupt.toFixed(3)} for bankrupt firms and ${insights.ebit_ok.toFixed(3)} for operating firms. A logistic model on the 1-year file reached a holdout ROC-AUC of ${insights.model_auc.toFixed(2)}.</p>
    <p>Across all files, leverage over 0.70 has a bankruptcy rate of 9.3% on 10,319 statements. Leverage under 0.40 has a rate of 2.4% on 17,788 statements.</p>`;
}
function renderTable(list) {
  const body = document.getElementById("rows");
  if (!body) return;
  const sorted = [...list].sort((a, b) => (a[state.sortKey] < b[state.sortKey] ? -1 : 1) * state.sortDir);
  const page = sorted.slice(0, 250);
  body.innerHTML = page.map((row) => `<tr><td>${row.statement_id}</td><td>${row.horizon}</td><td>${num(row.A2)}</td><td>${num(row.A7)}</td><td>${num(row.A1)}</td><td>${row.bankrupt}</td></tr>`).join("");
  const count = document.getElementById("count");
  if (count) count.textContent = `${list.length.toLocaleString()} statements. Showing the first ${page.length}.`;
}
function exportCsv() {
  const list = filtered();
  const header = ["statement_id", "horizon", "A2", "A7", "A1", "A10", "bankrupt", "leverage_band"];
  const blob = new Blob([[header.join(",")].concat(list.map((row) => header.map((key) => row[key] ?? "").join(","))).join("\n")], { type: "text/csv" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "filtered-statements.csv";
  link.click();
}
function render() {
  const list = filtered();
  const chip = document.getElementById("chip");
  if (chip) {
    if (state.cross) { chip.hidden = false; chip.textContent = `Filtered by ${state.cross.value}. Click it again to clear.`; chip.onclick = () => { state.cross = null; render(); }; }
    else chip.hidden = true;
  }
  renderKpis(list); renderCharts(list); renderInsights(); renderTable(list);
}
function bind() {
  [["horizon", "horizon"], ["band", "band"], ["outcome", "outcome"]].forEach(([id, key]) => {
    const el = document.getElementById(id);
    if (el) el.addEventListener("change", () => { state[key] = el.value; render(); });
  });
  const search = document.getElementById("search");
  if (search) search.addEventListener("input", () => { state.search = search.value.trim().toLowerCase(); render(); });
  const exportButton = document.getElementById("export");
  if (exportButton) exportButton.addEventListener("click", exportCsv);
  document.querySelectorAll("th[data-key]").forEach((th) => th.addEventListener("click", () => {
    if (state.sortKey === th.dataset.key) state.sortDir *= -1; else { state.sortKey = th.dataset.key; state.sortDir = 1; }
    render();
  }));
  const themeButton = document.getElementById("theme");
  if (themeButton) themeButton.addEventListener("click", () => {
    localStorage.setItem("polish-theme", document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark");
    theme(); render();
  });
}
async function boot() {
  theme();
  const payload = await (await fetch("data/statements.json")).json();
  rows = payload.rows; insights = payload.insights;
  fillSelect("horizon", ["5 years", "4 years", "3 years", "2 years", "1 year"]);
  fillSelect("band", [...new Set(rows.map((row) => row.leverage_band))].sort());
  bind();
  document.getElementById("loading").hidden = true;
  document.getElementById("app").hidden = false;
  render();
}
boot();
