// labels amigaveis das metricas
const LABELS = {
  spend: "Gasto (R$)",
  impressions: "Impressoes",
  reach: "Alcance",
  frequency: "Frequencia",
  cpm: "CPM (R$)",
  ctr: "CTR (%)",
  inline_link_clicks: "Cliques no link",
  cost_per_inline_link_click: "Custo / clique (R$)",
};
const ORDER = ["spend","impressions","reach","frequency","cpm","ctr","inline_link_clicks","cost_per_inline_link_click"];

let state = { account: null, scope: "account", campaigns: [], mock: false };
let chart = null;

// popula o seletor de metrica do grafico
document.getElementById("metricSelect").innerHTML =
  ORDER.map(k => `<option value="${k}">${LABELS[k]}</option>`).join("");

// ---- navegacao sidebar ----
document.querySelectorAll(".nav-item").forEach(item => {
  item.addEventListener("click", () => {
    document.querySelectorAll(".nav-item").forEach(n => n.classList.remove("active"));
    document.querySelectorAll(".page").forEach(p => p.classList.remove("active"));
    item.classList.add("active");
    document.getElementById(item.dataset.page).classList.add("active");
  });
});

// ---- helpers ----
function setBanner(isMock) {
  const b = document.getElementById("banner");
  b.classList.remove("error");
  b.textContent = "Dados de exemplo (token do Facebook expirado). Renove o fb_api_key no .env pra ver dados reais.";
  b.classList.toggle("show", isMock);
}

function showError(msg) {
  const b = document.getElementById("banner");
  b.classList.add("error", "show");
  b.textContent = msg;
}

function renderCards(metrics) {
  const el = document.getElementById("cards");
  if (!metrics || Object.keys(metrics).length === 0) {
    el.innerHTML = '<div class="empty">Sem dados pra essa selecao.</div>';
    return;
  }
  el.innerHTML = ORDER
    .filter(k => k in metrics)
    .map(k => `<div class="card"><div class="k">${LABELS[k] || k}</div><div class="v">${metrics[k]}</div></div>`)
    .join("");
}

function shortName(name, max = 22) {
  return name.length > max ? name.slice(0, max) + "..." : name;
}

function renderChart() {
  const metric = document.getElementById("metricSelect").value;
  const labels = state.campaigns.map(c => shortName(c.campaign_name || ""));
  const values = state.campaigns.map(c => parseFloat(c[metric]) || 0);

  const ctx = document.getElementById("chart");
  if (chart) chart.destroy();
  if (!state.campaigns.length) return;

  chart = new Chart(ctx, {
    type: "bar",
    data: {
      labels,
      datasets: [{
        label: LABELS[metric] || metric,
        data: values,
        backgroundColor: "#3b82f6",
        borderRadius: 6,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { labels: { color: "#a3a3a3" } } },
      scales: {
        x: { ticks: { color: "#a3a3a3" }, grid: { color: "#262626" } },
        y: { ticks: { color: "#a3a3a3" }, grid: { color: "#262626" }, beginAtZero: true },
      },
    },
  });
}

// ---- carregamento de dados ----
async function loadAccounts() {
  try {
    const res = await fetch("/api/adaccounts");
    if (!res.ok) throw new Error("HTTP " + res.status);
    const json = await res.json();
    setBanner(json.mock);
    if (!json.data || !json.data.length) { showError("A API nao retornou nenhuma conta."); return; }
    const sel = document.getElementById("accountSelect");
    sel.innerHTML = json.data.map(a => `<option value="${a.id}">${a.name}</option>`).join("");
    state.account = json.data[0].id;
    await onAccountChange();
  } catch (e) {
    showError("Nao consegui falar com o backend. Abra por http://127.0.0.1:5000 (rode 'python app.py'), nao pelo arquivo .html direto. Detalhe: " + e.message);
  }
}

async function loadCampaigns() {
  const res = await fetch("/api/campaigns?account=" + encodeURIComponent(state.account));
  const json = await res.json();
  setBanner(json.mock);
  state.campaigns = json.data;
  const sel = document.getElementById("campaignSelect");
  sel.innerHTML = json.data
    .map((c, i) => `<option value="${i}">${c.campaign_name} (${c.status || "-"})</option>`)
    .join("");
  renderChart();
}

async function loadAccountInsights() {
  const res = await fetch("/api/account?account=" + encodeURIComponent(state.account));
  const json = await res.json();
  setBanner(json.mock);
  renderCards(json.data);
}

function showSelectedCampaign() {
  const i = document.getElementById("campaignSelect").value;
  const c = state.campaigns[i];
  if (!c) { renderCards(null); return; }
  const { campaign_name, status, ...metrics } = c;
  renderCards(metrics);
}

// ---- eventos ----
async function onAccountChange() {
  await loadCampaigns();
  if (state.scope === "account") await loadAccountInsights();
  else showSelectedCampaign();
}

document.getElementById("accountSelect").addEventListener("change", e => {
  state.account = e.target.value;
  onAccountChange();
});

document.getElementById("campaignSelect").addEventListener("change", showSelectedCampaign);
document.getElementById("metricSelect").addEventListener("change", renderChart);

document.querySelectorAll("#scopeToggle button").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("#scopeToggle button").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    state.scope = btn.dataset.scope;
    document.getElementById("campaignField").style.display =
      state.scope === "campaign" ? "flex" : "none";
    if (state.scope === "account") loadAccountInsights();
    else showSelectedCampaign();
  });
});

// start
loadAccounts();
