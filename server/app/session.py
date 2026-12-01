import base64
import binascii
import io
import json
import wave
from uuid import uuid4

from .core.registry import ROOT
from .orchestrator.conversation import Orchestrator, Ports

def parse(message):
    if not isinstance(message, dict):
        raise ValueError()
    if isinstance(message.get("text"), str) and 0 < len(message["text"].strip()) <= 8192:
        return {"text": message["text"].strip()}
    if isinstance(message.get("audio"), str) and len(message["audio"]) <= 2_000_000:
        audio = base64.b64decode(message["audio"], validate=True)
        with wave.open(io.BytesIO(audio), "rb") as wav:
            if wav.getnframes() < 1:
                raise ValueError()
        return {"audio": audio}
    raise ValueError()

async def serve(receive_text, send_json, adapters, meter, stages, session=None):
    session = session or uuid4().hex
    ports = Ports(**{p: meter.wrap(p, obj, session) for p, obj in adapters.items()},
                  persona_path=str(ROOT / "personas/vanya"))
    runner = Orchestrator(ports, stages, lambda: meter.totals(session))
    while True:
        try:
            item = parse(json.loads(await receive_text()))
        except (ValueError, binascii.Error, wave.Error, EOFError):
            await send_json(dict(version=1, turn_id=uuid4().hex, type="error",
                code="invalid_input", message="Send a text message or base64 WAV audio."))
            continue
        async for event in runner.handle_turn(item):
            await send_json(event)
