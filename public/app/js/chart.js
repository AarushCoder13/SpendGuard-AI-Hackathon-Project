// SpendGuard AI — Interactive 14-Day Forecast SVG Chart
import { inr, shortDate } from "./ui.js";

const NS = "http://www.w3.org/2000/svg";
const svg = (tag, attrs = {}, text) => {
  const n = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  if (text != null) n.textContent = text;
  return n;
};

const compact = (n) => {
  const a = Math.abs(n);
  const s = a >= 100000 ? `${(a / 100000).toFixed(a % 100000 ? 1 : 0)}L` : a >= 1000 ? `${Math.round(a / 1000)}K` : `${a}`;
  return `${n < 0 ? "-" : ""}₹${s}`;
};

export function renderChart(container, forecast) {
  container.replaceChildren();
  const tooltip = document.getElementById("chartTooltip");
  const W = 760, H = 290, pad = { l: 64, r: 24, t: 20, b: 36 };
  const days = forecast.days || [];
  if (!days.length) return;

  const values = days.map((d) => d.balance);
  let lo = Math.min(0, ...values);
  let hi = Math.max(0, ...values);
  const span = hi - lo || 1;
  lo -= span * 0.08;
  hi += span * 0.08;

  const x = (i) => pad.l + (i * (W - pad.l - pad.r)) / (days.length - 1);
  const y = (v) => pad.t + ((hi - v) * (H - pad.t - pad.b)) / (hi - lo);
  const zeroY = y(0);

  const root = svg("svg", {
    viewBox: `0 0 ${W} ${H}`,
    role: "img",
    class: "chart-svg",
    "aria-label": forecast.status === "healthy"
      ? `Cash flow forecast healthy. Lowest balance ${inr(forecast.min_balance)} on ${shortDate(forecast.min_date)}.`
      : `Cash flow forecast at risk. Shortfall ${inr(forecast.shortfall)} on ${shortDate(forecast.first_shortfall_date)}.`,
  });

  // Gradient Defs & Clip Paths
  const defs = svg("defs");

  // Linear gradient for positive balance area
  const gradOk = svg("linearGradient", { id: "gradOk", x1: "0", y1: "0", x2: "0", y2: "1" });
  gradOk.append(svg("stop", { offset: "0%", "stop-color": "#38bdf8", "stop-opacity": "0.3" }));
  gradOk.append(svg("stop", { offset: "100%", "stop-color": "#38bdf8", "stop-opacity": "0.0" }));
  defs.append(gradOk);

  // Linear gradient for shortfall area
  const gradShort = svg("linearGradient", { id: "gradShort", x1: "0", y1: "0", x2: "0", y2: "1" });
  gradShort.append(svg("stop", { offset: "0%", "stop-color": "#f87171", "stop-opacity": "0.0" }));
  gradShort.append(svg("stop", { offset: "100%", "stop-color": "#f87171", "stop-opacity": "0.25" }));
  defs.append(gradShort);

  // Clip paths: above zero and below zero
  const above = svg("clipPath", { id: "clipAbove" });
  above.append(svg("rect", { x: 0, y: 0, width: W, height: zeroY }));
  defs.append(above);

  const below = svg("clipPath", { id: "clipBelow" });
  below.append(svg("rect", { x: 0, y: zeroY, width: W, height: H - zeroY }));
  defs.append(below);

  root.append(defs);

  // Grid lines & Y-axis labels
  const yTicks = [...new Set([Math.round(lo + span * 0.08), 0, Math.round(hi - span * 0.08)])];
  yTicks.forEach((t) => {
    const isZero = t === 0;
    root.append(svg("line", {
      x1: pad.l,
      x2: W - pad.r,
      y1: y(t),
      y2: y(t),
      class: isZero ? "zero-line" : "grid-line",
    }));
    root.append(svg("text", {
      x: pad.l - 10,
      y: y(t) + 4,
      class: isZero ? "axis zero-label" : "axis",
      "text-anchor": "end",
    }, compact(t)));
  });

  // Shortfall Danger Zone Background Shading
  const negativeDays = days.filter((d) => d.balance < 0);
  if (negativeDays.length) {
    const firstOffset = negativeDays[0].offset;
    const lastOffset = negativeDays[negativeDays.length - 1].offset;
    const bandX = x(firstOffset);
    const bandW = Math.max(12, x(lastOffset) - bandX);
    root.append(svg("rect", {
      x: bandX,
      y: zeroY,
      width: bandW,
      height: Math.max(4, H - pad.b - zeroY),
      class: "short-band",
    }));
    root.append(svg("text", {
      x: bandX + 6,
      y: H - pad.b - 6,
      fill: "#f87171",
      "font-size": "9px",
      "font-family": "monospace",
      "font-weight": "bold",
    }, "OVERDRAFT ZONE"));
  }

  // Stepped Balance Path Construction
  let pathD = `M ${x(0)} ${y(values[0])}`;
  for (let i = 1; i < days.length; i++) {
    pathD += ` H ${x(i)} V ${y(values[i])}`;
  }

  // Area fill above zero
  const areaOkD = `${pathD} V ${zeroY} H ${x(0)} Z`;
  root.append(svg("path", { d: areaOkD, fill: "url(#gradOk)", "clip-path": "url(#clipAbove)" }));

  // Area fill below zero
  const areaShortD = `${pathD} V ${zeroY} H ${x(0)} Z`;
  root.append(svg("path", { d: areaShortD, fill: "url(#gradShort)", "clip-path": "url(#clipBelow)" }));

  // Lines
  root.append(svg("path", { d: pathD, class: "line-ok", "clip-path": "url(#clipAbove)" }));
  root.append(svg("path", { d: pathD, class: "line-short", "clip-path": "url(#clipBelow)" }));

  // Event & Day Markers
  days.forEach((d, i) => {
    const hasEvents = d.events && d.events.length > 0;
    const isMin = d.date === forecast.min_date;
    const radius = hasEvents ? 5.5 : (isMin ? 4.5 : 3.5);
    const dotClass = d.balance < 0 ? "dot-short" : "dot-ok";

    const dot = svg("circle", {
      cx: x(i),
      cy: y(d.balance),
      r: radius,
      class: dotClass,
      tabindex: 0,
      "aria-label": `${shortDate(d.date)}: Balance ${inr(d.balance)}`,
    });

    // Tooltip interaction
    const showTip = (evt) => {
      if (!tooltip) return;
      const eventDetails = d.events && d.events.length
        ? d.events.map((e) => `<div style="margin-top:3px; color:${e.kind === 'credit' ? '#34d399' : '#f8fafc'}">${e.kind === 'credit' ? '+' : '-'}${inr(e.amount)} ${e.label}</div>`).join("")
        : `<div style="color:#94a3b8; font-size:11px;">No transactions scheduled</div>`;

      tooltip.innerHTML = `
        <div style="font-weight:700; color:#38bdf8; margin-bottom:2px;">${shortDate(d.date)} (Day ${d.offset})</div>
        <div style="font-size:13px; font-weight:800; color:${d.balance < 0 ? '#f87171' : '#f8fafc'};">Balance: ${inr(d.balance)}</div>
        <div style="margin-top:6px; border-top:1px solid #334155; padding-top:4px;">${eventDetails}</div>
      `;
      tooltip.hidden = false;
      const rect = container.getBoundingClientRect();
      const dotX = evt.clientX || (rect.left + x(i));
      const dotY = evt.clientY || (rect.top + y(d.balance));
      tooltip.style.left = `${Math.min(window.innerWidth - 220, Math.max(10, dotX + 12))}px`;
      tooltip.style.top = `${Math.max(10, dotY - 50)}px`;
    };

    const hideTip = () => {
      if (tooltip) tooltip.hidden = true;
    };

    dot.addEventListener("mouseenter", showTip);
    dot.addEventListener("mouseleave", hideTip);
    dot.addEventListener("focus", showTip);
    dot.addEventListener("blur", hideTip);

    root.append(dot);
  });

  // X-axis labels
  days.forEach((d, i) => {
    if (i % 2 === 0 || i === days.length - 1) {
      root.append(svg("text", {
        x: x(i),
        y: H - 10,
        class: "axis",
        "text-anchor": "middle",
      }, i === 0 ? "Today" : shortDate(d.date)));
    }
  });

  container.append(root);
}
