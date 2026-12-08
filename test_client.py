"""Automated end-to-end test client for BizData MCP Server."""
import json
import os
import subprocess
import sys

SERVER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bizdata_mcp_server.py")

REQUESTS = [
    {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
    {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
    {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "sales_summary", "arguments": {}}},
    {
        "jsonrpc": "2.0",
        "id": 4,
        "method": "tools/call",
        "params": {"name": "run_readonly_sql", "arguments": {"sql": "DROP TABLE orders"}},
    },
]


def main():
    payload = "\n".join(json.dumps(m) for m in REQUESTS) + "\n"
    proc = subprocess.run([sys.executable, SERVER], input=payload, capture_output=True, text=True, check=True)
    responses = [json.loads(line) for line in proc.stdout.strip().splitlines()]
    assert len(responses) == 4, f"Expected 4 responses, got {len(responses)}"
    assert responses[0]["result"]["serverInfo"]["name"] == "bizdata-mcp-server"
    assert len(responses[1]["result"]["tools"]) == 4
    assert "total_revenue_usd" in responses[2]["result"]["content"][0]["text"]
    assert responses[3]["result"].get("isError") is True
    print("ALL 4 MCP PROTOCOL & SECURITY TESTS PASSED!")
    for r in responses:
        print(f"  [id={r['id']}] OK")


if __name__ == "__main__":
    main()
