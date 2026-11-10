"""Wachtwoorden, sessietokens en de rem op inlogpogingen (zonder database)."""

from app.core.security import hash_password, needs_rehash, new_session_token, token_hash, verify_password
from app.services.auth import LoginThrottle

# ---------- wachtwoorden en tokens ----------


def test_password_hash_is_argon2id_and_only_matches_the_password() -> None:
    password_hash = hash_password("test-wachtwoord")

    assert password_hash.startswith("$argon2id$")
    assert verify_password("test-wachtwoord", password_hash)
    assert not verify_password("ander-wachtwoord", password_hash)
    assert not needs_rehash(password_hash)


def test_without_a_hash_or_with_a_broken_hash_nothing_matches() -> None:
    assert not verify_password("wat-dan-ook", None)
    assert not verify_password("wat-dan-ook", "geen-geldige-hash")


def test_session_tokens_are_long_and_unique_and_stored_as_sha256() -> None:
    first, second = new_session_token(), new_session_token()

    assert first != second
    assert len(first) >= 40
    assert len(token_hash(first)) == 64
    assert token_hash(first) == token_hash(first) != token_hash(second)


# ---------- rem op inlogpogingen ----------


class _Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def test_throttle_blocks_after_max_failures_until_the_window_is_over() -> None:
    clock = _Clock()
    throttle = LoginThrottle(max_attempts=3, window_seconds=900, clock=clock)
    for _ in range(3):
        assert throttle.retry_after("a@example.org", "10.0.0.1") == 0
        throttle.failed("a@example.org", "10.0.0.1")
        clock.now += 60

    assert throttle.retry_after("a@example.org", "10.0.0.1") == 900 - 180
    clock.now += 900 - 180
    assert throttle.retry_after("a@example.org", "10.0.0.1") == 0


def test_throttle_counts_the_email_without_case_or_spaces() -> None:
    throttle = LoginThrottle(max_attempts=2, window_seconds=900, clock=_Clock())
    throttle.failed("A@Example.org", "10.0.0.1")
    throttle.failed(" a@example.org ", "10.0.0.2")

    assert throttle.retry_after("a@example.org", "10.0.0.3") > 0


def test_throttle_success_resets_the_email_but_not_the_ip() -> None:
    throttle = LoginThrottle(max_attempts=1, window_seconds=900, clock=_Clock())
    for index in range(4):
        throttle.failed(f"user{index}@example.org", "10.0.0.1")

    throttle.succeeded("user0@example.org")

    assert throttle.retry_after("user0@example.org", "10.0.0.9") == 0
    # Per IP-adres mag 4 keer zoveel; dat is nu bereikt.
    assert throttle.retry_after("nieuw@example.org", "10.0.0.1") > 0
