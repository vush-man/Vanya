from unittest import IsolatedAsyncioTestCase
from server.app.core.registry import ADAPTERS, adapter

class Contract(IsolatedAsyncioTestCase):
    async def test_stt(self):
        for name in ADAPTERS["stt"]:
            with self.subTest(adapter=name):
                obj = adapter("stt", name)
                self.assertEqual(await obj.transcribe(b"audio"), "Hello Vanya")
