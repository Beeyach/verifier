import re

MAX_LOCAL_LENGTH = 64
MAX_DOMAIN_LENGTH = 253

# Practical subset of RFC 5322: covers real-world addresses, rejects garbage.
_LOCAL_RE = re.compile(r"^[A-Za-z0-9!#$%&'*+/=?^_`{|}~.-]+$")
_DOMAIN_RE = re.compile(
    r"^(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}$"
)


def normalize(email: str) -> tuple[str, str] | None:
    """Validate and normalize an address. Returns (local, domain) or None."""
    email = email.strip()
    if email.count("@") != 1:
        return None
    local, domain = email.split("@")
    domain = domain.lower()
    if not local or len(local) > MAX_LOCAL_LENGTH or not _LOCAL_RE.match(local):
        return None
    if local.startswith(".") or local.endswith(".") or ".." in local:
        return None
    if len(domain) > MAX_DOMAIN_LENGTH or not _DOMAIN_RE.match(domain):
        return None
    return local, domain
