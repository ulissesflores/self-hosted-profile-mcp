# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Return addresses (OAuth redirect URIs) released by the owner, and blocked connection attempts.

The fixed list in the code (DEFAULT_REDIRECT_URIS) always applies; the list stored on the server ONLY ADDS.
Releasing an address grants nothing: the app still goes through the section screen and the GitHub login.
A blocked attempt stores only the address, the name/id the client declared and the time (never a token
or content). Any client on the internet can feed attempts, so: a cap, dedupe, a 7-day expiry, and the
panel shows the name as "declared, not verified".
"""

from __future__ import annotations

import asyncio
import hashlib
import re
import time
import unicodedata
from urllib.parse import urlparse

from key_value.aio.adapters.pydantic import PydanticAdapter
from pydantic import BaseModel, Field

MAX_URI = 300
MAX_ALLOWED = 50
MAX_ATTEMPTS = 50
ATTEMPT_TTL = 7 * 86400
REPEAT_SECONDS = 60  # a repeated attempt inside this window does not rewrite the storage
_LOOPBACK = {"localhost", "127.0.0.1"}
_HOST = re.compile(r"^[a-z0-9]([a-z0-9.-]*[a-z0-9])?$")


def validate_redirect(uri: str) -> str:
    """Return the normalized address (lowercase scheme and host) or raise ValueError with the reason."""
    if not isinstance(uri, str):
        raise ValueError("invalid address")
    u = uri.strip()
    if not u or len(u) > MAX_URI:
        raise ValueError(f"address is empty or longer than {MAX_URI} characters")
    if not u.isascii() or any(c.isspace() or ord(c) < 32 or c in '\\"<>' for c in u):
        raise ValueError("address has a character that is not allowed (ASCII only; use punycode for domains)")
    if "*" in u or any(c in u for c in "[];"):
        raise ValueError("wildcards (*) and the characters [ ] ; are not allowed")
    if "#" in u:
        raise ValueError("a return address cannot have a fragment (#)")
    try:
        p = urlparse(u)
        port = p.port
    except ValueError:
        raise ValueError("malformed address") from None
    host = (p.hostname or "").lower()
    if p.scheme.lower() not in ("https", "http") or not host:
        raise ValueError("use https://domain/path")
    if p.username is not None or p.password is not None or "@" in p.netloc:
        raise ValueError("an address with user/password (@) is not allowed")
    if not _HOST.match(host) or ".." in host:
        raise ValueError("invalid domain")
    loop = host in _LOOPBACK or host.endswith(".localhost") or host.startswith("127.")
    if p.scheme.lower() == "http":
        if host not in _LOOPBACK:
            raise ValueError("http is only accepted for localhost and 127.0.0.1")
        if p.path in ("", "/"):
            raise ValueError("a local address needs a path (e.g. http://localhost:8080/callback)")
    elif loop or re.fullmatch(r"[0-9.]+", host):
        raise ValueError("https does not accept localhost or an IP number; use the app's domain")
    if port is not None and not (1 <= port <= 65535):
        raise ValueError("invalid port")
    if any(seg in ("..", ".") for seg in p.path.split("/")):
        raise ValueError("a path with . or .. is not allowed")
    scheme, _, rest = u.partition("://")  # scheme and domain lowercase; the rest stays as given
    return f"{scheme.lower()}://{p.netloc.lower()}{rest[len(p.netloc) :]}"


def clean_name(name: str) -> str:
    """Drop control and format characters (e.g. U+202E, which reverses text on screen)."""
    return "".join(c for c in (name or "") if unicodedata.category(c) not in ("Cc", "Cf"))[:80]


def attempt_id(uri: str) -> str:
    """Return the short stable id of a blocked attempt, derived from its address."""
    return hashlib.sha256(uri.encode()).hexdigest()[:16]


class Allowed(BaseModel):
    """A return address the owner released, with its host and when it was released."""

    uri: str
    host: str
    created: float


class Attempt(BaseModel):
    """A blocked connection attempt: the address, what the client declared about itself, and how often."""

    id: str
    uri: str
    host: str
    client_id: str  # declared by the client; may be a URL (CIMD). Not verified.
    name: str
    when: float
    times: int = 1


class _State(BaseModel):
    """Everything persisted under one key: released addresses and blocked attempts."""

    allowed: dict[str, Allowed] = Field(default_factory=dict)
    attempts: dict[str, Attempt] = Field(default_factory=dict)


class RedirectStore:
    """Persistent store of released return addresses and the blocked attempts waiting for review."""

    def __init__(self, storage):
        """Wrap the given key-value storage in a typed collection and create the write lock."""
        self._state = PydanticAdapter[_State](
            key_value=storage,
            pydantic_model=_State,
            default_collection="profile-redirects",
            raise_on_validation_error=True,
        )
        self._lock = asyncio.Lock()

    async def _load(self) -> _State:
        """Load the stored state, dropping attempts older than the expiry."""
        state = await self._state.get(key="state") or _State()
        cutoff = time.time() - ATTEMPT_TTL
        state.attempts = {k: t for k, t in state.attempts.items() if t.when >= cutoff}
        return state

    async def _save(self, state: _State) -> None:
        """Write the whole state back to storage."""
        await self._state.put(key="state", value=state)

    async def allowed(self) -> list[Allowed]:
        """Return the released addresses, oldest first."""
        return sorted((await self._load()).allowed.values(), key=lambda x: x.created)

    async def attempts(self) -> list[Attempt]:
        """Return the blocked attempts, newest first."""
        return sorted((await self._load()).attempts.values(), key=lambda t: -t.when)

    async def attempt(self, tid: str) -> Attempt | None:
        """Return one blocked attempt by id, or ``None``."""
        return (await self._load()).attempts.get(tid)

    async def record_attempt(self, uri: str, client_id: str, name: str) -> bool:
        """Store a blocked attempt. An address the validation would refuse is not stored (cannot be allowed)."""
        try:
            uri = validate_redirect(uri)
        except ValueError:
            return False
        now = time.time()
        tid = attempt_id(uri)
        async with self._lock:
            state = await self._load()
            if uri in state.allowed:
                return False
            prev = state.attempts.get(tid)
            if prev is not None and now - prev.when < REPEAT_SECONDS:  # per address: a new client_id on every /register
                return False
            if prev is None and len(state.attempts) >= MAX_ATTEMPTS:  # full: refuse the new one, never evict the old
                return False
            state.attempts[tid] = Attempt(
                id=tid,
                uri=uri,
                host=(urlparse(uri).hostname or "").lower(),
                client_id=client_id[:200],
                name=clean_name(name),
                when=now,
                times=(prev.times + 1 if prev else 1),
            )
            await self._save(state)
        return True

    async def allow(self, uri: str) -> Allowed:
        """Release a validated address and clear its blocked attempt.

        Raise ``ValueError`` if the address is invalid or the limit of released addresses is reached.
        """
        uri = validate_redirect(uri)
        async with self._lock:
            state = await self._load()
            if uri not in state.allowed and len(state.allowed) >= MAX_ALLOWED:
                raise ValueError(f"limit of {MAX_ALLOWED} allowed addresses; remove one")
            item = state.allowed.get(uri) or Allowed(
                uri=uri, host=(urlparse(uri).hostname or "").lower(), created=time.time()
            )
            state.allowed[uri] = item
            state.attempts.pop(attempt_id(uri), None)
            await self._save(state)
        return item

    async def dismiss(self, tid: str) -> bool:
        """Delete one blocked attempt; return whether it existed."""
        async with self._lock:
            state = await self._load()
            ok = state.attempts.pop(tid, None) is not None
            await self._save(state)
        return ok

    async def dismiss_all(self) -> int:
        """Delete every blocked attempt and return how many there were."""
        async with self._lock:
            state = await self._load()
            n = len(state.attempts)
            state.attempts = {}
            await self._save(state)
        return n

    async def remove(self, uri: str) -> bool:
        """Withdraw a released address; return whether it was on the list."""
        async with self._lock:
            state = await self._load()
            ok = state.allowed.pop(uri, None) is not None
            await self._save(state)
        return ok
