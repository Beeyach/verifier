# Email Verifier — Design Spec

**Date:** 2026-07-17
**Repo:** https://github.com/Beeyach/verifier.git
**Status:** Approved defaults (built autonomously; user was away — every decision below is revisable)

## Purpose

A self-hosted email verifier for cleaning cold-outreach prospect lists before
sending, replacing (or pre-filtering ahead of) paid services like ZeroBounce /
NeverBounce. Goal: kill invalid and risky addresses cheaply so bounces don't
burn sender reputation.

## Scope (v1)

Included:

- **Syntax validation** — practical RFC-lite check + normalization (trim,
  lowercase domain).
- **MX lookup** — does the domain publish mail servers (falls back to A record
  per RFC 5321).
- **Disposable-domain detection** — via the `disposable-email-domains` PyPI
  dataset (~4k domains, maintained upstream).
- **Role-account detection** — info@, admin@, support@, sales@, etc.
- **Typo suggestions** — gamil.com → gmail.com for the major providers.
- **Best-effort SMTP mailbox check** — connect to the MX on port 25, RCPT TO
  without sending. Degrades gracefully: if port 25 is unreachable (home ISPs,
  most clouds), the result is `unknown`, not a failure. Includes catch-all
  detection (probe a random address; if accepted, domain is catch-all →
  `risky`).

Excluded (YAGNI, possible v2):

- Web UI / HTTP API — CLI only.
- IP-pool rotation, retry queues, greylist re-tries.
- Bulk-speed optimizations beyond simple concurrency.

## Interface

CLI, installed as `verifier` (or `python -m verifier`):

```
verifier check someone@domain.com            # one email, human-readable + exit code
verifier clean list.csv -o cleaned.csv       # CSV in → CSV out with verdict columns
    --column email        # which column holds the address (default: auto-detect)
    --no-smtp             # skip the SMTP layer (fast, DNS-only mode)
    --workers 8           # concurrent DNS/SMTP lookups
```

`clean` writes every input row back out with three added columns:
`verdict`, `reasons` (semicolon-joined), `suggestion` (typo fix, if any).

## Verdicts

Same vocabulary as commercial tools:

| Verdict   | Meaning                                                        |
|-----------|----------------------------------------------------------------|
| `invalid` | Bad syntax, no MX/A record, or SMTP said mailbox doesn't exist |
| `risky`   | Disposable domain, catch-all domain, or role account           |
| `valid`   | Syntax + MX ok and SMTP confirmed the mailbox                  |
| `unknown` | Syntax + MX ok but SMTP couldn't be performed / was ambiguous  |

Precedence: `invalid` beats everything; `risky` beats `valid`/`unknown`.
Every verdict carries machine-readable reason codes (e.g. `no_mx`,
`disposable_domain`, `smtp_mailbox_missing`, `smtp_unreachable`).

## Architecture

```
verifier/
  models.py       # Verdict enum, CheckResult dataclass — no logic
  syntax.py       # normalize(email) -> (local, domain) | error
  disposable.py   # is_disposable(domain)
  roles.py        # is_role_account(local)
  typos.py        # suggest(domain) -> str | None
  dns_check.py    # resolve_mx(domain) -> [hosts] | None, cached per domain
  smtp_check.py   # probe(mx_host, email) -> exists|missing|unknown; catch-all probe
  pipeline.py     # verify(email) -> CheckResult; orchestration + verdict precedence
  cli.py          # argparse; check + clean subcommands; CSV I/O; ThreadPoolExecutor
  __main__.py
tests/            # pytest; DNS + SMTP mocked, no network in tests
```

Each module is independently testable and importable; `pipeline.verify()` is
the single public entry point for library use.

## Error handling

- DNS timeouts/NXDOMAIN → `no_mx` (invalid); transient DNS errors → `unknown`
  with `dns_error`, never a crash.
- SMTP connection refused / timeout / blocked port → `unknown` with
  `smtp_unreachable`.
- SMTP 4xx (greylisting) → `unknown`; 5xx on RCPT → `smtp_mailbox_missing`.
- Malformed CSV rows are passed through with `invalid` / `bad_row` rather than
  aborting the run.

## Dependencies

- `dnspython` — MX resolution (stdlib has no DNS client).
- `disposable-email-domains` — maintained disposable-domain dataset.
- `pytest` + `pytest-cov` (dev only).

## Testing

TDD, pytest, 80%+ coverage. All network I/O (DNS, SMTP) is mocked; the SMTP
protocol conversation is tested against a scripted fake server object. One
opt-in live smoke test (marked `network`) excluded from the default run.

## Cost model

Runs free on any machine for the DNS-layer checks. SMTP layer requires an
egress-port-25 host (e.g. Hetzner VPS ~€4/mo with rDNS set) to give real
answers; elsewhere it self-detects blockage and returns `unknown`.
