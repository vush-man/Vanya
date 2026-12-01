import importlib
from pathlib import Path
import json
import os

ROOT = Path(__file__).resolve().parents[3]
PRICES = json.loads((ROOT / "server/prices.json").read_text())
ADAPTERS = {port: {"fake": f"server.app.adapters.{port}.fake:{name}"} for port, name in {
    "llm": "FakeLLM", "stt": "FakeSTT", "tts": "FakeTTS", "turn": "FakeTurn",
    "memory": "FakeMemory", "persona": "FakePersona", "metrics": "FakeMetrics"}.items()}

def adapter(port, name, **kwargs):
    module, cls = ADAPTERS[port][name].split(":")
    return getattr(importlib.import_module(module), cls)(**kwargs)

def configured(config):
    db = ROOT / os.getenv("VANYA_METRICS_DB", ".local/metrics.sqlite3")
    db.parent.mkdir(parents=True, exist_ok=True)
    return {p: adapter(p, config["adapters"][p], **({"path": db} if p == "metrics" else {}))
            for p in ADAPTERS}
