import importlib
from pathlib import Path
import json
import os

ROOT = Path(__file__).resolve().parents[3]
PRICES = json.loads((ROOT / "server/prices.json").read_text())
ADAPTERS = {port: {"fake": f"server.app.adapters.{port}.fake:{name}"} for port, name in {
    "llm": "FakeLLM", "stt": "FakeSTT", "tts": "FakeTTS", "turn": "FakeTurn",
    "memory": "FakeMemory", "persona": "FakePersona", "metrics": "FakeMetrics"}.items()}

ADAPTERS["llm"]["gemini"] = "server.app.adapters.llm.gemini:GeminiLLM"
ADAPTERS["persona"]["package"] = "server.app.adapters.persona.package:LocalPersona"

def adapter(port, name, **kwargs):
    module, cls = ADAPTERS[port][name].split(":")
    return getattr(importlib.import_module(module), cls)(**kwargs)

def configured(config):
    db = ROOT / os.getenv("VANYA_METRICS_DB", ".local/metrics.sqlite3")
    db.parent.mkdir(parents=True, exist_ok=True)
    selected = dict(config["adapters"])
    selected["llm"] = os.getenv("VANYA_LLM") or selected["llm"]
    if selected["llm"] == "auto":
        selected["llm"] = "gemini" if os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") else "fake"
    return {p: adapter(p, selected[p], **({"path": db} if p == "metrics" else {}))
            for p in ADAPTERS}
