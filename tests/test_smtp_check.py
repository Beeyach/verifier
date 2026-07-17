import smtplib

from verifier.smtp_check import EXISTS, MISSING, UNKNOWN, check_mailbox, is_catch_all


class FakeSMTP:
    """Scripted smtplib.SMTP stand-in: rcpt_codes maps address -> reply code."""

    def __init__(self, rcpt_codes, fail_connect=False):
        self.rcpt_codes = rcpt_codes
        self.fail_connect = fail_connect

    def __call__(self, host, port=25, timeout=None):
        if self.fail_connect:
            raise OSError("connection refused")
        return self

    def ehlo(self):
        return 250, b"ok"

    def helo(self):
        return 250, b"ok"

    def mail(self, sender):
        return 250, b"ok"

    def rcpt(self, recipient):
        return self.rcpt_codes.get(recipient, 550), b"scripted"

    def quit(self):
        pass

    def close(self):
        pass


def test_accepted_rcpt_means_exists():
    smtp = FakeSMTP({"jane@example.com": 250})
    status, reason = check_mailbox(["mx.example.com"], "jane@example.com", smtp_factory=smtp)
    assert status == EXISTS
    assert reason == "smtp_mailbox_confirmed"


def test_rejected_rcpt_means_missing():
    smtp = FakeSMTP({"gone@example.com": 550})
    status, reason = check_mailbox(["mx.example.com"], "gone@example.com", smtp_factory=smtp)
    assert status == MISSING
    assert reason == "smtp_mailbox_missing"


def test_greylisting_4xx_means_unknown():
    smtp = FakeSMTP({"jane@example.com": 451})
    status, reason = check_mailbox(["mx.example.com"], "jane@example.com", smtp_factory=smtp)
    assert status == UNKNOWN
    assert reason == "smtp_ambiguous"


def test_unreachable_server_means_unknown():
    smtp = FakeSMTP({}, fail_connect=True)
    status, reason = check_mailbox(["mx.example.com"], "jane@example.com", smtp_factory=smtp)
    assert status == UNKNOWN
    assert reason == "smtp_unreachable"


def test_smtp_protocol_error_means_unknown():
    class ExplodingSMTP(FakeSMTP):
        def mail(self, sender):
            raise smtplib.SMTPServerDisconnected("bye")

    smtp = ExplodingSMTP({})
    status, reason = check_mailbox(["mx.example.com"], "jane@example.com", smtp_factory=smtp)
    assert status == UNKNOWN
    assert reason == "smtp_unreachable"


def test_catch_all_domain_detected():
    smtp = FakeSMTP({})  # accepts nothing by default

    class AcceptAll(FakeSMTP):
        def rcpt(self, recipient):
            return 250, b"anything goes"

    assert is_catch_all(["mx.example.com"], "example.com", smtp_factory=AcceptAll({})) is True
    assert is_catch_all(["mx.example.com"], "example.com", smtp_factory=smtp) is False


def test_catch_all_unreachable_is_not_catch_all():
    smtp = FakeSMTP({}, fail_connect=True)
    assert is_catch_all(["mx.example.com"], "example.com", smtp_factory=smtp) is False
