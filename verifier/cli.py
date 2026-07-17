import argparse
import csv
import sys
from concurrent.futures import ThreadPoolExecutor

from verifier.models import CheckResult, Verdict
from verifier.pipeline import verify

DEFAULT_WORKERS = 8
RESULT_COLUMNS = ["verdict", "reasons", "suggestion"]


def detect_email_column(fieldnames: list[str]) -> str:
    for name in fieldnames:
        if "email" in name.lower():
            return name
    return fieldnames[0]


def _cmd_check(args) -> int:
    result = verify(args.email, use_smtp=not args.no_smtp)
    print(f"{result.email}: {result.verdict.value}")
    if result.reasons:
        print(f"  reasons: {', '.join(result.reasons)}")
    if result.suggestion:
        print(f"  did you mean: {result.suggestion}")
    return 0 if result.verdict in (Verdict.VALID, Verdict.UNKNOWN) else 1


def _cmd_clean(args) -> int:
    with open(args.input, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            sys.exit(f"error: {args.input} has no header row")
        column = args.column or detect_email_column(list(reader.fieldnames))
        if column not in reader.fieldnames:
            sys.exit(f"error: column '{column}' not found in {args.input}")
        rows = list(reader)

    def check_row(row) -> CheckResult:
        email = (row.get(column) or "").strip()
        if not email:
            return CheckResult(email="", verdict=Verdict.INVALID, reasons=["bad_row"])
        return verify(email, use_smtp=not args.no_smtp)

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(check_row, rows))

    out_fields = list(rows[0].keys() if rows else [column]) + RESULT_COLUMNS
    with open(args.output, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=out_fields, extrasaction="ignore")
        writer.writeheader()
        counts: dict[str, int] = {}
        for row, result in zip(rows, results):
            counts[result.verdict.value] = counts.get(result.verdict.value, 0) + 1
            writer.writerow(
                {
                    **row,
                    "verdict": result.verdict.value,
                    "reasons": ";".join(result.reasons),
                    "suggestion": result.suggestion or "",
                }
            )

    total = len(results)
    summary = ", ".join(f"{v}: {n}" for v, n in sorted(counts.items()))
    print(f"checked {total} rows -> {args.output} ({summary})")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="verifier", description="Self-hosted email verifier")
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check", help="verify a single address")
    check.add_argument("email")
    check.add_argument("--no-smtp", action="store_true", help="skip the SMTP mailbox probe")
    check.set_defaults(func=_cmd_check)

    clean = sub.add_parser("clean", help="verify every address in a CSV")
    clean.add_argument("input", help="input CSV path")
    clean.add_argument("-o", "--output", required=True, help="output CSV path")
    clean.add_argument("--column", help="email column name (default: auto-detect)")
    clean.add_argument("--no-smtp", action="store_true", help="skip the SMTP mailbox probe")
    clean.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    clean.set_defaults(func=_cmd_clean)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
