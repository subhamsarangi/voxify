from collections.abc import AsyncIterable

from livekit import rtc
from livekit.agents import Agent, llm
from livekit.agents.voice.agent import ModelSettings

from .schemas import VoiceReply
from .streaming import bounded_tts_text


class VoiceAgent(Agent):
    async def llm_node(
        self,
        chat_ctx: llm.ChatContext,
        tools: list[llm.Tool],
        model_settings: ModelSettings,
    ) -> AsyncIterable[str]:
        activity = self._get_activity_or_raise()
        assert activity.llm is not None

        conn_options = activity.session.conn_options.llm_conn_options
        reply_parts = []
        async with activity.llm.chat(
            chat_ctx=chat_ctx,
            tools=tools,
            tool_choice=model_settings.tool_choice,
            conn_options=conn_options,
        ) as stream:
            async for chunk in stream:
                if chunk.delta and chunk.delta.content:
                    reply_parts.append(chunk.delta.content)
                    yield chunk.delta.content

        VoiceReply.model_validate({"reply": "".join(reply_parts)})

    async def tts_node(
        self,
        text: AsyncIterable[str],
        model_settings: ModelSettings,
    ) -> AsyncIterable[rtc.AudioFrame]:
        async for frame in Agent.default.tts_node(
            self, bounded_tts_text(text), model_settings
        ):
            yield frame
