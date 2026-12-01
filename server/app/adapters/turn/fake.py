class FakeTurn:
    async def complete(self, audio):
        return bool(audio)
