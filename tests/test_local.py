# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Tests for the local (stdio) MCP: plain or externally decrypted JSON file, top-level keys only, masked errors."""

import json
import shlex
import subprocess
import sys
from pathlib import Path

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError

from profile_mcp.local import LocalStore, build_local_server, decrypt_with_command, store_from_env

DATA = {"identity": {"full_name": "Alex Example", "national_id": "000"}, "health": {"allergies": "none"}}
MASKED = "could not read the local file"


@pytest.fixture
def store():
    """Build a store over a fake path whose decryptor returns the test data."""
    return LocalStore(Path("/x/sensitive.json"), decrypt=lambda p: DATA)


@pytest.fixture
def plain_file(tmp_path):
    """Write the test data to a plain JSON file and return its path."""
    f = tmp_path / "sensitive.json"
    f.write_text(json.dumps(DATA), encoding="utf-8")
    return f


@pytest.fixture
def fake_decryptor(tmp_path):
    """Build a tiny stand-in for sops/age/gpg: it prints the JSON file given as its LAST argument, plus what it saw."""
    script = tmp_path / "fake_decrypt.py"
    script.write_text(
        "import json, sys\n"
        "if '--fail' in sys.argv:\n"
        "    sys.stderr.write('secret-in-stderr /home/x/keys.txt')\n"
        "    sys.exit(3)\n"
        "data = json.load(open(sys.argv[-1], encoding='utf-8'))\n"
        "if '--wrap' in sys.argv:\n"
        "    data = {**data, '_args': sys.argv[1:-1]}\n"
        "print(json.dumps(data))\n",
        encoding="utf-8",
    )
    return f"{shlex.quote(sys.executable)} {shlex.quote(str(script))}"


def test_lists_top_level_sections(store):
    """List the top-level keys in sorted order."""
    assert store.list_sections() == ["health", "identity"]


def test_reads_section_as_json(store):
    """Return a section as JSON text."""
    assert json.loads(store.read_section("identity"))["full_name"] == "Alex Example"


@pytest.mark.parametrize(
    "name", ["", "../x", "national_id", "identity/national_id", "IDENTITY", "sops", "identity.full_name"]
)
def test_rejects_unknown_section(store, name):
    """Reject any name that is not a top-level key with ``KeyError``."""
    with pytest.raises(KeyError):
        store.read_section(name)


def test_plain_json_file_works_without_any_command(plain_file):
    """Read a plain JSON file without a decrypt command."""
    s = LocalStore(plain_file)
    assert s.list_sections() == ["health", "identity"]
    assert json.loads(s.read_section("health")) == {"allergies": "none"}


def test_section_value_can_be_any_json_value(tmp_path):
    """Return any JSON value, not only an object, as a section."""
    f = tmp_path / "v.json"
    f.write_text(json.dumps({"list": [1, 2], "text": "hello", "n": 3}), encoding="utf-8")
    s = LocalStore(f)
    assert json.loads(s.read_section("list")) == [1, 2]
    assert json.loads(s.read_section("text")) == "hello"


@pytest.mark.parametrize("content", ["[1, 2]", '"text"', "42", "null"])
def test_non_object_json_is_rejected(tmp_path, content):
    """Reject a file whose top level is not a JSON object."""
    f = tmp_path / "bad.json"
    f.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError):
        LocalStore(f).list_sections()
    with pytest.raises(ValueError):
        LocalStore(f).read_section("x")


async def test_non_object_json_via_tool_is_masked(tmp_path):
    """Mask the error when the file's top level is not an object."""
    f = tmp_path / "bad.json"
    f.write_text("[1, 2]", encoding="utf-8")
    async with Client(build_local_server(LocalStore(f))) as c:
        with pytest.raises(ToolError, match=MASKED):
            await c.call_tool("list_local_sections", {})


async def test_decrypt_error_does_not_leak_detail(tmp_path):
    """Hide the details of a decryption error from the tool caller."""

    def fails(p):
        """Raise an error whose message carries a secret and a path."""
        raise RuntimeError("secret-in-error /home/x/keys.txt")

    srv = build_local_server(LocalStore(tmp_path / "f", decrypt=fails))
    async with Client(srv) as c:
        for tool, args in (("list_local_sections", {}), ("read_local_section", {"name": "identity"})):
            with pytest.raises(ToolError, match=MASKED) as e:
                await c.call_tool(tool, args)
            assert "secret-in-error" not in str(e.value) and "keys.txt" not in str(e.value)


async def test_missing_and_invalid_files_are_masked(tmp_path):
    """Mask the error for a missing file and for invalid JSON, without revealing the path."""
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    for f in (tmp_path / "nope.json", bad):
        async with Client(build_local_server(LocalStore(f))) as c:
            with pytest.raises(ToolError, match=MASKED) as e:
                await c.call_tool("list_local_sections", {})
            assert str(tmp_path) not in str(e.value)


async def test_tools_through_a_client(store):
    """Expose the two tools through an MCP client and refuse an unknown section."""
    srv = build_local_server(store)
    async with Client(srv) as c:
        assert {t.name for t in await c.list_tools()} == {"list_local_sections", "read_local_section"}
        assert (await c.call_tool("list_local_sections", {})).data == ["health", "identity"]
        r = await c.call_tool("read_local_section", {"name": "health"})
        assert "allergies" in r.content[0].text
        with pytest.raises(ToolError, match="unknown section; use list_local_sections"):
            await c.call_tool("read_local_section", {"name": "../etc"})


def test_decrypt_with_command_passes_the_file_as_last_argument(plain_file, fake_decryptor):
    """Pass the file as the last argument, after the command's own arguments."""
    assert decrypt_with_command(plain_file, fake_decryptor + " --wrap --extra")["_args"] == ["--wrap", "--extra"]
    assert decrypt_with_command(plain_file, fake_decryptor)["identity"]["full_name"] == "Alex Example"


def test_decrypt_with_command_runs_without_a_shell(plain_file, fake_decryptor):
    # shell metacharacters stay plain arguments: with a shell, `;` would end the command and run `echo`
    """Run the decrypt command without a shell so metacharacters stay plain arguments."""
    out = decrypt_with_command(plain_file, fake_decryptor + " --wrap ; echo injected $HOME")
    assert out["_args"] == ["--wrap", ";", "echo", "injected", "$HOME"]


def test_decrypt_with_command_calls_subprocess_safely(monkeypatch, tmp_path):
    """Call subprocess without a shell, with a timeout and with the exit status checked."""
    seen = {}

    def fake_run(cmd, **kw):
        """Record the command and options and return the test data."""
        seen.update(cmd=cmd, kw=kw)
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(DATA), stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    f = tmp_path / "f.enc"
    assert decrypt_with_command(f, "tool -d --flag 'a b'") == DATA
    assert seen["cmd"] == ["tool", "-d", "--flag", "a b", str(f)]
    assert not seen["kw"].get("shell") and seen["kw"]["timeout"] > 0 and seen["kw"]["check"] is True


def test_decrypt_command_failure_raises(plain_file, fake_decryptor):
    """Raise when the decrypt command exits with an error."""
    with pytest.raises(subprocess.CalledProcessError):
        decrypt_with_command(plain_file, fake_decryptor + " --fail")


async def test_decrypt_command_failure_is_masked_in_the_tool(plain_file, fake_decryptor):
    """Keep the failing command's stderr out of the tool error."""
    store = LocalStore(plain_file, lambda p: decrypt_with_command(p, fake_decryptor + " --fail"))
    async with Client(build_local_server(store)) as c:
        with pytest.raises(ToolError, match=MASKED) as e:
            await c.call_tool("read_local_section", {"name": "identity"})
        assert "secret-in-stderr" not in str(e.value) and "keys.txt" not in str(e.value)


def test_store_from_env_plain(plain_file):
    """Build a store from the file variable alone."""
    s = store_from_env({"PROFILE_LOCAL_FILE": str(plain_file)})
    assert s.list_sections() == ["health", "identity"]


@pytest.mark.parametrize("cmd", ["", "   "])
def test_store_from_env_blank_command_means_plain(plain_file, cmd):
    """Treat a blank decrypt command as no command."""
    s = store_from_env({"PROFILE_LOCAL_FILE": str(plain_file), "PROFILE_LOCAL_DECRYPT_CMD": cmd})
    assert json.loads(s.read_section("health")) == {"allergies": "none"}


def test_store_from_env_with_decrypt_command(tmp_path, fake_decryptor):
    # the configured command (not the plain reader) is what produces the data
    """Produce the data with the configured decrypt command, not the plain reader."""
    enc = tmp_path / "sensitive.enc"
    enc.write_text(json.dumps(DATA), encoding="utf-8")
    s = store_from_env({"PROFILE_LOCAL_FILE": str(enc), "PROFILE_LOCAL_DECRYPT_CMD": fake_decryptor})
    assert s.list_sections() == ["health", "identity"]
    assert "allergies" in s.read_section("health")


def test_store_from_env_requires_the_file_variable():
    """Require the file variable."""
    with pytest.raises(KeyError):
        store_from_env({})


def test_the_local_server_runs_only_over_stdio():
    """Every ``.run`` call in ``local.py``, except ``subprocess.run``, asks for ``stdio``.

    The guidance asks authors of local servers to use ``stdio``, which only the client that launched the process
    can reach, instead of a network port that other local processes could call.
    """
    import ast

    import profile_mcp.local as local

    tree = ast.parse(Path(local.__file__).read_text(encoding="utf-8"))
    runs = [
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.Call)
        and getattr(n.func, "attr", "") == "run"
        and getattr(n.func.value, "id", "") != "subprocess"  # the decrypt command, not the server
    ]
    transports = [kw.value.value for call in runs for kw in call.keywords if kw.arg == "transport"]
    assert runs and transports == ["stdio"] * len(runs)
