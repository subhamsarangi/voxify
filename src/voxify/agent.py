import asyncio
import json

from dotenv import load_dotenv
from livekit import agents
from livekit.agents import AgentSession
from livekit.plugins import groq, silero

from .prompts import VOICE_AGENT_INSTRUCTIONS
from .voice_agent import VoiceAgent

load_dotenv()


async def entrypoint(ctx: agents.JobContext):
    session = AgentSession(
        vad=silero.VAD.load(
            min_speech_duration=0.25,
            activation_threshold=0.65,
        ),
        stt=groq.STT(
            model="whisper-large-v3-turbo",
            language="en",
            prompt=(
                "Transcribe only clearly audible spoken words. "
                "Never invent words from silence or background noise."
            ),
        ),
        llm=groq.LLM(
            model="qwen/qwen3.8-27b",
            reasoning_effort="none",
        ),
        tts=groq.TTS(model="canopylabs/orpheus-v1-english", voice="autumn"),
    )
    tasks = set()

    def send(topic, data):
        task = asyncio.create_task(
            ctx.room.local_participant.publish_data(json.dumps(data), topic=topic)
        )
        tasks.add(task)
        task.add_done_callback(tasks.discard)

    @session.on("error")
    def on_error(ev):
        cause = getattr(ev.error, "error", ev.error)
        step = type(ev.source).__name__  # LLM, STT or TTS
        send("error", {"message": f"{step}: {cause}"[:300]})

    @session.on("conversation_item_added")
    def on_item(ev):
        delay = (getattr(ev.item, "metrics", None) or {}).get("e2e_latency")
        if delay is not None:
            send("latency", {"seconds": delay})

    await session.start(
        room=ctx.room,
        agent=VoiceAgent(
            instructions=VOICE_AGENT_INSTRUCTIONS
        ),
    )
    session.output.set_audio_enabled(True)
    session.output.set_transcription_enabled(True)


def main():
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))
