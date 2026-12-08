import time
from threading import Lock

MAX_FAILURES = 5
WINDOW_SECONDS = 15 * 60

_failures = {}
_lock = Lock()


def _prune(key, now):
    attempts = [t for t in _failures.get(key, []) if now - t < WINDOW_SECONDS]
    if attempts:
        _failures[key] = attempts
    else:
        _failures.pop(key, None)
    return attempts


def is_limited(key):
    with _lock:
        return len(_prune(key, time.time())) >= MAX_FAILURES


def record_failure(key):
    with _lock:
        now = time.time()
        attempts = _prune(key, now)
        attempts.append(now)
        _failures[key] = attempts


def reset(key):
    with _lock:
        _failures.pop(key, None)


IP_MAX_FAILURES = 20


def is_ip_limited(ip):
    return len(_prune("ip:" + ip, time.time())) >= IP_MAX_FAILURES


def record_ip_failure(ip):
    record_failure("ip:" + ip)
