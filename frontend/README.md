<div align="center">

# 🖥️ FinBuddy Frontend

### *A multilingual React SPA with role-based portals, lesson audio, and four simulators — no UI framework, no state library, ~zero dependencies.*

[![React](https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-6-646CFF?style=for-the-badge&logo=vite&logoColor=white)](https://vitejs.dev/)
[![React Router](https://img.shields.io/badge/React_Router-6-CA4245?style=for-the-badge&logo=reactrouter&logoColor=white)](https://reactrouter.com/)
[![JavaScript](https://img.shields.io/badge/JavaScript-ESM-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)](https://developer.mozilla.org/en-US/docs/Web/JavaScript)

[![Vercel](https://img.shields.io/badge/Deploy-Vercel-000000?style=flat-square&logo=vercel&logoColor=white)](https://vercel.com/)
[![i18n](https://img.shields.io/badge/i18n-6_languages-FF6F61?style=flat-square&logo=googletranslate&logoColor=white)](#-internationalisation--tts)
[![TTS](https://img.shields.io/badge/TTS-SpeechSynthesis-4285F4?style=flat-square&logo=googlechrome&logoColor=white)](#-internationalisation--tts)
[![Deps](https://img.shields.io/badge/runtime_deps-3-brightgreen?style=flat-square)](package.json)

**13 pages · 3 role portals · 6 languages · 3 runtime dependencies**

[⬅️ Back to project root](../README.md) · [Backend README ➡️](../backend/README.md)

</div>

---

> The frontend is deliberately lean: `react`, `react-dom` and `react-router-dom` are the **only runtime dependencies**. State is a single React context, i18n is a plain dictionary module, TTS is the browser's built-in `SpeechSynthesis`. Everything else is the platform.

## 📚 Table of Contents

- [🚀 Quick Start](#-quick-start)
- [🗂️ Source Layout](#️-source-layout)
- [🧭 App Shell & Role Routing](#-app-shell--role-routing)
- [📄 Pages](#-pages)
- [🔄 State & Data Flow](#-state--data-flow)
- [🌏 Internationalisation & TTS](#-internationalisation--tts)
- [⚙️ Configuration](#️-configuration)
- [☁️ Build & Deploy](#️-build--deploy)

---

## 🎨 UI stack

[Mantine 7](https://mantine.dev) components and forms, [Tabler Icons](https://tabler.io/icons), Inter (bundled via Fontsource, works offline). Theme in `src/theme.js`; shared pieces in `src/components/`; formatting and validation rules in `src/lib/` (validation mirrors `backend/app/schemas.py`).

## 🚀 Quick Start

```bash
cd frontend
npm install
npm run dev      # → http://localhost:5173
```

> [!TIP]
> The Vite dev server proxies `/api/*` to the backend on `http://127.0.0.1:8001` ([`vite.config.js`](vite.config.js)), so there are **no CORS issues locally** — just make sure the backend is running first.

| Script | What it does |
|---|---|
| `npm run dev` | Dev server with HMR + `/api` proxy |
| `npm run build` | Production bundle → `dist/` |
| `npm run lint` | ESLint (React + hooks rules) |
| `npm run preview` | Serve the production bundle locally |

---

## 🗂️ Source Layout

```text
frontend/
├── index.html
├── vite.config.js            # port 5173 + /api → :8001 proxy
├── vercel.json               # SPA rewrite (deep routes survive refresh)
└── src/
    ├── main.jsx              # entry — wraps App in StoreProvider
    ├── App.jsx               # shell: sidebar + role-based routes
    ├── store.jsx             # auth context · language · TTS helpers
    ├── api.js                # fetch wrapper — JWT header + VITE_API_URL
    ├── i18n.js               # 6-language dictionaries + t()
    ├── styles.css            # the entire design system (plain CSS)
    └── pages/                # 13 pages
        ├── Auth.jsx  Dashboard.jsx  Assessment.jsx  Learn.jsx
        ├── Planner.jsx  BankSim.jsx  Fraud.jsx  Stocks.jsx
        ├── Chat.jsx  FailureLab.jsx  Settings.jsx
        ├── NgoPortal.jsx     # mentor-only
        └── Admin.jsx         # admin-only
```

---

## 🧭 App Shell & Role Routing

[`App.jsx`](src/App.jsx) renders a sidebar + main area and mounts **only the routes the logged-in role is allowed to see** — anything else redirects to that role's home:

```mermaid
flowchart TD
    START([app load]) --> TOK{"JWT in<br/>localStorage?"}
    TOK -->|no| AUTH["🔑 Auth page<br/>(login / signup wizard)"]
    TOK -->|yes| ME["GET /api/auth/me"]
    ME -->|401| AUTH
    ME -->|ok| ROLE{"user.role"}

    ROLE -->|USER| U["👤 User app<br/>/ · /assessment · /learn · /planner<br/>/bank · /fraud · /stocks · /chat · /settings"]
    ROLE -->|NGO_MENTOR| N["🤝 /ngo — mentor portal"]
    ROLE -->|SUPER_ADMIN| A["🛠️ /admin — admin console"]

    U & N & A --> FB["* → Navigate(home) — no cross-role access"]
```

> [!NOTE]
> Route guarding is UI-level convenience only — the **backend enforces RBAC on every endpoint**, so a forged client gains nothing.

---

## 📄 Pages

| Page | Route | Role | What it does |
|---|---|:---:|---|
| 🔑 `Auth` | `/` (logged out) | — | Login + multi-step signup wizard: language → profile → financial background → goals → NGO consent |
| 🏠 `Dashboard` | `/` | USER | Tier, coins/XP, next lesson, quick links |
| 📝 `Assessment` | `/assessment` | USER | The 8-question agent-selected starting quiz |
| 📚 `Learn` | `/learn` | USER | Lesson plan, read or 🔊 listen (TTS), quizzes |
| 🗺️ `Planner` | `/planner` | USER | Plan archetypes, check-in calendar, schemes feed |
| 🏦 `BankSim` | `/bank` | USER | Branch-visit simulator with injected disruptions |
| 🛡️ `Fraud` | `/fraud` | USER | Paste-a-message checker + practice inbox |
| 📈 `Stocks` | `/stocks` | USER | Simulated market *(tier-gated: advanced+)* |
| 💬 `Chat` | `/chat` | USER | Failure-aware AI tutor: decision badges (Answered / Needs clarification / Outside scope / Human hand-off), clarification & confirmation chips, "Why this answer?" signal panel, mentor line |
| 🔬 `FailureLab` | `/lab` | USER, SUPER_ADMIN | Live side-by-side: confidence-only vs failure-aware vs no-context; model card; measured evaluation |
| ⚙️ `Settings` | `/settings` | USER | Profile, language, **consent toggle** |
| 🤝 `NgoPortal` | `/ngo` | MENTOR | Case queue, dossier view, chat, resolve |
| 🛠️ `Admin` | `/admin` | ADMIN | Provision NGO mentors, user list, stats |

---

## 🔄 State & Data Flow

Two tiny modules carry the whole app — no Redux, no react-query.

### `api.js` — the fetch wrapper

- Prepends `VITE_API_URL` (empty locally → relative `/api/...` → Vite proxy).
- Attaches `Authorization: Bearer <token>` from `localStorage`.
- Normalises errors: non-2xx → `Error` with the backend's `detail` message and `.status`.

### `store.jsx` — the single context

Provides `user`, `login`, `signup`, `logout`, `setLanguage`, `refreshUser`, and the translator `tr()`.

```mermaid
sequenceDiagram
    autonumber
    participant P as 📄 Page
    participant S as 🧠 store.jsx
    participant A as 📡 api.js
    participant LS as 💾 localStorage
    participant BE as ⚡ Backend

    Note over S: on mount — restore session
    S->>LS: getToken()
    alt token exists
        S->>A: GET /api/auth/me
        A->>BE: Bearer token
        BE-->>S: user → context
    end

    P->>S: login(username, password)
    S->>A: POST /api/auth/login
    BE-->>A: {token, user}
    A-->>S: response
    S->>LS: setToken(token)
    S-->>P: user (re-render everything)

    P->>S: setLanguage("hi")
    S->>A: PUT /api/profile/language
    BE-->>S: updated user
    Note over S,P: tr() now serves Hindi strings —<br/>the whole UI switches instantly
```

---

## 🌏 Internationalisation & TTS

[`i18n.js`](src/i18n.js) is a plain dictionary module — no i18n library. The language lives on the **user's profile** (server-side), so it follows them across devices; `localStorage` keeps a fallback for the logged-out screen.

| Code | Language | TTS voice |
|:---:|---|---|
| `en` | English | `en-IN` |
| `hi` | हिन्दी (Hindi) | `hi-IN` |
| `mr` | मराठी (Marathi) | `mr-IN` |
| `ta` | தமிழ் (Tamil) | `ta-IN` |
| `te` | తెలుగు (Telugu) | `te-IN` |
| `bn` | বাংলা (Bengali) | `bn-IN` |

**Lesson audio** uses the browser's built-in `SpeechSynthesis` (see `speak()` in [`store.jsx`](src/store.jsx)) — the utterance language is mapped to the user's UI language, so lessons are *read aloud in-language* with zero external TTS service.

> [!NOTE]
> Voice availability varies by browser/OS. If a language voice isn't installed, the browser falls back to a default voice — the text content is always available regardless.

---

## ⚙️ Configuration

One variable. That's it.

| Variable | Local dev | Production |
|---|---|---|
| `VITE_API_URL` | *unset* — relative `/api` → Vite proxy → `:8001` | your backend origin, e.g. `https://finbuddy-api.onrender.com` (**no trailing slash**) |

> [!WARNING]
> `VITE_API_URL` is baked into the bundle **at build time**. Changing it on Vercel does nothing until you **redeploy**.

---

## ☁️ Build & Deploy

Target: **Vercel free tier**.

```mermaid
flowchart LR
    GH["📦 repo<br/>(root dir = frontend)"] --> V["▲ Vercel build<br/>npm run build → dist/"]
    V --> CDN["🌐 static SPA on CDN"]
    CDN -->|"fetch VITE_API_URL/api/*"| BE["⚡ Render backend"]
    BE -.->|"must allow via CORS_ORIGINS"| CDN
```

1. [vercel.com/new](https://vercel.com/new) → import the repo → **Root Directory = `frontend`** ([`vercel.json`](vercel.json) supplies framework, build command and output directory).
2. Set `VITE_API_URL` to the backend URL.
3. Deploy, then **set `CORS_ORIGINS` on the backend to your exact Vercel URL** and redeploy the backend.

> [!CAUTION]
> Forgetting step 3 is the #1 cause of *"works locally, broken in production"* — the browser silently blocks every API call.

`vercel.json` rewrites every path to `/index.html`, so deep links like `/learn` or `/ngo` survive a hard refresh.

---

<div align="center">

[⬅️ Project root](../README.md) · [Backend README ➡️](../backend/README.md)

</div>
