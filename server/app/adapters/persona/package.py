import json
from pathlib import Path

class LocalPersona:
    async def load(self, path):
        root = Path(path)
        def read(name):
            return (root / name).read_text(encoding="utf-8")
        voice = json.loads(read("voice.json"))
        recipes = json.loads(read("emotions.json"))
        examples = [json.loads(line) for line in read("examples.jsonl").splitlines() if line.strip()]
        json.loads(read("behavior.json"))
        tags = list(recipes)
        samples = "\n".join(f"[{e['tag']}] {e['text']}" for e in examples)
        system = (read("persona.md") + "\nPrefix each sentence with one allowed tag: "
                  + ", ".join(f"[{tag}]" for tag in tags)
                  + ". Reply in one to four short chat bursts. Separate bubbles with [break]."
                  + "\nExamples of your voice:\n" + samples)
        return dict(name=voice["name"], voice=voice["voice"], system_prompt=system, allowed_tags=tags)
