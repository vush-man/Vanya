import base64
import re
from contextlib import aclosing

from server.app.core.metrics import BudgetExceeded
from .tags import tags

async def turn(stream, ctx):
    async for item in stream:
        if "audio" in item and not await ctx.turn.complete(item["audio"]):
            raise ValueError("empty audio turn")
        yield item

async def stt(stream, ctx):
    async for item in stream:
        if "audio" in item:
            item = {"text": await ctx.stt.transcribe(item["audio"])}
        yield item

async def llm(stream, ctx):
    async for item in stream:
        persona = await ctx.persona.load(ctx.persona_path)
        ctx.allowed_tags = persona["allowed_tags"]
        ctx.user_text = item["text"]
        ctx.voice = persona["voice"]
        try:
            memories = await ctx.memory.search("local", item["text"])
        except Exception:
            memories = []
            yield {"type":"error", "code":"memory_unavailable","message":"Continuing without memories."}
        async with aclosing(ctx.llm.stream([*ctx.history, item["text"]], persona, memories)) as tokens:
            async for token in tokens:
                if token["text"]:
                    yield {"token": token["text"]}

async def sentences(stream, ctx):
    buf, index, controls = "", 0, []
    def sentence(text):
        nonlocal index
        result = [dict(e, sentence_index=index) for e in controls]
        controls.clear()
        result.append(dict(type="text_delta", text=text.strip(), sentence_index=index))
        index += 1
        return result

    async for item in stream:
        if "fragment" in item:
            buf += item["fragment"]
            while match := re.search(r"[.!?]+(?=[^.!?])", buf):
                for event in sentence(buf[:match.end()]):
                    yield event
                buf = buf[match.end():]
        else:
            boundary = item["type"] == "message_break" or re.search(r"[.!?]\s*$", buf)
            if boundary and buf.strip():
                for event in sentence(buf):
                    yield event
                buf = ""
            if item["type"] in ("emotion", "gesture"):
                controls.append(item)
            else:
                controls.clear()
                yield item
    if buf.strip():
        for event in sentence(buf):
            yield event

async def speech(stream, ctx):
    fixes = {"nhi":"nahi", "kr":"kar", "hu":"hoon", "ig":"I guess"}
    async for item in stream:
        if item["type"] == "text_delta":
            item["speech_text"] = re.sub(r"\b(?:nhi|kr|hu|ig)\b", lambda m: fixes[m[0].lower()],
                                          item["text"], flags=re.I)
        yield item

async def tts(stream, ctx):
    async for item in stream:
        yield item
        if item["type"] != "text_delta":
            continue
        try:
            async for chunk in ctx.tts.stream(item["speech_text"], ctx.voice):
                yield dict(type="audio_chunk", data=base64.b64encode(chunk).decode("ascii"),
                           mime="audio/wav", sentence_index=item["sentence_index"], speech_text=item["speech_text"])
        except BudgetExceeded:
            yield dict(type="error", code="budget_cap", message="Daily cap reached. Continuing with text.")
        except Exception:
            yield dict(type="error", code="tts_unavailable", message="Audio unavailable for this sentence.")

STAGES = {fn.__name__: fn for fn in (turn, stt, llm, tags, sentences, speech, tts)}
