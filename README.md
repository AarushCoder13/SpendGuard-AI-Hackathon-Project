# SpendGuard AI — Autonomous Financial Guardian & Bill Optimizer

**Your money. One step ahead.** SpendGuard AI is an agentic fintech web application that forecasts cash-flow risk 14 days in advance, catches stealth subscription price increases and duplicate mandates, and proposes ranked preventive actions. The agent operates strictly under **Sovereign User Consent**: no sandbox financial operation executes without explicit, one-tap cryptographic approval.

> **Hackathon Prototype Notice:** This repository runs exclusively on simulated banking records and sandbox operations. It is not connected to a live banking rail, credit bureau, or NPCI UPI switch, and must not be used to store real financial passwords, PINs, or card numbers. The current backend keeps a shared state store designed for seamless hackathon evaluations.

---

## What SpendGuard AI Demonstrates

- **Deterministic 14-Day Cash-Flow Forecasting:** Projects liquidity day-by-day without AI hallucination.
- **Financial Health & Protection Score:** Computes real-time 0-100 score, grade (A to D), and actionable recovery factors.
- **Overdraft & Liquidity Shortfall Prevention:** Identifies balance gaps hours before scheduled rent or bill debits.
- **Subscription Intelligence:** 
  - Silent price hike detection (flags charges increasing ≥15% above 3-cycle baseline).
  - Duplicate subscription detection (flags redundant mandates for the same service group).
  - Dormant/forgotten membership detection (flags unused plans inactive for &gt;60 days).
  - Annual recoverable savings calculation.
- **Simulated Transaction Statement:** Realistic ledger of salary deposits, auto-debits, and agent-executed buffer transfers.
- **Sovereign User Consent Gate:** The agent proposes options, but the user must explicitly approve the exact triple (`amount`, `destination`, `merchant`).
- **Cryptographic Audit Ledger:** Action receipts chained using SHA-256 block hashing with instant 1-click Undo reversal.
- **Hard Guardrails:** ₹10,000 per-action limit, ₹25,000 daily cap, internal-only transfer scope, and essential-bill protection (rent, utilities, and EMIs cannot be paused).

---

## 3-Minute Hackathon Judge Walkthrough

A complete, timed script and click-by-click guide is available in [HACKATHON_DEMO.md](HACKATHON_DEMO.md).

---

## Run Locally

Requires Python 3.10+ (tested on Python 3.12 and Python 3.14).

### Option 1: Standard Setup
```bash
# 1. Create and activate a virtual environment
python -m venv .venv
# On Windows PowerShell:
.venv\Scripts\Activate.ps1
# On macOS/Linux:
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Start the application
python run.py
```

### Option 2: Quick Start
```bash
pip install -r requirements.txt
python run.py
```

Then open your browser:
- **Cinematic Landing Page:** <http://localhost:8000>
- **Guardian Dashboard:** <http://localhost:8000/app/app.html>
- **FastAPI Interactive Docs:** <http://localhost:8000/docs>
- **Health Check Endpoint:** <http://localhost:8000/api/health> or <http://localhost:8000/health>

---

## Run Automated Tests

SpendGuard AI includes 36 automated unit and integration tests covering agent simulation, detectors, planner options, guardrails, and API flows:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

---

## Deployment Configuration (Production Ready)

The frontend and backend deploy together as a unified application. FastAPI statically mounts `frontend/` at `/` while serving the JSON API at `/api`. No separate Node build step or CORS configuration is needed.

### Environment Variables
| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `PORT` | `8000` | Port listened to by the web server (automatically set by Render/Heroku/Railway). |
| `HOST` | `0.0.0.0` | Host interface binding (`0.0.0.0` ensures cloud platform accessibility). |
| `PSGBOA_DATA_FILE` | `data/user_data.json` | Path to the JSON state store (persistent disk in production). |
| `ANTHROPIC_API_KEY`| *None* (optional) | Optional Claude API key for natural language explanation wording. |

### Option A — Render Blueprint (`render.yaml`)
1. Push this repository to GitHub.
2. In Render, select **New → Blueprint**, connect your repository, and select `render.yaml`.
3. Render builds the Docker image and configures the `/api/health` health check.
4. Open the deployed application URL.

### Option B — Docker Container
```bash
# Build the Docker image
docker build -t spendguard-ai .

# Run the container with persistent data volume
docker run --rm -p 8000:8000 \
  -e HOST=0.0.0.0 \
  -e PORT=8000 \
  -e PSGBOA_DATA_FILE=/var/data/user_data.json \
  -v spendguard-data:/var/data \
  spendguard-ai
```
Then visit <http://localhost:8000>.

---

## Project Structure

```text
spendguard-ai-hackathon/
├── backend/
│   ├── app/
│   │   ├── agent/               # Autonomous agent loop
│   │   │   ├── detectors.py     # Shortfall, price hike, duplicate & unused detectors
│   │   │   ├── explainer.py     # Natural language wording layer
│   │   │   ├── guardrails.py    # Hard transfer limits, daily caps, essential bill policy
│   │   │   ├── orchestrator.py  # 5-stage loop, health score, intelligence & history
│   │   │   ├── planner.py       # Ranked preventive options generator
│   │   │   ├── simulator.py     # Deterministic 14-day cash-flow simulation engine
│   │   │   └── tools.py         # Internal transfers & mandate pausing tools
│   │   ├── audit/
│   │   │   └── ledger.py        # SHA-256 hash-chained tamper-evident receipt ledger
│   │   ├── bank/
│   │   │   ├── models.py        # Account, Bucket, Mandate, Inflow data models
│   │   │   └── store.py         # BankStore state management & serialization
│   │   ├── config.py            # Global thresholds, caps, and paths
│   │   ├── demo.py              # Synthetic hackathon demo dataset
│   │   ├── main.py              # FastAPI app setup, health check & static file mount
│   │   ├── routes.py            # JSON REST API endpoints
│   │   └── state.py             # Atomic file locking and persistence
│   └── tests/                   # 36 automated test cases
├── frontend/
│   ├── app/
│   │   ├── app.html             # Professional Guardian Dashboard
│   │   ├── css/app.css          # Dashboard layout and component styles
│   │   └── js/
│   │       ├── api.js           # API client
│   │       ├── chart.js         # Interactive 14-day SVG forecast chart
│   │       ├── data.js          # CRUD forms for checking, buckets, debits, income
│   │       ├── main.js          # App router, filter controller & consent modals
│   │       └── ui.js            # DOM renderer for health, intelligence, receipts
│   ├── css/
│   │   ├── index.css            # Cinematic AI startup landing page styles
│   │   └── tokens.css           # Design tokens, fonts, dark navy & electric blue palette
│   ├── js/landing.js            # Interactive scenario preview switcher
│   ├── favicon.svg              # SpendGuard AI shield favicon
│   └── index.html               # Cinematic landing page
├── Dockerfile                   # Production container definition
├── render.yaml                  # Render Infrastructure-as-Code Blueprint
├── requirements.txt             # Production Python dependencies
├── requirements-dev.txt         # Development & testing dependencies
├── run.py                       # Single-command launcher
├── HACKATHON_DEMO.md            # 3-minute pitch script & judge demo guide
└── README.md                    # Project documentation
```
