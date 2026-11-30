// SpendGuard AI — Primary Dashboard Application Controller
import { api } from "./api.js";
import { renderChart } from "./chart.js";
import { initData, renderData } from "./data.js";
import {
  el, inr, renderAccounts, renderAlerts, renderCases, renderForecastNote,
  renderFullAuditReceipts, renderHealthIndicator, renderKpis, renderLoop,
  renderPolicy, renderReceipts, renderSilent, renderStatus,
  renderSubscriptionIntelligence, renderTransactions, renderUpcoming,
} from "./ui.js";

const $ = (selector) => document.querySelector(selector);
const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, reduceMotion ? 0 : ms));

let data = null;
let filter = null;          // active case key on dashboard
let subFilter = "all";      // filter on subscriptions view
let txFilter = "all";       // filter on transactions view
let txSearchQuery = "";     // search query on transactions view
let toastTimer = null;

function toast(message, isError = false) {
  const node = $("#toast");
  if (!node) return;
  node.textContent = message;
  node.className = `toast show${isError ? " error" : ""}`;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (node.className = "toast"), 4500);
}

// ---------- VIEW ROUTER (#dashboard / #subscriptions / #transactions / #receipts / #data) ----------
const VIEWS = ["dashboard", "subscriptions", "transactions", "receipts", "data"];

function currentView() {
  const hash = (location.hash || "").replace("#", "");
  return VIEWS.includes(hash) ? hash : "dashboard";
}

function showView() {
  const view = currentView();

  $("#viewDashboard").hidden = view !== "dashboard";
  $("#viewSubscriptions").hidden = view !== "subscriptions";
  $("#viewTransactions").hidden = view !== "transactions";
  $("#viewReceipts").hidden = view !== "receipts";
  $("#viewData").hidden = view !== "data";

  $("#tabDashboard").classList.toggle("active", view === "dashboard");
  $("#tabSubscriptions").classList.toggle("active", view === "subscriptions");
  $("#tabTransactions").classList.toggle("active", view === "transactions");
  $("#tabReceipts").classList.toggle("active", view === "receipts");
  $("#tabData").classList.toggle("active", view === "data");

  $("#runCycle").hidden = view !== "dashboard";

  // Re-paint active view specific data if needed
  if (data) {
    if (view === "subscriptions") {
      renderSubscriptionIntelligence(data.subscription_intelligence, subFilter, { onPause: onPausePlanFromSubTable });
    } else if (view === "transactions") {
      renderTransactions($("#txTableBody"), data.transactions, txFilter, txSearchQuery);
    } else if (view === "receipts") {
      renderFullAuditReceipts($("#fullReceiptsList"), data.receipts, data.audit, { onUndo });
    }
  }

  window.scrollTo({ top: 0, behavior: reduceMotion ? "auto" : "smooth" });
}

window.addEventListener("hashchange", showView);

// ---------- DASHBOARD PAINTING ----------
function visibleAlerts() {
  return filter ? data.alerts.filter((a) => a.type === filter) : data.alerts;
}

function paintAlerts() {
  const filtered = visibleAlerts();
  const activeCase = data.cases.find((c) => c.key === filter);
  const note = $("#filterNote");
  note.replaceChildren();
  if (activeCase) {
    note.append(
      `Showing: ${activeCase.name} `,
      el("button", {
        class: "link-btn",
        type: "button",
        style: "margin-left:6px;",
        onclick: () => { filter = null; paintCases(); paintAlerts(); },
      }, "Show All")
    );
  }
  let emptyTitle = "All clear.";
  let emptyText = "No active risks detected in the next 14 days. The autonomous guardian continues monitoring in the background.";
  if (!data.has_mandates) {
    emptyTitle = "No debits configured yet.";
    emptyText = "Add recurring debits or load sample data to see predictive forecasting in action.";
  } else if (activeCase) {
    emptyTitle = `${activeCase.name}: All clear.`;
    emptyText = "Checked just now. No anomalies found for this specific category.";
  }
  const emptyAction = !data.has_mandates
    ? el("button", { class: "btn small primary-glow", type: "button", onclick: openAddMenu }, "+ Add Recurring Debit")
    : null;

  renderAlerts($("#alerts"), filtered, {
    onChoose: openConsent,
    onDismiss: openDismissModal,
    emptyTitle,
    emptyText,
    emptyAction,
  });
}

function paintCases() {
  renderCases($("#cases"), data.cases, filter, {
    onSelect: (key) => {
      filter = filter === key ? null : key;
      paintCases();
      paintAlerts();
      $("#alertsSection").scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
    },
  });
}

function paint(next) {
  data = next;

  // 1. Health & Status
  renderStatus($("#statusPill"), data.forecast, data.needs_setup, data.needs_account);
  renderHealthIndicator($("#healthCard"), data.health_indicator);

  // 2. Metrics & Overview
  renderKpis($("#kpis"), data.kpis);
  paintCases();
  renderLoop($("#loop"), data.trace);

  // 3. 14-Day Forecast
  renderForecastNote($("#forecastNote"), data.forecast);
  renderChart($("#chart"), data.forecast);

  // 4. Alerts
  paintAlerts();

  // 5. Receipts & Audit
  renderReceipts($("#receipts"), data.receipts, data.audit, $("#chainBadge"), { onUndo });
  renderFullAuditReceipts($("#fullReceiptsList"), data.receipts, data.audit, { onUndo });

  // 6. Subscription Intelligence & Transactions
  renderSubscriptionIntelligence(data.subscription_intelligence, subFilter, { onPause: onPausePlanFromSubTable });
  renderTransactions($("#txTableBody"), data.transactions, txFilter, txSearchQuery);

  // 7. Side Panels
  renderAccounts($("#accounts"), data.accounts, data.limits);
  renderUpcoming($("#upcoming"), data.upcoming);
  renderSilent($("#silent"), data.silent_log);
  renderPolicy($("#policy"), data.policy);

  // 8. Manage Data Forms
  renderData(data);

  showView();
}

async function guarded(task) {
  try {
    return await task();
  } catch (error) {
    toast(error.message, true);
    if (error.status === 404 || error.status === 409) {
      paint(await api.dashboard());
    }
    return null;
  }
}

// ---------- CONSENT GATE (APPROVAL MODAL) ----------
function openConsent(alert, option) {
  const dialog = $("#consent");
  const { consent } = option;

  $("#consentTitle").textContent = option.kind === "dismiss" ? "Dismiss Alert" : "Approve Preventive Action";
  $("#consentIntro").textContent = option.title;

  $("#consentRows").replaceChildren(
    ...[
      ["Action Type", option.kind === "transfer" ? "Internal Buffer Transfer" : (option.kind === "pause_mandate" ? "Pause Auto-Debit" : "Dismiss Finding")],
      ["Transfer Amount", consent.amount ? inr(consent.amount) : "₹0 (No Money Moves)"],
      ["Destination", consent.destination],
      ["Beneficiary / Obligation", consent.merchant],
    ].map(([label, value]) => el("div", {}, el("dt", {}, label), el("dd", {}, value)))
  );

  $("#consentApprove").onclick = async () => {
    dialog.close();
    const result = await guarded(() => api.execute(option.id, { approved: true, ...consent }));
    if (result) {
      paint(result.dashboard);
      toast(`Action Executed. ${result.receipt.summary}`);
    }
  };

  $("#consentCancel").onclick = () => dialog.close();
  dialog.showModal();
  $("#consentApprove").focus();
}

// ---------- DISMISSAL CONFIRMATION MODAL ----------
let pendingDismissAction = null;

function openDismissModal(alert, dismissOption) {
  const dialog = $("#dismissModal");
  $("#dismissIntro").textContent = `Dismiss the alert: "${alert.title}"? It will be removed from your dashboard.`;

  pendingDismissAction = async () => {
    dialog.close();
    let result = null;
    if (dismissOption) {
      result = await guarded(() => api.execute(dismissOption.id, { approved: true, ...dismissOption.consent }));
    } else {
      result = await guarded(() => api.dismiss(alert.id));
    }
    if (result) {
      const fresh = result.dashboard || result;
      paint(fresh);
      toast(`Alert dismissed: ${alert.title}`);
    }
  };

  $("#dismissConfirm").onclick = pendingDismissAction;
  $("#dismissCancel").onclick = () => dialog.close();
  dialog.showModal();
}

// ---------- PAUSE PLAN FROM SUBSCRIPTION INTELLIGENCE TABLE ----------
function onPausePlanFromSubTable(mandate) {
  // Find matching alert or create prompt
  let foundOption = null;
  let foundAlert = null;
  for (const alert of (data.alerts || [])) {
    for (const opt of (alert.options || [])) {
      if (opt.kind === "pause_mandate" && opt.params.mandate_id === mandate.id) {
        foundOption = opt;
        foundAlert = alert;
        break;
      }
    }
    if (foundOption) break;
  }

  if (foundOption && foundAlert) {
    openConsent(foundAlert, foundOption);
  } else {
    // Direct pause consent
    const mockOption = {
      id: `manual|pause|${mandate.id}`,
      kind: "pause_mandate",
      title: `Pause ${mandate.merchant} (${inr(mandate.amount)})`,
      consent: {
        amount: mandate.amount,
        destination: "No funds move (mandate paused)",
        merchant: mandate.merchant,
      },
    };
    openConsent({ id: `manual:${mandate.id}` }, mockOption);
  }
}

// ---------- UNDO ACTION ----------
async function onUndo(receipt) {
  const confirmed = window.confirm(`Undo "${receipt.summary}"? This will reverse the balances or resume the mandate.`);
  if (!confirmed) return;
  const result = await guarded(() => api.undo(receipt.id));
  if (result) {
    paint(result.dashboard);
    toast(`Reversed. ${result.receipt.summary}`);
  }
}

// ---------- HEADER ACTIONS ----------
async function runCycle() {
  const button = $("#runCycle");
  button.disabled = true;
  for (let i = 0; i < data.trace.length; i++) {
    renderLoop($("#loop"), data.trace, i);
    await sleep(300);
  }
  const fresh = await guarded(() => api.run());
  if (fresh) {
    paint(fresh);
    toast("Agent cycle complete. Telemetry synchronized.");
  } else {
    renderLoop($("#loop"), data.trace);
  }
  button.disabled = false;
}

$("#runCycle").addEventListener("click", runCycle);

async function loadSampleDataset() {
  const confirmed = window.confirm("Load the synthetic hackathon scenario? This populates simulated checking, buffer buckets, income, and recurring mandates.");
  if (!confirmed) return;
  const btn1 = $("#loadDemo");
  const btn2 = $("#quickReloadDemo");
  if (btn1) btn1.disabled = true;
  if (btn2) btn2.disabled = true;

  const fresh = await guarded(() => api.loadDemo());
  if (fresh) {
    filter = null;
    location.hash = "#dashboard";
    paint(fresh);
    toast("Synthetic scenario loaded. Rent shortfall, price hike, and duplicate detected.");
  }
  if (btn1) btn1.disabled = false;
  if (btn2) btn2.disabled = false;
}

$("#loadDemo").addEventListener("click", loadSampleDataset);
const quickBtn = $("#quickReloadDemo");
if (quickBtn) quickBtn.addEventListener("click", loadSampleDataset);
const dataLoadSampleBtn = $("#dataLoadSampleBtn");
if (dataLoadSampleBtn) dataLoadSampleBtn.addEventListener("click", loadSampleDataset);

// ---------- ADD MENU ----------
function openAddMenu() {
  $("#addMenu").showModal();
}

$("#addInfo").addEventListener("click", openAddMenu);
$("#addMenuClose").addEventListener("click", () => $("#addMenu").close());

document.querySelectorAll("#addMenu [data-target]").forEach((button) => {
  button.addEventListener("click", () => {
    $("#addMenu").close();
    location.hash = "#data";
    showView();
    const form = document.getElementById(button.dataset.target);
    if (form) {
      form.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "center" });
      const first = form.querySelector("input, select");
      if (first) first.focus({ preventScroll: true });
    }
  });
});

// Quick add shortcut buttons across views
document.querySelectorAll("[data-add]").forEach((btn) => {
  btn.addEventListener("click", () => {
    const targetFormMap = {
      bucket: "bucketForm",
      mandate: "mandateForm",
      income: "incomeForm",
      account: "accountForm",
    };
    const targetId = targetFormMap[btn.dataset.add] || "accountForm";
    location.hash = "#data";
    showView();
    const form = document.getElementById(targetId);
    if (form) {
      form.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "center" });
      const first = form.querySelector("input, select");
      if (first) first.focus({ preventScroll: true });
    }
  });
});

// ---------- SUBSCRIPTION INTELLIGENCE FILTERS ----------
document.querySelectorAll("[data-sub-filter]").forEach((chip) => {
  chip.addEventListener("click", () => {
    document.querySelectorAll("[data-sub-filter]").forEach((c) => c.classList.remove("active"));
    chip.classList.add("active");
    subFilter = chip.dataset.subFilter;
    if (data) renderSubscriptionIntelligence(data.subscription_intelligence, subFilter, { onPause: onPausePlanFromSubTable });
  });
});

// ---------- TRANSACTION FILTERS & SEARCH ----------
document.querySelectorAll("[data-tx-filter]").forEach((chip) => {
  chip.addEventListener("click", () => {
    document.querySelectorAll("[data-tx-filter]").forEach((c) => c.classList.remove("active"));
    chip.classList.add("active");
    txFilter = chip.dataset.txFilter;
    if (data) renderTransactions($("#txTableBody"), data.transactions, txFilter, txSearchQuery);
  });
});

const txSearch = $("#txSearch");
if (txSearch) {
  txSearch.addEventListener("input", (e) => {
    txSearchQuery = e.target.value;
    if (data) renderTransactions($("#txTableBody"), data.transactions, txFilter, txSearchQuery);
  });
}

// ---------- DATA MANAGEMENT INIT ----------
initData({ onChange: paint, toast });

// ---------- BOOTSTRAP ----------
guarded(api.dashboard).then((first) => {
  if (first) {
    if (first.needs_setup) location.hash = "#data";
    paint(first);
  } else {
    $("#statusPill").textContent = "Cannot connect to SpendGuard backend.";
  }
});
