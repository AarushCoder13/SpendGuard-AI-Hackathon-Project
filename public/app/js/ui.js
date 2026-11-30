// SpendGuard AI — UI Rendering Engine
// All nodes built safely via DOM manipulation (no innerHTML for API data) to protect against injection.

export const inr = (n) => `${n < 0 ? "-" : ""}₹${Math.abs(Math.round(n)).toLocaleString("en-IN")}`;
export const shortDate = (iso) => new Date(`${iso}T00:00:00`).toLocaleDateString("en-IN", { day: "numeric", month: "short" });
export const clock = (iso) => new Date(iso).toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" });

export function el(tag, attrs = {}, ...kids) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value == null || value === false) continue;
    if (key === "class") node.className = value;
    else if (key.startsWith("on") && typeof value === "function") node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value === true ? "" : value);
  }
  for (const kid of kids.flat()) {
    if (kid == null || kid === false) continue;
    node.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
  }
  return node;
}

// 1. System Status Pill
export function renderStatus(pill, forecast, needsSetup = false, needsAccount = false) {
  if (needsSetup) {
    pill.className = "pill";
    pill.textContent = "⚙️ Configure accounts to begin";
    return;
  }
  if (needsAccount) {
    pill.className = "pill";
    pill.textContent = "Save checking balance for forecast";
    return;
  }
  const healthy = forecast.status === "healthy";
  pill.className = `pill ${healthy ? "ok" : "risk"}`;
  pill.textContent = healthy
    ? `✓ Forecast Healthy · Lowest ${inr(forecast.min_balance)}`
    : `⚠️ Overdraft Risk · ${inr(forecast.shortfall)} Short on ${shortDate(forecast.first_shortfall_date)}`;
}

// 2. Financial Health Indicator Card
export function renderHealthIndicator(healthCard, health) {
  if (!healthCard || !health) return;
  const scoreNode = document.getElementById("healthScore");
  const gradeNode = document.getElementById("healthGrade");
  const statusNode = document.getElementById("healthStatus");
  const tipNode = document.getElementById("healthTip");
  const factorsNode = document.getElementById("healthFactors");
  const circleNode = document.getElementById("healthCircle");

  if (scoreNode) scoreNode.textContent = health.score;
  if (gradeNode) gradeNode.textContent = `Grade ${health.grade}`;
  if (statusNode) statusNode.textContent = health.status;
  if (tipNode) tipNode.textContent = health.action_tip;

  if (circleNode) {
    const colorMap = {
      emerald: "var(--emerald)",
      blue: "var(--electric-blue)",
      amber: "var(--warn)",
      rose: "var(--rose)",
    };
    circleNode.style.borderColor = colorMap[health.color] || "var(--electric-blue)";
    circleNode.style.boxShadow = `0 0 20px ${colorMap[health.color] || "var(--electric-blue)"}`;
  }

  if (factorsNode && health.factors) {
    factorsNode.replaceChildren(
      ...health.factors.map((f) =>
        el("div", { class: "health-factor-item" },
          el("div", { class: "factor-text" },
            el("strong", {}, f.name),
            el("small", {}, f.description)),
          el("span", { class: `factor-impact ${f.severity || "ok"}` }, f.impact)
        )
      )
    );
  }
}

// 3. KPIs
export function renderKpis(root, kpis) {
  root.replaceChildren(
    ...kpis.map((k) =>
      el("div", { class: "kpi" },
        el("span", { class: "kpi-label" }, k.label),
        el("strong", { class: "kpi-value" }, k.value),
        el("span", { class: "kpi-note" }, k.note))
    )
  );
}

// 4. Cases at a Glance
export function renderCases(root, cases, activeKey, { onSelect }) {
  root.replaceChildren(
    ...cases.map((c) =>
      el("button", {
        type: "button",
        class: `case ${c.status}${activeKey === c.key ? " active" : ""}`,
        "aria-pressed": activeKey === c.key ? "true" : "false",
        onclick: () => onSelect(c.key),
      },
        el("span", { class: "case-top" },
          el("span", { class: "case-name" }, c.name),
          el("span", { class: "case-count" }, c.status === "attention" ? `${c.count} Found` : "Clear")),
        el("strong", { class: "case-headline" }, c.headline),
        el("span", { class: "case-detail" }, c.detail),
        el("span", { class: "case-tag" }, c.case))
    )
  );
}

// 5. 5-Stage Agent Loop
export function renderLoop(root, trace, runningIndex = -1) {
  root.replaceChildren(
    ...trace.map((t, i) => {
      const status = runningIndex >= 0 ? (i < runningIndex ? "done" : i === runningIndex ? "running" : "idle") : t.status;
      return el("li", { class: `step ${status}`, "data-status": status },
        el("span", { class: "step-name" }, t.stage),
        el("span", { class: "step-detail" }, runningIndex >= 0 && i >= runningIndex ? "Processing…" : t.detail));
    })
  );
}

// 6. Forecast Note
export function renderForecastNote(node, forecast) {
  node.textContent = forecast.status === "healthy"
    ? `All good. Checking balance stays safely above zero for the next ${forecast.horizon_days} days. Lowest point: ${inr(forecast.min_balance)} on ${shortDate(forecast.min_date)}.`
    : `Shortfall detected: balance falls below zero on ${shortDate(forecast.first_shortfall_date)}. Lowest dip: ${inr(forecast.min_balance)} on ${shortDate(forecast.min_date)}.`;
}

// 7. Accounts & Buckets Side Panel
export function renderAccounts(root, accounts, limits) {
  const rankLabel = {
    1: "Rank 1 · Buffer",
    2: "Rank 2 · Secondary",
    3: "Rank 3 · Protected",
  };
  root.replaceChildren(
    el("div", { class: "balance" },
      el("span", { class: "muted" }, `${accounts.checking.name} ••${accounts.checking.mask}`),
      el("strong", { class: "big" }, inr(accounts.checking.balance))),
    el("ul", { class: "rows" },
      accounts.buckets.map((b) =>
        el("li", {},
          el("div", {},
            el("span", {}, b.name),
            b.protect_rank ? el("span", { class: "tag quiet", style: "margin-left:6px; font-size:10px;" }, rankLabel[b.protect_rank] || `Rank ${b.protect_rank}`) : null),
          el("span", { class: "amount" }, inr(b.balance))))),
    el("p", { class: "note", style: "margin-top:10px;" },
      `Agent daily transfer quota: ${inr(limits.moved_today)} used of ${inr(limits.daily_cap)} cap.`)
  );
}

// 8. Upcoming Debits Side Panel
export function renderUpcoming(root, upcoming) {
  if (!upcoming.length) {
    root.replaceChildren(el("li", { class: "empty-row note" }, "No recurring debits configured yet."));
    return;
  }
  root.replaceChildren(
    ...upcoming.map((m) =>
      el("li", { class: m.status === "paused" ? "paused" : "" },
        el("span", {},
          el("span", { class: "date" }, shortDate(m.date)),
          m.merchant,
          m.status === "paused" ? el("span", { class: "status-pill unused", style: "margin-left:6px;" }, "Paused") : null,
          m.essential ? el("span", { class: "status-pill ok", style: "margin-left:6px;" }, "Essential") : null),
        el("span", { class: "amount" }, inr(m.amount)))
    )
  );
}

// 9. Historical Price Hike Bars
function historyBars(history) {
  const all = [...history.previous, history.upcoming];
  const max = Math.max(...all);
  return el("div", { class: "history", role: "img", "aria-label": `Past debits ${history.previous.map(inr).join(", ")}, next debit ${inr(history.upcoming)}` },
    all.map((v, i) => {
      const isNew = i === all.length - 1;
      return el("div", { class: `bar-col${isNew ? " new" : ""}` },
        el("span", { class: "bar-value" }, inr(v)),
        el("span", { class: "bar", style: `height:${Math.max(12, Math.round((v / max) * 64))}px` }),
        el("span", { class: "bar-label" }, isNew ? "Upcoming" : `Cycle ${i + 1}`));
    }));
}

// 10. Alerts & Recommendations
const BUTTON_LABEL = {
  transfer: "Review & Approve Transfer",
  pause_mandate: "Review & Pause Mandate",
  dismiss: "Dismiss Alert",
};

export function renderAlerts(root, alerts, { onChoose, onDismiss, emptyTitle = "All clear.", emptyText = "", emptyAction = null }) {
  const countTag = document.getElementById("alertsCountTag");
  if (countTag) countTag.textContent = `${alerts.length} Active`;

  if (!alerts.length) {
    root.replaceChildren(
      el("div", { class: "panel empty", style: "text-align:center; padding:36px 20px;" },
        el("div", { style: "font-size:2rem; margin-bottom:8px;" }, "🛡️"),
        el("strong", { style: "font-size:1.1rem; display:block; margin-bottom:6px;" }, emptyTitle),
        el("p", { class: "note", style: "max-width:440px; margin:0 auto 16px;" }, emptyText),
        emptyAction)
    );
    return;
  }

  root.replaceChildren(
    ...alerts.map((a) => {
      const ranked = a.options.filter((o) => o.rank);
      const secondary = a.options.filter((o) => !o.rank);
      const dismissOption = a.options.find((o) => o.kind === "dismiss");

      return el("article", { class: `alert ${a.severity}` },
        el("div", { class: "alert-head" },
          el("span", { class: "chip" }, a.severity === "high" ? "Critical Shortfall" : (a.severity === "medium" ? "Needs Action" : "Suggestion")),
          el("h3", {}, a.title)),
        el("p", { class: "explain" }, a.explanation.text,
          a.explanation.source === "claude" ? el("span", { class: "badge", style: "margin-left:8px;" }, "Worded by Claude") : null),
        el("dl", { class: "facts" }, a.facts.map((f) => el("div", {}, el("dt", {}, f.label), el("dd", {}, f.value)))),
        a.history ? historyBars(a.history) : null,
        el("div", { class: "options" },
          ranked.map((o) =>
            el("div", { class: "option" },
              el("span", { class: "option-rank" }, o.rank === 1 ? "Option 1 · Recommended Action" : `Option ${o.rank}`),
              el("strong", {}, o.title),
              el("p", {}, o.description),
              el("p", { class: "effect" }, `✓ ${o.effect}`),
              el("div", { class: "option-actions" },
                el("button", { class: "btn small primary-glow", type: "button", onclick: () => onChoose(a, o) }, BUTTON_LABEL[o.kind] || "Review & Approve"),
                dismissOption ? el("button", { class: "btn ghost small", type: "button", onclick: () => onDismiss(a, dismissOption) }, "Dismiss") : null)
            ))),
        secondary.length ? el("div", { style: "margin-top:10px; display:flex; gap:12px;" },
          secondary.map((o) =>
            el("button", { class: "link-btn", type: "button", onclick: () => onChoose(a, o) }, o.title))) : null
      );
    })
  );
}

// 11. Quick Audit Receipts (Dashboard Widget)
export function renderReceipts(root, receipts, audit, badge, { onUndo }) {
  if (badge) {
    badge.textContent = audit.count ? (audit.chain_ok ? `✓ SHA-256 Verified · ${audit.count}` : "⚠️ Chain Broken") : "No Receipts Yet";
    badge.className = `badge${audit.count && audit.chain_ok ? " ok" : ""}`;
  }
  if (!receipts.length) {
    root.replaceChildren(el("li", { class: "empty-row note" }, "Approved actions and verified transfers will appear here."));
    return;
  }
  root.replaceChildren(
    ...receipts.slice(0, 5).map((r) =>
      el("li", { class: `receipt ${r.status}` },
        el("div", { class: "receipt-main" },
          el("span", { class: "receipt-id" }, `${r.id} · ${clock(r.timestamp)}`),
          el("strong", {}, r.summary),
          r.before && r.after && r.before.shortfall !== r.after.shortfall
            ? el("span", { class: "muted" }, `Shortfall ${inr(r.before.shortfall)} → ${inr(r.after.shortfall)}`) : null,
          el("span", { class: "hash" }, `#${r.short_hash}`)),
        el("div", { class: "receipt-side" },
          el("span", { class: `status-pill ${r.status === "executed" ? "ok" : "unused"}` }, r.status === "executed" ? "Executed" : r.status === "blocked" ? "Blocked" : "Undone"),
          r.undoable ? el("button", { class: "btn ghost small", type: "button", onclick: () => onUndo(r) }, "Undo") : null))
    )
  );
}

// 12. Full Cryptographic Audit Ledger (View 4)
export function renderFullAuditReceipts(root, receipts, audit, { onUndo }) {
  const blockCountNode = document.getElementById("ledgerBlockCount");
  const statusTextNode = document.getElementById("ledgerStatusText");
  const fullBadgeNode = document.getElementById("fullChainBadge");

  if (blockCountNode) blockCountNode.textContent = `${audit.count} Block${audit.count !== 1 ? 's' : ''}`;
  if (statusTextNode) {
    statusTextNode.textContent = audit.chain_ok ? "Cryptographically Verified" : "Chain Integrity Broken";
    statusTextNode.className = `meta-val ${audit.chain_ok ? "safe" : "warn"}`;
  }
  if (fullBadgeNode) {
    fullBadgeNode.textContent = audit.chain_ok ? `✓ SHA-256 Verified (${audit.count} Blocks)` : "⚠️ Integrity Failure";
    fullBadgeNode.className = `badge ${audit.chain_ok ? "ok" : "risk"}`;
  }

  if (!receipts.length) {
    root.replaceChildren(el("li", { class: "empty-row note", style: "padding:24px; text-align:center;" },
      "No actions have been executed yet. Load sample data and approve an action to see cryptographic block generation."));
    return;
  }

  root.replaceChildren(
    ...receipts.map((r, idx) =>
      el("li", { class: `receipt ${r.status}`, style: "margin-bottom:12px;" },
        el("div", { class: "receipt-main" },
          el("div", { style: "display:flex; align-items:center; gap:8px;" },
            el("span", { class: "status-pill ok" }, `Block #${receipts.length - idx}`),
            el("span", { class: "receipt-id" }, `${r.id} · ${r.timestamp}`)),
          el("strong", { style: "font-size:1rem; margin:4px 0;" }, r.summary),
          r.before && r.after
            ? el("span", { class: "muted", style: "font-size:0.8rem;" },
                `Forecast Impact: Shortfall ${inr(r.before.shortfall)} → ${inr(r.after.shortfall)} | Lowest Balance ${inr(r.before.min_balance)} → ${inr(r.after.min_balance)}`)
            : null,
          el("div", { style: "display:flex; gap:16px; margin-top:4px;" },
            el("span", { class: "hash" }, `Block Hash: #${r.short_hash}`),
            r.details && r.details.consent ? el("span", { class: "muted", style: "font-size:0.75rem;" }, `Destination: ${r.details.consent.destination}`) : null)),
        el("div", { class: "receipt-side" },
          el("span", { class: `status-pill ${r.status === "executed" ? "ok" : "unused"}` }, r.status === "executed" ? "Chained" : r.status),
          r.undoable ? el("button", { class: "btn ghost small", type: "button", onclick: () => onUndo(r) }, "↩ Undo Action") : null))
    )
  );
}

// 13. Subscription Intelligence View (View 2)
export function renderSubscriptionIntelligence(subs, activeFilter = "all", { onPause }) {
  if (!subs) return;
  const activeCountNode = document.getElementById("subsActiveCount");
  const monthlyBurdenNode = document.getElementById("subsMonthlyBurden");
  const annualBurdenNode = document.getElementById("subsAnnualBurden");
  const anomaliesCountNode = document.getElementById("subsAnomaliesCount");
  const potentialSavingsNode = document.getElementById("subsPotentialSavings");
  const tbody = document.getElementById("subsTableBody");

  if (activeCountNode) activeCountNode.textContent = subs.total_active || 0;
  if (monthlyBurdenNode) monthlyBurdenNode.textContent = inr(subs.total_monthly || 0);
  if (annualBurdenNode) annualBurdenNode.textContent = `${inr(subs.total_annual || 0)} / year`;
  if (anomaliesCountNode) anomaliesCountNode.textContent = subs.anomalies_count || 0;
  if (potentialSavingsNode) potentialSavingsNode.textContent = `${inr(subs.potential_savings_annual || 0)} / yr`;

  if (!tbody) return;

  const items = (subs.items || []).filter((item) => {
    if (activeFilter === "all") return true;
    if (activeFilter === "anomalies") return item.has_anomaly;
    if (activeFilter === "price_hike") return item.flags.includes("price_hike");
    if (activeFilter === "duplicate") return item.flags.includes("duplicate");
    if (activeFilter === "unused") return item.flags.includes("unused");
    return true;
  });

  if (!items.length) {
    tbody.replaceChildren(
      el("tr", {},
        el("td", { colspan: "9", style: "text-align:center; padding:32px; color:var(--muted);" },
          "No mandates matching the selected filter."))
    );
    return;
  }

  tbody.replaceChildren(
    ...items.map((m) => {
      const pills = [];
      if (m.essential) pills.push(el("span", { class: "status-pill ok" }, "Essential Bill"));
      if (m.flags.includes("price_hike")) pills.push(el("span", { class: "status-pill hike" }, "+40% Price Spike"));
      if (m.flags.includes("duplicate")) pills.push(el("span", { class: "status-pill dupe" }, "Duplicate Plan"));
      if (m.flags.includes("unused")) pills.push(el("span", { class: "status-pill unused" }, "Dormant (>60d)"));
      if (!pills.length) pills.push(el("span", { class: "status-pill ok" }, "Normal"));

      return el("tr", {},
        el("td", {},
          el("strong", {}, m.merchant),
          m.service && m.service !== m.merchant ? el("small", { style: "display:block; color:var(--muted); font-size:11px;" }, `Service: ${m.service}`) : null),
        el("td", {}, m.category),
        el("td", {}, m.rail),
        el("td", { class: "tx-amount debit" }, inr(m.amount)),
        el("td", {}, shortDate(m.next_debit)),
        el("td", {}, m.interval_days ? `Every ${m.interval_days}d` : "One-time"),
        el("td", {}, m.last_used_days != null ? `${m.last_used_days}d ago` : "—"),
        el("td", {}, el("div", { style: "display:flex; gap:4px; flex-wrap:wrap;" }, pills)),
        el("td", {},
          !m.essential && m.status === "active"
            ? el("button", { class: "btn ghost small", type: "button", onclick: () => onPause(m) }, "Pause Plan")
            : el("span", { class: "muted", style: "font-size:11px;" }, m.essential ? "Protected" : "Paused"))
      );
    })
  );
}

// 14. Transaction History View (View 3)
export function renderTransactions(tbody, transactions, activeFilter = "all", searchQuery = "") {
  if (!tbody) return;
  const query = (searchQuery || "").trim().toLowerCase();

  const filtered = (transactions || []).filter((tx) => {
    if (activeFilter === "credits" && tx.type !== "credit") return false;
    if (activeFilter === "debits" && tx.type !== "debit") return false;
    if (activeFilter === "agent" && tx.type !== "internal_transfer" && tx.type !== "action") return false;
    if (query) {
      const match = tx.description.toLowerCase().includes(query) ||
                    tx.category.toLowerCase().includes(query) ||
                    tx.rail.toLowerCase().includes(query) ||
                    String(tx.amount).includes(query);
      if (!match) return false;
    }
    return true;
  });

  if (!filtered.length) {
    tbody.replaceChildren(
      el("tr", {},
        el("td", { colspan: "8", style: "text-align:center; padding:32px; color:var(--muted);" },
          "No simulated banking transactions found for this view."))
    );
    return;
  }

  tbody.replaceChildren(
    ...filtered.map((tx) =>
      el("tr", {},
        el("td", {},
          el("span", {}, shortDate(tx.date)),
          el("small", { style: "display:block; color:var(--muted-dark); font-size:11px;" }, tx.time || "00:00")),
        el("td", {},
          el("strong", {}, tx.description),
          tx.badge ? el("span", { class: "status-pill ok", style: "margin-left:6px; font-size:10px;" }, tx.badge) : null),
        el("td", {}, tx.category),
        el("td", {}, tx.rail),
        el("td", {}, tx.account),
        el("td", { class: `tx-amount ${tx.amount >= 0 ? "credit" : "debit"}` },
          `${tx.amount >= 0 ? "+" : ""}${inr(tx.amount)}`),
        el("td", {}, el("span", { class: "badge-simulated" }, "SANDBOX")),
        el("td", {}, el("span", { class: "status-pill ok" }, tx.status || "Settled"))
      )
    )
  );
}

// 15. Silent Telemetry & Policy
export function renderSilent(root, log) {
  if (!log.length) return root.replaceChildren(el("li", { class: "note" }, "Telemetry engine running. No events logged yet."));
  root.replaceChildren(...log.map((l) => el("li", { style: "padding:6px 0; border-bottom:1px solid var(--line); font-size:0.8rem;" }, l.message)));
}

export function renderPolicy(root, policy) {
  root.replaceChildren(
    ...policy.map((p) =>
      el("li", { style: "padding:8px 0; border-bottom:1px solid var(--line);" },
        el("strong", { style: "display:block; font-size:0.85rem; color:var(--text-bright);" }, p.title),
        el("span", { class: "muted", style: "font-size:0.78rem;" }, p.text))
    )
  );
}
