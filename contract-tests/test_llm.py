from unittest import IsolatedAsyncioTestCase
from server.app.core.registry import ADAPTERS, adapter

class Contract(IsolatedAsyncioTestCase):
    async def test_llm(self):
        for name in ADAPTERS["llm"]:
            with self.subTest(adapter=name):
                obj = adapter("llm", name)
                tokens = [t async for t in obj.stream(["hi"], {"name":"Vanya","voice":"test"}, [])]
                self.assertTrue(all(isinstance(t,str) for t in tokens))
                self.assertIn("[break]", "".join(tokens))
                self.assertIn("[happy]", "".join(tokens))
