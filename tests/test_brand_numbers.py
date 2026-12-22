# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Every number on the banner cards and in the READMEs is read from the code, and these tests pin it.

Claim-map: assets/brand/facts.json is produced by assets/brand/make_brand.py from the code; here each fact is
recomputed independently and compared with the file, the SVG cards and all five READMEs.
"""

import asyncio
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import httpx2 as httpx
import pytest
from fastmcp.server.auth.oauth_proxy.models import OAuthTransaction
from key_value.aio.stores.memory import MemoryStore

from profile_mcp.core import ProfileStore
from profile_mcp.panel import Panel, PanelConfig
from profile_mcp.server import DEFAULT_REDIRECT_URIS, build_server, make_provider

ROOT = Path(__file__).parent.parent
FACTS = json.loads((ROOT / "assets" / "brand" / "facts.json").read_text(encoding="utf-8"))
LANGS = ["en", "pt-BR", "es", "it", "he"]
READMES = {"en": "README.md", **{lang: f"README.{lang}.md" for lang in LANGS[1:]}}


def test_tool_count_matches_the_server():
    """Match the tool count in the facts file to the tools the server lists."""
    with tempfile.TemporaryDirectory() as d:
        mcp = build_server(
            ProfileStore(Path(d), Path(d)), None, "1", _insecure_test_mode=True, _check_override=lambda ctx: True
        )
        assert FACTS["tools"] == len(asyncio.run(mcp.list_tools())) == 4


async def _real_consent_screen(tmp: Path) -> str:
    """Return the page the owner really gets: /authorize's transaction -> owner login -> GET /consent."""
    (tmp / "profile").mkdir()
    for name in ("01-a", "02-b", "03-c"):
        (tmp / "profile" / f"{name}.md").write_text(f"# {name}\n", encoding="utf-8")
    store = ProfileStore(tmp / "profile", tmp / "proposals")
    env = {
        "PROFILE_GITHUB_CLIENT_ID": "id",
        "PROFILE_GITHUB_CLIENT_SECRET": "secret",
        "PROFILE_BASE_URL": "https://example.com",
        "PROFILE_JWT_SIGNING_KEY": "k" * 40,
        "PROFILE_OWNER_GITHUB_ID": "42",
    }
    prov = make_provider(env, store.list_sections, storage=MemoryStore())

    async def exchange(*_):
        """Stand in for the GitHub code exchange and return the owner id."""
        return "42"

    panel = Panel(
        PanelConfig(
            base_url="https://example.com",
            secret_key=env["PROFILE_JWT_SIGNING_KEY"],
            client_id="c",
            client_secret="s",
            allowed_id="42",
            grants=prov.grants,
            valid_sections=store.list_sections,
            revoke=prov.revoke_app,
            exchange=exchange,
        )
    )
    app = build_server(store, prov, "42", grants=prov.grants, panel=panel).http_app(path="/mcp")
    await prov._transaction_store.put(
        key="t1",
        value=OAuthTransaction(
            txn_id="t1",
            client_id="app",
            client_redirect_uri="https://app.example/cb",
            client_state="s",
            code_challenge=None,
            code_challenge_method="S256",
            scopes=["read:user"],
            created_at=time.time(),
        ),
        ttl=900,
    )
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="https://example.com") as c:
            r = await c.get("/panel", params={"consent": "t1"}, headers={"Sec-Fetch-Site": "same-origin"})
            state = parse_qs(urlparse(r.headers["location"]).query)["state"][0]
            await c.get("/auth/callback/panel", params={"code": "ok", "state": state})
            return (await c.get("/consent", params={"txn_id": "t1"})).text


def test_nothing_ticked_by_default_and_redirect_count():
    """Match the facts file to the real consent page and the built-in redirect count."""
    with tempfile.TemporaryDirectory() as d:
        page = asyncio.run(_real_consent_screen(Path(d)))
    boxes = re.findall(r"<input[^>]*type=\"checkbox\"[^>]*>", page)
    assert len(boxes) == 3  # the screen really lists the sections (this is the real owner-side page)
    assert FACTS["ticked_by_default"] == sum(" checked" in b for b in boxes) == 0
    assert FACTS["builtin_redirects"] == len(DEFAULT_REDIRECT_URIS)


def test_test_count_matches_the_suite():
    """Match the test count in the facts file to what pytest collects."""
    if not (ROOT / ".git").exists():
        pytest.skip("the count depends on the tracked files; no git metadata in an unpacked archive")
    out = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:warnings", "tests"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert FACTS["tests"] == int(re.search(r"(\d+) tests? collected", out).group(1))


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("theme", ["light", "dark"])
def test_cards_show_the_facts(lang, theme):
    """Show the four fact numbers on each banner card, reversed for right-to-left Hebrew."""
    svg = (ROOT / "assets" / "brand" / f"cards-{lang}-{theme}.svg").read_text(encoding="utf-8")
    shown = re.findall(r">(\d+)<", svg)  # the four big numbers, in card order
    expected = [str(FACTS[k]) for k in ("ticked_by_default", "tools", "builtin_redirects", "tests")]
    assert shown == (expected[::-1] if lang == "he" else expected)  # Hebrew cards run right to left


@pytest.mark.parametrize("lang", LANGS)
def test_readme_numbers_and_assets_agree(lang):
    """Check each README's test badge, embedded assets and language links."""
    text = (ROOT / READMES[lang]).read_text(encoding="utf-8")
    assert f"tests-{FACTS['tests']}" in text
    assert f"assets/brand/banner-{lang}-light.svg" in text and f"assets/brand/cards-{lang}-dark.svg" in text
    for ref in re.findall(r'(?:src|srcset)="([^"]+)"', text):  # every embedded asset exists
        assert (ROOT / ref).is_file(), ref
    for other in (READMES[x] for x in LANGS if x != lang):  # the language selector links the other four
        assert other in text, other


def test_readmes_have_the_same_numbers_and_sections():
    """Parity: same count of sections (##), same ``docs/`` files linked (anchors ignored), and the test count present."""
    per = {lang: (ROOT / READMES[lang]).read_text(encoding="utf-8") for lang in LANGS}
    sections = {lang: len(re.findall(r"^## ", t, flags=re.M)) for lang, t in per.items()}
    assert len(set(sections.values())) == 1, sections
    docs = {lang: sorted(set(re.findall(r"\((docs/[^)#]+)", t))) for lang, t in per.items()}
    assert all(d == docs["en"] for d in docs.values()), docs
    for lang, t in per.items():
        assert str(FACTS["tests"]) in t, lang
