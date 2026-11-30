// "My data" view: forms and lists where the user enters and edits their own financial data.
import { api } from "./api.js";
import { el, inr, shortDate } from "./ui.js";

const $ = (selector) => document.querySelector(selector);
const PROTECTION = { 1: "Use first", 2: "Use if needed", 3: "Protected" };

const editing = { bucket: null, mandate: null, income: null };
let latest = null;
let hooks = { onChange: () => {}, toast: () => {} };

// ---------- form helpers ----------
function wholeNumber(form, name, { optional = false } = {}) {
  const raw = form.elements[name].value.trim();
  if (raw === "") {
    if (optional) return null;
    throw new Error("Please fill in every required field.");
  }
  const n = Number(raw);
  if (!Number.isInteger(n)) throw new Error("Amounts must be whole rupees, like 2500.");
  return n;
}

function parseHistory(raw) {
  const parts = raw.split(",").map((p) => p.trim()).filter(Boolean);
  const values = parts.map(Number);
  if (values.some((n) => !Number.isInteger(n) || n <= 0)) throw new Error("Previous amounts must be whole rupees separated by commas.");
  return values.slice(-6);
}

function setEditing(kind, form, record) {
  editing[kind] = record ? record.id : null;
  const submit = form.querySelector('button[type="submit"]');
  const cancel = form.querySelector("[data-cancel]");
  const base = submit.dataset.base || (submit.dataset.base = submit.textContent);
  submit.textContent = record ? "Save changes" : base;
  cancel.hidden = !record;
  if (!record) {
    form.reset();
    if (form.elements.interval_days) form.elements.interval_days.value = 30;
  }
}

async function run(task, doneMessage) {
  try {
    const dashboard = await task();
    hooks.onChange(dashboard);
    if (doneMessage) hooks.toast(doneMessage);
    return true;
  } catch (error) {
    hooks.toast(error.message, true);
    return false;
  }
}

function confirmDelete(label) {
  return window.confirm(`Delete ${label}? This cannot be undone.`);
}

// ---------- records lists ----------
function row(title, meta, { onEdit, onDelete }) {
  return el("li", { class: "record" },
    el("div", { class: "record-main" }, el("strong", {}, title), el("span", { class: "muted" }, meta)),
    el("div", { class: "record-actions" },
      el("button", { class: "btn ghost small", type: "button", onclick: onEdit }, "Edit"),
      el("button", { class: "btn ghost small", type: "button", onclick: onDelete }, "Delete")));
}

const repeats = (days) => (days > 0 ? `every ${days} days` : "once");

export function renderData(dashboard) {
  latest = dashboard;
  const { data } = dashboard;

  $("#welcome").hidden = !dashboard.needs_account;

  // Checking form: prefill unless the user is typing in it right now
  const accountForm = $("#accountForm");
  if (!accountForm.contains(document.activeElement)) {
    accountForm.elements.name.value = dashboard.needs_account ? "" : data.checking.name;
    accountForm.elements.last4.value = data.checking.last4 || "";
    accountForm.elements.balance.value = dashboard.needs_account ? "" : data.checking.balance;
  }

  const empty = (text) => el("li", { class: "empty-row" }, text);

  $("#bucketList").replaceChildren(
    ...(data.buckets.length ? data.buckets.map((b) =>
      row(b.name, `${inr(b.balance)} · ${PROTECTION[b.protect_rank]}`, {
        onEdit: () => startEditBucket(b),
        onDelete: () => confirmDelete(b.name) && run(() => api.deleteBucket(b.id), "Bucket deleted."),
      })) : [empty("No savings buckets yet. Optional, but they let the agent fix a shortfall.")]));

  $("#mandateList").replaceChildren(
    ...(data.mandates.length ? data.mandates.map((m) =>
      row(m.merchant, `${inr(m.amount)} on ${shortDate(m.next_debit)} · ${repeats(m.interval_days)} · ${m.category}${m.essential ? " · essential" : ""}${m.status === "paused" ? " · paused" : ""}`, {
        onEdit: () => startEditMandate(m),
        onDelete: () => confirmDelete(m.merchant) && run(() => api.deleteMandate(m.id), "Debit deleted."),
      })) : [empty("No recurring debits yet. Add rent, bills and subscriptions.")]));

  $("#incomeList").replaceChildren(
    ...(data.income.length ? data.income.map((i) =>
      row(i.label, `${inr(i.amount)} on ${shortDate(i.next_date)} · ${repeats(i.interval_days)}`, {
        onEdit: () => startEditIncome(i),
        onDelete: () => confirmDelete(i.label) && run(() => api.deleteIncome(i.id), "Income deleted."),
      })) : [empty("No income yet. Add your salary so the forecast knows when money arrives.")]));
}

// ---------- edit starters ----------
function startEditBucket(b) {
  const form = $("#bucketForm");
  setEditing("bucket", form, b);
  form.elements.name.value = b.name;
  form.elements.balance.value = b.balance;
  form.elements.protect_rank.value = b.protect_rank;
  form.scrollIntoView({ behavior: "smooth", block: "center" });
}

function startEditMandate(m) {
  const form = $("#mandateForm");
  setEditing("mandate", form, m);
  form.elements.merchant.value = m.merchant;
  form.elements.amount.value = m.amount;
  form.elements.next_debit.value = m.next_debit;
  form.elements.interval_days.value = m.interval_days;
  form.elements.category.value = m.category;
  form.elements.rail.value = m.rail;
  form.elements.last_used_days.value = m.last_used_days ?? "";
  form.elements.history.value = m.history.join(", ");
  form.elements.service.value = m.service;
  form.elements.essential.checked = m.essential;
  form.scrollIntoView({ behavior: "smooth", block: "center" });
}

function startEditIncome(i) {
  const form = $("#incomeForm");
  setEditing("income", form, i);
  form.elements.label.value = i.label;
  form.elements.amount.value = i.amount;
  form.elements.next_date.value = i.next_date;
  form.elements.interval_days.value = i.interval_days;
  form.scrollIntoView({ behavior: "smooth", block: "center" });
}

// ---------- wiring ----------
export function initData(options) {
  hooks = options;

  $("#accountForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const f = event.target;
    try {
      const body = { name: f.elements.name.value.trim(), last4: f.elements.last4.value.trim(), balance: wholeNumber(f, "balance") };
      await run(() => api.saveAccount(body), "Account saved.");
    } catch (error) { hooks.toast(error.message, true); }
  });

  $("#bucketForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const f = event.target;
    try {
      const body = { name: f.elements.name.value.trim(), balance: wholeNumber(f, "balance"), protect_rank: Number(f.elements.protect_rank.value) };
      const id = editing.bucket;
      if (await run(() => (id ? api.updateBucket(id, body) : api.addBucket(body)), id ? "Bucket updated." : "Bucket added.")) setEditing("bucket", f, null);
    } catch (error) { hooks.toast(error.message, true); }
  });

  $("#mandateForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const f = event.target;
    try {
      const body = {
        merchant: f.elements.merchant.value.trim(),
        amount: wholeNumber(f, "amount"),
        next_debit: f.elements.next_debit.value,
        interval_days: wholeNumber(f, "interval_days"),
        category: f.elements.category.value,
        rail: f.elements.rail.value,
        last_used_days: wholeNumber(f, "last_used_days", { optional: true }),
        history: parseHistory(f.elements.history.value),
        service: f.elements.service.value.trim(),
        essential: f.elements.essential.checked,
      };
      const id = editing.mandate;
      if (await run(() => (id ? api.updateMandate(id, body) : api.addMandate(body)), id ? "Debit updated." : "Debit added.")) setEditing("mandate", f, null);
    } catch (error) { hooks.toast(error.message, true); }
  });

  $("#incomeForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const f = event.target;
    try {
      const body = { label: f.elements.label.value.trim(), amount: wholeNumber(f, "amount"), next_date: f.elements.next_date.value, interval_days: wholeNumber(f, "interval_days") };
      const id = editing.income;
      if (await run(() => (id ? api.updateIncome(id, body) : api.addIncome(body)), id ? "Income updated." : "Income added.")) setEditing("income", f, null);
    } catch (error) { hooks.toast(error.message, true); }
  });

  for (const [kind, selector] of [["bucket", "#bucketForm"], ["mandate", "#mandateForm"], ["income", "#incomeForm"]]) {
    const form = $(selector);
    form.querySelector("[data-cancel]").addEventListener("click", () => setEditing(kind, form, null));
  }

  $("#resetAll").addEventListener("click", async () => {
    if (!window.confirm("Delete ALL your data and audit receipts from this computer? This cannot be undone.")) return;
    await run(() => api.resetAll(), "All data deleted.");
  });
}
