# BizData MCP Server — Safe Read-Only SQL Analytics for Claude & Cursor

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![MCP Protocol](https://img.shields.io/badge/MCP-2024--11--05-green.svg)](https://modelcontextprotocol.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A zero-dependency, production-structured **Model Context Protocol (MCP)** server written in Python that connects SQLite/business databases to **Claude Desktop**, **Cursor**, and other MCP-compatible AI agents—with a built-in read-only SQL security firewall.

> **Need a custom MCP server for PostgreSQL, MySQL, HubSpot, Shopify, or internal REST APIs?** Feel free to reach out for custom enterprise integration.

## Features
- **Zero External Dependencies**: Pure Python 3.10+ standard library (`stdio` JSON-RPC 2.0). Runs out of the box in seconds.
- **Strict Read-Only SQL Guard**:
  - Opens SQLite in URI read-only mode (`?mode=ro`)
  - Blocks all DDL/DML and dangerous keywords (`DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `ATTACH`, `PRAGMA`, `VACUUM`)
  - Prevents multi-statement injection (`;`) and enforces a hard 100-row output cap
- **4 Ready-to-Use Tools**:
  1. `list_tables` — Discover available tables
  2. `describe_table` — Inspect table schema safely
  3. `run_readonly_sql` — Execute validated `SELECT` queries
  4. `sales_summary` — Instant regional revenue & order KPI breakdown

## Quick Start & Self-Test
```bash
git clone https://github.com/qcllskz/bizdata-mcp-server.git
cd bizdata-mcp-server
python test_client.py
```

Expected output verifies `initialize`, `tools/list`, live `sales_summary` aggregation, and blocked `DROP TABLE` injection.

## Connect to Claude Desktop
Add this entry to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "bizdata": {
      "command": "python",
      "args": ["/absolute/path/to/bizdata_mcp_server.py"],
      "env": {
        "BIZDATA_DB_PATH": "/absolute/path/to/your_business.db"
      }
    }
  }
}
```

## Architecture
```text
Claude Desktop / Cursor  <-- stdio JSON-RPC 2.0 -->  bizdata_mcp_server.py
                                                           │
                                                 [Read-Only SQL Guard]
                                                           │
                                                  SQLite (?mode=ro)
```

## License
MIT License.
