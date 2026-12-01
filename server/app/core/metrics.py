import io
import math
import time
import wave
from datetime import datetime, timezone
from functools import wraps
from inspect import signature
from uuid import uuid4
import json

class RequestNotSent(Exception):
    pass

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
                    model = getattr(target, "model", None)
                    rates = meter.prices[model or port] if model or port in meter.prices else {}
                    bound = signature(method).bind(*args, **kwargs).arguments
                    if port == "llm":
                        if model:
                            ceiling = target.input_limit * rates["input_tokens"] + target.output_limit * rates["output_tokens"]
                        else:
                            call["usage"]["input_tokens"] = len(json.dumps(bound, ensure_ascii=False).split())
                            ceiling = call["usage"]["input_tokens"] * rates["input_tokens"] + 128 * rates["output_tokens"]
                    elif port == "stt":
                        call["usage"]["audio_seconds"] = seconds(bound["audio"])
                        ceiling = call["usage"]["audio_seconds"] * rates["audio_seconds"]
                    elif port == "tts":
                        ceiling = 0.1 * rates["audio_seconds"]  # Fixed fake WAV duration
                    else:
                        ceiling = 0
                    call.update(ticket=uuid4().hex, model=model, ceiling=ceiling, confirmed=False)
                    if rates and not await meter.sink.reserve(call["ticket"], "local", call["day"], ceiling, meter.cap):
                        await meter.sink.record(dict(call, status="blocked", latency_ms=0.0))
                        raise BudgetExceeded()
                    meter.price(call)
                    meter.active.append(call)
                    return call

                async def finish(call, started):
                    call["latency_ms"] = (time.perf_counter() - started) * 1000
                    meter.active.remove(call)
                    if call["model"] and call["status"] != "not_sent" and (not call["confirmed"] or call["status"] != "ok"):
                        call.update(cost=0.0, status="awaiting_usage")
                        await meter.sink.record(call)
                        return  # Keep the durable hold until usage can be reconciled.
                    await meter.sink.settle(call["ticket"], call)

                @wraps(method)
                async def stream(*args, **kwargs):
                    started = time.perf_counter()
                    call = await start(args, kwargs)
                    try:
                        async for item in method(*args, **kwargs):
                            if port == "llm":
                                if call["model"]:
                                    call["confirmed"] = item["input_tokens"] is not None and item["output_tokens"] is not None
                                    if call["confirmed"]:
                                        call["usage"].update(input_tokens=item["input_tokens"], output_tokens=item["output_tokens"],
                                                             cached_tokens=item["cached_tokens"] or 0)
                                else:
                                    call["usage"]["output_tokens"] += len(item["text"].split())
                            if port == "tts":
                                call["usage"]["audio_seconds"] += seconds(item)
                            meter.price(call)
                            yield item
                    except RequestNotSent:
                        call["status"] = "not_sent"
                        raise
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
        rates = self.prices.get(call.get("model") or call["port"], {})
        call["cost"] = sum(rates.get(unit, 0) * count for unit, count in call["usage"].items())
        call["cost"] -= call["usage"].get("cached_tokens", 0) * rates.get("input_tokens", 0)
