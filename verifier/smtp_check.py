import smtplib

SMTP_TIMEOUT_SECONDS = 10
SMTP_PORT = 25
HELO_DOMAIN = "verifier.local"
MAIL_FROM = "verify@verifier.local"
# Improbable local part used to detect catch-all domains.
CATCH_ALL_PROBE_LOCAL = "kx7q-verifier-probe-2f9d"

EXISTS = "exists"
MISSING = "missing"
UNKNOWN = "unknown"


def _rcpt_code(mx_hosts, recipient, smtp_factory):
    """Ask each MX in order; return the first RCPT reply code, or None if unreachable."""
    for host in mx_hosts:
        try:
            conn = smtp_factory(host, SMTP_PORT, timeout=SMTP_TIMEOUT_SECONDS)
            try:
                conn.ehlo()
                conn.mail(MAIL_FROM)
                code, _ = conn.rcpt(recipient)
                return code
            finally:
                try:
                    conn.quit()
                except Exception:
                    conn.close()
        except (OSError, smtplib.SMTPException):
            continue
    return None


def check_mailbox(mx_hosts, email, smtp_factory=smtplib.SMTP) -> tuple[str, str]:
    """Probe whether the mailbox exists via RCPT TO. Never sends mail."""
    code = _rcpt_code(mx_hosts, email, smtp_factory)
    if code is None:
        return UNKNOWN, "smtp_unreachable"
    if code in (250, 251):
        return EXISTS, "smtp_mailbox_confirmed"
    if 500 <= code < 600:
        return MISSING, "smtp_mailbox_missing"
    return UNKNOWN, "smtp_ambiguous"


def is_catch_all(mx_hosts, domain, smtp_factory=smtplib.SMTP) -> bool:
    """A domain that accepts an improbable random address accepts everything."""
    code = _rcpt_code(mx_hosts, f"{CATCH_ALL_PROBE_LOCAL}@{domain}", smtp_factory)
    return code in (250, 251)
