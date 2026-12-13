import asyncio
import json

from dotenv import load_dotenv
from livekit import agents
from livekit.agents import Agent, AgentSession
from livekit.plugins import groq, silero

load_dotenv()


async def entrypoint(ctx: agents.JobContext):
    session = AgentSession(
        vad=silero.VAD.load(),
        stt=groq.STT(model="whisper-large-v3-turbo", language="en"),
        llm=groq.LLM(model="openai/gpt-oss-120b"),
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
        agent=Agent(
            instructions=(
                "You are a voice demo. Speak English only. "
                "Reply in one short sentence, no lists or symbols. "
                "You give no medical advice."
            )
        ),
    )


if __name__ == "__main__":
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))
