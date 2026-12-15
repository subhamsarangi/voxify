from pydantic import BaseModel, Field


class VoiceReply(BaseModel):
    reply: str = Field(min_length=1, max_length=360)
