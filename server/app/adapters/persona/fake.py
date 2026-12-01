import json
from pathlib import Path

class FakePersona:
    async def load(self, path):
        return dict(system_prompt="Friendly scripted companion", allowed_tags=["happy","curious","tease","neutral","sad","surprised"], **json.loads((Path(path) / "voice.json").read_text(encoding="utf-8")))
