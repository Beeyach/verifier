from unittest.mock import patch

import dns.resolver
import pytest

from verifier.dns_check import DnsLookupError, resolve_mx


class FakeMx:
    def __init__(self, preference, host):
        self.preference = preference
        self.exchange = host


def _clear_cache():
    resolve_mx.cache_clear()


@patch("verifier.dns_check.dns.resolver.resolve")
def test_mx_records_sorted_by_preference(mock_resolve):
    _clear_cache()
    mock_resolve.return_value = [FakeMx(20, "mx2.example.com."), FakeMx(10, "mx1.example.com.")]
    assert resolve_mx("example.com") == ["mx1.example.com", "mx2.example.com"]


@patch("verifier.dns_check.dns.resolver.resolve")
def test_nxdomain_returns_none(mock_resolve):
    _clear_cache()
    mock_resolve.side_effect = dns.resolver.NXDOMAIN()
    assert resolve_mx("no-such-domain.example") is None


@patch("verifier.dns_check.dns.resolver.resolve")
def test_no_mx_falls_back_to_a_record(mock_resolve):
    _clear_cache()

    class FakeA:
        def __str__(self):
            return "93.184.216.34"

    def side_effect(domain, rtype, **kwargs):
        if rtype == "MX":
            raise dns.resolver.NoAnswer()
        return [FakeA()]

    mock_resolve.side_effect = side_effect
    assert resolve_mx("example.com") == ["example.com"]


@patch("verifier.dns_check.dns.resolver.resolve")
def test_no_mx_and_no_a_returns_none(mock_resolve):
    _clear_cache()
    mock_resolve.side_effect = dns.resolver.NoAnswer()
    assert resolve_mx("example.com") is None


@patch("verifier.dns_check.dns.resolver.resolve")
def test_timeout_raises_dns_lookup_error(mock_resolve):
    _clear_cache()
    mock_resolve.side_effect = dns.resolver.LifetimeTimeout()
    with pytest.raises(DnsLookupError):
        resolve_mx("slow.example")


@patch("verifier.dns_check.dns.resolver.resolve")
def test_results_are_cached_per_domain(mock_resolve):
    _clear_cache()
    mock_resolve.return_value = [FakeMx(10, "mx.example.com.")]
    resolve_mx("cached.example")
    resolve_mx("cached.example")
    assert mock_resolve.call_count == 1
