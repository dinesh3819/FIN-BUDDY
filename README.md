<div align="center">

# 💰 FinBuddy

### *An agentic AI platform that teaches financial literacy to underserved users — and knows when to hand them to a human.*

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)](https://langchain-ai.github.io/langgraph/)
[![React](https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-6-646CFF?style=for-the-badge&logo=vite&logoColor=white)](https://vitejs.dev/)

[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Supabase-4169E1?style=flat-square&logo=postgresql&logoColor=white)](https://supabase.com/)
[![SQLite](https://img.shields.io/badge/SQLite-local_dev-003B57?style=flat-square&logo=sqlite&logoColor=white)](https://sqlite.org/)
[![Neo4j](https://img.shields.io/badge/Neo4j-optional-008CC1?style=flat-square&logo=neo4j&logoColor=white)](https://neo4j.com/)
[![Redis](https://img.shields.io/badge/Redis-optional-DC382D?style=flat-square&logo=redis&logoColor=white)](https://redis.io/)
[![Gemini](https://img.shields.io/badge/Google_Gemini-optional-8E75B2?style=flat-square&logo=googlegemini&logoColor=white)](https://ai.google.dev/)
[![JWT](https://img.shields.io/badge/Auth-JWT_+_bcrypt-000000?style=flat-square&logo=jsonwebtokens&logoColor=white)](https://jwt.io/)

[![Vercel](https://img.shields.io/badge/Frontend-Vercel-000000?style=flat-square&logo=vercel&logoColor=white)](https://vercel.com/)
[![Render](https://img.shields.io/badge/Backend-Render-46E3B7?style=flat-square&logo=render&logoColor=black)](https://render.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)](LICENSE)
[![Tests](https://img.shields.io/badge/E2E_checks-92_passed-brightgreen?style=flat-square)](#-testing)

**🔗 Live Demo:** _add your deployed URL here_ · **📖 Docs:** [Backend](backend/README.md) · [Frontend](frontend/README.md)

</div>

---

> FinBuddy assesses what someone actually knows about money, builds them a personalised learning path, lets them practise banking, investing and fraud-spotting in safe simulations, watches how they behave, and — when someone keeps getting stuck — escalates them to a certified NGO mentor with a full context dossier.

## 📚 Table of Contents

<details open>
<summary><b>Click to expand / collapse</b></summary>

- [🎯 The Problem](#-the-problem)
- [✨ Features](#-features)
- [🧰 Tech Stack](#-tech-stack)
- [🏗️ System Architecture](#️-system-architecture)
- [🤖 The Agent System](#-the-agent-system)
- [🔁 Core Loops](#-core-loops)
- [🗄️ Data Model](#️-data-model)
- [📁 Project Structure](#-project-structure)
- [🔌 API Reference](#-api-reference)
- [🚀 Getting Started](#-getting-started)
- [⚙️ Configuration](#️-configuration)
- [☁️ Deployment](#️-deployment)
- [🧪 Testing](#-testing)
- [🛡️ Safety & Design Decisions](#️-safety--design-decisions)
- [🗺️ Limitations & Roadmap](#️-limitations--roadmap)
- [📄 License](#-license)

</details>

---

## 🎯 The Problem

> Financial literacy apps assume you already understand money. They're written in English, in jargon, for people with bank accounts. That excludes exactly the people who most need help: **first-generation bank users, informal and seasonal earners, and anyone one predatory loan or phishing SMS away from disaster.**

FinBuddy is built for that user:

| | Principle | How |
|:---:|---|---|
| 🌏 | **Meets them in their language** | 6 languages, switchable mid-session, with audio for every lesson |
| 📍 | **Starts where they are** | A dynamic assessment, not a fixed syllabus |
| 🎮 | **Teaches by doing** | Practise a bank visit, a market crash, and a scam *before* meeting them for real |
| 🤝 | **Never leaves them stuck** | Repeated failure summons a real human — with consent |

---

## ✨ Features

| Module | What it does |
|---|---|
| 🌏 **Multilingual onboarding** | Language chosen at signup, changeable any time. Profile → financial background → goals → consent. 18+ only. |
| 📝 **Dynamic assessment** | 8 questions selected *from the user's profile* (a street vendor gets budgeting/fraud; a salaried engineer gets compounding). Scores into 4 tiers: low → intermediate → advanced → expert. |
| 📚 **Adaptive learning** | A plan generated per tier and goal. Lessons can be **read or listened to** (browser TTS, in-language). Quizzes award/deduct coins and XP. |
| 🗺️ **Financial planner** | 2–3 **optional** plan archetypes (Conservative / Balanced / Growth) with real numbers. Not advice — follow one, adapt it, or ignore all of them. Plus a check-in calendar and a schemes/economy feed filtered to the user's profile. |
| 🏦 **Bank operations simulator** | A full back-office sim, not a slideshow: account opening (KYC, nominee, compliance), cash deposit, withdrawal, fixed deposit, and a deep loan journey (income → DTI → risk → comparable offers → sanction). Realistic disruptions get injected: name mismatches, counterfeit notes, signature failures, network lag, manager approvals. |
| 🛡️ **Fraud shield** | Paste any suspicious SMS/link → traffic-light verdict with the reasons. Plus an **in-app practice inbox** that plants real and fake messages; clicking a scam costs you coins. |
| 📈 **Stock simulator** | Tier-gated (advanced+). A simulated market with an agent-triggered **crash** to test your psychology. Panic-selling gets flagged and fed back into your lessons. |
| 🤝 **NGO mentor safety net** | Fail the same concept 3× and — *only with explicit consent* — a certified mentor gets a dossier and opens a chat. Revoking consent removes you from their queue instantly. |
| 💬 **Dual chat** | An always-on AI tutor (confidence-gated) and a separate human mentor line. |
| 🛠️ **Admin console** | NGO mentors are **provisioned by an admin only** — there is no public NGO signup, by design. |

---

## 🧰 Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | ![Python](https://img.shields.io/badge/-Python-3776AB?logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/-FastAPI-009688?logo=fastapi&logoColor=white) ![SQLAlchemy](https://img.shields.io/badge/-SQLAlchemy_2.0-D71F00?logo=sqlalchemy&logoColor=white) |
| **Agents** | ![LangGraph](https://img.shields.io/badge/-LangGraph-1C3C3C?logo=langchain&logoColor=white) branching, stateful graphs — not linear chains |
| **LLM** | ![Gemini](https://img.shields.io/badge/-Google_Gemini-8E75B2?logo=googlegemini&logoColor=white) optional, with deterministic fallbacks |
| **Database** | ![PostgreSQL](https://img.shields.io/badge/-PostgreSQL-4169E1?logo=postgresql&logoColor=white) / Supabase (production) · ![SQLite](https://img.shields.io/badge/-SQLite-003B57?logo=sqlite&logoColor=white) (zero-config local dev) |
| **Graph DB** | ![Neo4j](https://img.shields.io/badge/-Neo4j-008CC1?logo=neo4j&logoColor=white) Aura *(optional)* |
| **Cache** | ![Redis](https://img.shields.io/badge/-Redis-DC382D?logo=redis&logoColor=white) / Upstash *(optional)* |
| **Frontend** | ![React](https://img.shields.io/badge/-React_18-61DAFB?logo=react&logoColor=black) ![Vite](https://img.shields.io/badge/-Vite-646CFF?logo=vite&logoColor=white) ![React Router](https://img.shields.io/badge/-React_Router-CA4245?logo=reactrouter&logoColor=white) · Browser SpeechSynthesis for TTS |
| **Auth** | ![JWT](https://img.shields.io/badge/-JWT-000000?logo=jsonwebtokens&logoColor=white) + bcrypt, role-based access control |
| **Deploy** | ![Vercel](https://img.shields.io/badge/-Vercel-000000?logo=vercel&logoColor=white) frontend · ![Render](https://img.shields.io/badge/-Render-46E3B7?logo=render&logoColor=black) backend · ![Supabase](https://img.shields.io/badge/-Supabase-3FCF8E?logo=supabase&logoColor=white) Postgres — all free tier |

---

## 🏗️ System Architecture

```mermaid
flowchart TB
    subgraph CLIENT["🖥️ React + Vite SPA"]
        direction LR
        UI["i18n (6 languages)<br/>lessons + TTS<br/>simulators · dual chat"]
        PORTALS["NGO mentor portal<br/>admin console"]
    end

    subgraph API["⚡ FastAPI — 53 endpoints"]
        direction TB
        ROUTERS["routers/ — 12 routers<br/><i>the API surface</i>"]
        AGENTS["agents/ — LangGraph graphs<br/>+ Gemini + confidence gate"]
        SERVICES["services.py — event log · wallet<br/>behavior · NGO escalation"]
        CONTENT["content*.py — lessons, questions,<br/>bank flows (pure data)"]
        MODELS["models.py — 24 SQLAlchemy tables"]
        ROUTERS --> AGENTS
        ROUTERS --> SERVICES
        AGENTS --> CONTENT
        SERVICES --> MODELS
    end

    subgraph DATA["💾 Persistence & Enrichment"]
        PG[("🐘 PostgreSQL<br/><b>source of truth</b>")]
        NEO[("🕸️ Neo4j <i>(optional)</i><br/>User→Concept<br/>struggle graph")]
        LLM["✨ Gemini <i>(optional)</i><br/>personalises<br/>wording only"]
        CACHE[("⚡ Redis <i>(optional)</i>")]
    end

    CLIENT -- "JSON / JWT bearer" --> API
    MODELS --> PG
    SERVICES -. "best-effort projection" .-> NEO
    AGENTS -. "graceful fallback" .-> LLM
    SERVICES -.-> CACHE
```

> [!IMPORTANT]
> **Two rules explain most of the codebase:**
> 1. **Graceful degradation.** Neo4j, Redis and Gemini are *enrichments*. The relational DB and deterministic logic are the source of truth, so the app is fully functional with none of them configured.
> 2. **Events feed agents.** Every meaningful action writes an `Event` row. The behavior logic reads those signals to adapt lessons and trigger the human safety net.

---

## 🤖 The Agent System

Six agent systems, built as **branching LangGraph state graphs** with conditional edges and loops — not linear chains.

### 1️⃣ Assessment Graph — *who is this user?*

```mermaid
flowchart LR
    A[profile_analyzer] --> B[question_selector]
    B -->|"< 8 questions"| B
    B -->|"8 picked"| C[finalize]
```

Converts profession/income/stability into tags (`student`, `low_income`, `irregular`), then loops the question bank picking the best tag-overlap questions.

### 2️⃣ Scoring Graph — *what do they know?*

```mermaid
flowchart LR
    G[grade] --> C{classify}
    C -->|low| R1[rec_low]
    C -->|intermediate| R2[rec_intermediate]
    C -->|advanced| R3[rec_advanced]
    C -->|expert| R4[rec_expert]
```

Weighted scoring, then a **4-way fan-out** to tier-specific recommendations.

### 3️⃣ Learning Graph — *what should they learn next?*

```mermaid
flowchart LR
    CL[context_loader] --> SR{struggle_router}
    SR -->|"no repeated failures"| SP[standard_planner]
    SR -->|"concept failed 2+ times"| RP["remedial_planner<br/>prepends Focus Review"]
    SP --> P["personalize<br/>(Gemini, optional)"]
    RP --> P
```

Reads live struggle data. **Any concept failed 2+ times routes down the remedial branch**, which prepends a "Focus Review" module targeting exactly those weak concepts. This is the Behavior → Learning feedback loop.

### 4️⃣ Planner Graph — *how might they reach their goal?*

```mermaid
flowchart LR
    GA[goal_analyzer] --> AR{affordability_router}
    AR -->|"irregular / seasonal income"| TWO["two_plans<br/>(conservative only)"]
    AR -->|"stable income"| THREE[three_plans]
    TWO --> DG[/"disclaimer_gate<br/>🚫 unskippable"/]
    THREE --> DG
```

Irregular earners get conservative options only. The `disclaimer_gate` node is **unskippable** — every response carries the not-financial-advice disclaimer.

### 5️⃣ Loan Assessment Graph — *what can they actually afford?*

```mermaid
flowchart LR
    AI2[analyze_income] --> RISK{assess_risk}
    RISK -->|low| RL["rate_low · 10.5%"]
    RISK -->|medium| RM["rate_medium · 13.5%"]
    RISK -->|high| RH["rate_high · 17.0%"]
```

Computes disposable income and debt-to-income ratio, then branches on risk to build comparable offers across tenures — and **explains why**, e.g. *"Your current obligations already use most of your income, so we cannot responsibly add a new EMI."*

### 6️⃣ Bank Back-Office Sub-Agents

> The bank sim is modelled as an **operations floor**, not screens:

| Agent | Responsibility |
|---|---|
| 📄 **Document Verification** | Clarity, name/DOB mismatch, expiry — returns a verdict *with confidence* |
| ⚖️ **Compliance** | PAN for large cash, AML declarations, nominee, age rules |
| 🎬 **Scenario Manager** | The "game director" — difficulty, branch mood, which disruptions fire |
| 🧠 **Behavior** | Scores every reaction → coins/XP + struggle signals |

---

## 🔁 Core Loops

### The Behavior → Learning → Human loop

```mermaid
sequenceDiagram
    autonumber
    actor U as 👤 User
    participant API as ⚡ FastAPI
    participant BEH as 🧠 Behavior Service
    participant DB as 🐘 Postgres
    actor M as 🤝 NGO Mentor

    U->>API: fails a quiz / sim step / clicks a scam
    API->>BEH: record_struggle(concept)
    BEH->>DB: attempts += 1  (concept_struggles)
    alt attempts < 3
        BEH-->>API: adapt lessons (remedial branch)
        API-->>U: "Focus Review" prepended to plan
    else attempts ≥ 3 on one concept
        BEH->>DB: check NGO consent (live)
        alt consent granted
            BEH->>DB: open mentor case + DOSSIER 📋
            Note over BEH,DB: weak concepts + attempt counts<br/>behavior profile · recent events<br/>quiz scores · language + literacy tier
            M->>API: reads case queue
            API->>DB: re-check consent on EVERY read
            M-->>U: opens mentor chat
        else no consent
            BEH-->>U: AI-tutor fallback
        end
    end
```

> [!NOTE]
> Consent is re-checked **live on every mentor read** — flip it off in Settings and the case vanishes from the mentor's queue immediately.

### The hallucination guard (confidence gate)

The AI chat is the only free-form generation surface, so every candidate reply is scored against FinBuddy's own knowledge base *before* the user sees it:

```mermaid
sequenceDiagram
    autonumber
    actor U as 👤 User
    participant C as 💬 Chat Router
    participant G as ✨ Gemini
    participant CG as 🚦 Confidence Gate
    participant KB as 📚 Knowledge Base

    U->>C: question
    C->>CG: pre-check scope
    alt prohibited topic ("which stock should I buy?")
        CG-->>U: 🔴 always deflect
    else in scope
        C->>G: generate candidate answer
        G-->>C: candidate text
        C->>CG: score(question, answer)
        CG->>KB: grounding + answer_support
        alt confidence ≥ 0.66
            CG-->>U: 🟢 deliver as-is
        else confidence ≥ 0.40
            CG-->>U: 🟡 deliver + "verify this" caveat
        else confidence < 0.40
            CG-->>U: 🔴 suppress model text, serve grounded answer
        end
    end
```

```text
relevance  = 0.6 × grounding       (does the QUESTION map to what we teach?)
           + 0.4 × answer_support  (does the ANSWER use our domain vocabulary?)
confidence = relevance × scope_safety      ← a MULTIPLIER, not an addend
```

Scope gates multiplicatively, so an off-topic question **can't be rescued** by a fluent, finance-flavoured answer.

| Level | Score | Action |
|:---:|:---:|---|
| 🟢 high | ≥ 0.66 | deliver as-is |
| 🟡 medium | ≥ 0.40 | deliver with a "verify this" caveat |
| 🔴 low | < 0.40 | **suppress the model's text**, serve a grounded answer instead |
| 🔴 prohibited | — | always deflect — never answers *"which stock should I buy?"* |

> [!TIP]
> The score is **deterministic** — it never trusts the model's own self-reported certainty. Confidence, level and caveat are stored on every message and shown as a badge in the UI.

---

## 🗄️ Data Model

**PostgreSQL — the source of truth (24 tables):**

```mermaid
erDiagram
    USERS ||--o| FINANCIAL_PROFILES : has
    USERS ||--o{ CONSENTS : "appends"
    USERS ||--o{ EVENTS : "emits"
    USERS ||--o{ ASSESSMENT_SESSIONS : takes
    USERS ||--o{ LEARNING_PLANS : "superseded, never overwritten"
    USERS ||--o{ QUIZ_ATTEMPTS : makes
    USERS ||--o{ CONCEPT_STRUGGLES : accumulates
    USERS ||--o| BEHAVIOR_PROFILES : has
    USERS ||--o| WALLETS : owns
    WALLETS ||--o{ WALLET_TRANSACTIONS : records
    USERS ||--o{ SUGGESTED_PLANS : receives
    SUGGESTED_PLANS ||--o{ PLAN_CHECKINS : tracks
    USERS ||--o{ BANK_SESSIONS : practises
    USERS ||--o{ FRAUD_CHECKS : runs
    USERS ||--o{ STOCK_ORDERS : places
    USERS ||--o{ CHAT_MESSAGES : sends
    USERS ||--o{ MENTOR_ASSIGNMENTS : "escalated via"
    NGO_PROFILES ||--o{ MENTOR_ASSIGNMENTS : handles
```

| Group | Tables |
|---|---|
| 👤 Identity | `users`, `financial_profiles` |
| ✅ Consent & audit | `consents`, `events`, `tier_history` |
| 📚 Learning | `assessment_sessions`, `learning_plans`, `quiz_attempts`, `concept_struggles` |
| 🧠 Behavior | `behavior_profiles` |
| 🪙 Gamification | `wallets`, `wallet_transactions` |
| 🗺️ Planner | `suggested_plans`, `plan_checkins` |
| 🎮 Simulators | `bank_sessions`, `fraud_checks`, `fraud_inbox`, `stock_holdings`, `stock_orders`, `market_state` |
| 🤝 Humans | `chat_messages`, `ngo_profiles`, `mentor_assignments` |

> [!NOTE]
> **A design habit worth keeping:** nothing user-facing is ever overwritten. Plans are *superseded*, consents are *appended*, tier changes are *recorded*. Agents reason over histories, not snapshots.

**Neo4j** receives best-effort projections (`(:User)-[:STRUGGLED_WITH {attempts}]->(:Concept)`). It is currently **write-only** — every context read comes from Postgres, and the graph is mirrored relationally in `concept_struggles`, so the app never depends on it.

---

## 📁 Project Structure

```text
FinBuddy/
├── backend/                      # → see backend/README.md
│   ├── app/
│   │   ├── agents/
│   │   │   ├── graphs.py         # assessment, scoring, learning, planner graphs
│   │   │   ├── bank_agents.py    # document, compliance, loan, scenario-manager
│   │   │   ├── confidence.py     # hallucination guard
│   │   │   └── llm.py            # Gemini wrapper (graceful fallback)
│   │   ├── routers/              # 12 routers, 53 endpoints
│   │   ├── content.py            # lessons, question bank, plan archetypes
│   │   ├── content_bank.py       # detailed bank operation flows
│   │   ├── models.py             # 24 SQLAlchemy tables
│   │   ├── services.py           # events, wallet, behavior, escalation
│   │   ├── security.py           # JWT + bcrypt + RBAC
│   │   ├── config.py             # env-driven settings + prod guards
│   │   └── main.py               # app, CORS, health, rate limiting, seeds
│   ├── Dockerfile · Procfile · render.yaml
│   └── test_e2e.py               # 92 live endpoint checks
├── frontend/                     # → see frontend/README.md
│   ├── src/
│   │   ├── pages/                # 13 pages (user app, NGO portal, admin)
│   │   ├── api.js                # fetch wrapper (JWT + VITE_API_URL)
│   │   ├── i18n.js               # 6-language dictionaries
│   │   └── store.jsx             # auth context, language, TTS
│   └── vercel.json
└── infra/docker-compose.yml      # LOCAL DEV ONLY (Postgres/Neo4j/Redis)
```

---

## 🔌 API Reference

**53 endpoints.** Interactive docs at `/docs` when running. Full details in [`backend/README.md`](backend/README.md).

<details>
<summary><b>📖 Click to expand the endpoint map</b></summary>

| Group | Endpoints |
|---|---|
| 🔐 **Auth** | `POST /api/auth/signup` · `POST /api/auth/login` · `GET /api/auth/me` · `GET /api/auth/languages` |
| 👤 **Profile** | `GET /api/profile` · `PUT /api/profile/basic` · `PUT /api/profile/financial` · `PUT /api/profile/language` · `POST /api/profile/consent` · `GET /api/profile/consents` |
| 📝 **Assessment** | `POST /api/assessment/start` · `POST /api/assessment/submit` · `GET /api/assessment/history` |
| 📚 **Learning** | `GET /api/learning/plan` · `POST /api/learning/plan/regenerate` · `GET /api/learning/lesson/{id}` · `POST /api/learning/lesson/{id}/quiz` |
| 🗺️ **Planner** | `GET /api/planner/suggestions` · `POST /api/planner/plans/{id}/follow` · `.../dismiss` · `.../checkin` · `GET /api/planner/progress` · `GET /api/planner/updates` |
| 🏦 **Bank sim** | `GET /api/bank/flows` · `POST /api/bank/{flow}/start` · `GET /api/bank/session/{id}` · `POST /api/bank/session/{id}/respond` · `GET /api/bank/behavior` |
| 🛡️ **Fraud** | `POST /api/fraud/check` · `GET /api/fraud/inbox` · `POST /api/fraud/inbox/{id}/react` |
| 📈 **Stocks** | `GET /api/sim/stocks/market` · `POST /api/sim/stocks/order` · `GET /api/sim/stocks/portfolio` |
| 💬 **Chat** | `POST /api/chat/ai` · `GET /api/chat/ai/history` · `POST /api/chat/ngo` · `GET /api/chat/ngo/history` · `GET /api/chat/ngo/status` |
| 🪙 **Wallet** | `GET /api/wallet` · `GET /api/wallet/transactions` |
| 🤝 **NGO portal** | `GET /api/ngo/cases` · `GET /api/ngo/cases/{id}` · `POST .../accept` · `POST .../message` · `GET .../messages` · `POST .../resolve` |
| 🛠️ **Admin** | `POST /api/admin/ngo` · `GET /api/admin/ngo` · `GET /api/admin/users` · `GET /api/admin/stats` |
| ❤️ **Ops** | `GET /api/health` (liveness) · `GET /api/ready` (readiness + service status) |

</details>

---

## 🚀 Getting Started

> [!TIP]
> **Prerequisites:** Python 3.10+ and Node 18+. *Nothing else* — no Docker, no database, no API key required to run it.

### ⚡ Backend

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
python -m uvicorn app.main:app --port 8001
```

→ <http://localhost:8001/api/health> · interactive API docs at <http://localhost:8001/docs>

On first boot it creates all tables (SQLite: `backend/finbuddy.db`) and seeds the admin + demo mentor accounts.

### 🖥️ Frontend

In a **second terminal**:

```bash
cd frontend
npm install
npm run dev
```

→ <http://localhost:5173> — Vite proxies `/api/*` to the backend on `:8001`, so no CORS issues locally.

### 🔑 Seeded accounts

| Role | Username | Password | Lands on |
|---|---|---|---|
| 🛠️ Super admin | `admin` | `admin123` | Admin console |
| 🤝 NGO mentor | `mentor_rahul` | `mentor123` | Mentor case queue |
| 👤 User | *sign up in the app* | — | Learning dashboard |

> [!WARNING]
> Regular users sign up in-app (18+). **NGO mentors have no public signup** — the admin provisions them. Rotate these passwords via `SEED_*` env vars before any real deployment.

---

## ⚙️ Configuration

Everything is read from environment variables (or a local `backend/.env`). **All of it is optional for local dev.**

| Variable | Required | Purpose |
|---|:---:|---|
| `ENVIRONMENT` | prod | `production` enables fail-fast security guards |
| `DATABASE_URL` | prod | `postgresql+psycopg2://…` (SQLite locally) |
| `JWT_SECRET` | prod | Signs auth tokens — must be strong |
| `CORS_ORIGINS` | prod | Comma-separated allowed frontend origins |
| `GEMINI_API_KEY` | — | LLM personalisation ([free key](https://aistudio.google.com/apikey)) |
| `NEO4J_URI` / `NEO4J_USER` / `NEO4J_PASSWORD` | — | Neo4j Aura graph projection |
| `REDIS_URL` | — | Must start with `redis://` or `rediss://` |
| `SEED_ADMIN_PASSWORD` / `SEED_MENTOR_PASSWORD` | — | Override the demo credentials |
| `VITE_API_URL` | prod (frontend) | Backend origin — baked in at build time |

> [!NOTE]
> **With a Gemini key**, the AI chat gives free-form answers and lesson titles are personalised to the user's goal. **Without one**, everything still works via deterministic grounded fallbacks. Either way, **scoring, tiering, plan maths, simulations and escalations stay deterministic** — the LLM personalises wording, it never makes decisions about users.

---

## ☁️ Deployment

Fully deployable on **free tiers**: Supabase (Postgres) + Render (backend) + Vercel (frontend).

```mermaid
flowchart LR
    S1["1️⃣ Supabase<br/>🐘 Postgres"] -->|DATABASE_URL| S2["2️⃣ Render<br/>⚡ FastAPI backend"]
    S2 -->|VITE_API_URL| S3["3️⃣ Vercel<br/>🖥️ React frontend"]
    S3 -.->|"CORS_ORIGINS<br/>(go back & set!)"| S2
```

> Deploy order: **Database → Backend → Frontend** — each step needs the previous one's URL.

### 1️⃣ Database → Supabase (free)

1. [supabase.com](https://supabase.com) → **New project**. Save the database password.
2. Click **Connect** (top bar) → choose **Session pooler** → copy the URI.
3. Turn it into your `DATABASE_URL` by adding the driver and SSL:

```text
postgresql+psycopg2://postgres.<ref>:<password>@aws-0-<region>.pooler.supabase.com:5432/postgres?sslmode=require
          ^^^^^^^^^                                    ^^^^^^^^^^^^^^^^^^^^^^^^                  ^^^^^^^^^^^^^^^
          add driver                                   pooler host (IPv4)                        add SSL
```

> [!CAUTION]
> **Two traps that will break the deploy — get these right:**
> 1. **Use the Session pooler, not "Direct connection."** Supabase's direct host (`db.<ref>.supabase.co`) is **IPv6-only**, and Render has no IPv6 egress — it simply cannot reach it. The pooler host is IPv4.
> 2. **Add `+psycopg2`.** Supabase hands you a bare `postgresql://…`; SQLAlchemy needs the driver named explicitly.

No SQL to run. Tables are created automatically on first boot, and the admin/mentor accounts are seeded.

### 2️⃣ Backend → Render (free)

1. [render.com](https://render.com) → **New → Web Service** → connect this repo.
2. Configure:

   | Setting | Value |
   |---|---|
   | **Root Directory** | `backend` |
   | **Runtime** | Python |
   | **Build Command** | `pip install -r requirements.txt` |
   | **Start Command** | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
   | **Health Check Path** | `/api/health` |
   | **Instance Type** | Free |

   *(Or skip all of that: **New → Blueprint** and Render reads `backend/render.yaml`.)*

3. Add environment variables:

   | Key | Value |
   |---|---|
   | `ENVIRONMENT` | `production` |
   | `DATABASE_URL` | the Supabase pooler URL from step 1 |
   | `JWT_SECRET` | `python -c "import secrets;print(secrets.token_urlsafe(48))"` |
   | `CORS_ORIGINS` | *leave blank for now* — filled in step 3 |
   | `SEED_ADMIN_PASSWORD` | a strong password (**not** `admin123` — the repo is public) |
   | `GEMINI_API_KEY`, `NEO4J_*`, `REDIS_URL` | optional |

4. Verify `https://<backend>.onrender.com/api/health` → `{"status":"ok"}`, and `/api/ready` to confirm the database connected.

> [!WARNING]
> ⏰ **Free-tier cold starts.** Render free services sleep after ~15 minutes idle. The next request wakes them, taking **~50 seconds**. The app is fine — it's just asleep. If the demo must feel instant, either upgrade the instance or ping `/api/health` periodically to keep it warm.

> [!NOTE]
> 🛡️ The backend **refuses to boot** in production with SQLite, a default `JWT_SECRET`, or localhost CORS — by design. If it won't start, the logs name the exact problem.

### 3️⃣ Frontend → Vercel (free)

1. [vercel.com/new](https://vercel.com/new) → import the repo → **Root Directory = `frontend`**.
2. Add `VITE_API_URL` = your Render URL, e.g. `https://finbuddy-api.onrender.com` (**no trailing slash**).
3. Deploy → copy your Vercel URL.
4. **Go back to Render** → set `CORS_ORIGINS` to that exact Vercel URL → redeploy.

> [!CAUTION]
> *Skipping step 4 is the #1 cause of "works locally, broken in production" — the browser will block every request.*

`vercel.json` handles the SPA rewrite so deep routes like `/learn` survive a refresh. HTTPS is automatic on all three platforms.

> [!NOTE]
> `VITE_API_URL` is baked in **at build time** — if you change it, redeploy the frontend.

### 🐳 Local full stack (optional)

```bash
docker compose -f infra/docker-compose.yml up -d   # Postgres + Neo4j + Redis
```

This compose file is **local development only** — production uses managed services.

---

## 🧪 Testing

```bash
cd backend
python test_e2e.py     # needs the server running on :8001
```

**92 live HTTP checks** covering the full journey: signup, consent, assessment, tiering, lessons, quiz failures → NGO escalation, planner adaptation on profile change, bank simulation, fraud drills, stock gating, AI confidence gating, mentor workflow, consent revocation, and admin provisioning — plus the error paths (401s, 403s, 409s, rate limits).

```text
===== RESULT: 92 passed, 0 failed =====
```

---

## 🛡️ Safety & Design Decisions

> [!IMPORTANT]
> These are deliberate. Please don't undo them casually.

- 🚫 **No real SMS/push phishing.** All fraud drills live in an **in-app simulated inbox**. Sending real fake-phishing texts would be legally fraught and would train users to distrust genuine notifications.
- 🚫 **No personalised investment advice.** FinBuddy is not a SEBI-registered adviser. The planner offers *educational archetypes* behind an unskippable disclaimer, and the chat's confidence gate deterministically deflects "which stock should I buy?".
- 🔒 **Consent is an audit trail, not a boolean.** Append-only records, re-checked live at every NGO data access, revocable instantly.
- 🔞 **18+ only.** Avoids guardian-consent obligations under India's DPDP Act.
- 🏦 **NGO accounts are admin-provisioned.** No public signup path — an open endpoint for people who see vulnerable users' financial data is an unacceptable risk.
- 📈 **The stock sim is simulated, not live.** A controllable market lets us *deliberately* trigger crashes to teach panic-selling — impossible with a real feed, and it avoids market-data licensing.
- 🧠 **The LLM never decides.** Tiering, scoring, plan maths and escalation are all deterministic and explainable.

---

## 🗺️ Limitations & Roadmap

> Being honest about what isn't done:

- [ ] **Neo4j is write-only.** Projections are written, but every context read still comes from Postgres. Making the graph a real read source (multi-hop prerequisite reasoning for the mentor dossier) is the highest-value next step.
- [ ] **Rate limiting is in-process.** It resets per worker/instance — back it with Redis for multi-instance scale.
- [ ] **`create_all`, not Alembic.** Fine for a first deploy on an empty database; adopt Alembic once the live schema starts evolving.
- [ ] **Chat polls, not WebSockets.** 4-second polling is fine at this scale; a FastAPI WebSocket + Redis pub/sub would be the upgrade.
- [ ] **AI-generated lesson video** is stubbed (`video_available: false`) — text + TTS ship today.
- [ ] **Free-tier cold starts.** The demo backend sleeps after ~15 min idle on Render's free plan; the first request then takes ~50s to wake it. A paid instance removes this.

---

## 📄 License

MIT — see [`LICENSE`](LICENSE).

<div align="center">

**Made with ❤️ for financial inclusion**

⭐ *If this project helped you, consider giving it a star!*

</div>
"# Fin_Buddy" 
"# Fin_Buddy1" 
