from dataclasses import dataclass, field
from enum import Enum


class Verdict(str, Enum):
    VALID = "valid"
    RISKY = "risky"
    INVALID = "invalid"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class CheckResult:
    email: str
    verdict: Verdict
    reasons: list[str] = field(default_factory=list)
    suggestion: str | None = None
