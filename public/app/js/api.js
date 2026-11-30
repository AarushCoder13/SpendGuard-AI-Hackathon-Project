// Thin wrapper around the Spend-Guard API. Same-origin, so no base URL or CORS setup is needed.
async function request(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  let body = null;
  try { body = await res.json(); } catch (_) { /* empty body */ }
  if (!res.ok) {
    const detail = body && body.detail;
    let message = "Something went wrong. Please try again.";
    if (detail && detail.message) message = detail.message;
    else if (typeof detail === "string") message = detail;
    else if (Array.isArray(detail) && detail.length) {
      // Validation error from the server: show which field is wrong.
      const first = detail[0];
      const field = (first.loc || []).filter((p) => p !== "body").join(" ");
      message = `Please check "${field}": ${first.msg}.`;
    }
    const error = new Error(message);
    error.status = res.status;
    error.code = detail && detail.code;
    throw error;
  }
  return body;
}

const send = (method, path, data) => request(path, { method, body: data === undefined ? undefined : JSON.stringify(data) });

export const api = {
  dashboard: () => request("/api/dashboard"),
  run: () => send("POST", "/api/agent/run"),
  loadDemo: () => send("POST", "/api/demo/load"),
  execute: (optionId, consent) => send("POST", "/api/actions/execute", { option_id: optionId, consent }),
  undo: (receiptId) => send("POST", `/api/receipts/${encodeURIComponent(receiptId)}/undo`),
  dismiss: (findingId) => send("POST", "/api/alerts/dismiss", { finding_id: findingId }),

  saveAccount: (body) => send("PUT", "/api/account", body),
  addBucket: (body) => send("POST", "/api/buckets", body),
  updateBucket: (id, body) => send("PUT", `/api/buckets/${encodeURIComponent(id)}`, body),
  deleteBucket: (id) => send("DELETE", `/api/buckets/${encodeURIComponent(id)}`),
  addMandate: (body) => send("POST", "/api/mandates", body),
  updateMandate: (id, body) => send("PUT", `/api/mandates/${encodeURIComponent(id)}`, body),
  deleteMandate: (id) => send("DELETE", `/api/mandates/${encodeURIComponent(id)}`),
  addIncome: (body) => send("POST", "/api/income", body),
  updateIncome: (id, body) => send("PUT", `/api/income/${encodeURIComponent(id)}`, body),
  deleteIncome: (id) => send("DELETE", `/api/income/${encodeURIComponent(id)}`),
  resetAll: () => send("POST", "/api/reset"),
};
