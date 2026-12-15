import asyncio
import unittest

from src.voxify.schemas import VoiceReply
from src.voxify.streaming import bounded_tts_text, strip_tool_call_markup


async def collect(text):
    return [chunk async for chunk in bounded_tts_text(text)]


async def chunks(*values):
    for value in values:
        yield value


async def collect_filtered(*values):
    return "".join(
        [chunk async for chunk in strip_tool_call_markup(chunks(*values))]
    )


class AgentTests(unittest.TestCase):
    def test_tts_chunks_stay_within_groq_limit(self):
        source = chunks("A" * 179 + " ", "B" * 179)
        result = asyncio.run(collect(source))

        self.assertTrue(all(len(chunk) <= 180 for chunk in result))
        self.assertEqual("".join(result), "A" * 179 + "B" * 179)

    def test_reply_schema_caps_length(self):
        schema = VoiceReply.model_json_schema()
        self.assertEqual(schema["properties"]["reply"]["maxLength"], 360)

    def test_tool_call_markup_is_removed_across_chunks(self):
        reply = asyncio.run(
            collect_filtered(
                "Plain ",
                "<too",
                "l_call>{\"name\":\"x\"}</tool_call>",
                " answer",
            )
        )
        self.assertEqual(reply, "Plain  answer")

if __name__ == "__main__":
    unittest.main()
