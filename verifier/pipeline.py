from verifier.disposable import is_disposable
from verifier.dns_check import DnsLookupError, resolve_mx
from verifier.models import CheckResult, Verdict
from verifier.roles import is_role_account
from verifier.smtp_check import EXISTS, MISSING, check_mailbox, is_catch_all
from verifier.syntax import normalize
from verifier.typos import suggest


def verify(email: str, use_smtp: bool = True) -> CheckResult:
    """Run all checks on one address and combine them into a verdict."""
    parts = normalize(email)
    if parts is None:
        return CheckResult(email=email, verdict=Verdict.INVALID, reasons=["bad_syntax"])
    local, domain = parts

    typo_fix = suggest(domain)
    suggestion = f"{local}@{typo_fix}" if typo_fix else None
    reasons: list[str] = []
    risky = False

    if is_role_account(local):
        reasons.append("role_account")
        risky = True
    if is_disposable(domain):
        reasons.append("disposable_domain")
        risky = True

    try:
        mx_hosts = resolve_mx(domain)
    except DnsLookupError:
        return CheckResult(
            email=email,
            verdict=Verdict.UNKNOWN,
            reasons=reasons + ["dns_error"],
            suggestion=suggestion,
        )
    if not mx_hosts:
        return CheckResult(
            email=email,
            verdict=Verdict.INVALID,
            reasons=reasons + ["no_mx"],
            suggestion=suggestion,
        )

    if "disposable_domain" in reasons or not use_smtp:
        if not use_smtp:
            reasons.append("smtp_skipped")
        verdict = Verdict.RISKY if risky else Verdict.UNKNOWN
        return CheckResult(email=email, verdict=verdict, reasons=reasons, suggestion=suggestion)

    status, smtp_reason = check_mailbox(mx_hosts, f"{local}@{domain}")
    reasons.append(smtp_reason)
    if status == MISSING:
        verdict = Verdict.INVALID
    elif status == EXISTS:
        if is_catch_all(mx_hosts, domain):
            reasons.append("catch_all_domain")
            verdict = Verdict.RISKY
        else:
            verdict = Verdict.RISKY if risky else Verdict.VALID
    else:
        verdict = Verdict.RISKY if risky else Verdict.UNKNOWN
    return CheckResult(email=email, verdict=verdict, reasons=reasons, suggestion=suggestion)
