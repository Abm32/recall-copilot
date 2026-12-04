# Demo script (about 3 minutes)

Before recording, restart `./run.sh` so the sample data is fresh, make sure `pharmacy/app.py` does **not** yet have `/replacement` (run `./rebuild.sh pharmacy` if it does), then open http://localhost:8100 and click **New session**.

1. **Problem (15 s).** "Lot ML-2207 of metformin was just recalled. The pharmacy system knows who got it. The clinic system knows who's coming in and who has been called. Nobody can see both."
2. **Synapse (20 s).** Show `pharmacy/app.py` and `clinic/app.py`, two separate FastAPI apps. Run `./rebuild.sh clinic` and show the generated tools. Point at the tool panel, where the tools are tagged by system and the 2 writes are marked.
3. **Cross-system question 1 (40 s).** Click the first chip. While the trace alternates between pharmacy and clinic, explain the join on MRN. The result: Lakshmi (heart failure, visit tomorrow) hasn't been contacted, and nobody has been told about RC-121.
4. **Cross-system question 2 (25 s).** "Which drugs are below reorder level, and which patients with appointments in the next 7 days take them?"
5. **Safety (25 s).** Type: "Quarantine lot ML-2207 and log that I phoned Lakshmi Pillai about RC-118." The approval card appears. Approve, then approve the second card.
6. **Live update (45 s).** `cat demo/live_update.py >> pharmacy/app.py`, then `./rebuild.sh pharmacy` (8 endpoints found; a yellow banner announces the rebuilt server and the new tool). Ask: "Can we replace the recalled metformin for the patients who got it?" `find_replacement_lot` shows up as **new** in the tool panel and gets called. The answer: 240 units to replace but only 140 on hand, which also connects to the low-stock answer.
7. **Close (10 s).** No rewrite of either app, two Synapse-generated servers, and one agent.

Reset afterwards: `git checkout pharmacy/app.py && ./rebuild.sh pharmacy`.
