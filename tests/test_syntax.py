from verifier.syntax import normalize


def test_valid_simple_address():
    assert normalize("jane@example.com") == ("jane", "example.com")


def test_domain_is_lowercased_local_preserved():
    assert normalize("Jane.Doe@EXAMPLE.COM") == ("Jane.Doe", "example.com")


def test_whitespace_is_trimmed():
    assert normalize("  jane@example.com \n") == ("jane", "example.com")


def test_plus_tag_and_dots_allowed():
    assert normalize("jane.doe+tag@example.co.uk") == ("jane.doe+tag", "example.co.uk")


def test_missing_at_sign_invalid():
    assert normalize("janeexample.com") is None


def test_multiple_at_signs_invalid():
    assert normalize("jane@doe@example.com") is None


def test_empty_local_part_invalid():
    assert normalize("@example.com") is None


def test_domain_without_dot_invalid():
    assert normalize("jane@localhost") is None


def test_domain_with_invalid_chars_invalid():
    assert normalize("jane@exa mple.com") is None


def test_local_with_invalid_chars_invalid():
    assert normalize("ja ne@example.com") is None


def test_leading_dot_in_domain_invalid():
    assert normalize("jane@.example.com") is None


def test_overlong_local_part_invalid():
    assert normalize("a" * 65 + "@example.com") is None


def test_empty_string_invalid():
    assert normalize("") is None
