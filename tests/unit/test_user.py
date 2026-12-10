"""Rules for the ``User`` entity: email, name and password validation."""

import pytest

from pytodo.domain.errors import UserValidationError
from pytodo.domain.user import (
    User,
    normalize_email,
    validate_email,
    validate_name,
    validate_password,
)


def code_of(fn, value):
    with pytest.raises(UserValidationError) as info:
        fn(value)
    return info.value.field, info.value.code


def test_normalize_email_trims_and_lowercases():
    assert normalize_email("  Ana@Example.COM ") == "ana@example.com"


@pytest.mark.parametrize("email", ["ana@example.com", "a.b@sub.example.co", " Ana@Example.com "])
def test_valid_emails(email):
    assert validate_email(email) == email.strip().lower()


@pytest.mark.parametrize(
    "email",
    [
        "",
        "ana@",
        "@example.com",
        "ana.example.com",
        "ana@@example.com",
        "ana@example",
        "ana@.example.com",
        "ana@example.com.",
        "an a@example.com",
    ],
)
def test_invalid_emails(email):
    assert code_of(validate_email, email) == ("email", "email_invalid")


def test_email_too_long():
    email = "a" * 243 + "@example.com"  # 255 characters
    assert len(email) == 255
    assert code_of(validate_email, email) == ("email", "email_too_long")


def test_email_at_limit_is_accepted():
    email = "a" * 242 + "@example.com"
    assert len(email) == 254
    assert validate_email(email) == email


def test_name_is_trimmed():
    assert validate_name("  Ana ") == "Ana"


def test_blank_name():
    assert code_of(validate_name, "   ") == ("name", "name_required")


def test_name_length_limit():
    assert validate_name("x" * 100) == "x" * 100
    assert code_of(validate_name, "x" * 101) == ("name", "name_too_long")


def test_password_too_short():
    assert code_of(validate_password, "1234567") == ("password", "password_too_short")


def test_password_is_not_trimmed():
    validate_password(" " * 8)  # 8 spaces count as 8 characters


def test_password_length_limit():
    validate_password("x" * 128)
    assert code_of(validate_password, "x" * 129) == ("password", "password_too_long")


def test_password_counts_code_points():
    validate_password("😀" * 8)


def test_register_builds_user():
    user = User.register("  Ana ", " Ana@Example.com", "hash")
    assert user.id is None
    assert (user.name, user.email, user.password_hash) == ("Ana", "ana@example.com", "hash")
    assert user.created_at.tzinfo is not None


@pytest.mark.parametrize(("name", "email"), [("", "ana@example.com"), ("Ana", "nope")])
def test_register_rejects_invalid_fields(name, email):
    with pytest.raises(UserValidationError):
        User.register(name, email, "hash")
