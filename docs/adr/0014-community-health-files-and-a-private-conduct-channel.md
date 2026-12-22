# 0014. Community-health files and a private conduct channel

Status: Accepted (2026-12-22)

## Context

The repository is public and cited. Readers, reviewers and contributors expect a contribution guide, a code of conduct and
issue forms that ask for what a maintainer needs. The repository has one maintainer and no service, and a personal
e-mail address in a public file would expose data without a need.

## Decision

1. `CODE_OF_CONDUCT.md` is the Contributor Covenant 2.1 (CC BY 4.0), official text, changed only where the text asks for a
   contact method. The official text exists in English, Portuguese (Brazil), Spanish and Italian. There is no official
   Hebrew text: the Hebrew edition is an unofficial translation of the English text. The English text is the binding one
   for every translation; the official translations differ from it in places, and each says so in its last line. The four translations live in `docs/community/`.
2. A conduct report goes through the repository's private report form (the one `SECURITY.md` names), with "Conduct report"
   in the title, in every language. A report there is visible to its author, to the repository's administrators and to anyone they add to it.
   A report about the maintainer goes to GitHub's abuse report form (https://github.com/contact/report-abuse). No e-mail address is published.
3. `CONTRIBUTING` exists in English and, in `docs/community/`, in the other four languages of the README. The English
   file is the reference when they differ.
4. The issue forms ask for the command, what was expected, what happened, the version and the environment, or for the
   place, the claim and the evidence of a number that does not match; blank issues are off. The pull-request template lists
   this repository's own checks and the rule about files covered by the seal.
5. The issue forms and the pull-request template live under `.github/`, which the seal covers, so `main` gets a new seal; the code of
   conduct and the translations are outside it ([ADR 0010](0010-seal-scope.md)).
6. The code of conduct is CC BY 4.0, the license of its text, and its license text is in `LICENSES/CC-BY-4.0.txt`; the
   forms and the contributing guides are MIT, like the rest of the documentation ([ADR 0011](0011-licenses-mit-code-cc-by-documents.md)).

## Alternatives considered

- A published e-mail address as the contact method: rejected, it exposes personal data and adds nothing the private form lacks.
- Waiting for an official Hebrew text: rejected, the other four languages of the README would stay ahead of it indefinitely.
- Publishing a translation without review: rejected, an instruction that says what must not be edited has to survive translation.

## Consequences

- The private form was built for vulnerabilities; the title convention is what tells a conduct report apart from a vulnerability report; both arrive at the same
  maintainer. With one maintainer
  there is no independent body to appeal to, and this record says so instead of promising one.
- The four translations have to follow the English files; a change to a `CONTRIBUTING` file updates them in the same pull request.
