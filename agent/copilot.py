"""Recall Copilot: one Claude agent over two Synapse-generated MCP servers.

Servers come from mcp.json (the mcpServers snippet Synapse prints after each
build). Servers are reconnected for every question, so a `synapse build
--discover` rebuild is picked up on the next question without restarting.
"""
import json
import os
import re
from contextlib import AsyncExitStack
from pathlib import Path

from anthropic import AsyncAnthropic
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent.parent
MODEL = os.getenv("COPILOT_MODEL", "claude-sonnet-5-5")
WRITE_HINT = re.compile(r"(changes data|^post_|create|log_|quarantine|update|delete)", re.I)

SYSTEM = """You are Recall Copilot for a clinic and its pharmacy. You answer by calling tools on two separate systems:
- pharmacy__* tools: drug stock, lots, recalls, dispense records (who received which lot).
- clinic__* tools: patients, phone numbers, appointments, outreach log (who was already contacted).
Both systems identify patients by the same MRN. Join across them on MRN; never guess data a tool can return.
Answer with a short, scannable result: a table or list per patient with the facts from each system, then one recommended next action.
Tools that change data (quarantine, logging outreach) are gated: the app pauses and shows the operator an approval dialog before they run.
So when the operator asks for a change, call the write tool directly instead of asking permission in prose. Never call a write tool the operator did not ask for; suggest it instead."""


def load_env():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def server_configs():
    return json.loads((ROOT / "mcp.json").read_text())["mcpServers"]


class Copilot:
    def __init__(self):
        load_env()
        self.client = AsyncAnthropic()
        self.messages = []
        self.pending = None  # (tool_use blocks awaiting approval)

    def reset(self):
        self.messages, self.pending = [], None

    async def _connect(self, stack):
        routes, tools = {}, []
        for name, cfg in server_configs().items():
            params = StdioServerParameters(
                command=cfg["command"], args=cfg.get("args", []),
                env={**os.environ, **cfg.get("env", {})}, cwd=cfg.get("cwd", str(ROOT)),
            )
            r, w = await stack.enter_async_context(stdio_client(params))
            s = await stack.enter_async_context(ClientSession(r, w))
            await s.initialize()
            for t in (await s.list_tools()).tools:
                full = f"{name}__{t.name}"[:64]
                routes[full] = (s, t.name, name)
                tools.append({"name": full, "description": t.description or "", "input_schema": t.inputSchema})
        return routes, tools

    async def list_tools(self):
        async with AsyncExitStack() as stack:
            _, tools = await self._connect(stack)
            return [{"name": t["name"], "write": self.is_write(t), "description": t["description"]} for t in tools]

    @staticmethod
    def is_write(tool):
        return bool(WRITE_HINT.search(tool["name"].split("__", 1)[1]) or WRITE_HINT.search(tool["description"]))

    async def run(self, question=None, approve=None):
        """Async generator of UI events. Pass question to ask, or approve=True/False to resolve a pending write."""
        async with AsyncExitStack() as stack:
            routes, tools = await self._connect(stack)
            yield {"type": "tools", "tools": [{"name": t["name"], "write": self.is_write(t)} for t in tools]}
            writes = {t["name"] for t in tools if self.is_write(t)}

            if question is not None:
                self.pending = None
                # Signed thinking blocks are bound to the tool list they were made with. A rebuild
                # changes that list, so drop thinking from finished turns (the API allows omitting it).
                for m in self.messages:
                    if m["role"] == "assistant" and isinstance(m["content"], list):
                        m["content"] = [b for b in m["content"] if b.get("type") not in ("thinking", "redacted_thinking")] or [{"type": "text", "text": "(no text)"}]
                self.messages.append({"role": "user", "content": question})
            elif not self.pending:
                yield {"type": "text", "text": "Nothing is waiting for approval."}
                yield {"type": "done"}
                return
            else:
                results = []
                for b in self.pending:
                    if approve:
                        async for ev in self._call(routes, b, results):
                            yield ev
                    else:
                        results.append({"type": "tool_result", "tool_use_id": b["id"], "content": "Operator declined this action. Do not retry it.", "is_error": True})
                        yield {"type": "declined", "name": b["name"]}
                self.messages.append({"role": "user", "content": results})
                self.pending = None

            for _ in range(15):
                resp = await self.client.messages.create(
                    model=MODEL, max_tokens=2000, system=SYSTEM, tools=tools, messages=self.messages)
                content = [b.model_dump(exclude_none=True) for b in resp.content]
                self.messages.append({"role": "assistant", "content": content})
                for b in content:
                    if b["type"] == "text" and b["text"].strip():
                        yield {"type": "text", "text": b["text"]}
                uses = [b for b in content if b["type"] == "tool_use"]
                if not uses:
                    yield {"type": "done"}
                    return
                if any(u["name"] in writes for u in uses):
                    # ponytail: holds the whole tool batch for approval, even reads batched with a write.
                    self.pending = uses
                    yield {"type": "confirm", "calls": [{"name": u["name"], "input": u["input"]} for u in uses if u["name"] in writes]}
                    return
                results = []
                for u in uses:
                    async for ev in self._call(routes, u, results):
                        yield ev
                self.messages.append({"role": "user", "content": results})
            yield {"type": "text", "text": "Stopped after 15 steps."}
            yield {"type": "done"}

    async def _call(self, routes, use, results):
        if use["name"] not in routes:
            results.append({"type": "tool_result", "tool_use_id": use["id"], "content": "unknown tool", "is_error": True})
            return
        session, tool, system = routes[use["name"]]
        yield {"type": "call", "system": system, "name": tool, "input": use["input"]}
        try:
            r = await session.call_tool(tool, use["input"])
            text = "\n".join(c.text for c in r.content if getattr(c, "type", "") == "text")
            err = bool(r.isError)
        except Exception as e:  # tool transport failure: let the model see it
            text, err = f"{type(e).__name__}: {e}", True
        yield {"type": "result", "system": system, "name": tool, "ok": not err, "preview": text[:400]}
        results.append({"type": "tool_result", "tool_use_id": use["id"], "content": text or "(empty)", "is_error": err})
