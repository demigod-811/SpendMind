# SpendMind

An expense tracker that watches your spending for you. Log what you spend, and SpendMind:

1. **flags unusual expenses** the moment you add them (*"₹4,800 on Shopping is 6.2× your usual ₹775"*),
2. **forecasts your month-end spend** and tells you whether you are on track for your budget,
3. **coaches you in plain language** through a chat assistant that knows your budget, savings rate and recent anomalies.

It is three small services: a React app, an Express + MongoDB API, and a Python (FastAPI) engine that does the machine learning.

## What's in it

| | |
|---|---|
| **Dashboard** | this month's spend, budget used, savings rate, forecast card, per-category budget bars, anomaly banner |
| **Add expense** | amount, category, date, note. The result comes back with an anomaly verdict and a short explanation |
| **Anomaly detection** | rule-based from day one, switches to a per-user Isolation Forest once you have 10+ expenses |
| **Forecast** | next 7 days plus projected month-end total with a lower / upper range |
| **Analytics** | monthly history, category drift vs last month, best / worst month, list of flagged expenses |
| **AI Coach** | Gemini-powered chat and a short health summary, grounded in your own numbers |
| **Settings** | monthly budget, income, currency (INR, USD, EUR, GBP, SGD, AED, CAD, AUD) and per-category caps |
| **Accounts** | email + password, JWT sessions, bcrypt-hashed passwords |

## Architecture

```
┌─────────────┐   /api    ┌──────────────────┐   HTTP    ┌──────────────────┐
│ React (Vite)│ ───────▶  │ Express + MongoDB│ ───────▶  │ FastAPI AI engine │
│  :5173      │           │  :5000           │           │  :8000            │
└─────────────┘           └────────┬─────────┘           └──────────────────┘
                                   │ Gemini API (AI Coach)
```

The browser only ever talks to the Express server. Express owns the data (MongoDB) and calls the engine to score expenses,
build summaries, forecast and (re)train models. The engine stores nothing but the trained model files.

### How anomaly detection works

No hard-coded "normal" amounts. Everything is relative to *your* budget, income and history.

| Your data | Method | Rule |
|---|---|---|
| fewer than 10 expenses | **cold start** | flagged if above 3× your usual spend in that category (when you have 3+ in it), otherwise 3× the daily share of the category cap, otherwise 3× the daily share of your monthly budget |
| 10+ expenses | **Isolation Forest** | one model per user, trained on amount, weekday, rolling average, z-score, category and budget / income ratios. The expected outlier rate shrinks as you add data |

Models are trained automatically when you reach 10 expenses and re-trained every 50 after that. If a model file is missing the
engine falls back to the cold-start rules, so an expense is never left unscored.

### How the forecast works

| Days of data this month | Method |
|---|---|
| 0–3 | your budget spread evenly over the month |
| 4–13 | a blend of budget and actual daily spend, trusting actual data more each day |
| 14+ | [Prophet](https://facebook.github.io/prophet/) time-series model on your real daily totals |

If Prophet isn't installed the engine uses the blended method instead.

## Tech

React 19 · Vite · React Router · Recharts · Axios · Node 20+ · Express 5 · Mongoose (MongoDB) · JWT · bcrypt ·
Google Gemini (`@google/genai`) · Python · FastAPI · scikit-learn · Prophet · pandas.

## Running it

You need **Node 20+**, **Python 3.11+** (developed on 3.14), a **MongoDB** database (local or a free
[Atlas](https://www.mongodb.com/atlas) cluster) and, optionally, a [Gemini API key](https://aistudio.google.com/apikey) for the AI Coach.

Open three terminals.

**1. AI engine**

```bash
cd ai-engine
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn main:app --reload --port 8000
```

**2. Server**

```bash
cd server
npm install
cp .env.example .env              # then fill in MONGO_URI, JWT_SECRET, GEMINI_API_KEY
npm run dev                       # http://localhost:5000
```

**3. Client**

```bash
cd client
npm install
cp .env.example .env              # optional, see below
npm run dev                       # http://localhost:5173
```

Open http://localhost:5173, create an account and add a few expenses. The AI Coach needs the Gemini key; everything
else works without it.

### Environment variables

`server/.env`

| Variable | Meaning |
|---|---|
| `MONGO_URI` | MongoDB connection string. **Required** |
| `JWT_SECRET` | long random string used to sign login tokens (16+ characters). **Required**. Generate one with `openssl rand -hex 32` |
| `GEMINI_API_KEY` | key for the AI Coach. Without it the coach shows a "not configured" message |
| `GEMINI_MODEL` | defaults to `gemini-2.5-flash` |
| `PORT` | defaults to `5000` |
| `ALLOWED_ORIGINS` | comma-separated CORS origins, defaults to `http://localhost:5173,http://localhost:3000` |
| `AI_ENGINE_URL` | where the engine runs, defaults to `http://localhost:8000` |
| `AI_ENGINE_API_KEY` | optional shared key, sent as `X-API-Key`. Set the same value in the engine's `.env` |

`ai-engine/.env`

| Variable | Meaning |
|---|---|
| `ALLOWED_ORIGINS` | CORS origins, defaults to `http://localhost:3000,http://localhost:5000` |
| `AI_ENGINE_API_KEY` | if set, every request must send it as `X-API-Key` |

`client/.env`

| Variable | Meaning |
|---|---|
| `VITE_API_URL` | only needed when the API is on another origin. In development Vite proxies `/api` to `localhost:5000` |

## Tests

```bash
cd ai-engine
pip install -r requirements-dev.txt
pytest                            # 16 tests: cold start, training, ML path, forecast, summary, auth, input safety
```

The tests write models to a temporary folder and never touch `saved_models/`.

## API

All routes except signup/login need `Authorization: Bearer <token>`.

| Method | Route | Purpose |
|---|---|---|
| POST | `/api/auth/signup`, `/api/auth/login` | create account / sign in (rate limited) |
| GET | `/api/auth/me` | current user |
| PATCH | `/api/auth/settings` | budget, income, currency, category caps, name |
| POST | `/api/expenses` | add an expense, returns the anomaly verdict |
| GET | `/api/expenses` | list, with `month`, `category`, `anomaly_only`, `page`, `limit` |
| DELETE | `/api/expenses/:id` | delete an expense |
| GET | `/api/expenses/forecast` | 7-day and month-end forecast |
| GET | `/api/expenses/summary/current`, `/summary/history` | monthly summaries |
| GET | `/api/expenses/analytics` | history, category drift, anomalies |
| POST | `/api/coach/insights` | AI Coach chat (`chatMessage`, `chatHistory`) or health summary |

The engine exposes `POST /train`, `/analyze`, `/forecast`, `/summary` and `GET /`. FastAPI's interactive docs are at
http://localhost:8000/docs while it runs.

## Project layout

```
client/                 React app
  src/pages/            Dashboard, AddExpense, Analytics, AICoach, Settings, Login, Signup
  src/components/       charts, cards, forms, navbar, route guard
  src/context/          auth state
server/                 Express API
  controllers/          auth, expenses, coach
  models/               User, Expense, MonthlySummary (Mongoose)
  middleware/ routes/ utils/
ai-engine/              FastAPI service
  routes/               train, analyze, forecast, summary
  cold_start.py         rule-based detection used before a model exists
  features.py           feature engineering for the Isolation Forest
  tests/                pytest suite
  saved_models/         per-user trained models (generated, git-ignored)
```

## Security notes

* Passwords are hashed with bcrypt (cost 12); responses never include the hash.
* Sign-up and login are rate limited per IP (20 requests / 15 minutes) and only accept plain strings, which also blocks NoSQL operator injection.
* Query parameters (`month`, `limit`, `category`) are validated before they reach the database.
* The server refuses to start without `MONGO_URI` and a reasonably long `JWT_SECRET`.
* The engine builds model file names from `user_id`, so it only accepts `[A-Za-z0-9_-]` up to 64 characters.
* **Don't expose the AI engine to the internet.** It has no user authentication. Keep it on a private network, or set `AI_ENGINE_API_KEY`.
* Never commit your `.env` files. They're git-ignored; the `.env.example` files are the templates.

## Limits

* Email + password only: no email verification or password reset.
* Login tokens last 30 days and are stored in the browser's `localStorage`.
* The anomaly model is per user and needs 10+ expenses. Isolation Forest scores any amount far above your usual range the same, so the very largest spends are flagged but not ranked against each other.
* Currency is a display setting. Amounts are not converted between currencies.
* The AI Coach depends on the Gemini API and its quota. When the quota is hit it shows a friendly "busy" message.

## License

[MIT](LICENSE)
