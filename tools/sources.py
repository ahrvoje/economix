"""Export the dashboard's source register, one JSON record per element.

  py -m tools.sources [card_id] [--snapshot 2026-12-28T061004Z]
"""
import argparse
import json
import os
from pathlib import Path
import sys
import threading

from playwright.sync_api import sync_playwright

from collector.catalogue import load
from collector.sources import officialnews

ROOT = Path(__file__).resolve().parents[1]


def export(card_id, snapshot):
    series, forecasts, _ = load()
    publishers = {item[1] for item in officialnews.FEEDS + officialnews.PAGES}
    with sync_playwright() as play:
        browser = play.chromium.launch(channel="chrome", timeout=20000)
        p = browser.new_page()
        p.goto((ROOT / "index.html").as_uri(), timeout=30000)
        p.wait_for_function("economix.wall.latest()", timeout=35000)
        if snapshot and snapshot not in p.evaluate("economix.controller.names()"):
            raise SystemExit(f"Unknown snapshot {snapshot}")
        stamp = snapshot or p.evaluate("economix.wall.latest()")
        cards = p.evaluate("""() => economix.cards.map(({id, title, form, domain, years, map, view}) =>
            ({id, title, form, domain, years, map, view}))""")
        if card_id and not any(c["id"] == card_id for c in cards):
            raise SystemExit(f"Unknown card {card_id}")
        for card in cards:
            if card_id and card["id"] != card_id:
                continue
            rows = p.evaluate("""async ([id, stamp]) => economix.forms.references(
                economix.cards.find(c => c.id === id), await economix.controller.open(stamp))""", [card["id"], stamp])
            for entry in rows:
                if card["form"] == "news":
                    item = entry["item"]
                    item.setdefault("adapter", "officialnews" if item["source"] in publishers else item["source"])
                for src in entry.get("inputs", []):
                    if src["id"] in series:
                        src["catalogueRefs"] = series[src["id"]].refs
                for e in entry.get("estimates", []):
                    if e.get("ref") in forecasts:
                        e["catalogueRef"] = forecasts[e["ref"]].ref
                yield {"snapshot": stamp, "card": card, **entry}
        browser.close()


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("card_id", nargs="?")
    args.add_argument("--snapshot")
    opts = args.parse_args()
    limit = threading.Timer(180, lambda: os._exit(2))
    limit.daemon = True
    limit.start()
    sys.stdout.reconfigure(encoding="utf-8")
    for record in export(opts.card_id, opts.snapshot):
        print(json.dumps(record, ensure_ascii=False, separators=(",", ":")))
