import io
import math
import struct
import wave

def tone():
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setparams((1, 2, 8000, 0, "NONE", ""))
        samples = (int(500 * math.sin(i * math.tau * 330 / 8000)) for i in range(800))
        wav.writeframes(struct.pack("<800h", *samples))
    return buf.getvalue()

class FakeTTS:
    async def stream(self, text, voice):
        if text == "Note kar leti hoon.":
            raise RuntimeError("scripted synthesis failure")
        yield tone()
