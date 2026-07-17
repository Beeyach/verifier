import functools

import dns.exception
import dns.resolver

DNS_TIMEOUT_SECONDS = 5.0
CACHE_SIZE = 4096


class DnsLookupError(Exception):
    """Transient DNS failure — the domain may still be fine."""


@functools.lru_cache(maxsize=CACHE_SIZE)
def resolve_mx(domain: str) -> list[str] | None:
    """Return the domain's mail hosts sorted by MX preference.

    Falls back to the A record per RFC 5321. Returns None when the domain
    definitively has no mail setup; raises DnsLookupError on transient errors.
    """
    try:
        try:
            answers = dns.resolver.resolve(domain, "MX", lifetime=DNS_TIMEOUT_SECONDS)
            hosts = sorted((r.preference, str(r.exchange).rstrip(".")) for r in answers)
            return [host for _, host in hosts if host]
        except (dns.resolver.NoAnswer, dns.resolver.NoNameservers):
            dns.resolver.resolve(domain, "A", lifetime=DNS_TIMEOUT_SECONDS)
            return [domain]
    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.NoNameservers):
        return None
    except dns.exception.DNSException as exc:
        raise DnsLookupError(str(exc)) from exc
