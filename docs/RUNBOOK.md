# How to run the verifier yourself

Two ways to run it. Start with the **local route** — it's free, needs no server,
and for 100-at-a-time cold outreach it's usually all you need. Move to the
**VPS route** only if you specifically want SMTP mailbox confirmation.

---

## Route A — Local (free, on your own PC)

Your home internet blocks port 25, so the SMTP mailbox probe won't work here —
but everything else does, and that's the layer that kills most bad addresses
(dead domains, disposables, role accounts, typos). You always run with
`--no-smtp` locally.

### One-time setup (Windows / PowerShell)

```powershell
cd F:\verifier
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .
```

If `Activate.ps1` is blocked by execution policy, run this once:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then activate again.

After activating, the `verifier` command is available. (If you ever see
`No module named 'verifier'`, run `pip install -e .` again from the repo folder —
it means the install ran before the code existed.)

### Check one address

```powershell
verifier check --no-smtp someone@example.com
```

You get a verdict, the reasons, and a typo suggestion if there is one. Exit code
is 0 for good, non-zero for bad — handy in scripts.

### Verify a batch of ~100

1. Put your emails in a CSV with a header row. Simplest possible file:

   ```
   email
   jane@acme.com
   bob@gamil.com
   info@mailinator.com
   ```

   Any extra columns (name, company, whatever) are fine — they're carried
   through to the output untouched. The email column is auto-detected as long as
   its header contains the word "email"; otherwise pass `--column "Your Header"`.

2. Run it:

   ```powershell
   verifier clean prospects.csv -o cleaned.csv --no-smtp
   ```

3. Open `cleaned.csv`. It's your original file plus three columns:
   `verdict`, `reasons`, `suggestion`.

### What to keep

| verdict   | do what                                                     |
|-----------|-------------------------------------------------------------|
| `invalid` | **drop it** — dead domain or broken address, will bounce    |
| `risky`   | **drop or handle with care** — disposable / role / catch-all|
| `unknown` | **keep** — domain is fine, mailbox just wasn't SMTP-checked  |
| `valid`   | keep (only appears when SMTP ran — i.e. the VPS route)       |

Locally everything good comes back `unknown` (because SMTP was skipped) — that's
expected, not an error. `unknown` here means "passed every free check."

---

## Route B — VPS (adds real mailbox confirmation, ~€4/mo)

Do this only if you want the tool to actually confirm a mailbox exists, turning
`unknown` into `valid` / `invalid`.

### 1. Get a box with port 25

- Order the cheapest **Hetzner** Cloud VPS (or OVH). ~€4/month.
- Open a support ticket asking them to **unblock outbound port 25** — Hetzner
  does this quickly for legitimate accounts.
- Set a **reverse-DNS (PTR)** record on the server's IP (in Hetzner's console:
  the IP's "Edit reverse DNS" field → point it at a hostname you control).
  Without a PTR, mail servers will reject or mislead your probes.

### 2. Install on the VPS (Ubuntu/Debian)

```bash
sudo apt update && sudo apt install -y python3-venv git
git clone https://github.com/Beeyach/verifier.git
cd verifier
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

### 3. Run it (SMTP on — just omit --no-smtp)

```bash
verifier check someone@example.com
verifier clean prospects.csv -o cleaned.csv --workers 8
```

Upload your CSV with `scp prospects.csv user@your-vps-ip:~/verifier/`, run
`clean`, then `scp` the result back down.

### Reality check on the SMTP layer

- **Gmail** answers honestly. **Outlook / Microsoft 365** and **Yahoo** often
  give ambiguous answers → you'll see `unknown` with `smtp_ambiguous`. That's the
  provider being evasive, not a bug. Paid tools hit the same wall.
- **Catch-all domains** (accept mail for any address) can only ever be flagged
  `risky` / `catch_all_domain` — nobody can confirm individual mailboxes on them.
- At 100 at a time you're completely fine. Don't blast thousands of SMTP checks
  from one IP in a short window, or providers will throttle your IP.

---

## Cheat sheet

```
verifier check --no-smtp a@b.com        # one address, free/local
verifier check a@b.com                   # one address, with SMTP (VPS)
verifier clean in.csv -o out.csv --no-smtp   # batch, free/local
verifier clean in.csv -o out.csv         # batch, with SMTP (VPS)
verifier clean in.csv -o out.csv --column "Email Address"   # custom header
```
