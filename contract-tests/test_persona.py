from unittest import IsolatedAsyncioTestCase
from server.app.core.registry import ADAPTERS, adapter, ROOT

class Contract(IsolatedAsyncioTestCase):
    async def test_persona(self):
        for name in ADAPTERS["persona"]:
            with self.subTest(adapter=name):
                obj = adapter("persona", name)
                persona = await obj.load(str(ROOT / "personas/vanya"))
                self.assertEqual(persona["name"], "Vanya")
                self.assertTrue(persona["voice"])
