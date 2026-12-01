from unittest import IsolatedAsyncioTestCase
from server.app.core.registry import ADAPTERS, adapter

class Contract(IsolatedAsyncioTestCase):
    async def test_metrics(self):
        for name in ADAPTERS["metrics"]:
            with self.subTest(adapter=name):
                obj = adapter("metrics", name)
                call = dict(user_id="local", session="a", day="2026-01-01", port="tts", method="stream",
                            usage=dict(input_tokens=0, output_tokens=0, audio_seconds=1), cost=0.01, latency_ms=10, status="ok")
                await obj.record(call)
                self.assertEqual(await obj.totals("local","a","2026-01-02"), [0.01, 0])
                self.assertEqual(await obj.totals("local","b","2026-01-01"), [0, 0.01])
                self.assertEqual(await obj.totals("other","a","2026-01-01"), [0, 0])
