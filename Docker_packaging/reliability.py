"""Reliability toolkit: request IDs, errors, retry + backoff, timeouts, rate limits, cache, fault injection."""
import contextvars
import copy
import json
import logging
import os
import re
import sys
import threading
import time
import uuid
from collections import OrderedDict, deque
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout

# =====================================================================
# Step 5: request IDs + structured logs
# =====================================================================
request_id = contextvars.ContextVar("request_id", default="-")
current_agent = contextvars.ContextVar("current_agent", default="-")
EVENTS = []                                    # in-memory copy of every log event (for reports and tests)
log = logging.getLogger("reliability")


def new_request_id():
    return "req-" + uuid.uuid4().hex[:8]

def setup_logging(path=None, level="INFO"):
    """No path: log to stdout, which is where Docker collects logs (docker logs)."""
    if not log.handlers:
        if path:
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        handler = logging.FileHandler(path) if path else logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(message)s"))   # one JSON object per line
        log.addHandler(handler)
        log.setLevel(level)

def event(name, **fields):
    rec = {"ts": round(time.time(), 3), "request_id": request_id.get(), "agent": current_agent.get(),
           "event": name, **fields}
    EVENTS.append(rec)
    log.info(json.dumps(rec, default=str))
    return rec


# =====================================================================
# Step 6: error types: every failure becomes one of these
# =====================================================================
class AgentError(Exception):
    kind, retryable = "unknown", False

    def __init__(self, message="", retry_after=None):
        super().__init__(message)
        self.retry_after = retry_after


class RateLimited(AgentError):
    kind, retryable = "rate_limit", True


class Timeout(AgentError):
    kind, retryable = "timeout", True


class Unavailable(AgentError):
    kind, retryable = "unavailable", True


class InvalidResponse(AgentError):
    kind, retryable = "invalid_response", True       # the next try often returns valid output


class BadRequest(AgentError):
    kind, retryable = "bad_request", False           # our fault (bad key, bad input): retrying won't help


SECRET = re.compile(r"gsk_[A-Za-z0-9]+|sk-[A-Za-z0-9_-]+|pk-lf-[0-9a-f-]+")


def safe_message(e):
    """Short, key-free text that is safe to log."""
    return SECRET.sub("[REDACTED]", f"{type(e).__name__}: {e}")[:200]


def _status(e):
    return getattr(e, "status_code", None) or getattr(getattr(e, "response", None), "status_code", None)


def _retry_after(e):
    try:
        return float(e.response.headers.get("retry-after"))
    except (AttributeError, TypeError, ValueError):
        return None


def classify(e):
    """Map any exception (Groq, httpx, Chroma, Pydantic, ours) to one AgentError."""
    if isinstance(e, AgentError):
        return e
    name, msg, status = type(e).__name__, str(e).lower(), _status(e)
    text = safe_message(e)
    if status == 429 or "ratelimit" in name.lower() or "rate limit" in msg:
        return RateLimited(text, retry_after=_retry_after(e))
    if isinstance(e, (TimeoutError, FutureTimeout)) or "timeout" in name.lower():
        return Timeout(text)
    if isinstance(e, ConnectionError) or "connection" in name.lower() or (status and status >= 500):
        return Unavailable(text)
    if status == 400 and ("called a tool" in msg or "json" in msg):  # gpt-oss glitches (seen on Day 22)
        return InvalidResponse(text)
    if status and 400 <= status < 500:
        return BadRequest(text)
    if isinstance(e, (ValueError, KeyError, TypeError)):      # incl. Pydantic ValidationError, bad JSON
        return InvalidResponse(text)
    return AgentError(text)


# =====================================================================
# Steps 1, 2, 4: retry with exponential backoff, rate-limit aware
# =====================================================================
BACKOFF_BASE, BACKOFF_CAP = 1, 8     # waits: 1s, 2s, 4s (capped at 8s)
MAX_ATTEMPTS = 4                     # 1 try + 3 retries
MAX_RETRY_AFTER = 30                 # wait at most this long for a rate limit; longer = quota gone
sleep = time.sleep                   # tests replace this to run instantly


def backoff(attempt):
    return min(BACKOFF_CAP, BACKOFF_BASE * 2 ** (attempt - 1))


def retry(fn, op, attempts=MAX_ATTEMPTS):
    for attempt in range(1, attempts + 1):
        event("call", op=op, attempt=attempt)
        try:
            result = fn()
            if attempt > 1:
                event("recovered", op=op, attempt=attempt)
            return result
        except Exception as raw:
            err = classify(raw)
            event("error", op=op, attempt=attempt, kind=err.kind, retryable=err.retryable,
                  message=safe_message(raw))
            if not err.retryable or attempt == attempts:
                raise err from raw
            wait = backoff(attempt)
            if err.kind == "rate_limit" and err.retry_after:
                if err.retry_after > MAX_RETRY_AFTER:          # daily quota, not a short burst
                    event("give_up", op=op, reason=f"retry-after {err.retry_after:.0f}s too long")
                    raise err from raw
                wait = max(wait, err.retry_after)              # the server told us how long
            event("retry", op=op, attempt=attempt, wait=wait)
            sleep(wait)


# =====================================================================
# Step 3: timeouts
# =====================================================================
TIMEOUTS = {"llm": 30, "vector_search": 5, "keyword_search": 5}   # seconds per single attempt
_pool = ThreadPoolExecutor(max_workers=8)


def with_timeout(fn, seconds):
    ctx = contextvars.copy_context()                  # keep request_id inside the worker thread
    future = _pool.submit(ctx.run, fn)
    try:
        return future.result(timeout=seconds)
    except FutureTimeout:
        raise Timeout(f"took longer than {seconds}s") from None


# =====================================================================
# Step 4: client-side rate limiter (stay under the provider's limit)
# =====================================================================
class RateLimiter:
    def __init__(self, max_calls, per_seconds, clock=time.monotonic):
        self.max_calls, self.per, self.clock = max_calls, per_seconds, clock
        self.calls = deque()
        self.lock = threading.Lock()

    def acquire(self):
        while True:
            with self.lock:
                now = self.clock()
                while self.calls and now - self.calls[0] >= self.per:
                    self.calls.popleft()
                if len(self.calls) < self.max_calls:
                    self.calls.append(now)
                    return
                wait = self.per - (now - self.calls[0])
            event("throttled", wait=round(wait, 2))
            sleep(wait)


llm_limiter = RateLimiter(max_calls=20, per_seconds=60)   # Groq free tier allows 30/min; keep headroom


# =====================================================================
# Step 8: cache for read-only operations
# =====================================================================
class TTLCache:
    def __init__(self, maxsize=256, ttl=3600, clock=time.monotonic):
        self.maxsize, self.ttl, self.clock = maxsize, ttl, clock
        self.data = OrderedDict()
        self.hits = self.misses = 0
        self.lock = threading.Lock()

    def get(self, key):
        with self.lock:
            item = self.data.get(key)
            if item and self.clock() - item[0] < self.ttl:
                self.data.move_to_end(key)
                self.hits += 1
                return True, copy.deepcopy(item[1])    # a copy, so callers can't change the cache
            self.data.pop(key, None)
            self.misses += 1
            return False, None

    def set(self, key, value):
        with self.lock:
            self.data[key] = (self.clock(), copy.deepcopy(value))
            self.data.move_to_end(key)
            while len(self.data) > self.maxsize:
                self.data.popitem(last=False)          # drop the least recently used

    def clear(self):
        with self.lock:
            self.data.clear()
            self.hits = self.misses = 0


cache = TTLCache()


# =====================================================================
# Step 9: fault injection (simulate failures on purpose)
# =====================================================================
FAULTS = {}               # op or agent.op -> faults to raise, in order, e.g. {"llm": ["rate_limit"]}
_faults_lock = threading.Lock()


def set_faults(faults):
    with _faults_lock:
        FAULTS.clear()
        FAULTS.update({op: list(f) for op, f in (faults or {}).items()})


def inject(op):
    with _faults_lock:
        queue = FAULTS.get(f"{current_agent.get()}.{op}") or FAULTS.get(op)   # "designer.llm" beats "llm"
        fault = queue.pop(0) if queue else None
    if fault is None:
        return
    event("fault_injected", op=op, fault=fault)
    if fault == "hang":
        time.sleep(TIMEOUTS[op] + 1)                   # really hang, so the timeout really fires
    elif fault == "rate_limit":
        raise RateLimited("simulated 429", retry_after=1)
    elif fault == "quota":
        raise RateLimited("simulated daily quota", retry_after=3600)
    elif fault == "unavailable":
        raise ConnectionError("simulated outage")
    elif fault == "invalid":
        raise ValueError("simulated invalid JSON")
    elif fault == "auth":
        raise BadRequest("simulated 401 invalid API key")


# =====================================================================
# The one entry point: every LLM and tool call goes through here
# =====================================================================
def call(op, fn, *args, cache_key=None, **kwargs):
    """cache -> rate limit -> timeout -> retry with backoff."""
    if cache_key is not None:
        hit, value = cache.get(cache_key)
        if hit:
            event("cache_hit", op=op)
            return value

    def work():
        inject(op)                                     # does nothing unless a test set a fault
        return fn(*args, **kwargs)

    def attempt():
        if op == "llm":
            llm_limiter.acquire()
        return with_timeout(work, TIMEOUTS[op])

    result = retry(attempt, op)
    if cache_key is not None:
        cache.set(cache_key, result)                   # only successes are cached
    return result
