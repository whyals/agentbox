from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

Profile = Literal["strict", "standard"]
Status = Literal["ok", "error", "timeout", "output_limit", "memory_limit", "infra_error"]


class TimeoutExceeded(ValueError):
    pass


class Limits(BaseModel):
    model_config = ConfigDict(frozen=True)
    seconds: int
    max_seconds: int
    memory_mb: int
    cpus: float
    processes: int
    output_bytes: int = 16384

    def with_timeout(self, seconds: int | None) -> "Limits":
        if seconds is None:
            return self
        if not 1 <= seconds <= self.max_seconds:
            raise TimeoutExceeded
        return self.model_copy(update={"seconds": seconds})


PROFILES: dict[Profile, Limits] = {
    "strict": Limits(seconds=3, max_seconds=3, memory_mb=128, cpus=0.5, processes=16),
    "standard": Limits(seconds=10, max_seconds=10, memory_mb=256, cpus=0.5, processes=16),
}


class Script(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {"code": "print(0)", "profile": "strict", "timeout_s": 3},
                {"code": "1/0", "profile": "standard"},
            ]
        },
    )
    code: str = Field(min_length=1, max_length=65536, pattern=r"\S")
    profile: Profile = "standard"
    stdin: str = Field(default="", max_length=262144)
    timeout_s: int | None = Field(
        default=None, ge=1, le=max(p.max_seconds for p in PROFILES.values()), strict=True
    )


class Result(BaseModel):
    id: UUID
    profile: Profile
    status: Status
    duration_ms: int
    output: str


class Failure(BaseModel):
    detail: str
