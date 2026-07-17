from verifier.disposable import is_disposable
from verifier.roles import is_role_account
from verifier.typos import suggest


def test_known_disposable_domain():
    assert is_disposable("mailinator.com") is True


def test_normal_domain_not_disposable():
    assert is_disposable("gmail.com") is False


def test_role_accounts_detected():
    for local in ["info", "admin", "support", "sales", "contact", "billing", "INFO"]:
        assert is_role_account(local) is True, local


def test_personal_locals_not_role():
    for local in ["jane", "jane.doe", "informatics", "adminassistant"]:
        assert is_role_account(local) is False, local


def test_typo_domain_gets_suggestion():
    assert suggest("gamil.com") == "gmail.com"
    assert suggest("hotmial.com") == "hotmail.com"
    assert suggest("gmail.con") == "gmail.com"


def test_correct_domain_no_suggestion():
    assert suggest("gmail.com") is None
    assert suggest("example.com") is None
