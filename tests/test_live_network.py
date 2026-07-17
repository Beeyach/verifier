"""Opt-in live-network smoke tests. Run with: pytest -m network"""

import pytest

from verifier.dns_check import resolve_mx
from verifier.models import Verdict
from verifier.pipeline import verify


@pytest.mark.network
def test_gmail_has_mx():
    resolve_mx.cache_clear()
    hosts = resolve_mx("gmail.com")
    assert hosts and any("google" in h for h in hosts)


@pytest.mark.network
def test_dead_domain_is_invalid_dns_only():
    result = verify("jane@this-domain-does-not-exist-xk29.com", use_smtp=False)
    assert result.verdict == Verdict.INVALID
    assert "no_mx" in result.reasons
