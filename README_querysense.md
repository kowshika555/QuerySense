# ⚡ QuerySense — AI Database Query Optimizer

> Paste any SQL query → AI detects bottlenecks, rewrites it, recommends indexes, and predicts performance impact — before it hits production.

---

## Quick start (2 minutes)

```bash
pip install -r requirements_querysense.txt
export GROQ_API_KEY=gsk_your_key_here
streamlit run query_optimizer_app.py
```

Opens at http://localhost:8501

---

## Features

| Feature | Description |
|---|---|
| ⚡ Performance scoring | 0-100 score with letter grade (A-F) |
| 🔍 Issue detection | N+1 queries, missing indexes, SELECT *, wildcard LIKE, correlated subqueries |
| 🤖 AI rewrite | LLaMA 3 70B rewrites the full query with comments |
| 📈 Impact prediction | Estimated ms before vs after, with Nx speedup |
| 🗂️ Index recommendations | CREATE INDEX statements ready to run |
| 🗄️ SQLite history | All analyses persisted with score + speedup |
| 📖 Anti-patterns guide | Interactive reference for common SQL mistakes |
| 🎯 Demo mode | Works without API key using rule-based mock analysis |

---

## Environment variables

| Variable | Required | Description |
|---|---|---|
| `GROQ_API_KEY` | Optional | Free at console.groq.com. Without it, uses demo mode. |

---

## Demo script (3 minutes)

1. Open sidebar → load "Missing index on JOIN" sample
2. Click Analyze — show score 45/100, Grade D
3. Walk through issues: JOIN without index, SELECT *
4. Show the AI-rewritten query and CREATE INDEX statements
5. Load "Correlated subquery" — show O(n²) warning
6. Switch to Anti-patterns Guide tab — show interactive SQL reference
7. Show History tab — queries saved to SQLite DB

---

## Architecture

```
Streamlit UI (single file)
    ↓ paste SQL
Rule engine (detect anti-patterns)
    ↓ + schema hints
Groq API (LLaMA 3 70B)
    ↓ JSON response
Performance score + rewritten SQL + indexes
    ↓
SQLite (querysense.db) — persists all analyses
```
