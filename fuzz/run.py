# SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
# SPDX-License-Identifier: MIT
"""Atheris entry point: coverage-guided fuzzing of one target from ``fuzz/targets.py``.

Run: ``python fuzz/run.py <target> -runs=100000`` (Linux, Python 3.13, ``atheris`` installed).
Targets: redirect, proposal_text, proposal_file, descriptions. A crash or failed assertion exits non-zero.
"""

import sys

import atheris

with atheris.instrument_imports():
    import targets  # noqa: E402  (instrumented import must happen inside the context)


def main() -> None:
    """Pick the target named on the command line and hand control to Atheris."""
    name = sys.argv.pop(1)
    atheris.Setup(sys.argv, targets.TARGETS[name])
    atheris.Fuzz()


if __name__ == "__main__":
    main()
