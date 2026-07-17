"""Self-hosted email verifier."""

from verifier.models import CheckResult, Verdict
from verifier.pipeline import verify

__all__ = ["CheckResult", "Verdict", "verify"]
