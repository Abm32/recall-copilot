"""Cross-system correctness check for Recall Copilot.

Ground truth is computed straight from the two services' HTTP APIs (not from the
agent), then each demo question is put to the agent and its answer is checked:
every expected patient named, both systems actually called, no write tool used.

Run with both services up:  .venv/bin/python eval.py
"""
import asyncio
import json
import urllib.request
from datetime import date, timedelta

from agent.copilot import Copilot

RX, CL = "http://localhost:8101", "http://localhost:8102"
get = lambda url: json.load(urllib.request.urlopen(url))


def truth():
    patients = {p["mrn"]: p["name"] for p in get(f"{CL}/patients")}
    week = {a["mrn"] for a in get(f"{CL}/appointments/upcoming/7")}
    recipients = set()
    for r in get(f"{RX}/recalls"):
        recipients |= {x["mrn"] for x in get(f"{RX}/lots/{r['lot_id']}/dispenses")}
    low = {d["sku"] for d in get(f"{RX}/drugs/low-stock")}
    low_week = {m for m in week if any(x["sku"] in low for x in get(f"{RX}/patients/{m}/dispenses"))}
    jv = "MRN-1002"
    jv_lots = {x["lot_id"] for x in get(f"{RX}/patients/{jv}/dispenses")} & {r["lot_id"] for r in get(f"{RX}/recalls")}
    return [
        ("Which patients received a recalled lot, are any coming in this week, and who has not been contacted yet?",
         [patients[m] for m in recipients]),
        ("Joseph Varghese: what recalled drugs does he have, and when is his next visit?",
         sorted(jv_lots) + [a["date"] for a in get(f"{CL}/patients/{jv}")["appointments"]]),
        ("Which drugs are below reorder level, and which patients with appointments in the next 7 days take them?",
         [patients[m] for m in low_week]),
    ]


async def ask(q):
    bot, text, systems, writes = Copilot(), "", set(), []
    async for ev in bot.run(question=q):
        if ev["type"] == "text":
            text += ev["text"]
        elif ev["type"] == "call":
            systems.add(ev["system"])
        elif ev["type"] == "confirm":
            writes += ev["calls"]
    return text, systems, writes


async def main():
    cases = truth()
    failures = 0
    for q, expected in cases:
        text, systems, writes = await ask(q)
        missing = [e for e in expected if e not in text]
        ok = not missing and systems == {"pharmacy", "clinic"} and not writes
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {q[:70]}…")
        print(f"      systems={sorted(systems)} expected={expected} missing={missing} writes={len(writes)}")
    print(f"\n{len(cases) - failures}/{len(cases)} passed")
    raise SystemExit(failures)


if __name__ == "__main__":
    asyncio.run(main())
