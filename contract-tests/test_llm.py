from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from server.app.core.registry import ADAPTERS, adapter, ROOT

class Models:
    async def generate_content_stream(self, **request):
        self.request = request
        async def recorded():
            usage = SimpleNamespace(prompt_token_count=50,total_token_count=60,cached_content_token_count=2)
            yield SimpleNamespace(text="[happy]Hi[break]Hello",usage_metadata=usage)
        return recorded()

class Contract(IsolatedAsyncioTestCase):
    async def test_llm(self):
        persona = await adapter("persona","package").load(str(ROOT/"personas/vanya"))
        for name in ADAPTERS["llm"]:
            with self.subTest(adapter=name):
                models = Models()
                options = {"client": SimpleNamespace(models=models)} if name == "gemini" else {}
                obj = adapter("llm", name, **options)
                chunks = [t async for t in obj.stream(["hi"], persona, [])]
                self.assertTrue(all(isinstance(t["text"],str) for t in chunks))
                self.assertIn("[break]", "".join(c["text"] for c in chunks))
                if name == "gemini":
                    self.assertEqual(chunks[-1]["output_tokens"], 10)
                    self.assertEqual(models.request["config"]["system_instruction"],persona["system_prompt"])
