# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Measure what an anonymous visitor learns from the consent screen, with and without the owner gate.

The owner gate (ADR 0009) draws the section checkboxes only for a browser that holds an owner session. This
script measures its effect as a declared *ablation*: the same inputs are sent to two builds of the server, the
repository as it is and a temporary copy of ``src/`` with ``ablation/no-owner-gate.patch`` applied (the patch
removes the gate and nothing else). No earlier public version of the project exists, so the comparison is an
ablation and is never described as a measured older release.

Inputs: random profiles drawn from fixed seeds (``SEEDS``); each has 3 to 12 sections whose names and
descriptions are high-entropy tokens, so a token found in a page can only have come from the profile. For each
profile an anonymous browser (no cookies) requests ``GET /consent?txn_id=<id>`` and ``POST /consent`` with the
"approve" action.

Outputs: ``data/surface.json`` (written with ``--write``, compared with ``--check``): per build and per seed, the
status code, the response size in bytes, the number of section checkboxes, and how many of the profile's section
names and description tokens appear in the page. Nothing in the output depends on the machine or the clock.

Run::

    uv run python scripts/measure_surface.py --check    # recompute and compare with data/surface.json
    uv run python scripts/measure_surface.py --write    # recompute and rewrite data/surface.json

Status: post hoc measurement of a design decision already taken (ADR 0009); the claim it supports is in
``data/paper_numbers.json`` (keys ``surface.*``).
Author: Carlos Ulisses Flores (ORCID 0000-0002-6034-7765). Repository:
https://github.com/ulissesflores/self-hosted-profile-mcp
"""

from __future__ import annotations

import argparse
import asyncio
import json
import random
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "surface.json"
PATCH = ROOT / "ablation" / "no-owner-gate.patch"
SEEDS = tuple(range(20))
DESCRIPTION_TOKENS = 3  # high-entropy tokens in each section description
BASE_URL = "https://example.com"
CALLBACK = "https://app.example/cb"
ENV = {
    "PROFILE_GITHUB_CLIENT_ID": "id",
    "PROFILE_GITHUB_CLIENT_SECRET": "secret",
    "PROFILE_BASE_URL": BASE_URL,
    "PROFILE_JWT_SIGNING_KEY": "k" * 40,
    "PROFILE_OWNER_GITHUB_ID": "42",
}


def make_profile(seed: int, root: Path) -> tuple[Path, Path, list[str], dict[str, dict], list[str]]:
    """Write a random profile for ``seed`` and return its folders, section names, descriptions and tokens.

    Parameters
    ----------
    seed : int
        Seed of the pseudo-random generator; the same seed always gives the same profile.
    root : pathlib.Path
        Empty folder that receives ``profile/`` and ``proposals/``.

    Returns
    -------
    tuple
        ``(profile_dir, proposals_dir, section_names, descriptions, description_tokens)``.
    """
    rng = random.Random(seed)
    profile, proposals = root / "profile", root / "proposals"
    profile.mkdir()
    proposals.mkdir()
    names: list[str] = []
    descriptions: dict[str, dict] = {}
    tokens: list[str] = []
    for i in range(rng.randint(3, 12)):
        name = f"{i + 1:02d}-zq{rng.getrandbits(48):012x}"
        words = [f"zk{rng.getrandbits(48):012x}" for _ in range(DESCRIPTION_TOKENS)]
        (profile / f"{name}.md").write_text(f"# {name}\n", encoding="utf-8")
        names.append(name)
        descriptions[name] = {
            "text": " ".join(words),
            "sensitivity": rng.choice(["low", "medium", "high"]),
            "attention": rng.random() < 0.5,
        }
        tokens.extend(words)
    return profile, proposals, names, descriptions, tokens


async def _measure_one(seed: int, workdir: Path) -> dict:
    """Build a server for the profile of ``seed`` and probe it as an anonymous browser."""
    import httpx2 as httpx
    from fastmcp.server.auth.oauth_proxy.models import OAuthTransaction
    from key_value.aio.stores.memory import MemoryStore

    from profile_mcp.core import ProfileStore
    from profile_mcp.panel import Panel, PanelConfig
    from profile_mcp.server import build_server, make_provider

    profile, proposals, names, descriptions, tokens = make_profile(seed, workdir)
    store = ProfileStore(profile, proposals)
    prov = make_provider(ENV, store.list_sections, storage=MemoryStore(), descriptions=descriptions)

    async def exchange(*_args):
        """Stand in for the GitHub code exchange, which an anonymous visitor never reaches."""
        return None

    panel = Panel(
        PanelConfig(
            base_url=BASE_URL,
            secret_key=ENV["PROFILE_JWT_SIGNING_KEY"],
            client_id="cid",
            client_secret="secret",
            allowed_id="42",
            grants=prov.grants,
            valid_sections=store.list_sections,
            revoke=prov.revoke_app,
            exchange=exchange,
            descriptions=descriptions,
        )
    )
    app = build_server(store, prov, "42", grants=prov.grants, panel=panel).http_app(path="/mcp")
    await prov._transaction_store.put(
        key="t1",
        value=OAuthTransaction(
            txn_id="t1",
            client_id="app1",
            client_redirect_uri=CALLBACK,
            client_state="s",
            code_challenge=None,
            code_challenge_method="S256",
            scopes=["read:user"],
            created_at=time.time(),
        ),
        ttl=900,
    )
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=BASE_URL) as c:
        page = await c.get("/consent", params={"txn_id": "t1"})
        post = await c.post("/consent", data={"action": "approve", "txn_id": "t1", "sec": names[0]})
    text = page.text
    return {
        "sections": len(names),
        "get_status": page.status_code,
        "get_bytes": len(page.content),
        "checkboxes": text.count('name="sec"'),
        "names_visible": sum(n in text for n in names),
        "tokens_visible": sum(t in text for t in tokens),
        "post_approve_status": post.status_code,
    }


def run_child(src: Path) -> dict:
    """Measure every seed against the ``profile_mcp`` package found in ``src`` and return the summary."""
    sys.path.insert(0, str(src))
    import profile_mcp

    if Path(profile_mcp.__file__).resolve().parent.parent != src.resolve():
        raise RuntimeError(f"profile_mcp was imported from {profile_mcp.__file__}, not from {src}")
    rows = []
    for seed in SEEDS:
        with tempfile.TemporaryDirectory() as tmp:
            rows.append(asyncio.run(_measure_one(seed, Path(tmp))))
    return {
        "seeds": len(rows),
        "sections_per_seed": [r["sections"] for r in rows],
        "sections_total": sum(r["sections"] for r in rows),
        "get_status": sorted({r["get_status"] for r in rows}),
        "get_bytes": [r["get_bytes"] for r in rows],
        "get_bytes_min": min(r["get_bytes"] for r in rows),
        "get_bytes_max": max(r["get_bytes"] for r in rows),
        "checkboxes_total": sum(r["checkboxes"] for r in rows),
        "names_visible_total": sum(r["names_visible"] for r in rows),
        "tokens_visible_total": sum(r["tokens_visible"] for r in rows),
        "tokens_possible_total": sum(r["sections"] for r in rows) * DESCRIPTION_TOKENS,
        "post_approve_status": sorted({r["post_approve_status"] for r in rows}),
    }


def _child(src: Path) -> dict:
    """Run :func:`run_child` in a fresh interpreter so each build is imported from its own folder."""
    out = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--child", str(src)],
        capture_output=True,
        text=True,
        check=True,
        cwd=ROOT,
    ).stdout
    return json.loads(out.strip().splitlines()[-1])


def measure() -> dict:
    """Return the measurement for the repository build and for the build with the ablation patch applied."""
    with tempfile.TemporaryDirectory() as tmp:
        ablated = Path(tmp) / "src"
        shutil.copytree(ROOT / "src", ablated, ignore=shutil.ignore_patterns("__pycache__"))
        subprocess.run(["git", "apply", "--unsafe-paths", str(PATCH)], cwd=tmp, check=True)
        return {
            "method": "ablation: ablation/no-owner-gate.patch removes the owner gate of ADR 0009 and nothing else",
            "seeds": list(SEEDS),
            "with_gate": _child(ROOT / "src"),
            "without_gate": _child(ablated),
        }


def render(result: dict) -> str:
    """Return ``result`` as the canonical JSON text stored in ``data/surface.json``."""
    return json.dumps(result, indent=2, sort_keys=True) + "\n"


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point; return the process exit code."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help="rewrite data/surface.json")
    ap.add_argument("--check", action="store_true", help="exit 1 if the recomputed result differs from the file")
    ap.add_argument("--child", type=Path, help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    if args.child:
        print(json.dumps(run_child(args.child)))
        return 0
    text = render(measure())
    if args.write:
        OUT.write_text(text, encoding="utf-8")
        print(f"wrote {OUT.relative_to(ROOT)}")
        return 0
    if args.check:
        same = OUT.read_text(encoding="utf-8") == text
        print("surface: matches data/surface.json" if same else "surface: DIFFERS from data/surface.json")
        return 0 if same else 1
    print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
