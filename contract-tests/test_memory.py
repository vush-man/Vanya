from unittest import IsolatedAsyncioTestCase
from server.app.core.registry import ADAPTERS, adapter

class Contract(IsolatedAsyncioTestCase):
    async def test_memory(self):
        for name in ADAPTERS["memory"]:
            with self.subTest(adapter=name):
                obj = adapter("memory", name)
                row = await obj.add("a", "tea")
                self.assertEqual(await obj.search("a", "TEA"), [row])
                self.assertEqual(await obj.list("b"), [])
                await obj.delete("b", row["id"])
                changed = await obj.update("a", row["id"], "coffee")
                self.assertEqual(await obj.list("a"), [changed])
                await obj.delete("a", row["id"])
                self.assertEqual(await obj.search("a", ""), [])
