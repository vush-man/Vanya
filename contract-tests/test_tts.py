from unittest import IsolatedAsyncioTestCase
import io
import wave
from server.app.core.registry import ADAPTERS, adapter

class Contract(IsolatedAsyncioTestCase):
    async def test_tts(self):
        for name in ADAPTERS["tts"]:
            with self.subTest(adapter=name):
                obj = adapter("tts", name)
                chunks = [b async for b in obj.stream("Hi.", "fake-tone")]
                self.assertTrue(chunks)
                for chunk in chunks:
                    with wave.open(io.BytesIO(chunk)) as wav:
                        self.assertGreater(wav.getnframes(), 0)
                self.assertEqual(chunks, [b async for b in obj.stream("Hi.", "fake-tone")])
