<div align="center">

# ⚡ FinBuddy Backend

### *FastAPI + LangGraph agentic API — deterministic at the core, LLM-enriched at the edges.*

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-D71F00?style=for-the-badge&logo=sqlalchemy&logoColor=white)](https://www.sqlalchemy.org/)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)](https://langchain-ai.github.io/langgraph/)

[![Uvicorn](https://img.shields.io/badge/Uvicorn-ASGI-2094F3?style=flat-square&logo=gunicorn&logoColor=white)](https://www.uvicorn.org/)
[![Pydantic](https://img.shields.io/badge/Pydantic-v2-E92063?style=flat-square&logo=pydantic&logoColor=white)](https://docs.pydantic.dev/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-prod-4169E1?style=flat-square&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![SQLite](https://img.shields.io/badge/SQLite-dev-003B57?style=flat-square&logo=sqlite&logoColor=white)](https://sqlite.org/)
[![Neo4j](https://img.shields.io/badge/Neo4j-optional-008CC1?style=flat-square&logo=neo4j&logoColor=white)](https://neo4j.com/)
[![Redis](https://img.shields.io/badge/Redis-optional-DC382D?style=flat-square&logo=redis&logoColor=white)](https://redis.io/)
[![Gemini](https://img.shields.io/badge/Gemini-optional-8E75B2?style=flat-square&logo=googlegemini&logoColor=white)](https://ai.google.dev/)
[![JWT](https://img.shields.io/badge/JWT-HS256-000000?style=flat-square&logo=jsonwebtokens&logoColor=white)](https://jwt.io/)
[![Render](https://img.shields.io/badge/Deploy-Render-46E3B7?style=flat-square&logo=render&logoColor=black)](https://render.com/)

**12 routers · 53 endpoints · 24 tables · 6 agent graphs · 92 E2E checks**

[⬅️ Back to project root](../README.md) · [Frontend README ➡️](../frontend/README.md)

</div>

---

> The backend is a single FastAPI app. PostgreSQL (SQLite in dev) is the **source of truth**; Gemini, Neo4j and Redis are optional *enrichments* the app degrades gracefully without. Every meaningful user action writes an `Event` row, and the agent graphs reason over those histories.

## 📚 Table of Contents

- [🚀 Quick Start](#-quick-start)
- [🗂️ Module Map](#️-module-map)
- [🔄 Request Lifecycle](#-request-lifecycle)
- [🤖 Agent Graphs](#-agent-graphs)
- [🚦 The Confidence Gate](#-the-confidence-gate)
- [🗄️ Data Model](#️-data-model)
- [🔐 Auth & Roles](#-auth--roles)
- [🔌 API Surface](#-api-surface)
- [⚙️ Configuration](#️-configuration)
- [🧪 Testing](#-testing)
- [☁️ Deployment](#️-deployment)

---

## 🚀 Quick Start

> [!TIP]
> Zero infrastructure needed — SQLite, deterministic fallbacks and seeded accounts mean `pip install` is the only setup.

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

| URL | What you get |
|---|---|
| <http://localhost:8001/api/health> | ❤️ Liveness — `{"status": "ok"}` |
| <http://localhost:8001/api/ready> | ✅ Readiness + optional-service status |
| <http://localhost:8001/docs> | 📖 Interactive Swagger UI (all 53 endpoints) |

On first boot the app runs `create_all` (SQLite file: `backend/finbuddy.db`) and seeds two accounts: `admin` / `admin123` (SUPER_ADMIN) and `mentor_rahul` / `mentor123` (NGO_MENTOR).

---

## 🗂️ Module Map

```text
backend/
├── app/
│   ├── main.py               # app factory, CORS, rate limiter, health/ready, seeds
│   ├── config.py             # pydantic-settings, env-driven, production guards
│   ├── database.py           # engine, SessionLocal, ensure_schema()
│   ├── models.py             # 24 SQLAlchemy tables
│   ├── security.py           # JWT + bcrypt + role-based access control
│   ├── services.py           # event log · wallet · behavior · NGO escalation · Neo4j/Redis
│   ├── content.py            # lessons, question bank, plan archetypes (pure data)
│   ├── content_bank.py       # detailed bank operation flows (pure data)
│   ├── agents/
│   │   ├── graphs.py         # assessment, scoring, learning, planner LangGraph graphs
│   │   ├── bank_agents.py    # document verification, compliance, loan, scenario manager
│   │   ├── confidence.py     # the hallucination guard (deterministic scoring)
│   │   └── llm.py            # Gemini wrapper — graceful fallback when unconfigured
│   └── routers/              # 12 routers = the entire API surface
│       ├── auth.py  profile.py  assessment.py  learning.py
│       ├── planner.py  wallet.py  bank.py  fraud.py
│       └── stocks.py  chat.py  ngo.py  admin.py
├── requirements.txt
├── Dockerfile · Procfile · render.yaml
└── test_e2e.py               # 92 live HTTP checks against a running server
```

### Layering rules

| Layer | Owns | Never does |
|---|---|---|
| `routers/` | HTTP concerns: validation, status codes, auth deps | business logic |
| `agents/` | LangGraph graphs, LLM calls, confidence scoring | direct DB writes |
| `services.py` | events, wallet, behavior, escalation, Neo4j/Redis I/O | HTTP concerns |
| `content*.py` | pure data — lessons, questions, bank flows | logic of any kind |
| `models.py` | schema only | queries |

---

## 🔄 Request Lifecycle

Every request passes through the same pipeline:

```mermaid
sequenceDiagram
    autonumber
    actor C as 🖥️ Client (SPA)
    participant MW as 🧱 Middleware
    participant SEC as 🔐 security.py
    participant R as 🔀 Router
    participant AG as 🤖 Agents
    participant SVC as ⚙️ services.py
    participant DB as 🐘 Postgres / SQLite

    C->>MW: HTTPS + JWT bearer
    Note over MW: CORS check<br/>rate limit (auth routes only,<br/>20 req / 60 s / IP)
    MW->>SEC: decode + verify JWT (HS256)
    SEC->>R: current_user + role check (RBAC)
    R->>AG: invoke LangGraph graph (if agentic route)
    AG->>SVC: read context / record outcomes
    SVC->>DB: source-of-truth reads & writes
    SVC--)SVC: best-effort Neo4j projection (never blocks)
    DB-->>R: result
    R-->>C: JSON (errors → {"detail": ...}, no stack traces)
```

> [!NOTE]
> The global exception handler **never leaks stack traces** — clients get a generic 500 while the full traceback is logged server-side (`main.py`).

---

## 🤖 Agent Graphs

All graphs live in [`app/agents/graphs.py`](app/agents/graphs.py) and [`app/agents/bank_agents.py`](app/agents/bank_agents.py). They are **branching LangGraph state graphs** — conditional edges and loops, not linear chains.

### Assessment — profile-driven question selection

```mermaid
flowchart LR
    A[profile_analyzer] -->|"tags: student,<br/>low_income, irregular…"| B[question_selector]
    B -->|"< 8 questions"| B
    B -->|"8 picked"| C[finalize]
```

### Scoring — 4-way tier fan-out

```mermaid
flowchart LR
    G[grade] --> C{classify}
    C -->|low| R1[rec_low]
    C -->|intermediate| R2[rec_intermediate]
    C -->|advanced| R3[rec_advanced]
    C -->|expert| R4[rec_expert]
```

### Learning — the remedial branch

```mermaid
flowchart LR
    CL[context_loader] --> SR{struggle_router}
    SR -->|"clean record"| SP[standard_planner]
    SR -->|"concept failed 2+×"| RP["remedial_planner<br/>prepends Focus Review"]
    SP --> P["personalize (Gemini,<br/>wording only)"]
    RP --> P
```

### Planner — affordability routing + unskippable disclaimer

```mermaid
flowchart LR
    GA[goal_analyzer] --> AR{affordability_router}
    AR -->|"irregular/seasonal"| TWO[two_plans]
    AR -->|"stable income"| THREE[three_plans]
    TWO --> DG[/"disclaimer_gate 🚫"/]
    THREE --> DG
```

### Loan assessment — risk-tiered offers

```mermaid
flowchart LR
    AI[analyze_income] -->|"disposable income,<br/>DTI ratio"| RISK{assess_risk}
    RISK -->|low| RL["10.5%"]
    RISK -->|medium| RM["13.5%"]
    RISK -->|high| RH["17.0%"]
```

### Bank back-office sub-agents

| Agent | Responsibility |
|---|---|
| 📄 **Document Verification** | clarity, name/DOB mismatch, expiry — verdict *with confidence* |
| ⚖️ **Compliance** | PAN for large cash, AML declarations, nominee, age rules |
| 🎬 **Scenario Manager** | difficulty, branch mood, which disruptions fire |
| 🧠 **Behavior** | scores every reaction → coins/XP + struggle signals |

---

## 🚦 The Confidence Gate

[`app/agents/confidence.py`](app/agents/confidence.py) — the hallucination guard. The AI chat is the only free-form generation surface, so every candidate reply is deterministically scored before delivery:

```text
relevance  = 0.6 × grounding       (question maps to what we teach?)
           + 0.4 × answer_support  (answer uses our domain vocabulary?)
confidence = relevance × scope_safety      ← multiplier, not addend
```

```mermaid
flowchart TD
    Q[user question] --> S{scope check}
    S -->|prohibited| D["🔴 deflect<br/>(never answers 'which stock?')"]
    S -->|in scope| G["Gemini candidate<br/>(or grounded fallback)"]
    G --> SC[deterministic score]
    SC -->|"≥ 0.66"| HI["🟢 deliver as-is"]
    SC -->|"≥ 0.40"| MED["🟡 deliver + caveat"]
    SC -->|"< 0.40"| LO["🔴 suppress model text,<br/>serve grounded answer"]
```

> [!IMPORTANT]
> The score never trusts the model's self-reported certainty. Confidence, level and caveat are **stored on every `chat_messages` row** and surfaced as a badge in the UI.

---

## 🗄️ Data Model

24 tables in [`app/models.py`](app/models.py). Core relationships:

```mermaid
erDiagram
    USERS ||--o| FINANCIAL_PROFILES : has
    USERS ||--o{ CONSENTS : "append-only"
    USERS ||--o{ EVENTS : emits
    USERS ||--o{ TIER_HISTORY : "recorded, never edited"
    USERS ||--o{ LEARNING_PLANS : "superseded, never overwritten"
    USERS ||--o{ CONCEPT_STRUGGLES : accumulates
    USERS ||--o| WALLETS : owns
    WALLETS ||--o{ WALLET_TRANSACTIONS : records
    USERS ||--o{ BANK_SESSIONS : practises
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
> Nothing user-facing is ever overwritten — plans are *superseded*, consents *appended*, tier changes *recorded*. Neo4j receives best-effort `(:User)-[:STRUGGLED_WITH]->(:Concept)` projections but is **write-only**; `concept_struggles` mirrors it relationally.

---

## 🔐 Auth & Roles

JWT (HS256, 24 h expiry) + bcrypt password hashing in [`app/security.py`](app/security.py).

| Role | How created | Sees |
|---|---|---|
| `USER` | public signup (18+ enforced) | learning app, simulators, chat |
| `NGO_MENTOR` | **admin-provisioned only** | mentor case queue + chat |
| `SUPER_ADMIN` | seeded at boot | admin console |

```mermaid
sequenceDiagram
    autonumber
    actor U as Client
    participant A as /api/auth
    participant S as security.py
    participant DB as DB

    U->>A: POST /login {username, password}
    Note over A: rate limited: 20 req / 60 s / IP
    A->>DB: fetch user
    A->>S: bcrypt verify
    S-->>A: ok
    A->>S: sign JWT (HS256, role claim)
    A-->>U: {token, user}
    U->>A: subsequent requests — Authorization: Bearer <token>
    A->>S: decode + role check per route
```

---

## 🔌 API Surface

53 endpoints across 12 routers. Explore them live at `/docs`.

| Router | Prefix | Endpoints | Highlights |
|---|---|:---:|---|
| `auth.py` | `/api/auth` | 4 | signup, login, me, languages |
| `profile.py` | `/api/profile` | 6 | basic/financial/language updates, consent trail |
| `assessment.py` | `/api/assessment` | 3 | start (agent-selected questions), submit (tiering), history |
| `learning.py` | `/api/learning` | 4 | plan, regenerate, lesson, quiz |
| `planner.py` | `/api/planner` | 6 | suggestions, follow/dismiss/checkin, progress, updates |
| `wallet.py` | `/api/wallet` | 2 | balance, transactions |
| `bank.py` | `/api/bank` | 5 | flows, start, session state, respond, behavior report |
| `fraud.py` | `/api/fraud` | 3 | check, inbox, react |
| `stocks.py` | `/api/sim/stocks` | 3 | market, order, portfolio *(tier-gated)* |
| `chat.py` | `/api/chat` | 5 | AI (confidence-gated) + NGO lines, histories, status |
| `ngo.py` | `/api/ngo` | 6 | cases, dossier, accept, message, resolve *(consent re-checked live)* |
| `admin.py` | `/api/admin` | 4 | provision NGO, list users, stats |
| `main.py` | `/api` | 2 | `health` (liveness) · `ready` (readiness + service checks) |

---

## ⚙️ Configuration

All settings come from environment variables or `backend/.env` ([`app/config.py`](app/config.py)). **Everything is optional in dev.**

| Variable | Default (dev) | Required in prod | Purpose |
|---|---|:---:|---|
| `ENVIRONMENT` | `development` | ✅ | `production` enables fail-fast guards |
| `DATABASE_URL` | `sqlite:///./finbuddy.db` | ✅ | `postgresql+psycopg2://…` |
| `JWT_SECRET` | dev placeholder | ✅ | must be strong & random |
| `CORS_ORIGINS` | `localhost:5173` | ✅ | comma-separated frontend origins |
| `GEMINI_API_KEY` | — | — | LLM personalisation; deterministic fallback without |
| `GEMINI_MODEL` | `gemini-flash-latest` | — | tracks Google's newest flash model |
| `NEO4J_URI` / `NEO4J_USER` / `NEO4J_PASSWORD` | — | — | graph projection |
| `REDIS_URL` | — | — | must start `redis://` or `rediss://` |
| `SEED_ADMIN_PASSWORD` / `SEED_MENTOR_PASSWORD` | demo values | ⚠️ | rotate before real deployment |
| `AUTH_RATE_LIMIT` / `AUTH_RATE_WINDOW_SEC` | `20` / `60` | — | brute-force guard on auth routes |

> [!WARNING]
> In production the app **refuses to boot** with SQLite, the default `JWT_SECRET`, or a localhost `CORS_ORIGINS` — `assert_production_ready()` names each problem in the logs.

---

## 🧪 Testing

```bash
# terminal 1 — run the server
python -m uvicorn app.main:app --port 8001

# terminal 2 — run the suite
python test_e2e.py
```

**92 live HTTP checks** exercise the real stack end to end:

> signup → consent → assessment → tiering → lessons → quiz failures → NGO escalation → planner adaptation → bank simulation → fraud drills → stock gating → AI confidence gating → mentor workflow → consent revocation → admin provisioning — plus the error paths (401s, 403s, 409s, rate limits).

```text
===== RESULT: 92 passed, 0 failed =====
```

---

## ☁️ Deployment

Target: **Render free tier** (see [`render.yaml`](render.yaml) for the blueprint, or the [root README](../README.md#️-deployment) for the full Supabase → Render → Vercel walkthrough).

| Setting | Value |
|---|---|
| Root Directory | `backend` |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Health Check Path | `/api/health` |

> [!CAUTION]
> Use Supabase's **Session pooler** URL (IPv4) with the `+psycopg2` driver suffix — Render cannot reach Supabase's IPv6-only direct host.

A [`Dockerfile`](Dockerfile) and [`Procfile`](Procfile) are also included for container or Heroku-style hosts.

---

<div align="center">

[⬅️ Project root](../README.md) · [Frontend README ➡️](../frontend/README.md)

</div>
