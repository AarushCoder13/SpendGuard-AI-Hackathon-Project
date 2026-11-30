// SpendGuard AI Landing Page Interactivity
(function () {
  // Sticky Topbar Scroll Effect
  const bar = document.querySelector(".topbar");
  if (bar) {
    const onScroll = () => bar.classList.toggle("scrolled", window.scrollY > 20);
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }

  // Reveal On Scroll Animations
  const reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const items = document.querySelectorAll(".feature-card, .workflow-item, .trust-row, .intel-card, .section-intro, .final-cta");
  if (!reduceMotion && "IntersectionObserver" in window) {
    items.forEach((item, index) => {
      item.classList.add("reveal-on-scroll");
      item.style.setProperty("--reveal-delay", (index % 3) * 70 + "ms");
    });
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.1 });
    items.forEach((item) => observer.observe(item));
  }

  // Interactive Product Preview Scenarios
  const scenarios = {
    overdraft: {
      account: "EVERYDAY CHECKING ••4821",
      balance: "₹24,350",
      riskClass: "risk-chip risk",
      riskText: "Shortfall in 48h (-₹650)",
      alertClass: "mock-alert warn",
      alertSymbol: "!",
      alertTitle: "Upcoming Rent Shortfall: ₹650 Gap",
      alertSub: "HomeNest Rentals (₹25,000) debits in 48 hours. Available balance is ₹24,350.",
      areaPath: "M0,60 L60,60 L60,122 L160,122 L160,25 L460,25 L460,150 L0,150 Z",
      linePath: "M0,60 L60,60 L60,122 L160,122 L160,25 L460,25",
      dot1: { cx: 60, cy: 122, fill: "#f87171" },
      dot2: { cx: 160, cy: 25, fill: "#34d399" },
    },
    pricehike: {
      account: "EVERYDAY CHECKING ••4821",
      balance: "₹24,350",
      riskClass: "risk-chip warn",
      riskText: "Stealth Price Hike (+40%)",
      alertClass: "mock-alert hike",
      alertSymbol: "↑",
      alertTitle: "StreamFlix Increased Price by 40%",
      alertSub: "Previous 3 cycles were ₹350. Next auto-debit on Day 6 is billed at ₹490 (+₹140 extra).",
      areaPath: "M0,60 L180,60 L180,78 L260,78 L260,35 L460,35 L460,150 L0,150 Z",
      linePath: "M0,60 L180,60 L180,78 L260,78 L260,35 L460,35",
      dot1: { cx: 180, cy: 78, fill: "#fbbf24" },
      dot2: { cx: 260, cy: 35, fill: "#60a5fa" },
    },
    duplicate: {
      account: "EVERYDAY CHECKING ••4821",
      balance: "₹24,350",
      riskClass: "risk-chip dupe",
      riskText: "2 Redundant Subscriptions",
      alertClass: "mock-alert dupe",
      alertSymbol: "⧉",
      alertTitle: "Paying Twice for MusicWave Service",
      alertSub: "MusicWave Premium (₹119) and MusicWave Duo (₹149) both active. Pausing saves ₹1,788/yr.",
      areaPath: "M0,60 L240,60 L240,75 L300,75 L300,45 L460,45 L460,150 L0,150 Z",
      linePath: "M0,60 L240,60 L240,75 L300,75 L300,45 L460,45",
      dot1: { cx: 240, cy: 75, fill: "#818cf8" },
      dot2: { cx: 300, cy: 45, fill: "#60a5fa" },
    },
    safe: {
      account: "EVERYDAY CHECKING ••4821",
      balance: "₹25,000",
      riskClass: "risk-chip safe",
      riskText: "Forecast 100% Healthy",
      alertClass: "mock-alert safe",
      alertSymbol: "✓",
      alertTitle: "Buffer Safeguard Executed (#a94e)",
      alertSub: "Approved ₹650 transfer from Bill Buffer. Rent covered with ₹0 overdraft penalty.",
      areaPath: "M0,55 L60,55 L60,65 L160,65 L160,20 L460,20 L460,150 L0,150 Z",
      linePath: "M0,55 L60,55 L60,65 L160,65 L160,20 L460,20",
      dot1: { cx: 60, cy: 65, fill: "#34d399" },
      dot2: { cx: 160, cy: 20, fill: "#34d399" },
    },
  };

  const buttons = document.querySelectorAll(".scenario-btn");
  const previewBalance = document.getElementById("previewBalance");
  const previewAccountLabel = document.getElementById("previewAccountLabel");
  const previewRiskChip = document.getElementById("previewRiskChip");
  const previewRiskText = document.getElementById("previewRiskText");
  const previewAlert = document.getElementById("previewAlert");
  const previewAlertTitle = document.getElementById("previewAlertTitle");
  const previewAlertSub = document.getElementById("previewAlertSub");
  const previewArea = document.getElementById("previewArea");
  const previewLine = document.getElementById("previewLine");
  const previewDot1 = document.getElementById("previewDot1");
  const previewDot2 = document.getElementById("previewDot2");

  function applyScenario(key) {
    const s = scenarios[key];
    if (!s) return;

    buttons.forEach((btn) => {
      const match = btn.dataset.scenario === key;
      btn.classList.toggle("active", match);
      btn.setAttribute("aria-selected", match ? "true" : "false");
    });

    if (previewBalance) previewBalance.textContent = s.balance;
    if (previewAccountLabel) previewAccountLabel.textContent = s.account;
    if (previewRiskChip) previewRiskChip.className = s.riskClass;
    if (previewRiskText) previewRiskText.textContent = s.riskText;
    if (previewAlert) previewAlert.className = s.alertClass;
    if (previewAlertTitle) previewAlertTitle.textContent = s.alertTitle;
    if (previewAlertSub) previewAlertSub.textContent = s.alertSub;

    if (previewArea) previewArea.setAttribute("d", s.areaPath);
    if (previewLine) previewLine.setAttribute("d", s.linePath);
    if (previewDot1) {
      previewDot1.setAttribute("cx", s.dot1.cx);
      previewDot1.setAttribute("cy", s.dot1.cy);
      previewDot1.setAttribute("fill", s.dot1.fill);
    }
    if (previewDot2) {
      previewDot2.setAttribute("cx", s.dot2.cx);
      previewDot2.setAttribute("cy", s.dot2.cy);
      previewDot2.setAttribute("fill", s.dot2.fill);
    }
  }

  buttons.forEach((btn) => {
    btn.addEventListener("click", () => {
      applyScenario(btn.dataset.scenario);
    });
  });
})();
