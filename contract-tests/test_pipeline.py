import json
import tempfile
from pathlib import Path
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from server.app.core.metrics import Meter
from server.app.core.registry import ADAPTERS, ROOT, PRICES, adapter
from server.app.orchestrator.conversation import Orchestrator, Ports
from server.app.stages.conversation import STAGES

class Acceptance(IsolatedAsyncioTestCase):
    def runner(self, cap=1, sink=None):
        self.sink = sink or adapter("metrics","fake")
        self.meter = Meter(self.sink, PRICES, cap)
        ports = Ports(**{p:self.meter.wrap(p,adapter(p,"fake"),"s") for p in ADAPTERS if p != "metrics"},
                      persona_path=str(ROOT / "personas/vanya"))
        cfg = json.loads((ROOT / "server/config.yaml").read_text())
        return Orchestrator(ports, [STAGES[n] for n in cfg["stages"]], lambda: self.meter.totals("s"))

    async def test_all_events(self):
        events = [e async for e in self.runner().handle_turn({"text":"/demo"})]
        spec = json.loads((ROOT / "protocol/v1.json").read_text())
        self.assertEqual({e["type"] for e in events}, set(spec["events"]))
        for e in events:
            self.assertEqual(set(e), {"type","version","turn_id"} | set(spec["events"][e["type"]]))
        self.assertEqual(len({e["turn_id"] for e in events}), 1)
        self.assertEqual(events[-2]["code"], "tts_unavailable")
        self.assertEqual(events[-1]["final_text"], "Aa gaya!\nTu theek hai? Note kr leti hu.")
        self.assertGreater(events[-1]["cost"], 0)
        self.assertFalse(self.meter.active)
        self.assertEqual([e["speech_text"] for e in events if e["type"]=="text_delta"][-1], "Note kar leti hoon.")

    async def test_cap_prevents_invocation_and_survives_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "metrics.db"
            runner = self.runner(0.000001, adapter("metrics","fake",path=path))
            first = [e async for e in runner.handle_turn({"text":"hi"})]
            self.assertIn("budget_cap", [e.get("code") for e in first])
            self.sink.db.close()
            runner = self.runner(0.000001, adapter("metrics","fake",path=path))
            events = [e async for e in runner.handle_turn({"text":"hi"})]
            self.assertEqual([e["type"] for e in events], ["error","turn_end"])
            self.assertEqual(events[-1]["cost"], 0)
            self.assertEqual(self.sink.db.execute("SELECT status FROM calls WHERE port='llm' ORDER BY rowid DESC LIMIT 1").fetchone(), ("blocked",))
            with patch("server.app.core.metrics.day", return_value="2100-01-01"):
                self.assertEqual((await self.meter.totals("s"))["daily_cost"], 0)
            self.sink.db.close()

    async def test_fake_audio_path_and_usage(self):
        wav = anext(adapter("tts","fake").stream("hello", "fake"))
        events = [e async for e in self.runner().handle_turn({"audio": await wav})]
        self.assertFalse(any(e["type"]=="error" for e in events))
        self.assertEqual(events[-1]["type"], "turn_end")
        calls = dict(self.sink.db.execute("SELECT port,count(*) FROM calls GROUP BY port"))
        self.assertEqual(set(calls), set(ADAPTERS) - {"metrics"})
        self.assertGreater(self.sink.db.execute("SELECT audio_seconds FROM calls WHERE port='stt'").fetchone()[0], 0)
