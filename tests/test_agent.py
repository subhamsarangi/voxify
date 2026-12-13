import asyncio
import unittest

from src.voxifiy.schemas import VoiceReply
from src.voxifiy.streaming import bounded_tts_text


async def collect(text):
    return [chunk async for chunk in bounded_tts_text(text)]


async def chunks(*values):
    for value in values:
        yield value


class AgentTests(unittest.TestCase):
    def test_tts_chunks_stay_within_groq_limit(self):
        source = chunks("A" * 179 + " ", "B" * 179)
        result = asyncio.run(collect(source))

        self.assertTrue(all(len(chunk) <= 180 for chunk in result))
        self.assertEqual("".join(result), "A" * 179 + "B" * 179)

    def test_reply_schema_caps_length(self):
        schema = VoiceReply.model_json_schema()
        self.assertEqual(schema["properties"]["reply"]["maxLength"], 360)

if __name__ == "__main__":
    unittest.main()
