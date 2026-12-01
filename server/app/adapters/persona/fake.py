import json
from pathlib import Path

class FakePersona:
    async def load(self, path):
        return json.loads((Path(path) / "voice.json").read_text(encoding="utf-8"))
