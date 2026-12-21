# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Per-app grants: which app may read which sections, the access log, revocation.

Everything lives in the same encrypted storage as the OAuth proxy. A grant does NOT travel as an OAuth
scope: GitHub only returns its own scopes (see docs/adr/0002-consent-per-app-and-section.md).
"""

from __future__ import annotations

import asyncio
import hashlib
import time
from urllib.parse import urlparse

from key_value.aio.adapters.pydantic import PydanticAdapter
from pydantic import BaseModel, Field

from .redirects import clean_name

MAX_ACCESSES = 1000
MAX_UPSTREAMS = 200
PENDING_TTL = 15 * 60


def host_of(redirect_uri: str) -> str:
    """Return the lowercase host of a redirect URI, or an empty string if it has none."""
    return (urlparse(redirect_uri).hostname or "").lower()


def app_key(client_id: str, redirect_uri: str) -> str:
    """Identity of an app = client id + the host it returns to. A new host is a new app (asks consent again)."""
    return hashlib.sha256(f"{client_id}|{host_of(redirect_uri)}".encode()).hexdigest()[:32]


class Grant(BaseModel):
    """What one app may read: its identity, the sections it was granted and when it was last used."""

    key: str
    client_id: str
    host: str
    name: str
    sections: list[str]
    created: float
    updated: float
    last_access: float | None = None
    upstream_ids: list[str] = Field(default_factory=list)


class Access(BaseModel):
    """One entry of the access log: which app read which section, and when."""

    when: float
    key: str
    app: str
    section: str  # the section name, never its content


class _State(BaseModel):
    """Everything persisted under one key: all grants and the access log."""

    grants: dict[str, Grant] = Field(default_factory=dict)
    accesses: list[Access] = Field(default_factory=list)


class _Bind(BaseModel):
    """Maps an upstream token id back to the grant it belongs to."""

    key: str


class _Pending(BaseModel):
    """A consent choice waiting for the login to finish before it becomes a grant."""

    name: str
    sections: list[str]


def format_utc(epoch: float | None) -> str:
    """Format an epoch time as ``YYYY-MM-DD HH:MM:SS UTC``, or ``never`` for ``None``."""
    if epoch is None:
        return "never"
    return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(epoch)) + " UTC"


class GrantStore:
    """Persistent store of per-app grants, pending consents, token bindings and the access log."""

    def __init__(self, storage):
        """Wrap the given key-value storage in typed collections and create the write lock."""
        self._state = PydanticAdapter[_State](
            key_value=storage,
            pydantic_model=_State,
            default_collection="profile-grants",
            raise_on_validation_error=True,
        )
        self._binds = PydanticAdapter[_Bind](
            key_value=storage, pydantic_model=_Bind, default_collection="profile-binds", raise_on_validation_error=True
        )
        self._pending = PydanticAdapter[_Pending](
            key_value=storage,
            pydantic_model=_Pending,
            default_collection="profile-pending",
            raise_on_validation_error=True,
        )
        self._lock = asyncio.Lock()

    async def _load(self) -> _State:
        """Load the stored state, or an empty one on first use."""
        return await self._state.get(key="state") or _State()

    async def _save(self, state: _State) -> None:
        """Write the whole state back to storage."""
        await self._state.put(key="state", value=state)

    async def get(self, key: str) -> Grant | None:
        """Return the grant stored under an app key, or ``None``."""
        return (await self._load()).grants.get(key)

    async def list_all(self) -> list[Grant]:
        """Return every grant, oldest first."""
        return sorted((await self._load()).grants.values(), key=lambda g: g.created)

    async def grant(self, client_id: str, redirect_uri: str, name: str, sections: list[str]) -> Grant:
        """Create or replace the grant for an app, keeping its creation time, last access and bindings."""
        key = app_key(client_id, redirect_uri)
        now = time.time()
        async with self._lock:
            state = await self._load()
            prev = state.grants.get(key)
            g = Grant(
                key=key,
                client_id=client_id,
                host=host_of(redirect_uri),
                name=clean_name(name),
                sections=sorted(set(sections)),
                created=prev.created if prev else now,
                updated=now,
                last_access=prev.last_access if prev else None,
                upstream_ids=prev.upstream_ids if prev else [],
            )
            state.grants[key] = g
            await self._save(state)
        return g

    async def hold_pending(self, key: str, name: str, sections: list[str]) -> None:
        """Hold the consent choice until the login completes.

        It is held under `txn:<id>:<N>` (N only in the cookie of the browser that consented) and then under
        `code:<code>`; it becomes a grant only when the code is exchanged, after the login of the right
        account.
        """
        await self._pending.put(
            key=key, value=_Pending(name=clean_name(name), sections=sorted(set(sections))), ttl=PENDING_TTL
        )

    async def move_pending(self, src: str, dst: str) -> None:
        """Re-key a pending consent from ``src`` to ``dst``; do nothing if ``src`` is gone."""
        p = await self._pending.get(key=src)
        if p is not None:
            await self._pending.put(key=dst, value=p, ttl=PENDING_TTL)
            await self._pending.delete(key=src)

    async def consume_pending(self, key: str) -> _Pending | None:
        """Return a pending consent and delete it, so it can be used only once."""
        p = await self._pending.get(key=key)
        if p is not None:
            await self._pending.delete(key=key)
        return p

    async def update_sections(self, key: str, sections: list[str]) -> Grant | None:
        """Replace the sections of an existing grant; return it, or ``None`` if there is no such grant."""
        async with self._lock:
            state = await self._load()
            g = state.grants.get(key)
            if g is None:
                return None
            g.sections = sorted(set(sections))
            g.updated = time.time()
            await self._save(state)
            return g

    async def bind(self, upstream_id: str, key: str) -> None:
        """Link an upstream token id to a grant; raise ``KeyError`` if the grant does not exist."""
        async with self._lock:
            state = await self._load()
            g = state.grants.get(key)
            if g is None:
                raise KeyError(key)
            g.upstream_ids = (g.upstream_ids + [upstream_id])[-MAX_UPSTREAMS:]
            await self._save(state)
        await self._binds.put(key=upstream_id, value=_Bind(key=key))

    async def key_for_upstream(self, upstream_id: str) -> str | None:
        """Return the app key bound to an upstream token id, or ``None``."""
        b = await self._binds.get(key=upstream_id)
        return b.key if b else None

    async def remove(self, key: str) -> list[str]:
        """Delete the grant and its bindings; return the upstream ids so the proxy can end them."""
        async with self._lock:
            state = await self._load()
            g = state.grants.pop(key, None)
            if g is None:
                return []
            await self._save(state)
        for u in g.upstream_ids:
            await self._binds.delete(key=u)
        return list(g.upstream_ids)

    async def record_access(self, key: str, app: str, section: str) -> None:
        """Log that an app read a section and stamp the grant's last access; the log keeps the newest entries."""
        now = time.time()
        async with self._lock:
            state = await self._load()
            g = state.grants.get(key)
            if g is not None:
                g.last_access = now
            entry = Access(when=now, key=key, app=app[:80], section=section)
            state.accesses = (state.accesses + [entry])[-MAX_ACCESSES:]
            await self._save(state)

    async def accesses(self, key: str | None = None, limit: int = 50) -> list[Access]:
        """Return up to ``limit`` log entries, newest first, optionally only those of one app key."""
        items = [a for a in (await self._load()).accesses if key is None or a.key == key]
        return items[-limit:][::-1]
