# PolicyProof — Skill Ville Project 2 extension

A local, deterministic policy release regression demo. Compare the same rule on two dates and see the answer alongside the exact source clause, version, effective date and clause text. Missing support or contradictory current clauses returns an explicit abstention rather than an invented answer. All event and retailer examples are fictional.

Inspired by [Project 2: Knowledge Catalog Semantics (audited revision cb581e3)](https://github.com/AbiramiSukumaran/project-02-knowledge-catalog-semantics/tree/cb581e3b5650892ef1d831715dec0cd153848f4a). Companion: [GCP Agentic Data Skills](https://github.com/AbiramiSukumaran/gcp-agentic-data-skills). This is an independent extension, not an official Skill Ville deliverable or a submitted project.

## Run locally

Requires **Python 3.10+**; no packages or credentials. From this directory:

```sh
python policyproof.py serve
# Open http://127.0.0.1:8080
python -m unittest -v
python policyproof.py report > regression-report.json
```

The browser buttons show the hackathon team limit changing **4 → 5**, a deadline unaffected by that release, contradictory venue clauses, a retailer review window changing **30 → 14 days**, and a missing rule. The regression report contains 25 independently labeled policy/date/evidence comparisons. Use it as a fail-closed release smoke gate: mismatches exit nonzero. The 25/25 count is against explicit synthetic labels, not an LLM benchmark. Optional UI logic smoke test, with the server running and **Node 18+** available: `node test_browser.mjs`. It exercises the shipped script against the live local API via a minimal DOM adapter; it does not measure browser layout.

## Rules of inference

- Date-only policy applicability; the effective day is inclusive.
- The latest effective date is selected separately for each question. A new effective team rule does not supersede an unrelated earlier deadline clause.
- Conflicting values on the selected date are surfaced together and suppress the answer. Missing, future-only, or unknown questions carry no citation.
- Case labels live in `cases.json`; knowledge clauses are separate in `policies.json`. CLI report provides actual/expected results and reasoned statuses through the API.

## Edit and repeat

To test a new release, copy a clause in `policies.json`, update its clause version, effective date, value and source text, and rerun the CLI before restarting the local server. Leave existing expected labels independent unless you have reviewed a deliberate policy change; add boundary cases for the new version. Catalog validation rejects malformed dates, missing fields, unsupported schema versions and duplicate versioned identities. Keep date-effective versions in the catalog so historical answers remain reproducible.

## Scope

This is a structured demo: not arbitrary-text search, a document parser, a policy-management system, or legal advice. It does not infer supersession beyond effective dates, interpret jurisdictional hierarchy, or model explicit expiration. No AI calls, real policies, or third-party services are used.
