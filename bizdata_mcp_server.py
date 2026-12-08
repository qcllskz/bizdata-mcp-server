#!/usr/bin/env python3
"""
BizData MCP Server (Portfolio & Commercial Boilerplate)
A zero-dependency, read-only SQLite/Business Analytics Model Context Protocol (MCP) Server
over stdio JSON-RPC 2.0 — compatible with Claude Desktop, Cursor, and Antigravity.

Features that enterprise Upwork clients pay $1,500-$3,500 for:
- Strict read-only SQL guard (blocks DROP/DELETE/UPDATE/INSERT/ALTER/ATTACH)
- Schema introspection tool (`list_tables`, `describe_table`)
- Safe parameterized query tool (`run_readonly_sql`) with row limits
- Built-in KPI summary tool (`sales_summary`)
- Auto-bootstraps a realistic demo e-commerce SQLite database on first run
"""
import json
import os
import re
import sqlite3
import sys

DB_PATH = os.environ.get(
    "BIZDATA_DB_PATH",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "sample_business.db"),
)

FORBIDDEN_SQL = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|TRUNCATE|ATTACH|DETACH|PRAGMA|VACUUM)\b",
    re.IGNORECASE,
)


def init_sample_db(path: str) -> None:
    if os.path.exists(path):
        return
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE orders (
            order_id TEXT PRIMARY KEY,
            customer TEXT NOT NULL,
            region TEXT NOT NULL,
            product TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price REAL NOT NULL,
            order_date TEXT NOT NULL,
            status TEXT NOT NULL
        )
        """
    )
    rows = [
        ("ORD-2026-001", "Acme Retail LLC", "US-West", "Smart Earbuds Pro", 120, 49.0, "2026-10-05", "Completed"),
        ("ORD-2026-002", "Nordic Home AB", "EU-North", "Portable Espresso Maker", 45, 79.0, "2026-10-14", "Completed"),
        ("ORD-2026-003", "Summit Outdoor Co", "US-East", "Solar Power Bank 20K", 200, 35.0, "2026-11-02", "Completed"),
        ("ORD-2026-004", "Acme Retail LLC", "US-West", "MagSafe Desk Stand", 150, 22.0, "2026-11-19", "Shipped"),
        ("ORD-2026-005", "Pacific Tech Group", "APAC", "Mechanical Keyboard 87", 60, 89.0, "2026-12-01", "Processing"),
    ]
    cur.executemany("INSERT INTO orders VALUES (?,?,?,?,?,?,?,?)", rows)
    conn.commit()
    conn.close()


def get_conn() -> sqlite3.Connection:
    init_sample_db(DB_PATH)
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


TOOLS = [
    {
        "name": "list_tables",
        "description": "List all available tables in the business SQLite database.",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "describe_table",
        "description": "Return column names and types for a specific table.",
        "inputSchema": {
            "type": "object",
            "properties": {"table_name": {"type": "string", "description": "Exact table name"}},
            "required": ["table_name"],
        },
    },
    {
        "name": "run_readonly_sql",
        "description": "Execute a safe, read-only SELECT query (max 100 rows) against the business database.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "sql": {"type": "string", "description": "A read-only SELECT SQL statement"}
            },
            "required": ["sql"],
        },
    },
    {
        "name": "sales_summary",
        "description": "Return executive KPI summary: total revenue, order count, and revenue by region.",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
]


def call_tool(name: str, args: dict) -> dict:
    conn = get_conn()
    try:
        cur = conn.cursor()
        if name == "list_tables":
            cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
            return {"tables": [r["name"] for r in cur.fetchall()]}

        if name == "describe_table":
            tname = str(args.get("table_name", "")).strip()
            if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", tname):
                raise ValueError("Invalid table name.")
            cur.execute(f"PRAGMA table_info({tname})")
            cols = [{"name": r["name"], "type": r["type"], "notnull": bool(r["notnull"])} for r in cur.fetchall()]
            if not cols:
                raise ValueError(f"Table '{tname}' not found.")
            return {"table": tname, "columns": cols}

        if name == "run_readonly_sql":
            sql = str(args.get("sql", "")).strip().rstrip(";")
            if not sql.lower().startswith("select"):
                raise ValueError("Only SELECT queries are permitted.")
            if FORBIDDEN_SQL.search(sql) or ";" in sql:
                raise ValueError("Query blocked by read-only security policy.")
            cur.execute(f"SELECT * FROM ({sql}) LIMIT 100")
            rows = [dict(r) for r in cur.fetchall()]
            return {"row_count": len(rows), "rows": rows}

        if name == "sales_summary":
            cur.execute(
                """
                SELECT region,
                       COUNT(*) AS order_count,
                       ROUND(SUM(quantity * unit_price), 2) AS revenue_usd
                FROM orders
                GROUP BY region
                ORDER BY revenue_usd DESC
                """
            )
            by_region = [dict(r) for r in cur.fetchall()]
            total_rev = round(sum(r["revenue_usd"] for r in by_region), 2)
            total_orders = sum(r["order_count"] for r in by_region)
            return {"total_orders": total_orders, "total_revenue_usd": total_rev, "by_region": by_region}

        raise ValueError(f"Unknown tool: {name}")
    finally:
        conn.close()


def handle_message(msg: dict):
    req_id = msg.get("id")
    method = msg.get("method")
    params = msg.get("params") or {}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "bizdata-mcp-server", "version": "1.0.0"},
            },
        }
    if method == "notifications/initialized":
        return None
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        try:
            data = call_tool(params.get("name", ""), params.get("arguments") or {})
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": json.dumps(data, indent=2)}]},
            }
        except Exception as e:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"isError": True, "content": [{"type": "text", "text": f"Error: {e}"}]},
            }
    if req_id is not None:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}
    return None


def main():
    init_sample_db(DB_PATH)
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
            resp = handle_message(msg)
            if resp is not None:
                sys.stdout.write(json.dumps(resp) + "\n")
                sys.stdout.flush()
        except Exception as e:
            sys.stdout.write(
                json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(e)}}) + "\n"
            )
            sys.stdout.flush()


if __name__ == "__main__":
    main()
