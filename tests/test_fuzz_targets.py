# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""The fuzz targets hold on random bytes (a local smoke test of what the Atheris job runs at scale)."""

import sys
from pathlib import Path

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fuzz"))
import targets  # noqa: E402

SEEDS = {
    "redirect": [b"https://claude.ai/api/mcp/auth_callback", b"http://localhost:8080/cb", b"https://a.b/%2e%2e/"],
    "proposal_text": [b"name: Alex 123.456.789-09", b"\xe2\x80\xae\x00 evil"],
    "proposal_file": [b"fact ``` with `fence` and ````` more"],
    "descriptions": [b'{"01-about-me": {"text": "About", "sensitivity": "low"}}', b"[]", b"\xff\xfe"],
}


@pytest.mark.parametrize("name", sorted(targets.TARGETS))
def test_target_holds_on_random_bytes(name: str) -> None:
    """Hypothesis feeds each target arbitrary bytes plus the seed inputs; none may break an invariant."""
    target = targets.TARGETS[name]

    @settings(max_examples=150, deadline=None, suppress_health_check=[HealthCheck.too_slow])
    @given(data=st.binary(max_size=400))
    def run(data: bytes) -> None:
        """Feed one random input to the target."""
        target(data)

    for seed in SEEDS[name]:
        target(seed)
    run()
