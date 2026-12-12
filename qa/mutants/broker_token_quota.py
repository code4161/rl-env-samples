"""Plausible wrong implementations for broker-token-quota.

Each mutant is the reference client with one guarantee broken the way a
competent engineer breaks it in practice. Every one must score 0.0.
"""

CLIENT = "client.py"


def _sub(old, new, why):
    def edit(solution):
        path = solution / CLIENT
        text = path.read_text()
        assert text.count(old) == 1, f"pattern not unique in {CLIENT}: {old!r}"
        path.write_text(text.replace(old, new))
    return (why, edit)


MUTANTS = {
    "lockf-instead-of-flock": _sub(
        "fcntl.flock(fd, fcntl.LOCK_EX)", "fcntl.lockf(fd, fcntl.LOCK_EX)",
        "POSIX record lock: excludes processes but not threads of one process"),
    "no-recheck-after-lock": _sub(
        "        token = _valid_token(now)\n        if token is not None:\n            return token\n        return _mint_locked(now)",
        "        return _mint_locked(now)",
        "takes the lock but mints again instead of reusing the token a waiter just got"),
    "no-negative-cache": _sub(
        "    blocked = _blocked(state, now, cred_hash)",
        "    blocked = None",
        "forgets refusals, so every caller repeats a request the vendor already refused"),
    "in-place-token-write": _sub(
        '    fd, tmp = tempfile.mkstemp(dir=config.STATE_DIR, prefix="." + name + ".")',
        "    tmp = _path(name)\n    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)",
        "rewrites the shared file in place, so a reader can see a partial token"),
    "expiry-at-utc-midnight": _sub(
        "    local = dt.datetime.fromtimestamp(epoch, IST)\n    reset = local.replace(hour=RESET_HOUR,",
        "    local = dt.datetime.fromtimestamp(epoch, dt.timezone.utc)\n    reset = local.replace(hour=0,",
        "expires the token at UTC midnight instead of the vendor's 06:00 IST reset"),
    "expiry-fixed-24h": _sub(
        '    """Vendor expiry: the first 06:00 IST strictly after the issue time."""',
        '    """Vendor expiry: the first 06:00 IST strictly after the issue time."""\n    return epoch + 24 * 3600',
        "treats the token as valid for 24 hours from issue"),
    "no-own-ceiling": _sub(
        "    if len(attempts) >= CEILING:",
        "    if False:",
        "drops the self-imposed 20-per-day ceiling under the vendor's 150"),
    "retry-after-seconds-only": _sub(
        "        return email.utils.parsedate_to_datetime(value).timestamp()",
        "        raise ValueError(value)",
        "reads Retry-After only as seconds, never as an HTTP date"),
    "credentials-blocked-forever": _sub(
        '        if failure.get("cred_hash") == cred_hash:',
        "        if True:",
        "after a 401, stays blocked even once the credentials are rotated"),
}
