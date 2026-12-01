from dataclasses import dataclass, field
import logging
from time import perf_counter
from uuid import uuid4
from server.app.core.metrics import BudgetExceeded, RequestNotSent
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
    history: list[str] = field(default_factory=list)
    allowed_tags: list[str] = field(default_factory=list)
    user_text: str = ""

class Orchestrator:
    def __init__(self, ports, stages, totals):
        self.ports, self.stages, self.totals = ports, stages, totals

    async def handle_turn(self, item):
        common = dict(version=1, turn_id=uuid4().hex)
        started = perf_counter()
        before = (await self.totals())["session_cost"]
        bubbles, first_audio = [[]], None
        completed = False
        try:
            async for event in run(self.stages, item, self.ports):
                if event["type"] == "text_delta":
                    bubbles[-1].append(event["text"])
                elif event["type"] == "message_break":
                    bubbles.append([])
                elif event["type"] == "audio_chunk" and first_audio is None:
                    first_audio = (perf_counter() - started) * 1000
                yield common | event
            completed = True
        except RequestNotSent as exc:
            yield dict(common, type="error", code="provider_unavailable", message=str(exc))
        except BudgetExceeded:
            yield dict(common, type="error", code="budget_cap", message="Daily budget cap reached.")
        except Exception as exc:
            logging.getLogger(__name__).warning("Turn failed (%s)", type(exc).__name__)
            yield dict(common, type="error", code="turn_failed", message="The turn could not finish.")
        metrics = await self.totals()
        final_text = "\n".join(" ".join(b) for b in bubbles)
        if completed and final_text:
            self.ports.history.extend([self.ports.user_text, final_text])
            self.ports.history = self.ports.history[-24:]
        yield dict(common, type="turn_end", final_text=final_text,
                   first_audio_ms=first_audio, elapsed_ms=(perf_counter()-started)*1000,
                   cost=metrics["session_cost"]-before, metrics=metrics)
