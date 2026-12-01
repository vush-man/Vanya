import base64
import re
from contextlib import aclosing

from server.app.core.metrics import BudgetExceeded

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
        ctx.voice = persona["voice"]
        try:
            memories = await ctx.memory.search("local", item["text"])
        except Exception:
            memories = []
            yield {"type":"error", "code":"memory_unavailable","message":"Continuing without memories."}
        async with aclosing(ctx.llm.stream([item["text"]], persona, memories)) as tokens:
            async for token in tokens:
                yield {"token": token}

async def tags(stream, ctx):
    pending = ""
    async for item in stream:
        if "token" not in item:
            yield item
            continue
        pending += item["token"]
        while pending:
            text, bracket, tail = pending.partition("[")
            if text:
                yield {"fragment": text}
            if not bracket:
                pending = ""
                break
            tag, close, rest = tail.partition("]")
            if not close:
                pending = "[" + tail
                break
            pending = rest
            if tag in {"happy","tease","curious","neutral","surprised","sad","embarrassed"}:
                yield dict(type="emotion", tag=tag, intensity=0.8)
            elif tag in {"gesture:nod","gesture:wave","gesture:shrug","gesture:think"}:
                yield dict(type="gesture", name=tag.split(":")[1])
            elif tag == "break":
                yield dict(type="message_break")

async def sentences(stream, ctx):
    buf, index = "", 0
    async for item in stream:
        if "fragment" in item:
            buf += item["fragment"]
            while match := re.search(r"[.!?]+", buf):
                cut = match.end()
                yield dict(type="text_delta", text=buf[:cut].strip(), sentence_index=index)
                index += 1
                buf = buf[cut:]
        else:
            if buf.strip():
                yield dict(type="text_delta", text=buf.strip(), sentence_index=index)
                index += 1
            buf = ""
            if item["type"] in ("emotion","gesture"):
                item = dict(item, sentence_index=index)
            yield item
    if buf.strip():
        yield dict(type="text_delta", text=buf.strip(), sentence_index=index)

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
