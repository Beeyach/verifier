import csv
from unittest.mock import patch

import pytest

from verifier.cli import detect_email_column, main
from verifier.models import CheckResult, Verdict


def fake_result(email, verdict=Verdict.VALID, reasons=None, suggestion=None):
    return CheckResult(email=email, verdict=verdict, reasons=reasons or [], suggestion=suggestion)


def test_detect_email_column_prefers_email_header():
    assert detect_email_column(["name", "Email Address", "phone"]) == "Email Address"


def test_detect_email_column_falls_back_to_first():
    assert detect_email_column(["contact", "name"]) == "contact"


def test_check_command_exit_codes(capsys):
    with patch("verifier.cli.verify", return_value=fake_result("a@b.com", Verdict.VALID)):
        assert main(["check", "a@b.com"]) == 0
    with patch(
        "verifier.cli.verify",
        return_value=fake_result("a@b.com", Verdict.INVALID, ["no_mx"]),
    ):
        assert main(["check", "a@b.com"]) == 1
    out = capsys.readouterr().out
    assert "invalid" in out
    assert "no_mx" in out


def test_clean_writes_verdict_columns(tmp_path):
    src = tmp_path / "in.csv"
    dst = tmp_path / "out.csv"
    src.write_text(
        "name,email\nJane,jane@example.com\nBob,bob@dead.example\n", encoding="utf-8"
    )

    def fake_verify(email, use_smtp=True):
        if email == "jane@example.com":
            return fake_result(email, Verdict.VALID, ["smtp_mailbox_confirmed"])
        return fake_result(email, Verdict.INVALID, ["no_mx"], suggestion=None)

    with patch("verifier.cli.verify", side_effect=fake_verify):
        assert main(["clean", str(src), "-o", str(dst), "--workers", "1"]) == 0

    rows = list(csv.DictReader(dst.open(encoding="utf-8")))
    assert rows[0]["verdict"] == "valid"
    assert rows[0]["name"] == "Jane"
    assert rows[1]["verdict"] == "invalid"
    assert rows[1]["reasons"] == "no_mx"


def test_clean_missing_column_errors(tmp_path):
    src = tmp_path / "in.csv"
    src.write_text("name\nJane\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        main(["clean", str(src), "-o", str(tmp_path / "out.csv"), "--column", "email"])


def test_clean_blank_email_marked_invalid(tmp_path):
    src = tmp_path / "in.csv"
    dst = tmp_path / "out.csv"
    src.write_text("email,name\n,Jane\n", encoding="utf-8")
    with patch("verifier.cli.verify") as mock_verify:
        main(["clean", str(src), "-o", str(dst)])
        mock_verify.assert_not_called()
    rows = list(csv.DictReader(dst.open(encoding="utf-8")))
    assert rows[0]["verdict"] == "invalid"
    assert rows[0]["reasons"] == "bad_row"
