import asyncio

class FakeLLM:
    async def stream(self, messages, persona, memories):
        pieces = ["[hap", "py][gesture:nod]Aa gaya! ", "[br", "eak][curious]Tu theek hai?"]
        if messages[-1] == "/demo":
            pieces.append(" [tease]Note kr leti hu.")
        for piece in pieces:
            await asyncio.sleep(0.015)
            yield piece
