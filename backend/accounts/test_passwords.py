from accounts.passwords import hash_password, is_long_enough, verify_password


def test_hash_is_argon2id_and_hides_plaintext() -> None:
    encoded = hash_password("correct horse battery")
    assert encoded.startswith("$argon2id$")
    assert "correct horse battery" not in encoded


def test_verify_accepts_right_password_and_rejects_wrong() -> None:
    encoded = hash_password("correct horse battery")
    assert verify_password(encoded, "correct horse battery") is True
    assert verify_password(encoded, "wrong password here") is False


def test_verify_returns_false_for_garbage_stored_value() -> None:
    assert verify_password("not-a-hash", "anything") is False


def test_minimum_length_is_twelve() -> None:
    assert is_long_enough("a" * 11) is False
    assert is_long_enough("a" * 12) is True
