"""Web UI for Recall Copilot. Run: .venv/bin/uvicorn agent.server:app --port 8100"""
import json
import traceback
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel

from agent.copilot import Copilot

app = FastAPI()
bot = Copilot()  # ponytail: one shared conversation, single-operator demo


class Ask(BaseModel):
    question: str | None = None
    approve: bool | None = None


def stream(gen):
    async def body():
        try:
            async for ev in gen:
                yield json.dumps(ev) + "\n"
        except Exception as e:
            traceback.print_exception(e)
            while isinstance(e, ExceptionGroup) and len(e.exceptions) == 1:
                e = e.exceptions[0]
            yield json.dumps({"type": "error", "text": f"{type(e).__name__}: {e}"}) + "\n"
    return StreamingResponse(body(), media_type="application/x-ndjson")


@app.get("/")
def index():
    return FileResponse(Path(__file__).with_name("index.html"))


@app.post("/ask")
def ask(body: Ask):
    if body.question is not None:
        return stream(bot.run(question=body.question))
    return stream(bot.run(approve=bool(body.approve)))


@app.post("/reset")
def reset():
    bot.reset()
    return {"ok": True}


@app.get("/tools")
async def tools():
    return await bot.list_tools()
