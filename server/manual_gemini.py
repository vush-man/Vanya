"""Deliberate paid smoke test. Run with python -m server.manual_gemini."""
import asyncio
import json
import os
import sqlite3
from uuid import uuid4

from dotenv import load_dotenv
from server.app.core.registry import ROOT

async def main():
    load_dotenv(ROOT / ".env")
    if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
        raise SystemExit("Configure a server-side Gemini credential first.")
    os.environ["VANYA_LLM"] = "gemini"
    from server.app.main import adapters, meter, stages
    from server.app.session import serve
    db = ROOT / os.getenv("VANYA_METRICS_DB", ".local/metrics.sqlite3")
    prompts = iter(["I named my fictional houseplant Orbit. Say hi in two short bubbles.",
                    "What did I name the plant?"])
    session = uuid4().hex
    failed = False
    class Finished(Exception):
        pass
    async def receive():
        text = next(prompts, None)
        if text is None or failed:
            raise Finished
        return json.dumps({"text":text})
    async def send(event):
        nonlocal failed
        if event["type"] == "error":
            failed = True
            print(event["code"], event["message"])
        elif event["type"] == "turn_end":
            print(event["final_text"])
            with sqlite3.connect(db) as ledger:
                row = ledger.execute("SELECT model,input_tokens,output_tokens,cached_tokens,cost,status "
                    "FROM calls WHERE session=? AND model IS NOT NULL ORDER BY rowid DESC LIMIT 1", (session,)).fetchone()
                print("model / input / output incl. thinking / cached / USD / status", row)
    try:
        await serve(receive,send,adapters,meter,stages,session)
    except Finished:
        if failed:
            raise SystemExit(1)

if __name__ == "__main__":
    asyncio.run(main())
