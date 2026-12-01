from unittest import IsolatedAsyncioTestCase
from server.app.core.registry import ADAPTERS, adapter

class Contract(IsolatedAsyncioTestCase):
    async def test_turn(self):
        for name in ADAPTERS["turn"]:
            with self.subTest(adapter=name):
                obj = adapter("turn", name)
                self.assertTrue(await obj.complete(b"audio"))
                self.assertFalse(await obj.complete(b""))
