from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from server.app.stages.conversation import tags, sentences, speech

class TagParser(IsolatedAsyncioTestCase):
    async def parse(self, *tokens):
        async def chunks():
            for token in tokens:
                yield {"token": token}
        ctx = SimpleNamespace(allowed_tags=["happy", "sad"])
        return [e async for e in speech(sentences(tags(chunks(), ctx), ctx), ctx)]

    async def test_every_possible_chunk_boundary(self):
        source = "[happy]Hi!! [break][sad]Okay nhi?"
        reference = await self.parse(source)
        self.assertEqual([(e["type"], e.get("sentence_index")) for e in reference],
                         [("emotion",0),("text_delta",0),("message_break",None),("emotion",1),("text_delta",1)])
        self.assertEqual(reference[-1]["speech_text"], "Okay nahi?")
        for cut in range(len(source)):
            self.assertEqual(reference, await self.parse(source[:cut], source[cut:]))

    async def test_unknown_malformed_and_unclosed(self):
        result = await self.parse("Hi [oops]the", "re][[sad]]", "[", "x"*600, "]!", "[bad")
        self.assertEqual([e["text"] for e in result], ["Hi there!"])
        self.assertEqual(result[0]["speech_text"], "Hi there!")

    async def test_emotion_inside_sentence_and_unpunctuated_burst(self):
        result = await self.parse("Hmm [sad]okay[break][happy]Hi")
        self.assertEqual(result[0], dict(type="emotion", tag="sad", intensity=.9, sentence_index=0))
        self.assertEqual(result[1]["text"], "Hmm okay")
        self.assertEqual(result[-2]["sentence_index"], 1)
