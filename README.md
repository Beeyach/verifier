# verifier

A self-hosted email verifier for cleaning cold-outreach lists before you send —
a free/low-cost alternative to ZeroBounce, NeverBounce, and friends. It filters
out invalid, disposable, role, and risky addresses so bounces don't burn your
sender reputation.

## What it checks

| Layer | What it does | Cost |
|-------|--------------|------|
| **Syntax** | Validates + normalizes the address | free, runs anywhere |
| **Typo** | Suggests fixes (`gamil.com` → `gmail.com`) | free |
| **Role** | Flags `info@`, `sales@`, `support@`, … | free |
| **Disposable** | Matches ~8k throwaway domains (maintained dataset) | free |
| **MX (DNS)** | Confirms the domain accepts mail | free |
| **SMTP** | Probes the mailbox via `RCPT TO` (no mail sent) + catch-all detection | needs port 25 egress |

The first five layers run for free on any machine and typically kill 20–40% of a
scraped list. The SMTP layer is the only part that needs infrastructure — see
[SMTP requirements](#smtp-requirements).

## Verdicts

- **`valid`** — syntax + MX ok and SMTP confirmed the mailbox exists
- **`risky`** — disposable domain, catch-all domain, or role account
- **`invalid`** — bad syntax, no MX record, or SMTP said the mailbox is gone
- **`unknown`** — reachable domain but SMTP couldn't run or was ambiguous

Precedence: `invalid` > `risky` > `valid`/`unknown`. Every verdict carries
reason codes (`no_mx`, `disposable_domain`, `smtp_mailbox_missing`, …).

## Install

```bash
python -m venv .venv
.venv/Scripts/activate        # Windows;  source .venv/bin/activate on Linux/macOS
pip install -e .
```

## Usage

Check one address:

```bash
verifier check jane@example.com
verifier check jane@example.com --no-smtp    # fast, DNS-only
```

Clean a CSV (adds `verdict`, `reasons`, `suggestion` columns):

```bash
verifier clean prospects.csv -o cleaned.csv
verifier clean prospects.csv -o cleaned.csv --no-smtp --workers 16
verifier clean prospects.csv -o cleaned.csv --column "Email Address"
```

The email column is auto-detected (any header containing "email"); override it
with `--column`. Exit code of `check` is non-zero for `invalid`/`risky`.

**New here?** Step-by-step instructions for running it yourself (local free route
and VPS route) are in [`docs/RUNBOOK.md`](docs/RUNBOOK.md).

Use as a library:

```python
from verifier import verify
result = verify("jane@example.com")
print(result.verdict, result.reasons)
```

## SMTP requirements

The SMTP layer opens a connection to the recipient's mail server on **port 25**.
Most home ISPs and cloud providers (AWS, GCP, Azure, DigitalOcean) block
outbound port 25 by default — when that happens the tool returns `unknown` with
`smtp_unreachable` rather than failing. To get real mailbox answers, run it on a
host with port-25 egress and a proper reverse-DNS record (e.g. a Hetzner VPS,
~€4/mo). Even then, Microsoft 365 / Outlook and Yahoo often give ambiguous
answers, and **catch-all** domains can only be flagged `risky`, never confirmed
— this is a fundamental limitation that paid services share.

For laptop/desktop use, run with `--no-smtp` to get the free DNS-layer verdicts
fast, then optionally send the survivors through the SMTP layer from a VPS.

## Development

```bash
pip install -e ".[dev]"
pytest                      # unit tests, all network mocked
pytest -m network           # opt-in live smoke tests
pytest --cov=verifier       # coverage
```

Design notes: [`docs/superpowers/specs/2026-07-17-email-verifier-design.md`](docs/superpowers/specs/2026-07-17-email-verifier-design.md).
