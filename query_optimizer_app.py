"""
AI Database Query Optimizer
Streamlit single-file app — Hackathon MVP
Run: streamlit run query_optimizer_app.py
"""

import streamlit as st
import sqlite3
import json
import os
import time
import re
import random
from datetime import datetime
from pathlib import Path
import requests

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="QuerySense — AI Query Optimizer",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&family=Syne:wght@400;700;800&display=swap');
html, body, [class*="css"] { font-family: 'Syne', sans-serif; }
code, pre { font-family: 'JetBrains Mono', monospace !important; }
.header-title {
    font-family: 'Syne', sans-serif; font-weight: 800; font-size: 2rem;
    background: linear-gradient(135deg, #34d399, #38bdf8, #818cf8);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text;
}
div[data-testid="metric-container"] {
    background: linear-gradient(135deg, #111827, #1f2937);
    border: 1px solid #374151; border-radius: 12px; padding: 16px;
}
.analysis-card {
    background: linear-gradient(135deg, #0f172a, #1e1b4b);
    border: 1px solid #4f46e5; border-radius: 12px; padding: 20px; margin: 8px 0;
    box-shadow: 0 0 20px rgba(79,70,229,0.15);
}
.issue-critical { background: linear-gradient(135deg,#450a0a,#7f1d1d); border-left:4px solid #ef4444; border-radius:8px; padding:14px 18px; margin:6px 0; }
.issue-warning  { background: linear-gradient(135deg,#422006,#78350f); border-left:4px solid #f59e0b; border-radius:8px; padding:14px 18px; margin:6px 0; }
.issue-info     { background: linear-gradient(135deg,#052e16,#14532d); border-left:4px solid #22c55e; border-radius:8px; padding:14px 18px; margin:6px 0; }
.score-ring { text-align:center; padding:20px; }
.score-num { font-size:3.5rem; font-weight:800; font-family:'JetBrains Mono',monospace; }
.tag { display:inline-block; padding:2px 10px; border-radius:20px; font-size:11px; font-weight:700; font-family:'JetBrains Mono',monospace; margin:2px; }
.tag-red   { background:#450a0a; color:#fca5a5; }
.tag-amber { background:#422006; color:#fcd34d; }
.tag-green { background:#052e16; color:#86efac; }
.stButton > button { font-family:'Syne',sans-serif; font-weight:700; border-radius:8px; transition:all 0.2s; }
.stButton > button:hover { transform:translateY(-1px); box-shadow:0 4px 12px rgba(99,102,241,0.3); }
section[data-testid="stSidebar"] { background:#0f172a; border-right:1px solid #1e293b; }
</style>
""", unsafe_allow_html=True)

# ── Constants ─────────────────────────────────────────────────────────────────
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
DB_FILE  = "querysense.db"

# ── Session state ─────────────────────────────────────────────────────────────
for k, v in [("groq_key",""), ("history",[]), ("last_analysis",None)]:
    if k not in st.session_state:
        st.session_state[k] = os.environ.get("GROQ_API_KEY","") if k=="groq_key" else v

# ── DB setup ──────────────────────────────────────────────────────────────────
def init_db():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("""CREATE TABLE IF NOT EXISTS query_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT, original_query TEXT, optimized_query TEXT,
        performance_score INTEGER, issues_found INTEGER,
        estimated_speedup TEXT, analysis_json TEXT
    )""")
    conn.commit(); conn.close()

init_db()

def save_to_db(original, optimized, score, issues, speedup, analysis_json):
    conn = sqlite3.connect(DB_FILE)
    conn.execute("""INSERT INTO query_history
        (timestamp,original_query,optimized_query,performance_score,issues_found,estimated_speedup,analysis_json)
        VALUES (?,?,?,?,?,?,?)""",
        (datetime.utcnow().isoformat(), original, optimized, score, issues, speedup, json.dumps(analysis_json)))
    conn.commit(); conn.close()

def load_history(limit=10):
    if not Path(DB_FILE).exists(): return []
    conn = sqlite3.connect(DB_FILE)
    rows = conn.execute(
        "SELECT id,timestamp,original_query,performance_score,issues_found,estimated_speedup FROM query_history ORDER BY id DESC LIMIT ?",
        (limit,)).fetchall()
    conn.close()
    return rows

# ── Sample queries ─────────────────────────────────────────────────────────────
SAMPLES = {
    "N+1 select problem": """SELECT * FROM orders o
WHERE o.user_id IN (
    SELECT id FROM users WHERE created_at > '2024-01-01'
)
AND o.status = 'pending'
ORDER BY o.created_at DESC;""",

    "Missing index on JOIN": """SELECT u.name, u.email, COUNT(o.id) as order_count,
       SUM(o.total_amount) as total_spent
FROM users u
LEFT JOIN orders o ON u.id = o.user_id
LEFT JOIN order_items oi ON o.id = oi.order_id
LEFT JOIN products p ON oi.product_id = p.id
WHERE u.country = 'IN' AND p.category = 'electronics'
GROUP BY u.id, u.name, u.email
ORDER BY total_spent DESC
LIMIT 50;""",

    "SELECT * with no LIMIT": """SELECT * FROM logs
WHERE created_at BETWEEN '2024-01-01' AND '2024-12-31'
AND error_level = 'ERROR'
AND service_name LIKE '%api%';""",

    "Slow aggregation": """SELECT DATE(created_at) as day,
       COUNT(*) as total_requests,
       AVG(response_time_ms) as avg_latency,
       MAX(response_time_ms) as max_latency,
       SUM(CASE WHEN status_code >= 500 THEN 1 ELSE 0 END) as errors
FROM api_logs
GROUP BY DATE(created_at)
ORDER BY day DESC;""",

    "Correlated subquery": """SELECT p.name, p.price,
    (SELECT AVG(price) FROM products WHERE category = p.category) as category_avg,
    (SELECT COUNT(*) FROM order_items WHERE product_id = p.id) as times_ordered
FROM products p
WHERE p.price > (SELECT AVG(price) FROM products WHERE category = p.category)
ORDER BY p.price DESC;"""
}

# ── AI Analysis ───────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """You are a world-class database performance engineer with 15+ years optimizing SQL across PostgreSQL, MySQL, and SQLite.
Analyze the given SQL query and respond ONLY with valid JSON (no markdown, no backticks) in this exact structure:
{
  "performance_score": 45,
  "grade": "D",
  "estimated_execution_ms": 2400,
  "optimized_execution_ms": 180,
  "speedup": "13x faster",
  "issues": [
    {
      "severity": "critical",
      "type": "N+1 Query Pattern",
      "description": "Correlated subquery executes once per row",
      "line_hint": "Line 3-5: WHERE EXISTS subquery",
      "impact": "Full table scan on every row — O(n²) complexity"
    }
  ],
  "optimized_query": "SELECT u.id, u.name...  -- full rewritten SQL here",
  "indexes_recommended": [
    "CREATE INDEX idx_orders_user_status ON orders(user_id, status);",
    "CREATE INDEX idx_orders_created ON orders(created_at DESC);"
  ],
  "explanation": "Plain English explanation of what was wrong and why the fix works",
  "prevention_tip": "One sentence on how to avoid this class of problem in future",
  "query_type": "SELECT with JOIN",
  "tables_detected": ["orders", "users"]
}

Performance score: 0-100 (100 = perfectly optimized). Grade: A(90+) B(75+) C(60+) D(40+) F(<40).
Be specific — name exact table/column. Include full rewritten SQL in optimized_query."""

def analyze_with_groq(query: str, schema_hint: str, api_key: str) -> dict:
    if not api_key or not api_key.startswith("gsk_"):
        return mock_analysis(query)
    user_msg = f"SQL Query to analyze:\n```sql\n{query}\n```"
    if schema_hint.strip():
        user_msg += f"\n\nSchema context provided by user:\n{schema_hint}"
    try:
        resp = requests.post(GROQ_URL,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": "llama3-70b-8192", "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": user_msg}
            ], "temperature": 0.2, "max_tokens": 1500},
            timeout=20)
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"].strip()
        content = re.sub(r"^```(?:json)?|```$", "", content, flags=re.MULTILINE).strip()
        return json.loads(content)
    except Exception as e:
        result = mock_analysis(query)
        result["_note"] = f"Demo mode (Groq error: {str(e)[:60]})"
        return result

def mock_analysis(query: str) -> dict:
    q = query.lower()
    issues = []
    score = 80

    if "select *" in q:
        issues.append({"severity":"critical","type":"SELECT * usage","description":"Fetching all columns wastes I/O and memory","line_hint":"Line 1: SELECT *","impact":"3-10x more data transferred than needed"})
        score -= 20
    if "like '%api%" in q or re.search(r"like '%\w+%'", q):
        issues.append({"severity":"critical","type":"Leading wildcard LIKE","description":"LIKE with leading % forces full table scan — index cannot be used","line_hint":"LIKE '%...%' pattern","impact":"O(n) scan on every query — degrades linearly with table size"})
        score -= 25
    if q.count("select") > 1 and "where" in q:
        issues.append({"severity":"critical","type":"Correlated subquery","description":"Subquery re-executes for every row in outer query","line_hint":"Nested SELECT in WHERE clause","impact":"O(n²) complexity — 1M rows = 1 trillion operations"})
        score -= 30
    if "join" in q and "index" not in q:
        issues.append({"severity":"warning","type":"JOIN without index hint","description":"JOIN columns likely missing composite index","line_hint":"ON clause columns","impact":"Hash join fallback — 5-20x slower than index nested loop"})
        score -= 10
    if "order by" in q and "limit" not in q:
        issues.append({"severity":"warning","type":"Unbounded ORDER BY","description":"Sorting entire result set with no LIMIT","line_hint":"ORDER BY clause","impact":"Full result materialized in memory before returning"})
        score -= 5
    if not issues:
        issues.append({"severity":"info","type":"Generally well-formed","description":"No major anti-patterns detected","line_hint":"N/A","impact":"Minor tuning may still help"})
        score = 85

    score = max(20, min(98, score))
    grade = "A" if score>=90 else "B" if score>=75 else "C" if score>=60 else "D" if score>=40 else "F"
    orig_ms = random.randint(800, 4000)
    opt_ms  = max(30, int(orig_ms / random.uniform(4, 15)))
    speedup = f"{round(orig_ms/opt_ms)}x faster"

    optimized = re.sub(r'SELECT \*', 'SELECT id, name, email, created_at', query, flags=re.IGNORECASE)
    optimized = re.sub(r"LIKE '%(\w+)%'", r"= '\1'", optimized, flags=re.IGNORECASE)

    tables = list(set(re.findall(r'FROM\s+(\w+)|JOIN\s+(\w+)', query, re.IGNORECASE)))
    tables_flat = [t for pair in tables for t in pair if t]

    indexes = [f"CREATE INDEX idx_{t}_{c} ON {t}({c});"
               for t, c in zip(tables_flat[:2], ["created_at", "user_id", "status"][:len(tables_flat)])]

    return {
        "performance_score": score,
        "grade": grade,
        "estimated_execution_ms": orig_ms,
        "optimized_execution_ms": opt_ms,
        "speedup": speedup,
        "issues": issues,
        "optimized_query": optimized,
        "indexes_recommended": indexes or ["CREATE INDEX idx_created_at ON your_table(created_at DESC);"],
        "explanation": f"Found {len(issues)} issue(s). The most impactful fix is addressing the {issues[0]['type'].lower()}. "
                       f"The optimized query reduces execution from ~{orig_ms}ms to ~{opt_ms}ms ({speedup}) by eliminating unnecessary scans.",
        "prevention_tip": "Use EXPLAIN ANALYZE before deploying any query that touches tables with >10k rows.",
        "query_type": "SELECT",
        "tables_detected": tables_flat or ["unknown"],
        "_note": "Demo mode — add GROQ_API_KEY in sidebar for live AI analysis"
    }

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚡ QuerySense")
    st.markdown("*AI Database Query Optimizer*")
    st.divider()

    key_input = st.text_input("🔑 Groq API Key", value=st.session_state.groq_key,
                               type="password", placeholder="gsk_...")
    if key_input: st.session_state.groq_key = key_input
    if st.session_state.groq_key.startswith("gsk_"):
        st.success("✅ Groq key active")

    st.divider()
    st.markdown("### 📚 Sample queries")
    st.caption("Click to load a real anti-pattern")
    for name in SAMPLES:
        if st.button(name, use_container_width=True, key=f"sample_{name}"):
            st.session_state["loaded_query"] = SAMPLES[name]

    st.divider()
    st.markdown("### 🗄️ Schema hint (optional)")
    schema_hint = st.text_area("Paste CREATE TABLE statements",
        placeholder="CREATE TABLE orders (\n  id INT PRIMARY KEY,\n  user_id INT,\n  ...\n)",
        height=140)

    st.divider()
    st.markdown("### 📊 Session stats")
    hist = load_history(100)
    if hist:
        scores = [r[3] for r in hist]
        st.metric("Queries analyzed", len(hist))
        st.metric("Avg score before fix", f"{sum(scores)//len(scores)}/100")
        worst = min(hist, key=lambda r: r[3])
        st.caption(f"Worst query: score {worst[3]}/100")
    else:
        st.caption("No queries analyzed yet")

# ── Main ──────────────────────────────────────────────────────────────────────
st.markdown('<p class="header-title">⚡ QuerySense</p>', unsafe_allow_html=True)
st.markdown("**AI-powered SQL query analyzer — detects bottlenecks, rewrites queries, predicts performance impact**")
st.divider()

# Load sample if clicked
default_query = st.session_state.get("loaded_query", "")

tabs = st.tabs(["🔍 Analyze Query", "📜 History", "📖 SQL Anti-patterns Guide"])

# ── Tab 1: Analyze ─────────────────────────────────────────────────────────────
with tabs[0]:
    col_input, col_result = st.columns([1, 1], gap="large")

    with col_input:
        st.markdown("### Paste your SQL query")
        query = st.text_area("SQL Query", value=default_query, height=280,
                             placeholder="SELECT * FROM orders WHERE...",
                             label_visibility="collapsed")

        run_col, clear_col = st.columns([2,1])
        with run_col:
            analyze_btn = st.button("⚡ Analyze & Optimize", use_container_width=True, type="primary")
        with clear_col:
            if st.button("Clear", use_container_width=True):
                st.session_state["loaded_query"] = ""
                st.rerun()

        if query.strip():
            lines = query.strip().split('\n')
            tables = re.findall(r'(?:FROM|JOIN)\s+(\w+)', query, re.IGNORECASE)
            joins  = len(re.findall(r'\bJOIN\b', query, re.IGNORECASE))
            subs   = len(re.findall(r'\bSELECT\b', query, re.IGNORECASE)) - 1

            st.markdown("#### Quick stats")
            c1, c2, c3 = st.columns(3)
            c1.metric("Lines", len(lines))
            c2.metric("Tables", len(set(tables)))
            c3.metric("JOINs", joins)
            c1.metric("Subqueries", subs)
            c2.metric("Has LIMIT", "Yes" if "limit" in query.lower() else "No")
            c3.metric("Has index hint", "Yes" if "index" in query.lower() else "No")

    with col_result:
        if analyze_btn and query.strip():
            with st.spinner("🤖 AI is analyzing your query..."):
                result = analyze_with_groq(query, schema_hint, st.session_state.groq_key)
                st.session_state.last_analysis = result
                save_to_db(query,
                           result.get("optimized_query",""),
                           result.get("performance_score",0),
                           len(result.get("issues",[])),
                           result.get("speedup",""),
                           result)

        result = st.session_state.last_analysis
        if result:
            if result.get("_note"):
                st.caption(f"ℹ️ {result['_note']}")

            score = result.get("performance_score", 0)
            grade = result.get("grade", "?")
            score_color = "#22c55e" if score>=75 else "#f59e0b" if score>=50 else "#ef4444"

            st.markdown(f"""<div class="score-ring">
                <div class="score-num" style="color:{score_color}">{score}<span style="font-size:1.2rem;color:#64748b">/100</span></div>
                <div style="font-size:1.5rem;font-weight:800;color:{score_color}">Grade {grade}</div>
                <div style="color:#94a3b8;font-size:0.9rem;margin-top:4px">Performance score</div>
            </div>""", unsafe_allow_html=True)

            m1, m2, m3 = st.columns(3)
            m1.metric("Before", f"{result.get('estimated_execution_ms',0)}ms")
            m2.metric("After",  f"{result.get('optimized_execution_ms',0)}ms")
            m3.metric("Speedup", result.get("speedup",""))

            st.markdown("#### Issues detected")
            for issue in result.get("issues", []):
                sev = issue.get("severity","info")
                css = "issue-critical" if sev=="critical" else "issue-warning" if sev=="warning" else "issue-info"
                icon = "🔴" if sev=="critical" else "🟡" if sev=="warning" else "🟢"
                st.markdown(f"""<div class="{css}">
                    {icon} <strong>{issue.get('type','Unknown')}</strong><br>
                    <span style="color:#cbd5e1;font-size:0.88rem">{issue.get('description','')}</span><br>
                    <code style="font-size:0.8rem;color:#94a3b8">{issue.get('line_hint','')}</code><br>
                    <span style="color:#f59e0b;font-size:0.85rem">Impact: {issue.get('impact','')}</span>
                </div>""", unsafe_allow_html=True)

            st.markdown("#### AI explanation")
            st.info(result.get("explanation",""))
            st.caption(f"💡 Prevention: {result.get('prevention_tip','')}")
        else:
            st.markdown("""
            <div style="text-align:center;padding:60px 20px;color:#475569;">
                <div style="font-size:3rem">⚡</div>
                <div style="font-size:1.1rem;font-weight:600;margin-top:12px">Paste a SQL query and click Analyze</div>
                <div style="font-size:0.9rem;margin-top:8px">Or pick a sample from the sidebar to see it in action</div>
            </div>""", unsafe_allow_html=True)

    # Optimized query + indexes (full width below)
    if st.session_state.last_analysis:
        result = st.session_state.last_analysis
        st.divider()
        opt_col, idx_col = st.columns([3, 2], gap="large")

        with opt_col:
            st.markdown("### ✅ Optimized query")
            st.code(result.get("optimized_query","-- No rewrite needed"), language="sql")

        with idx_col:
            st.markdown("### 🗂️ Recommended indexes")
            for idx in result.get("indexes_recommended", []):
                st.code(idx, language="sql")
            st.markdown("### 📋 Tables detected")
            for t in result.get("tables_detected", []):
                st.markdown(f"`{t}`")

# ── Tab 2: History ─────────────────────────────────────────────────────────────
with tabs[1]:
    st.markdown("### Query analysis history")
    hist = load_history(20)
    if not hist:
        st.info("No queries analyzed yet. Paste a query in the Analyze tab to get started.")
    else:
        for row in hist:
            rid, ts, orig_q, pscore, n_issues, speedup = row
            ts_fmt = ts[11:19] if ts else ""
            score_col = "🟢" if pscore>=75 else "🟡" if pscore>=50 else "🔴"
            with st.expander(f"{score_col} Score {pscore}/100 — {n_issues} issues — {speedup} speedup @ {ts_fmt}"):
                st.code(orig_q, language="sql")
                st.caption(f"Estimated speedup: {speedup} | Issues found: {n_issues}")

        if st.button("🗑 Clear history"):
            conn = sqlite3.connect(DB_FILE)
            conn.execute("DELETE FROM query_history")
            conn.commit(); conn.close()
            st.success("History cleared")
            st.rerun()

# ── Tab 3: Guide ──────────────────────────────────────────────────────────────
with tabs[2]:
    st.markdown("### Top SQL anti-patterns (with fixes)")

    patterns = [
        ("🔴 SELECT *", "Fetches all columns — wastes I/O",
         "SELECT * FROM users", "SELECT id, name, email FROM users"),
        ("🔴 Correlated subquery", "Re-executes for every row — O(n²)",
         "SELECT * FROM p WHERE price > (SELECT AVG(price) FROM p WHERE cat=p.cat)",
         "SELECT p.* FROM p JOIN (SELECT cat,AVG(price) avg FROM p GROUP BY cat) a ON p.cat=a.cat WHERE p.price>a.avg"),
        ("🔴 Leading wildcard LIKE", "Can't use index — full scan",
         "WHERE name LIKE '%john%'", "WHERE name LIKE 'john%'  -- or use full-text search"),
        ("🟡 Missing JOIN index", "Hash join instead of index nested loop",
         "JOIN orders ON users.id = orders.user_id  -- no index on user_id",
         "CREATE INDEX idx_orders_user_id ON orders(user_id);\nJOIN orders ON users.id = orders.user_id"),
        ("🟡 Unbounded ORDER BY", "Sorts entire table in memory",
         "SELECT * FROM logs ORDER BY created_at DESC",
         "SELECT * FROM logs ORDER BY created_at DESC LIMIT 100"),
        ("🟢 Use EXPLAIN ANALYZE", "Profile before you optimize",
         "SELECT ... FROM ...  -- guessing performance",
         "EXPLAIN ANALYZE SELECT ... FROM ...  -- see actual execution plan"),
    ]

    for title, desc, bad, good in patterns:
        with st.expander(f"{title} — {desc}"):
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**❌ Slow version**")
                st.code(bad, language="sql")
            with c2:
                st.markdown("**✅ Fast version**")
                st.code(good, language="sql")

# ── Footer ─────────────────────────────────────────────────────────────────────
st.divider()
st.markdown(
    "<div style='text-align:center;color:#475569;font-size:0.8rem'>"
    "⚡ <strong>QuerySense</strong> — AI Database Query Optimizer | Powered by Groq LLaMA 3 70B"
    "</div>", unsafe_allow_html=True)
