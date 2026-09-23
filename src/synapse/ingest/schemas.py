"""Public profile fields returned by the upload service."""

from pydantic import BaseModel, Field


class Profile(BaseModel):
    id: str = Field(pattern=r"^[a-f0-9]{64}$")
    name: str = Field(max_length=100)
    skills: list[str] = Field(min_length=1)
    reused: bool = False


class RejectedFile(BaseModel):
    filename: str
    reason: str
