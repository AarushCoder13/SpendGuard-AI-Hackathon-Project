# SpendGuard AI — Hackathon Presentation & Demonstration Guide

> **Project Name:** SpendGuard AI (formerly PSGBOA)  
> **Tagline:** *Your money. One step ahead.*  
> **Category:** Fintech / Autonomous AI Agents / Financial Health & Security  
> **Deployment Status:** Hackathon-ready, single-command run, Docker & Render blueprint ready.

---

## 1. Executive Summary & Problem

Traditional banking apps and budgeting tools suffer from a fundamental flaw: **they are reactive autopsies of past financial mistakes**.
- They alert you **after** an overdraft fee of ₹450 is already debited.
- They inform you **after** a streaming subscription sneakily hiked its monthly price by 40%.
- They show monthly summaries **after** duplicate mandates have drained thousands over months of neglected renewals.

### The SpendGuard AI Solution
**SpendGuard AI** is an autonomous agentic financial guardian designed around **prospective cash-flow protection**. Instead of looking backward, SpendGuard projects your liquidity **14 days into the future**, detects impending overdraft gaps and subscription anomalies before scheduled debits occur, and formulates mathematically verified preventive actions.

Crucially, **SpendGuard AI adheres to the principle of Sovereign Consent**:
The agent never executes a transaction on hallucinated whim or without explicit user approval. Every recommended action requires a one-tap cryptographic consent check, enforces hard financial guardrails (caps, internal-only transfers, essential-bill protections), and records every operation into a tamper-evident **SHA-256 hash-chained audit ledger** with instant one-click reversal.

---

## 2. Three-Minute Judge Demonstration Script

Use this exact script and click flow during the live hackathon pitch (target time: 2:45 to 3:00):

### ⏱️ Minute 0:00 - 0:45 | The Hook & Landing Page
- **Action:** Open `http://localhost:8000/` (or the deployed URL).
- **Pitch:**
  > *"Judges, modern banking tells you what happened yesterday. SpendGuard AI tells you what will happen on Day 2, Day 6, and Day 14. We built an autonomous financial guardian that eliminates overdraft fees, catches stealth price increases, and audits subscription leaks before money leaves your account."*
- **Action:** Scroll to the **Interactive Product Preview** on the landing page.
- **Click:** Click the scenario pills:
  1. Click **Rent Shortfall** -> point out the live dip into negative territory on Day 2.
  2. Click **+40% Price Spike** -> show the StreamFlix price hike detection.
  3. Click **Safeguard Executed** -> show how the curve lifts above zero.
- **Click:** Click **Launch App** or **Open Guardian Dashboard** to open `/app/app.html`.

### ⏱️ Minute 0:45 - 1:45 | The Predictive Engine & Shortfall Resolution
- **Action:** In the dashboard top bar, click **Sample Data** (or **Reload Sample Data**) to load the repeatable synthetic scenario.
- **Pitch:**
  > *"Here is the live banking guardian dashboard. Notice our Financial Health Score is currently at Grade C (55/100) with an active Overdraft Risk detected.*
  > *In the 14-day cash-flow forecast, our Everyday Checking account holds ₹24,350. But in 48 hours, a ₹25,000 rent mandate debits, which would cause an overdraft shortfall of ₹650 and trigger bank penalty fees."*
- **Action:** Scroll to the first alert: **Shortfall of ₹650 predicted in 2 days**.
- **Click:** Click **Review & Approve Transfer** on Option 1 (Move ₹650 from Bill Buffer).
- **Pitch:**
  > *"Notice the Sovereign Consent Modal. The agent proposes moving exactly ₹650 from the user's lowest-protected internal bucket ('Bill Buffer') to checking. The money stays entirely in the user's own accounts. If approved parameters differ by even one rupee, the backend rejects it."*
- **Click:** Click **Approve & Execute**.
- **Action:** Point out the instant UI transformation:
  - The forecast curve turns **100% green and healthy**.
  - The Financial Health Score jumps from **Grade C to Grade B**.
  - A new cryptographic receipt is minted in the Audit Ledger.

### ⏱️ Minute 1:45 - 2:30 | Subscription Intelligence & Anomaly Audit
- **Action:** Click the **Subscription Intelligence** tab in the navigation bar.
- **Pitch:**
  > *"Now let's examine recurring subscriptions. SpendGuard constantly audits recurring commitments against historical charges.*
  > *In our table, SpendGuard flagged three distinct anomalies:*
  > 1. **Price Hike:** StreamFlix spiked by 40% from its ₹350 baseline to ₹490.
  > 2. **Duplicate Subscriptions:** The user is paying twice for MusicWave (Premium at ₹119 and Duo at ₹149).
  > 3. **Dormant Membership:** FitPass gym has been unused for 74 days (&gt;60 day threshold).*
  > *By identifying these, SpendGuard calculates ₹3,768 in recoverable annual savings."*
- **Action:** Click **Pause Plan** next to the redundant MusicWave mandate. Show the consent modal and approve the pause.

### ⏱️ Minute 2:30 - 3:00 | Cryptographic Audit Ledger, Undo & Guardrails
- **Action:** Click the **Audit Ledger** tab.
- **Pitch:**
  > *"Every action executed by SpendGuard is linked via SHA-256 block hashing into a tamper-evident audit ledger. Notice the badge: 'SHA-256 Verified · 2 Blocks'.*
  > *Furthermore, every executed action is reversible. If I click 'Undo Action' right now, the transfer is safely reversed, returning the funds to the Bill Buffer, and the ledger records an undo block.*
  > *All operations run within hard backend guardrails: maximum ₹10,000 per action, ₹25,000 daily cap, internal-only transfers, and zero real money movement.*
  > *SpendGuard AI: Proactive, mathematically verified financial protection you can trust."*

---

## 3. Technology Stack & Architecture

```text
┌────────────────────────────────────────────────────────────────────────┐
│                        SPENDGUARD AI ARCHITECTURE                      │
├────────────────────────────────────────────────────────────────────────┤
│                                                                        │
│   CLIENT LAYER (Vanilla Web Standards - Zero Heavy Bundle)             │
│   ├── Cinematic Landing Page (index.html + landing.js + index.css)     │
│   ├── Professional Banking Dashboard (app.html + main.js + app.css)    │
│   ├── Pure SVG Forecast Visualization (chart.js)                       │
│   └── Typed Client API Gateway (api.js + data.js + ui.js)              │
│                                                                        │
│   FASTAPI APPLICATION GATEWAY (backend/app/main.py)                    │
│   ├── REST Endpoints: /api/dashboard, /api/actions/execute, etc.       │
│   ├── Cloud Health Check: /health & /api/health                        │
│   └── Production Static Asset Mounting                                 │
│                                                                        │
│   AUTONOMOUS AGENT CORE (backend/app/agent/)                           │
│   ├── Stage 1: Monitor & State Ingestion (BankStore)                   │
│   ├── Stage 2: Deterministic 14-Day Simulation Engine (simulator.py)   │
│   ├── Stage 3: Multi-Vector Anomaly Detectors (detectors.py)           │
│   │   ├── Liquidity Shortfall & Overdraft Detector                     │
│   │   ├── Silent Price Hike & Drift Analyzer (≥15% alert, <5% silent)  │
│   │   ├── Duplicate Mandate & Service Grouping Analyzer                │
│   │   └── Dormancy & Unused Membership Detector (>60 days)             │
│   ├── Stage 4: Preventive Option Planner (planner.py)                  │
│   │   └── Bucket Protection Ranking (Rank 1 Buffer → Rank 3 Protected) │
│   └── Stage 5: Sovereign Consent Gate & Guardrails (guardrails.py)     │
│       ├── Per-Action Transfer Cap: ₹10,000                             │
│       ├── Daily Cumulative Cap: ₹25,000                                │
│       ├── Internal Accounts Only Restriction                           │
│       └── Essential Bills Protection (Rent, Power, EMI can't pause)    │
│                                                                        │
│   CRYPTOGRAPHIC AUDIT & STORAGE (backend/app/audit/ & data/)           │
│   ├── SHA-256 Hash-Chained Action Ledger (ledger.py)                   │
│   ├── 1-Click State Reversal & Undo Engine                             │
│   └── Local Atomic JSON Persistence (user_data.json)                   │
│                                                                        │
└────────────────────────────────────────────────────────────────────────┘
```

### Key Technical Innovations
1. **Deterministic Over Generative:** Financial math is computed strictly using deterministic algorithms (`simulator.py`), not probabilistic LLM tokens. LLMs (optional Claude integration) are only used for natural language explanation wording.
2. **Conservative Cash Flow Ordering:** When computing daily balances, debits are always evaluated before credits on the same day, preventing false senses of security.
3. **Protection Tiering:** Savings buckets carry protection ranks (Rank 1: Low protection / use first; Rank 2: Secondary; Rank 3: Emergency reserve). The planner automatically prioritizes drawing from Rank 1 buffers before touching emergency reserves.
4. **Tamper-Evident Receipts:** Every approved action is signed into a SHA-256 block chain where block $n$ embeds `prev_hash = hash(block_{n-1})`.

---

## 4. Local Execution & Testing Guide

### Prerequisites
- Python 3.10+ (tested on Python 3.12 and 3.14)

### Quick Start (1 Command)
```bash
# Clone the repository and enter the directory
cd spendguard-ai-hackathon

# Install dependencies
pip install -r requirements.txt

# Start the SpendGuard AI application
python run.py
```

Open your browser:
- **Landing Page:** <http://127.0.0.1:8000>
- **Guardian Dashboard:** <http://127.0.0.1:8000/app/app.html>
- **Interactive API Documentation:** <http://127.0.0.1:8000/docs>
- **Health Check Endpoint:** <http://127.0.0.1:8000/api/health>

### Running Automated Test Suite
SpendGuard AI has 100% passing automated tests covering agent logic, API flows, guardrails, and cryptographic hashing:
```bash
python -m pytest
```
*Current test suite: 36 passed tests.*

---

## 5. Simulated Banking Safety Statement

SpendGuard AI is designed as a **responsible fintech hackathon prototype**:
- **Simulated Telemetry Only:** All account numbers, UPI IDs, balances, and recurring mandates in the demo dataset are synthetic representations.
- **Zero Real Money Movement:** The prototype does not connect to live banking payment rails, NPCI UPI switches, or banking gateways. No actual money ever moves.
- **Client-Side Secret Isolation:** No API keys, credentials, or private secrets are bundled into client-side assets.
