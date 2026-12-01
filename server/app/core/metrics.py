import io
import math
import time
import wave
from datetime import datetime, timezone
from functools import wraps
from inspect import signature

class BudgetExceeded(Exception):
    pass

def day():
    return datetime.now(timezone.utc).date().isoformat()

def seconds(audio):
    with wave.open(io.BytesIO(audio), "rb") as wav:
        return wav.getnframes() / wav.getframerate()

class Meter:
    """One application-wide ledger, including usage from streams still open."""
    def __init__(self, sink, prices, cap):
        if not math.isfinite(cap) or cap < 0:
            raise ValueError("daily cap must be finite and nonnegative")
        self.sink, self.prices, self.cap = sink, prices, cap
        self.active = []

    async def totals(self, session):
        today = day()
        session_cost, daily_cost = await self.sink.totals("local", session, today)
        for call in self.active:
            if call["session"] == session:
                session_cost += call["cost"]
            if call["day"] == today:
                daily_cost += call["cost"]
        return dict(session_cost=session_cost, daily_cost=daily_cost, daily_cap=self.cap)

    def wrap(self, port, target, session):
        meter = self
        class Measured:
            def __getattr__(self, name):
                method = getattr(target, name)
                async def start(args, kwargs):
                    call = dict(user_id="local", session=session, day=day(), port=port, method=name,
                                usage=dict(input_tokens=0, output_tokens=0, audio_seconds=0.0),
                                cost=0.0, status="ok")
                    if port in meter.prices and (await meter.totals(session))["daily_cost"] >= meter.cap:
                        await meter.sink.record(dict(call, status="blocked", latency_ms=0.0))
                        raise BudgetExceeded()
                    if port == "llm":
                        bound = signature(method).bind(*args, **kwargs).arguments
                        messages, persona, memories = (bound[k] for k in ("messages", "persona", "memories"))
                        call["usage"]["input_tokens"] = len(" ".join([*messages, *persona.values(),
                            *(m["content"] for m in memories)]).split())
                    elif port == "stt":
                        call["usage"]["audio_seconds"] = seconds(signature(method).bind(*args, **kwargs).arguments["audio"])
                    meter.price(call)
                    meter.active.append(call)
                    return call

                async def finish(call, started):
                    call["latency_ms"] = (time.perf_counter() - started) * 1000
                    meter.active.remove(call)
                    await meter.sink.record(call)

                @wraps(method)
                async def stream(*args, **kwargs):
                    started = time.perf_counter()
                    call = await start(args, kwargs)
                    try:
                        async for item in method(*args, **kwargs):
                            if port == "llm":
                                call["usage"]["output_tokens"] += len(item.split())
                            if port == "tts":
                                call["usage"]["audio_seconds"] += seconds(item)
                            meter.price(call)
                            yield item
                    except BaseException:
                        call["status"] = "interrupted"
                        raise
                    finally:
                        await finish(call, started)

                @wraps(method)
                async def invoke(*args, **kwargs):
                    started = time.perf_counter()
                    call = await start(args, kwargs)
                    try:
                        return await method(*args, **kwargs)
                    except BaseException:
                        call["status"] = "failed"
                        raise
                    finally:
                        await finish(call, started)
                return stream if name == "stream" else invoke
        return Measured()

    def price(self, call):
        rates = self.prices.get(call["port"], {})
        call["cost"] = sum(rates.get(unit, 0) * count for unit, count in call["usage"].items())
