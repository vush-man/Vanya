from dataclasses import dataclass
from time import perf_counter
from uuid import uuid4
from server.app.core.metrics import BudgetExceeded
from server.app.core.pipeline import run
from server.app.ports.v1 import LLMProvider, STTProvider, TTSProvider, TurnDetector, MemoryStore, PersonaPackage

@dataclass
class Ports:
    llm: LLMProvider
    stt: STTProvider
    tts: TTSProvider
    turn: TurnDetector
    memory: MemoryStore
    persona: PersonaPackage
    persona_path: str
    voice: str = ""

class Orchestrator:
    def __init__(self, ports, stages, totals):
        self.ports, self.stages, self.totals = ports, stages, totals

    async def handle_turn(self, item):
        common = dict(version=1, turn_id=uuid4().hex)
        started = perf_counter()
        before = (await self.totals())["session_cost"]
        bubbles, first_audio = [[]], None
        try:
            async for event in run(self.stages, item, self.ports):
                if event["type"] == "text_delta":
                    bubbles[-1].append(event["text"])
                elif event["type"] == "message_break":
                    bubbles.append([])
                elif event["type"] == "audio_chunk" and first_audio is None:
                    first_audio = (perf_counter() - started) * 1000
                yield common | event
        except BudgetExceeded:
            yield dict(common, type="error", code="budget_cap", message="Daily budget cap reached.")
        except Exception:
            yield dict(common, type="error", code="turn_failed", message="The turn could not finish.")
        metrics = await self.totals()
        yield dict(common, type="turn_end", final_text="\n".join(" ".join(b) for b in bubbles),
                   first_audio_ms=first_audio, elapsed_ms=(perf_counter()-started)*1000,
                   cost=metrics["session_cost"]-before, metrics=metrics)
