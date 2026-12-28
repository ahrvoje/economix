"""US producer prices from the public MarketSince API. Key: series slug."""
import json

from ..periods import parse


def page(key):
    return f"https://marketsince.com/series/{key}/"


def fetch(keys, net):
    def series(k):
        params = {"name": "get_series", "arguments": {"series_id": k, "limit": 200}}
        query = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": params}
        body = net.get("https://marketsince.com/mcp", json=query, headers={"Accept": "application/json, text/event-stream"})
        data = json.loads(json.loads(body)["result"]["content"][0]["text"])
        if data["series_id"] != k.replace("-", "_") or data["frequency"] != "Monthly" or data["unit"] != "Index 1982=100":
            raise ValueError("unexpected producer price series")
        return [(parse(r["date"]), float(r["value"])) for r in data["observations"] if r["value"] is not None]
    return {k: series(k) for k in keys}
