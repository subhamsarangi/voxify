import json
from collections.abc import AsyncIterable

from .schemas import VoiceReply


async def strip_tool_call_markup(chunks: AsyncIterable[str]) -> AsyncIterable[str]:
    buffer = ""
    inside_tool_call = False
    open_tag = "<tool_call>"
    close_tag = "</tool_call>"

    async for chunk in chunks:
        buffer += chunk
        while buffer:
            if inside_tool_call:
                close_at = buffer.find(close_tag)
                if close_at < 0:
                    keep = len(close_tag) - 1
                    buffer = buffer[-keep:] if len(buffer) >= keep else buffer
                    break
                buffer = buffer[close_at + len(close_tag) :]
                inside_tool_call = False
                continue

            open_at = buffer.find(open_tag)
            if open_at < 0:
                safe_length = max(0, len(buffer) - len(open_tag) + 1)
                if safe_length:
                    yield buffer[:safe_length]
                    buffer = buffer[safe_length:]
                break

            if open_at:
                yield buffer[:open_at]
            buffer = buffer[open_at + len(open_tag) :]
            inside_tool_call = True

    if buffer and not inside_tool_call and not open_tag.startswith(buffer):
        yield buffer


async def stream_reply_json(chunks: AsyncIterable[str]) -> AsyncIterable[str]:
    buffer = ""
    started = False
    escaped = False
    unicode_escape: str | None = None
    raw_value = ""

    async for chunk in chunks:
        buffer += chunk
        if not started:
            marker = '"reply"'
            marker_at = buffer.find(marker)
            if marker_at < 0:
                continue
            after_key = buffer[marker_at + len(marker) :]
            colon_at = after_key.find(":")
            if colon_at < 0:
                continue
            after_colon = after_key[colon_at + 1 :].lstrip()
            if not after_colon.startswith('"'):
                continue
            started = True
            buffer = after_colon[1:]

        index = 0
        while index < len(buffer):
            char = buffer[index]
            index += 1

            if unicode_escape is not None:
                unicode_escape += char
                if len(unicode_escape) == 4:
                    char = chr(int(unicode_escape, 16))
                    raw_value += char
                    yield char
                    unicode_escape = None
                continue

            if escaped:
                escaped = False
                escapes = {
                    '"': '"',
                    "\\": "\\",
                    "/": "/",
                    "b": "\b",
                    "f": "\f",
                    "n": "\n",
                    "r": "\r",
                    "t": "\t",
                }
                if char == "u":
                    unicode_escape = ""
                elif char in escapes:
                    decoded = escapes[char]
                    raw_value += decoded
                    yield decoded
                else:
                    raise ValueError(f"Invalid JSON escape: \\{char}")
                continue

            if char == "\\":
                escaped = True
            elif char == '"':
                VoiceReply.model_validate_json(json.dumps({"reply": raw_value}))
                return
            else:
                raw_value += char
                yield char

        buffer = ""

    raise ValueError("Incomplete structured reply")


async def bounded_tts_text(text: AsyncIterable[str]) -> AsyncIterable[str]:
    pending = ""
    async for chunk in text:
        pending += chunk
        while len(pending) > 180:
            split_at = pending.rfind(" ", 0, 181)
            if split_at <= 0:
                split_at = 180
            yield pending[:split_at].strip()
            pending = pending[split_at:].lstrip()
    if pending.strip():
        yield pending.strip()
