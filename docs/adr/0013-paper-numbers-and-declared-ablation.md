# 0013. Numbers come from scripts, and the "before" is a declared ablation

Status: Accepted

## Context

A technical note about this project will quote numbers: how much an anonymous visitor can read before the owner
signs in, how the eleven threats of the MCP security page map to tests, how much fuzzing runs. A number typed
into a paper can drift away from the code. There is also no earlier public version to measure: the first public
commit already contains the owner gate of [ADR 0009](0009-sections-only-after-owner-login.md), so "before the
fix" cannot be measured from the published history.

## Decision

- Every number the paper may cite is produced by a script in `scripts/` (`measure_surface.py`,
  `measure_threats.py`, `measure_fuzz.py`), written to a file in `data/`, and listed in `data/paper_numbers.json`
  with the SHA-256 of the script and of the file. `tests/test_paper_numbers.py` recomputes every measurement and
  fails if code, data or the list disagree. A hash alone proves nothing changed; the recomputation is what shows
  the script produces the number.
- The comparison for the owner gate is an **ablation**: `ablation/no-owner-gate.patch` removes the gate and
  nothing else, it is applied to a temporary copy of `src/`, and both builds receive the same inputs from the
  same seeds. The text says "ablation" and never "older version measured". A test checks that the patch still
  applies, so the ablation cannot rot.
- The threat matrix cites only tests that exist (checked by parsing `tests/`), and a threat is "covered" only
  when every requirement the page states for a server like this one has a test. Behaviour that comes from the
  pinned framework and is not tested here is labelled "inherited", never "covered". Requirements the page puts
  on clients are labelled "out of scope" with the reason.
- The fuzzing figure that counts is the number configured in CI, read from the workflow file. The Atheris job
  runs only on Linux, so the local script replays seeded random inputs as a smoke test and says so.

## Alternatives considered

- **Type the numbers into the paper and test them later.** Cheap, and exactly how numbers go stale.
- **Measure "before and after" from an old commit.** The only one without the gate was never
  published, so a reader of the public history could not check it.
- **Count every threat that has a mitigation as covered.** Flattering and not checkable.

## Consequences

- Adding or removing a test changes `tests.collected` in `data/paper_numbers.json`; the file is regenerated in
  the same change, and the paper quotes the count of the sealed suite.
- The ablation measures one design decision (the display gate). It does not measure how likely an attacker is
  to find the screen, and the paper must not claim it does.
- Two requirements of the MCP page had no test before this change (framing of the consent screen, refusal of a
  token this server did not issue); tests for both were added so the matrix could say "covered" honestly.

## Amendment 2026-12-21

- The surface measurement no longer plants a transaction in the store. Each profile walks the real chain
  `POST /register` -> `GET /authorize` -> `GET /consent` (and `POST /consent` with "approve") through the HTTP
  application, and the script stops with an error if a stage does not answer as expected; `data/surface.json`
  records the stages and their statuses (3 of 3). Byte sizes changed with it: the page is now the one a real
  transaction produces (333 bytes with the gate; 14,382 to 16,934 without), not the one built around a planted id.
- "Same size" and "same content" are different claims. The file now also holds the SHA-256 of each page body with
  the three random values of the run masked (transaction id, client id, CSRF token); the page with the gate is
  one and the same for all 20 profiles, the page without it is a different one for each.
- The threat `state-handle-hijacking` moved from "covered" to "out of scope". The page's attack needs a handle
  that a tool result carries and a tool argument returns; none of the four tools does that
  (`tests/test_no_state_handles.py` pins the arguments), and the four tests cited before were about the consent
  choice of the OAuth flow, which is tested under `confused-deputy`. Covered threats: 3 -> 2.

## Note added on 2026-12-22

The first point of the decision has two exceptions in `data/paper_numbers.json`. `tests.collected` comes from
pytest's collection, and `prior_art.rows` counts the rows of `data/prior-art.json`, a list compiled by hand;
`scripts/verify_paper_numbers.py` checks both, but no measurement script produces them.

## Second note added on 2026-12-22 (version 1.1.0)

Two rows of the threat matrix rested on less than they seemed to. Token passthrough is "covered", but no test isolated
the audience of a token; state handles are "out of scope", but the tests pinned the argument names and searched the descriptions for a few words.
`tests/test_token_audience.py` and `tests/test_no_state_handles.py` now test both properties, each with a control: one
neutralizes the audience comparison, the other plants two tools that exchange a handle. The four status counts stayed the same. An
older test, `test_every_tool_has_auth`, looped over an empty list; it now lists the four tools. In
`test_the_consent_form_refuses_any_other_origin`, the three unguarded cases put no constraint on the answer to the POST.
They are now the control of the guarded cases. The privacy scan now also has to report planted examples.

## Third note added on 2026-12-22 (version 1.1.0)

Local server compromise moves from "covered" to "partial", because its two tests leave gaps, now listed in the matrix. The
counts are one covered, five partial, two inherited and three out of scope. The text above first said that the
comparison could not be made from history. An earlier version without the gate does exist, in a local commit that was never
published. The wording was corrected, and the measurements do not use that commit. Of the four tests the amendment of
2026-12-21 describes as being about the consent choice, three were; the fourth checked that a revoked token stays refused
after a new consent.
