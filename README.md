# ⚡ QuerySense — AI Database Query Optimizer

> **Paste any SQL query → AI detects bottlenecks → rewrites it → recommends indexes → predicts performance impact — before bad queries hit production.**

Built with Streamlit + Groq (LLaMA 3 70B) + SQLite. Single file. Zero setup friction.

---

## Table of contents

- [Problem it solves](#problem-it-solves)
- [Features](#features)
- [Architecture](#architecture)
- [Quick start](#quick-start)
- [Running the app](#running-the-app)
- [How to use](#how-to-use)
- [AI analysis output explained](#ai-analysis-output-explained)
- [Anomaly types detected](#anomaly-types-detected)
- [Environment variables](#environment-variables)
- [Database schema](#database-schema)
- [Tech stack](#tech-stack)
- [Project structure](#project-structure)
- [Demo mode (no API key)](#demo-mode-no-api-key)
- [Sample queries included](#sample-queries-included)
- [Extending the project](#extending-the-project)
- [Hackathon submission notes](#hackathon-submission-notes)

---

## Problem it solves

Slow database queries are the #1 silent killer of application performance. The typical workflow is:

1. Developer writes a query
2. It works fine on 1,000 rows in dev
3. It ships to production with 10 million rows
4. Users experience 30-second load times
5. Senior engineer spends hours running `EXPLAIN ANALYZE` to find out why

**QuerySense short-circuits step 3 → 5.** It catches the problem before deployment — the moment the query is written — and gives the developer a ready-to-run fix.

---

## Features

| Feature | Description |
|---|---|
| ⚡ **Performance score** | 0-100 score with letter grade (A through F) — instant readability |
| 🔍 **Static analysis** | Rule-based pre-scan catches anti-patterns instantly without any API call |
| 🤖 **AI deep analysis** | LLaMA 3 70B (via Groq) performs full semantic analysis of the query |
| 📝 **Full query rewrite** | AI produces a complete optimized SQL replacement, not just hints |
| 📈 **Impact prediction** | Estimated before/after latency in milliseconds + Nx speedup multiplier |
| 🗂️ **Index recommendations** | Ready-to-run `CREATE INDEX` statements for the exact columns involved |
| 📋 **Quick stats panel** | Auto-detects line count, table count, JOIN count, subquery count |
| 🏗️ **Schema hint support** | Paste `CREATE TABLE` statements to give AI full context |
| 🗄️ **SQLite persistence** | Every analysis stored in `querysense.db` — survives restarts |
| 📜 **Analysis history** | Browse all past queries with score, issue count, speedup |
| 📖 **Anti-patterns guide** | Built-in interactive reference — 6 patterns with slow/fast SQL side-by-side |
| 🎯 **Demo mode** | Full functionality without API key — rule-based mock analysis |
| 🧪 **5 sample queries** | Pre-loaded real-world anti-patterns for instant demo |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                   Streamlit UI (port 8501)                  │
│                                                             │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────────┐    │
│  │ Analyze tab  │  │ History tab  │  │ Guide tab      │    │
│  │              │  │              │  │                │    │
│  │ SQL editor   │  │ Past queries │  │ 6 anti-pattern │    │
│  │ Quick stats  │  │ Score / time │  │ side-by-side   │    │
│  │ Score card   │  │ Expandable   │  │ slow vs fast   │    │
│  │ Issues list  │  │              │  │                │    │
│  │ Rewritten SQL│  │              │  │                │    │
│  │ Index DDL    │  └──────────────┘  └────────────────┘    │
│  └──────┬───────┘                                          │
│         │                                                   │
│   ┌─────▼──────────────────────┐                           │
│   │  Two-layer analysis engine  │                           │
│   │                             │                           │
│   │  Layer 1: Rule engine       │  ← instant, no API       │
│   │  • SELECT * detection       │                           │
│   │  • Wildcard LIKE scan       │                           │
│   │  • Correlated subquery      │                           │
│   │  • Missing JOIN index       │                           │
│   │  • Unbounded ORDER BY       │                           │
│   │                             │                           │
│   │  Layer 2: Groq AI           │  ← if API key set        │
│   │  • Full semantic analysis   │                           │
│   │  • Complete query rewrite   │                           │
│   │  • Precise index names      │                           │
│   │  • Execution plan reasoning │                           │
│   └─────┬──────────┬───────────┘                           │
│         │          │                                        │
│    ┌────▼────┐  ┌──▼──────────┐                            │
│    │ Groq API│  │ querysense  │                            │
│    │ LLaMA 3 │  │ .db         │                            │
│    │ 70B     │  │ (SQLite)    │                            │
│    └─────────┘  └─────────────┘                            │
└─────────────────────────────────────────────────────────────┘
```

**Key design decision:** Layer 1 (rule engine) runs first and always. If a Groq API key is present, Layer 2 runs on top for deeper analysis. This means the app is fully functional offline with zero API calls — important for demo reliability.

---

## Quick start

### Prerequisites

- Python 3.8+
- pip
- (Optional) Free Groq API key from [console.groq.com](https://console.groq.com)

### Install dependencies

```bash
pip install streamlit requests
```

That's it. No database setup. No Docker. No other services.

---

## Running the app

**Option A — with Groq API key (recommended):**

```bash
export GROQ_API_KEY=gsk_your_key_here
streamlit run query_optimizer_app.py
```

**Option B — demo mode (no API key needed):**

```bash
streamlit run query_optimizer_app.py
```

Then open [http://localhost:8501](http://localhost:8501)

---

## How to use

### Analyze tab (main feature)

1. **Paste your SQL query** into the editor on the left, or click a sample query in the sidebar
2. Optionally paste your `CREATE TABLE` statements in the **Schema hint** box in the sidebar — this gives the AI full table/column context for more precise analysis
3. Click **⚡ Analyze & Optimize**
4. The right panel shows:
   - Performance score (0-100) and letter grade
   - Before/after latency estimates and speedup multiplier
   - Color-coded issues (🔴 critical, 🟡 warning, 🟢 info) with exact line hints
   - AI plain-English explanation of what's wrong and why the fix works
   - Prevention tip for the future
5. Scroll below the split to see:
   - Full rewritten optimized query (copy-pasteable)
   - `CREATE INDEX` statements for recommended indexes
   - Tables detected in the query

### History tab

Shows the last 20 queries analyzed, each expandable to show:
- Original query
- Performance score and issue count
- Estimated speedup achieved

Use **🗑 Clear history** to reset the SQLite database.

### Anti-patterns guide tab

6 interactive expandable sections, each showing a slow version vs. fast version of a common SQL mistake, side-by-side with syntax highlighting.

### Sidebar — sample queries

Five real-world SQL anti-patterns pre-loaded. Click any to instantly populate the editor:

- **N+1 select problem** — subquery in WHERE clause
- **Missing index on JOIN** — 4-table JOIN with no indexes
- **SELECT * with no LIMIT** — wildcard + no row cap on logs table
- **Slow aggregation** — full GROUP BY on large time-series table
- **Correlated subquery** — O(n²) nested SELECT

---

## AI analysis output explained

The AI returns a structured JSON response with these fields:

| Field | Meaning |
|---|---|
| `performance_score` | 0-100. 100 = perfectly optimized. Anything below 60 is worth fixing immediately. |
| `grade` | A (90+), B (75+), C (60+), D (40+), F (<40) — mirrors academic grading |
| `estimated_execution_ms` | Rough estimate of current query execution time on a medium-sized table |
| `optimized_execution_ms` | Estimated execution time after applying all recommended fixes |
| `speedup` | Human-readable multiplier, e.g. "13x faster" |
| `issues` | Array of detected problems, each with: severity, type, description, line hint, impact |
| `optimized_query` | Complete rewritten SQL — not just hints, the actual query ready to use |
| `indexes_recommended` | `CREATE INDEX` DDL statements ready to run in your database |
| `explanation` | Plain English: what was wrong and why the rewrite fixes it |
| `prevention_tip` | One sentence rule to avoid this class of problem going forward |
| `tables_detected` | List of table names found in the query |

---

## Anomaly types detected

### Critical (score impact: -20 to -30 points)

| Anti-pattern | What it means | Typical impact |
|---|---|---|
| **SELECT \*** | Fetching all columns including unused ones | 3–10x excess I/O |
| **Correlated subquery** | Nested SELECT that re-executes per row | O(n²) complexity |
| **Leading wildcard LIKE** | `LIKE '%term%'` cannot use an index | Full table scan every call |

### Warning (score impact: -5 to -10 points)

| Anti-pattern | What it means | Typical impact |
|---|---|---|
| **JOIN without index** | Hash join fallback when index is missing | 5–20x slower than index nested loop |
| **Unbounded ORDER BY** | Sorting entire result set with no LIMIT | Full result materialized in memory |

### Info (no score penalty)

| Pattern | What it means |
|---|---|
| **Well-formed query** | No major anti-patterns detected — minor tuning may help |

---

## Environment variables

| Variable | Required | Description |
|---|---|---|
| `GROQ_API_KEY` | Optional | Groq API key for live AI analysis. Format: `gsk_...`. Get free at [console.groq.com](https://console.groq.com). Without it, app runs in demo mode with rule-based analysis. |

The API key can also be entered directly in the sidebar — it persists across reruns within the same session.

---

## Database schema

QuerySense creates `querysense.db` automatically on first run. Schema:

```sql
CREATE TABLE query_history (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp        TEXT,        -- ISO 8601 UTC, e.g. "2024-05-23T14:30:00"
    original_query   TEXT,        -- Raw SQL as pasted by user
    optimized_query  TEXT,        -- AI-rewritten SQL
    performance_score INTEGER,    -- 0-100
    issues_found     INTEGER,     -- Count of issues detected
    estimated_speedup TEXT,       -- e.g. "13x faster"
    analysis_json    TEXT         -- Full JSON response from AI, stringified
);
```

To inspect the database directly:

```bash
sqlite3 querysense.db
sqlite> SELECT timestamp, performance_score, issues_found, estimated_speedup FROM query_history ORDER BY id DESC LIMIT 10;
sqlite> .quit
```

---

## Tech stack

| Component | Technology | Why |
|---|---|---|
| UI | Streamlit 1.32+ | Single-file, no frontend build step, fast iteration |
| AI | Groq API + LLaMA 3 70B | Free tier, ~1s response time, best open model for code |
| Rule engine | Pure Python regex | Instant analysis without API call, demo-safe fallback |
| Storage | SQLite (built-in) | Zero setup, file-based, persists across restarts |
| HTTP | requests | Groq API calls |
| Styling | Custom CSS + Google Fonts | JetBrains Mono for code, Syne for headings |

**No external databases. No authentication. No Docker. No build step.** Two packages to install.

---

## Project structure

```
querysense/
├── query_optimizer_app.py    # Entire application — single file
├── querysense.db             # Created automatically on first run
├── requirements_querysense.txt
└── README_querysense.md
```

All logic lives in `query_optimizer_app.py`:

| Section | Lines | Purpose |
|---|---|---|
| Page config + CSS | 1–59 | Streamlit setup, custom dark theme, Google Fonts |
| Constants + session state | 61–68 | GROQ_URL, DB_FILE, Streamlit state init |
| Database functions | 70–98 | `init_db()`, `save_to_db()`, `load_history()` |
| Sample queries | 100–140 | 5 pre-loaded SQL anti-patterns |
| AI prompt + analysis | 142–301 | System prompt, `analyze_with_groq()`, `mock_analysis()` |
| Sidebar | 303–270 | API key, sample buttons, schema hint, session stats |
| Analyze tab | 290–405 | SQL editor, quick stats, score card, issues, rewrite, indexes |
| History tab | 406–426 | Past queries from SQLite |
| Guide tab | 428–459 | 6 anti-patterns with slow/fast SQL |
| Footer | 461–466 | Attribution |

---

## Demo mode (no API key)

When no Groq API key is set, `mock_analysis()` runs instead. It:

- Scans for `SELECT *`, wildcard LIKE, correlated subqueries, missing JOIN indexes, unbounded ORDER BY using regex
- Assigns a score reduction per issue found (same scoring logic as the AI)
- Generates a rewritten query (replaces `SELECT *` with specific columns, fixes LIKE patterns)
- Returns realistic estimated latency numbers and speedup multiplier
- Generates `CREATE INDEX` statements for detected tables
- Labels itself as "Demo mode" in the UI caption

The demo mode is completely presentation-safe — every button works, every feature shows output.

---

## Sample queries included

### 1. N+1 select problem
```sql
SELECT * FROM orders o
WHERE o.user_id IN (
    SELECT id FROM users WHERE created_at > '2024-01-01'
)
AND o.status = 'pending'
ORDER BY o.created_at DESC;
```
**Issue:** Subquery in `IN()` clause forces re-evaluation. Better: `JOIN` with index on `user_id`.

### 2. Missing index on JOIN (4-table join)
```sql
SELECT u.name, u.email, COUNT(o.id) as order_count, SUM(o.total_amount) as total_spent
FROM users u
LEFT JOIN orders o ON u.id = o.user_id
LEFT JOIN order_items oi ON o.id = oi.order_id
LEFT JOIN products p ON oi.product_id = p.id
WHERE u.country = 'IN' AND p.category = 'electronics'
GROUP BY u.id, u.name, u.email
ORDER BY total_spent DESC
LIMIT 50;
```
**Issue:** Four-table JOIN with no index hints. Missing composite indexes on JOIN columns.

### 3. SELECT * with wildcard LIKE
```sql
SELECT * FROM logs
WHERE created_at BETWEEN '2024-01-01' AND '2024-12-31'
AND error_level = 'ERROR'
AND service_name LIKE '%api%';
```
**Issues:** `SELECT *` on logs table (potentially millions of columns) + leading wildcard LIKE bypasses index.

### 4. Slow aggregation
```sql
SELECT DATE(created_at) as day, COUNT(*) as total_requests,
       AVG(response_time_ms) as avg_latency, MAX(response_time_ms) as max_latency
FROM api_logs GROUP BY DATE(created_at) ORDER BY day DESC;
```
**Issue:** `DATE()` function on `created_at` prevents index use. Fix: partial index or materialized view.

### 5. Correlated subquery (O(n²))
```sql
SELECT p.name, p.price,
    (SELECT AVG(price) FROM products WHERE category = p.category) as category_avg,
    (SELECT COUNT(*) FROM order_items WHERE product_id = p.id) as times_ordered
FROM products p
WHERE p.price > (SELECT AVG(price) FROM products WHERE category = p.category)
ORDER BY p.price DESC;
```
**Issue:** Three nested subqueries — each re-executes for every row in `products`. Fix: `JOIN` with aggregation subqueries computed once.

---

## Extending the project

### Add PostgreSQL EXPLAIN support

```python
import psycopg2

def get_explain_plan(query: str, conn_string: str) -> str:
    conn = psycopg2.connect(conn_string)
    cur = conn.cursor()
    cur.execute(f"EXPLAIN (FORMAT JSON) {query}")
    plan = cur.fetchone()[0]
    conn.close()
    return json.dumps(plan, indent=2)
```

Then pass the plan to `analyze_with_groq()` as additional context — the AI can reason about actual execution costs.

### Add Slack alert integration

```python
def send_slack_alert(webhook_url: str, query: str, score: int, issues: list):
    payload = {
        "text": f"⚠️ Low-score query detected (score: {score}/100)",
        "attachments": [{
            "color": "danger" if score < 50 else "warning",
            "fields": [{"title": i["type"], "value": i["impact"], "short": False} for i in issues]
        }]
    }
    requests.post(webhook_url, json=payload)
```

### Connect to a real database

```python
# Replace mock latency with actual timing
import time, psycopg2

def time_query(query: str, conn_string: str) -> float:
    conn = psycopg2.connect(conn_string)
    cur = conn.cursor()
    start = time.perf_counter()
    cur.execute(query)
    elapsed = (time.perf_counter() - start) * 1000  # ms
    conn.close()
    return elapsed
```

---

## Hackathon submission notes

- **Problem statement:** #5 — AI-Powered Database Query Optimizer
- **Team:** Individual submission
- **Tech stack:** Python, Streamlit, Groq API (LLaMA 3 70B), SQLite
- **Submission deadline:** 24th May, 11:59 PM IST
- **Demo video:** Max 3 minutes — see `VIDEO_SCRIPT.md`
- **GitHub:** Push `query_optimizer_app.py`, `requirements_querysense.txt`, and this README
- **Run command:** `pip install streamlit requests && streamlit run query_optimizer_app.py`

### Judging criteria mapping

| Criterion | How QuerySense addresses it |
|---|---|
| Innovation | Two-layer analysis (rule engine + LLM) — not just "I called GPT", but genuinely layered engineering |
| Technical execution | SQLite persistence, structured JSON AI output, regex-based pre-scanner, demo fallback mode |
| Problem-solving | Solves a real, expensive, daily problem for every developer who writes SQL |
| Product thinking | 3 tabs (Analyze / History / Guide), score grading, anti-patterns reference built in |
| Real-world usability | Works offline, no auth, instant setup, sample queries for exploration |
| Good UI/UX | Dark theme, color-coded severity, syntax-highlighted SQL output |
| AI integration | Groq LLaMA 3 70B with structured prompt engineering, schema-aware, full query rewrite |
| Creativity | Performance letter grade, before/after latency prediction, built-in SQL learning reference |
