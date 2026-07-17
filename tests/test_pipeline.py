from unittest.mock import patch

from verifier.models import Verdict
from verifier.pipeline import verify
from verifier.smtp_check import EXISTS, MISSING, UNKNOWN


MX = ["mx.example.com"]


def _verify(email, mx=MX, smtp=(EXISTS, "smtp_mailbox_confirmed"), catch_all=False, use_smtp=True):
    with patch("verifier.pipeline.resolve_mx", return_value=mx), patch(
        "verifier.pipeline.check_mailbox", return_value=smtp
    ), patch("verifier.pipeline.is_catch_all", return_value=catch_all):
        return verify(email, use_smtp=use_smtp)


def test_bad_syntax_is_invalid():
    result = _verify("not-an-email")
    assert result.verdict == Verdict.INVALID
    assert "bad_syntax" in result.reasons


def test_no_mx_is_invalid():
    result = _verify("jane@example.com", mx=None)
    assert result.verdict == Verdict.INVALID
    assert "no_mx" in result.reasons


def test_dns_error_is_unknown():
    from verifier.dns_check import DnsLookupError

    with patch("verifier.pipeline.resolve_mx", side_effect=DnsLookupError("timeout")):
        result = verify("jane@example.com")
    assert result.verdict == Verdict.UNKNOWN
    assert "dns_error" in result.reasons


def test_smtp_confirmed_is_valid():
    result = _verify("jane@example.com")
    assert result.verdict == Verdict.VALID
    assert result.reasons == ["smtp_mailbox_confirmed"]


def test_smtp_missing_is_invalid():
    result = _verify("gone@example.com", smtp=(MISSING, "smtp_mailbox_missing"))
    assert result.verdict == Verdict.INVALID


def test_smtp_unreachable_is_unknown():
    result = _verify("jane@example.com", smtp=(UNKNOWN, "smtp_unreachable"))
    assert result.verdict == Verdict.UNKNOWN


def test_catch_all_is_risky():
    result = _verify("jane@example.com", catch_all=True)
    assert result.verdict == Verdict.RISKY
    assert "catch_all_domain" in result.reasons


def test_disposable_is_risky_and_skips_smtp():
    with patch("verifier.pipeline.resolve_mx", return_value=MX), patch(
        "verifier.pipeline.check_mailbox"
    ) as mock_smtp:
        result = verify("x@mailinator.com")
    assert result.verdict == Verdict.RISKY
    assert "disposable_domain" in result.reasons
    mock_smtp.assert_not_called()


def test_role_account_is_risky_even_when_mailbox_exists():
    result = _verify("info@example.com")
    assert result.verdict == Verdict.RISKY
    assert "role_account" in result.reasons


def test_smtp_disabled_clean_email_is_unknown():
    result = _verify("jane@example.com", use_smtp=False)
    assert result.verdict == Verdict.UNKNOWN
    assert "smtp_skipped" in result.reasons


def test_typo_domain_gets_suggestion():
    result = _verify("jane@gamil.com", mx=None)
    assert result.suggestion == "jane@gmail.com"
    assert result.verdict == Verdict.INVALID


def test_invalid_beats_risky():
    result = _verify("info@mailinator.com", mx=None)
    assert result.verdict == Verdict.INVALID
