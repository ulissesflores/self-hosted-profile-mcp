# What changed in the report from version 1.0.0 to 1.1.0

**English** · [Português (Brasil)](pt-BR/report-changes-1.1.0.md)

This list of the main changes goes with version 1.1.0 of *Consent Before Login*, report 2026-12. Sections are those of version 1.1.0. The
measured results of Section 4 are unchanged. The [errata](ERRATA.md) explains the corrections published before it.

1. Cause of the exposure: the implementation, not the protocol (Abstract; Sections 1, 2, 5, 6.2 and 7).
2. Rule: limited to the page before sign-in (Section 5.1).
3. Cost of the gate: deduced from the design, not measured (Sections 1 and 4.3).
4. Local server compromise: partial, not covered; the counts of Table 2 go from 2, 4, 2 and 3 to 1, 5, 2 and 3 (Abstract; Section 6.1).
5. Description of the case: version 1.0.0 called it a near miss (its Sections 5.1 and 7); a private deployment had run without the gate (Section 1).
6. First browser walk: two clean stages, not three (Section 6.4).
7. Checking of the numbers: the real scope is stated (Declarations).
8. Fett et al. (2016): the formal analysis is of the OAuth 2.0 standard (Section 2.2).
9. Measurement client: in the ablated build it keeps the cookie that the framework's form sets (Section 3.4).
10. One pending sign-in per browser: the limit holds for the panel only (Section 4.3).
11. Count of zero: the effect of real words is corrected (Section 6.3).
12. Psychological acceptability: the reading follows the source (Section 5.4).
13. Property tests: the project has three, not two.
14. Dynamic client registration: its deprecation in revision 2026-07-28 is stated (Section 1).
15. Jing et al. (2025) and Microsoft Threat Intelligence (2021): the descriptions follow the sources (Sections 2.4 and 5.3).
16. Nissenbaum (2010): no longer cited (Section 2.4).
17. Other broad sentences were narrowed or removed.
18. Software 1.1.0: 432 collected test cases instead of 425; the matrix behind Table 2 cites 30 distinct tests instead of 26; and an error, instead of a page without checkboxes, if the pending request is gone when the server reads it again before adding them.

## A limit of version 1.0.0

At least four of the tests cited in version 1.0.0 could pass with a protection removed, so on their own they did not
show what the report cited them for. They were corrected in software 1.1.0. No test cited for token
passthrough checked which token reaches the GitHub verifier; two now check that a stand-in for it receives only the stored
upstream token.
