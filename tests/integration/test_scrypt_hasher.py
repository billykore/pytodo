"""The scrypt password hasher at production cost."""

from pytodo.adapters.security.scrypt_hasher import ScryptPasswordHasher


def test_round_trip_at_production_cost():
    hasher = ScryptPasswordHasher()
    stored = hasher.hash("correct horse")
    assert stored.startswith("scrypt$n=131072,r=8,p=1$")
    assert "correct horse" not in stored
    assert hasher.hash("correct horse") != stored  # random salt
    assert hasher.verify("correct horse", stored)
    assert not hasher.verify("wrong horse", stored)


def test_malformed_hash_does_not_verify():
    hasher = ScryptPasswordHasher(n=2**4)
    assert not hasher.verify("anything", "garbage")
    assert not hasher.verify("anything", "scrypt$n=x$y$z")


def test_low_cost_round_trip():
    hasher = ScryptPasswordHasher(n=2**4)
    stored = hasher.hash("12345678")
    assert stored.startswith("scrypt$n=16,r=8,p=1$")
    assert hasher.verify("12345678", stored)
