from disposable_email_domains import blocklist


def is_disposable(domain: str) -> bool:
    return domain.lower() in blocklist
