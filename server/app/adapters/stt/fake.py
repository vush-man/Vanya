class FakeSTT:
    async def transcribe(self, audio):
        return "Hello Vanya" if audio else ""
