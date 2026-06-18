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
  daily_budget: "Orcamento diario (R$)",
};
const ORDER = ["spend","impressions","reach","frequency","cpm","ctr","inline_link_clicks","cost_per_inline_link_click","daily_budget"];

let state = { account: null, scope: "account", campaigns: [], accountMetrics: {}, mock: false };
let chart = null;
let feedbackCache = {};  // feedback da IA ja gerado, por selecao (evita rechamar o Gemini)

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
  state.accountMetrics = json.data || {};
  renderCards(json.data);
}

async function showSelectedCampaign() {
  const i = document.getElementById("campaignSelect").value;
  const c = state.campaigns[i];
  if (!c) { renderCards(null); return; }
  const { campaign_name, status, objective, campaign_id, ...metrics } = c;

  // placeholder enquanto busca o orcamento, pra reservar o card
  metrics.daily_budget = "...";
  renderCards(metrics);

  // orcamento real da campanha (1 request); '-' quando nao houver
  let daily = null;
  if (campaign_id) {
    try {
      const res = await fetch("/api/budget?campaign=" + encodeURIComponent(campaign_id));
      const json = await res.json();
      daily = json.data && json.data.daily;
    } catch (e) { /* mantem null -> mostra traco */ }
  }
  metrics.daily_budget = daily ? Number(daily).toFixed(2) : "-";
  renderCards(metrics);
}

// ---- eventos ----
async function onAccountChange() {
  await loadCampaigns();
  if (state.scope === "account") await loadAccountInsights();
  else showSelectedCampaign();
  refreshFeedbackForSelection();
}

document.getElementById("accountSelect").addEventListener("change", e => {
  state.account = e.target.value;
  onAccountChange();
});

document.getElementById("campaignSelect").addEventListener("change", () => {
  showSelectedCampaign();
  refreshFeedbackForSelection();
});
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
    refreshFeedbackForSelection();
  });
});

// ---- feedback com IA (Gemini) ----
function toLabeled(m) {
  const out = {};
  ORDER.forEach(k => { if (m && k in m) out[LABELS[k]] = m[k]; });
  return out;
}

function buildContext() {
  const accSel = document.getElementById("accountSelect");
  const account_name = accSel.options[accSel.selectedIndex]?.text || "";

  if (state.scope === "campaign") {
    const c = state.campaigns[document.getElementById("campaignSelect").value] || {};
    return {
      scope: "campaign",
      account_name,
      campaign_name: c.campaign_name || "",
      objective: c.objective || "",
      campaign_id: c.campaign_id || "",
      metrics: toLabeled(c),
    };
  }
  return { scope: "account", account_name, metrics: toLabeled(state.accountMetrics) };
}

function escapeHtml(s) {
  return String(s == null ? "" : s)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

// estado do feedback abaixo das metricas (loading / erro / texto simples)
function setFeedbackMessage(text, loading) {
  const el = document.getElementById("aiFeedback");
  el.classList.add("show");
  el.innerHTML = `
    <div class="ai-feedback-head">Feedback da IA</div>
    <div class="ai-feedback-msg ${loading ? "loading" : ""}">${escapeHtml(text)}</div>`;
}

// monta os dois cards: Atencao (clicavel, revela a justificativa) e Recomendacao
function renderFeedbackCards(data) {
  const el = document.getElementById("aiFeedback");
  el.classList.add("show");
  if (!data.ok) {
    setFeedbackMessage(data.text || "Nao consegui gerar o feedback agora.", false);
    return;
  }

  // IA nao detectou problemas -> card verde unico
  if (data.all_ok) {
    el.innerHTML = `
      <div class="ai-feedback-head">Feedback da IA</div>
      <div class="fb-cards">
        <div class="fb-card all-ok">
          <div class="fb-card-head"><span class="fb-tag">Tudo certo</span></div>
          <div class="fb-card-text">Nenhum ponto de atencao detectado. O desempenho esta saudavel.</div>
        </div>
      </div>
    `;
    return;
  }

  el.innerHTML = `
    <div class="ai-feedback-head">Feedback da IA</div>
    <div class="fb-cards">
      <div class="fb-card awareness" id="fbAwareness" role="button" tabindex="0"
           aria-expanded="false" title="Clique para ver por que e um ponto de atencao">
        <div class="fb-card-head">
          <span class="fb-tag">Atencao</span>
          <span class="fb-hint">clique para ver o porque</span>
        </div>
        <div class="fb-card-text">${escapeHtml(data.awareness)}</div>
        <div class="fb-justify">
          <div class="fb-justify-label">Por que isso e um ponto de atencao</div>
          <div class="fb-justify-text">${escapeHtml(data.justification)}</div>
        </div>
      </div>
      <div class="fb-card recommendation">
        <div class="fb-card-head"><span class="fb-tag">Recomendacao</span></div>
        <div class="fb-card-text">${escapeHtml(data.recommendation)}</div>
      </div>
    </div>
  `;

  const aw = document.getElementById("fbAwareness");
  const toggle = () => {
    const open = aw.classList.toggle("open");
    aw.setAttribute("aria-expanded", open ? "true" : "false");
  };
  aw.addEventListener("click", toggle);
  aw.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggle(); }
  });
}

// identifica a selecao atual (escopo + conta + campanha) pra cachear o feedback
function feedbackKey() {
  if (state.scope === "campaign") {
    const c = state.campaigns[document.getElementById("campaignSelect").value] || {};
    return "campaign:" + state.account + ":" + (c.campaign_id || c.campaign_name || "");
  }
  return "account:" + state.account;
}

function hideFeedback() {
  const el = document.getElementById("aiFeedback");
  el.classList.remove("show");
  el.innerHTML = "";
}

// ao trocar de selecao: mostra o cache se existir, senao esconde o bloco
function refreshFeedbackForSelection() {
  const cached = feedbackCache[feedbackKey()];
  if (cached) renderFeedbackCards(cached);
  else hideFeedback();
}

async function askAI() {
  const key = feedbackKey();
  if (feedbackCache[key]) {           // ja analisado: reaproveita, sem chamar o Gemini
    renderFeedbackCards(feedbackCache[key]);
    document.getElementById("aiFeedback").scrollIntoView({ behavior: "smooth", block: "nearest" });
    return;
  }
  setFeedbackMessage("Analisando os dados...", true);
  document.getElementById("aiFeedback").scrollIntoView({ behavior: "smooth", block: "nearest" });
  try {
    const res = await fetch("/api/feedback", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(buildContext()),
    });
    const json = await res.json();
    if (json.ok) feedbackCache[key] = json;   // so cacheia quando deu certo
    renderFeedbackCards(json);
  } catch (e) {
    setFeedbackMessage("Erro ao falar com o servidor: " + e.message, false);
  }
}

document.getElementById("aiFab").addEventListener("click", askAI);

// start
loadAccounts();
