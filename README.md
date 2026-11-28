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
[![Tests](https://img.shields.io/badge/tests-225_pytest_%C2%B7_106_E2E_%C2%B7_18_UI-brightgreen?style=flat-square)](#-testing)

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
- [🚦 Failure Handling Beyond Intent Confidence](#-failure-handling-beyond-intent-confidence)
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
| 💬 **Failure-aware chat** | An AI tutor that detects ambiguity, missing details, multi-intent, context, risky actions and frustration — and asks, limits or hands off instead of guessing — plus a separate human mentor line. |
| 🔬 **Failure Lab** | Compare the confidence-only baseline with the proposed system on any query, and see the measured evaluation. |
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
| **Frontend** | ![React](https://img.shields.io/badge/-React_18-61DAFB?logo=react&logoColor=black) ![Vite](https://img.shields.io/badge/-Vite-646CFF?logo=vite&logoColor=white) ![Mantine](https://img.shields.io/badge/-Mantine_7-339AF0?logo=mantine&logoColor=white) · Tabler Icons · Inter (bundled) · React Router · Browser SpeechSynthesis for TTS |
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

    subgraph API["⚡ FastAPI — 57 endpoints"]
        direction TB
        ROUTERS["routers/ — 12 routers<br/><i>the API surface</i>"]
        AGENTS["agents/ + nlu/ — LangGraph graphs,<br/>failure-handling engine, Gemini"]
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

---

## 🚦 Failure Handling Beyond Intent Confidence

> Capstone *Conversational Agent Failure Handling Beyond Intent Confidence in the Finance Domain*
> (KL University · AIML-239 · C2C-66). This is the core of the AI chat.

A chatbot can be **confidently wrong**. So FinBuddy never answers just because the intent classifier is sure:
every message is analysed along several independent dimensions, and an ordered recovery policy decides
whether to **ANSWER**, **ASK**, explain its **LIMITS**, or **HAND OFF** to a human.

```mermaid
flowchart TB
    U["💬 user message"] --> PRE["preprocess + mask PII<br/>(card no., OTP, Aadhaar, PAN, phone)"]
    PRE --> INT["intent detection<br/>TF-IDF ⊕ DistilBERT ensemble · 93 intents<br/>calibrated confidence · top-2 gap · entropy"]
    INT --> SIM[semantic similarity<br/>to the intent's examples]
    SIM --> ENT[financial entities<br/>amount · rate · tenure · product]
    ENT --> CTX[conversation context<br/>follow-ups · pending confirmation · slots]
    CTX --> AMB[ambiguity · multi-intent ·<br/>sentiment · domain scope]
    AMB --> POL{{"recovery policy<br/>(first matching rule wins)"}}
    POL --> A["✓ ANSWER<br/>grounded KB answer / EMI & FD maths<br/>→ response validation"]
    POL --> Q["? ASK<br/>clarify · options · missing details · confirm"]
    POL --> L["⊘ LIMITS<br/>out of scope · investment advice · unreliable"]
    POL --> H["⇄ HAND_OFF<br/>asked for human · very frustrated · stuck"]
```

| # | Failure detected | Signal | Recovery |
|:-:|---|---|---|
| 1 | Personalised / predictive investment advice | pattern match | **LIMITS** — explain concepts instead |
| 2 | Asked for a human | intent `human_agent_request` | **HAND_OFF** (mentor case, consent-checked) |
| 3 | Very negative sentiment | PhraseBank model + frustration lexicon ≥ 0.75 | **HAND_OFF** |
| 4 | Pending risky action | user says yes / no | proceed / cancel |
| 5 | Details supplied for an earlier question | slot memory | fill slots, calculate |
| 6 | Follow-up with no usable context ("what about the interest?") | follow-up detector + no product named | **ASK** which product (chips re-ask the question) |
| 7 | Out of domain | OOD class · off-topic cues · low domain similarity | **LIMITS** |
| 8 | Too vague to act on ("something is wrong") | ≤ 4 content words, no banking cue | **ASK** with topic chips |
| 9 | Several requests in one message | request-aware segmentation | answer each, or **ASK** which first |
| 10 | Ambiguous term ("interest", "charges") | term without a product | **ASK** with resolving options |
| 11 | Uncertain intent | confidence < **0.70** or top-2 gap < **0.15** | **ASK** "did you mean…" |
| 12 | Semantic mismatch | similarity to intent's examples below tuned threshold | **ASK** to confirm |
| 13 | Invalid entity (300 % rate, 900-year tenure) | entity validation | **ASK** to check numbers |
| 14 | Missing information (EMI/FD without amount, rate, tenure) | required slots | **ASK** for exactly what's missing |
| 15 | Risky account-changing action | confidence ≥ **0.90** required | **ASK** explicit confirmation |
| 16 | No knowledge for the intent | KB lookup | **LIMITS** |
| 17 | Generated reply fails validation | empty · too long · leaks numbers · unsafe claim · ungrounded | **LIMITS** safe fallback |
| 18 | Third consecutive failed turn, or same message repeated after a failure | failure streak | **HAND_OFF** |

Thresholds 0.70 / 0.15 / 0.90 are the report's initial values (§7.4); the two similarity thresholds are tuned on the
validation split only. Every decision returns all its signals, shown in the chat's **"Why this answer?"** panel and in
the **Failure Lab** page, which runs any query through the confidence-only baseline, the proposed system and a
no-context ablation side by side.

> [!TIP]
> Optional Gemini only *re-phrases* an already-chosen grounded answer for the user's language and level, and that
> text must pass the same validation (including grounding against the knowledge-base answer) or the original is
> kept. The LLM never decides the action and never sees unmasked personal data.

**Datasets.** Banking77 (13,083 queries, 77 intents; 7 train/test duplicates found and removed from training) ·
Financial PhraseBank (4,840 sentences) · a project-specific extension of 16 intents for loans, EMI, savings, FDs,
budgeting, credit score, insurance, investing basics, fraud awareness, account opening, small talk, human requests
and out-of-domain · a labelled 95-case failure test set covering scenario groups S01–S15.

### 📊 Measured results

All numbers are measured by `python -m scripts.evaluate` (full report: [`backend/reports/EVALUATION.md`](backend/reports/EVALUATION.md);
TF-IDF-only configuration: [`EVALUATION_tfidf.md`](backend/reports/EVALUATION_tfidf.md)). Apple M-series laptop, single uvicorn worker.

**Intent classification — Banking77 test (3,080 queries)**

| Model | Accuracy | Macro F1 | Selective accuracy @ 0.70 |
|---|---|---|---|
| TF-IDF + LogReg (Banking77 only) | 91.75 % | 91.77 % | 96.47 % |
| DistilBERT, max 64 tokens (Banking77 only) | 91.85 % | 91.85 % | 95.71 % |
| **Production ensemble** (Banking77 + FinBuddy, 93 intents) | **93.64 %** | **93.66 %** | **97.50 %** |

**Failure detection & recovery — 95 labelled scenarios (S01–S15)**

| Configuration | Correct action | Failures detected | Risky actions confirmed first | PII masked |
|---|---|---|---|---|
| Confidence-only chatbot (report §7.2 baseline) | 49.5 % | 11.7 % | 33.3 % | 0 % |
| **Proposed failure-aware** | **91.6 %** | **95.0 %** | **100 %** | **100 %** |
| Failure-aware *without* context (ablation) | 81.0 % | 88.3 % | 100 % | 100 % |

On the clean Banking77 test queries the proposed system also delivers fewer wrong answers than the baseline
(67 vs 70), asking instead of guessing when unsure. Cost: ~4 ms extra per query (median 14.4 ms vs 10.3 ms) and
~93 vs 108 requests/s at 32 concurrent users, 0 % errors.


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
│   │   │   ├── chat_agent.py     # NLU decision → optional Gemini phrasing → validation
│   │   │   └── llm.py            # Gemini wrapper (graceful fallback)
│   │   ├── nlu/                  # ★ failure detection & recovery engine
│   │   ├── routers/              # 13 routers, 57 endpoints
│   │   ├── content.py            # lessons, question bank, plan archetypes
│   │   ├── content_bank.py       # detailed bank operation flows
│   │   ├── models.py             # 24 SQLAlchemy tables
│   │   ├── services.py           # events, wallet, behavior, escalation
│   │   ├── security.py           # JWT + bcrypt + RBAC
│   │   ├── config.py             # env-driven settings + prod guards
│   │   ├── middleware.py         # rate limits, security headers
│   │   └── main.py               # app, CORS, gzip, health, seeds
│   ├── data/                     # datasets + failure test set
│   ├── scripts/                  # prepare_data · train_models · train_distilbert · evaluate
│   ├── reports/EVALUATION.md     # measured results
│   ├── tests/  tests_ui/         # pytest suite · Playwright browser flows
│   ├── Dockerfile · Procfile · render.yaml
│   └── test_e2e.py               # 106 live endpoint checks
├── frontend/                     # → see frontend/README.md
│   ├── src/
│   │   ├── pages/                # 14 pages (user app, Failure Lab, NGO portal, admin)
│   │   ├── api.js                # fetch wrapper (JWT + VITE_API_URL)
│   │   ├── i18n.js               # 6-language dictionaries
│   │   └── store.jsx             # auth context, language, TTS
│   └── vercel.json
└── infra/docker-compose.yml      # LOCAL DEV ONLY (Postgres/Neo4j/Redis)
```

---

## 🔌 API Reference

**57 endpoints.** Interactive docs at `/docs` when running. Full details in [`backend/README.md`](backend/README.md).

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
| 💬 **Chat** | `POST /api/chat/ai` (`text`, optional `intent_hint`) · `GET`/`DELETE /api/chat/ai/history` · `POST /api/chat/ngo` · `GET /api/chat/ngo/history` · `GET /api/chat/ngo/status` |
| 🚦 **NLU** | `POST /api/nlu/analyze` (stateless; `mode` = `full` · `no_context` · `baseline`) · `GET /api/nlu/info` · `GET /api/nlu/intents` |
| 🪙 **Wallet** | `GET /api/wallet` · `GET /api/wallet/transactions` |
| 🤝 **NGO portal** | `GET /api/ngo/cases` · `GET /api/ngo/cases/{id}` · `POST .../accept` · `POST .../message` · `GET .../messages` · `POST .../resolve` |
| 🛠️ **Admin** | `POST /api/admin/ngo` · `GET /api/admin/ngo` · `GET /api/admin/users` · `GET /api/admin/stats` |
| ❤️ **Ops** | `GET /api/health` (liveness) · `GET /api/ready` (readiness + service status) |

</details>

---

## 🚀 Getting Started

> [!TIP]
> **Prerequisites:** Python 3.10+ and Node 18+. *Nothing else* — no Docker, no database, no API key, no GPU.

### ⚡ One-command setup

```bash
# macOS / Linux
./setup.sh        # venv + dependencies + trains the NLU models (~30 s) + npm install
./start.sh        # API on :8001 and web app on http://localhost:5173

# Windows (PowerShell)
powershell -ExecutionPolicy Bypass -File setup.ps1
powershell -ExecutionPolicy Bypass -File start.ps1
```

Or step by step:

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

The first start trains the lightweight NLU models from `backend/data/` (about 30 seconds, once); later starts load
them from `backend/models/`.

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

### 🧠 Optional: DistilBERT

The report's proposed model. Without it the app uses the TF-IDF classifier alone (91.6 % on Banking77 test); with it
the default `auto` backend becomes a TF-IDF + DistilBERT ensemble (the most accurate configuration, see the results above).

```bash
cd backend
pip install -r requirements-ml.txt
python -m scripts.train_distilbert --dataset finbuddy   # ~10 min on Apple-silicon / CUDA, ~1 h on CPU
```

Choose explicitly with `INTENT_BACKEND=auto|tfidf|distilbert|ensemble`.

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
| `INTENT_BACKEND` | — | `auto` (default) · `tfidf` · `distilbert` · `ensemble` |
| `AUTH_RATE_LIMIT` / `API_RATE_LIMIT` / `AUTH_RATE_WINDOW_SEC` | — | Per-client limits: login/signup (20), chat + NLU (120) per window (60 s) |
| `VITE_API_URL` | prod (frontend) | Backend origin — baked in at build time |

> [!NOTE]
> **With a Gemini key**, the AI chat re-phrases its grounded answers for the user's language and level (validated before delivery) and lesson titles are personalised to the user's goal. **Without one**, everything still works via deterministic grounded fallbacks. Either way, **scoring, tiering, plan maths, simulations and escalations stay deterministic** — the LLM personalises wording, it never makes decisions about users.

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

| Suite | Command (in `backend/`) | Checks |
|---|---|---|
| Unit, engine policy, API, hardening and input validation (in-process, temp DB) | `pytest` | **225** |
| Live end-to-end journey (server on :8001) | `python test_e2e.py` | **106** |
| Browser flows, every page at desktop and phone width (Playwright; frontend on :5173) | `python tests_ui/test_ui_flows.py` | **18** |
| Lint | `ruff check .` · `cd ../frontend && npm run lint` | clean |
| Evaluation (reproduces every number above) | `python -m scripts.evaluate --http http://127.0.0.1:8001` | — |

The pytest suite covers PII masking, entity extraction and validation, EMI/FD maths, calibration maths, context
tracking, response validation, every recovery-policy branch, multi-turn flows (context resolution, slot filling over
several turns, confirm / cancel, failure streaks), hostile input (SQL/HTML injection strings, 1,000-char messages,
emoji-only, Hindi, prompt-injection text) and the HTTP contract (auth, 400/422 validation, masked storage, mentor
hand-off with and without consent). `test_e2e.py` walks the whole product as a real user: signup, consent,
assessment, lessons, quiz failures → NGO escalation, planner, bank simulator, fraud drills, stocks, the failure-aware
chat, mentor workflow, consent revocation and admin provisioning.

```text
225 passed                                     # pytest
===== RESULT: 106 passed, 0 failed =====       # test_e2e.py
===== UI RESULT: 18 passed, 0 failed =====     # tests_ui
```

---

## 🛡️ Safety & Design Decisions

> [!IMPORTANT]
> These are deliberate. Please don't undo them casually.

- 🚫 **No real SMS/push phishing.** All fraud drills live in an **in-app simulated inbox**. Sending real fake-phishing texts would be legally fraught and would train users to distrust genuine notifications.
- 🚫 **No personalised investment advice.** FinBuddy is not a SEBI-registered adviser. The planner offers *educational archetypes* behind an unskippable disclaimer, and the chat's recovery policy refuses "which stock should I buy?" however confident the classifier is.
- 🔐 **Personal numbers never reach the database.** Card/account numbers, OTPs, PINs, Aadhaar, PAN, phone numbers and e-mails are masked before analysis and before storage, on both the AI and mentor lines.
- 🧾 **Validated on both sides.** Every form validates as you type (names, emails, usernames, password strength,
  ages, amounts, lengths) with the same rules the API enforces in `backend/app/schemas.py`. The server re-checks
  everything, caps every text field, and returns readable messages (`"Password: must contain at least one letter
  and one number"`) that the UI shows next to the right field.
- ✅ **Account-changing requests need a clear "yes".** Closing an account, cancelling a transfer, changing a PIN, updating details or requesting a refund require ≥ 0.90 confidence *and* explicit confirmation — and even then FinBuddy only explains the steps; it is a practice environment and never touches a real account.
- 🔒 **Consent is an audit trail, not a boolean.** Append-only records, re-checked live at every NGO data access, revocable instantly.
- 🔞 **18+ only.** Avoids guardian-consent obligations under India's DPDP Act.
- 🏦 **NGO accounts are admin-provisioned.** No public signup path — an open endpoint for people who see vulnerable users' financial data is an unacceptable risk.
- 📈 **The stock sim is simulated, not live.** A controllable market lets us *deliberately* trigger crashes to teach panic-selling — impossible with a real feed, and it avoids market-data licensing.
- 🛡️ **Hardened HTTP layer.** Per-client rate limits on login/signup (20/min) and on the ML endpoints (120/min,
  `429` + `Retry-After`), real client IPs behind proxies (`--proxy-headers`), security headers (CSP, `nosniff`,
  `DENY` framing, no referrer, HSTS in production) on API and frontend, `no-store` on personal data, API docs
  hidden in production, constant-time-ish login (unknown users still cost one bcrypt check), 8+ character passwords.
- 🧠 **The LLM never decides.** Tiering, scoring, plan maths and escalation are all deterministic and explainable.

---

## 🗺️ Limitations & Roadmap

> Being honest about what isn't done:

- [ ] **Neo4j is write-only.** Projections are written, but every context read still comes from Postgres. Making the graph a real read source (multi-hop prerequisite reasoning for the mentor dossier) is the highest-value next step.
- [ ] **Rate limiting is in-process.** It resets per worker/instance — back it with Redis for multi-instance scale.
- [ ] **`create_all`, not Alembic.** Fine for a first deploy on an empty database; adopt Alembic once the live schema starts evolving.
- [ ] **Chat polls, not WebSockets.** 4-second polling is fine at this scale; a FastAPI WebSocket + Redis pub/sub would be the upgrade.
- [ ] **AI-generated lesson video** is stubbed (`video_available: false`) — text + TTS ship today.
- [ ] **NLU data is small where Banking77 stops.** The 16 FinBuddy intents have ~25 hand-written examples each, so
  they are classified less accurately than Banking77's (see the extension-test row in `reports/EVALUATION.md`), and
  the 95-case failure test set was written by the team — it is evidence, not a substitute for real user logs.
- [ ] **Entity recognition is rule-based**, tuned for Indian formats (₹, lakh/crore). A trained NER model needs
  annotated customer messages that don't exist yet.
- [ ] **Replies are English unless Gemini is configured** — the UI is in 6 languages, the knowledge base is not yet.
- [ ] **Thresholds are validated, not guaranteed.** 0.70 / 0.15 / 0.90 come from the report and were checked on the
  validation split; real deployment should re-tune them on real traffic.
- [ ] **Free-tier cold starts.** The demo backend sleeps after ~15 min idle on Render's free plan; the first request then takes ~50s to wake it. A paid instance removes this.

---

## 📄 License

MIT — see [`LICENSE`](LICENSE).

<div align="center">

**Made with ❤️ for financial inclusion**

⭐ *If this project helped you, consider giving it a star!*

</div>
