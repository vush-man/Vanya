import json
import re
import tempfile
from pathlib import Path
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch
from server.app.adapters.llm.gemini import GeminiLLM
from server.app.core.metrics import Meter, BudgetExceeded
from server.app.core.registry import ROOT, PRICES, adapter
from server.app.orchestrator.conversation import Ports, Orchestrator
from server.app.stages.conversation import STAGES

class PhaseOne(IsolatedAsyncioTestCase):
    async def test_package(self):
        root = ROOT / "personas/vanya"
        persona = await adapter("persona","package").load(str(root))
        expected = re.findall(r'^\d+\. `\[(\w+)\]` "(.+)"$', (ROOT/"docs/spec.md").read_text(encoding="utf-8"), re.M)
        rows = [json.loads(line) for line in (root/"examples.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([(r["tag"],r["text"]) for r in rows], expected)
        self.assertEqual(len(rows), 12)
        self.assertTrue(set(r["tag"] for r in rows) <= set(persona["allowed_tags"]))
        for row in rows:
            self.assertIn(row["text"], persona["system_prompt"])

    async def test_persistent_reservation_and_settlement(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder)/"ledger.db"
            a, b = (adapter("metrics","fake",path=db) for _ in range(2))
            try:
                self.assertTrue(await a.reserve("a","local","today",.2,.3))
                self.assertFalse(await b.reserve("b","local","today",.2,.3))
                await a.settle("a", dict(user_id="local", session="s",day="today", port="llm",method="stream",
                    latency_ms=1, cost=.01,status="ok",usage=dict(input_tokens=1,output_tokens=2,audio_seconds=0)))
                self.assertTrue(await b.reserve("b","local","today",.2,.3))
                self.assertEqual(await b.totals("local","s","today"), [.01,.01])
            finally:
                a.db.close()
                b.db.close()

    async def test_refuses_before_paid_adapter_runs(self):
        sink = adapter("metrics","fake")
        target = GeminiLLM(client=object())
        stream = Meter(sink, PRICES, .01).wrap("llm",target,"s").stream(["hi"], {}, [])
        with self.assertRaises(BudgetExceeded):
            await anext(stream)
        self.assertEqual(sink.db.execute("SELECT status,cost FROM calls").fetchone(), ("blocked",0))

    async def test_paid_cached_and_thinking_usage(self):
        class Recorded(GeminiLLM):
            async def stream(self, messages, persona, memories):
                yield dict(text="Hi",input_tokens=120,output_tokens=32,cached_tokens=20)
        sink = adapter("metrics","fake")
        llm = Meter(sink,PRICES,.30).wrap("llm",Recorded(),"s")
        self.assertEqual(len([v async for v in llm.stream(["hi"],{},[])]), 1)
        row = sink.db.execute("SELECT model,input_tokens,output_tokens,cached_tokens,cost FROM calls").fetchone()
        self.assertEqual(row[:4], (Recorded.model,120,32,20))
        self.assertAlmostEqual(row[4], (100*.25+20*.025+32*1.5)/1e6)

    async def test_history_is_session_scoped(self):
        def runner():
            ports = Ports(**{name:adapter(name,"package" if name=="persona" else "fake") for name in
                         ("llm","memory","persona","stt","tts","turn")}, persona_path=str(ROOT/"personas/vanya"))
            async def totals():
                return dict(session_cost=0,daily_cost=0,daily_cap=.3)
            return Orchestrator(ports, list(STAGES.values()), totals)
        a, b = runner(), runner()
        original = a.ports.llm.stream
        inputs = []
        async def spy(messages, persona, memories):
            inputs.append(list(messages))
            async for chunk in original(messages,persona,memories):
                yield chunk
        with patch.object(a.ports.llm,"stream",spy):
            for text in ["first","second"]:
                events = [e async for e in a.handle_turn({"text":text})]
                self.assertFalse(any(e["type"]=="error" for e in events))
        self.assertEqual(inputs[1], ["first",events[-1]["final_text"],"second"])
        self.assertFalse(b.ports.history)
