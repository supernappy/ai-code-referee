# AI Code Referee

**A proposed code change should come with evidence, not just a green checkmark.**

This experimental referee combines a real execution trace, a formal checker, and a signed audit log. The included synthetic delivery-quote example shows how versioned code can be judged against a separate, pinned specification.

| Layer | Job |
|---|---|
| Eri | Execute the checked workflow and sign receipts that bind inputs, checker invocations and outputs. |
| Lean | Check a proposed finite-domain specification against observed results from the actual TypeScript code. |
| STRATA | Preserve signed history for each advisory review and its evidence. |
| Independent verifier | Recheck public evidence and recompute the result without importing Eri or STRATA. |

## What you can try

A quote function calculates the low and high end of a delivery charge range. With a synthetic minimum of $40, the original code can create a reversed range of $40–$15. A one-line candidate correction resolves that mismatch. A separate change tries to alter the formal rules rather than fix the code; the referee refuses automatic evaluation.

Expected local demo outcomes:

| Candidate | Advisory result |
|---|---|
| Original synthetic fixture | FINDING — 201 violations across the 504 selected observations |
| Recognized correction | PASS_BOUNDED — 0 violations across the 504 selected observations |
| Modified specification | REVIEW_REQUIRED_POLICY_CHANGE — no candidate execution |

The TypeScript program is evaluated on 251 distances at one-tenth-mile intervals plus one unknown-location case under each of two synthetic configurations. The fixture pipeline also exercises both reviewed implementations as controls. The independent judge verifies the actual output rows, reconstruction of the Lean checker input, bridge bindings, signatures and audit records. These are finite-domain checks, not a universal theorem about arbitrary TypeScript.

## Run the demo locally

Requires a Linux x86-64 environment, Python 3, git, OpenSSL, curl, zstd and **Node 24.24.0**. It downloads pinned Eri 2.9.3, Lean 4.8.0 and STRATA, then creates a new disposable local Git repository. It needs network access only for dependencies and installs no services. No paid model API is required.

```sh
bash demo.sh
```

The final line prints a directory with three independently verified evidence reports. The demo makes local synthetic commits only; it does not push or change any GitHub repository.

## Verify a report offline

If you have a report artifact produced by this version, use Python and OpenSSL:

```sh
python3 .referee/ci_verifier.py /path/to/report
```

The integrity verdict is separate from the check result. A report with valid signatures may correctly report a finding or review requirement. With a trusted copy of the relevant Git repository, `verify_external_head.py` can also independently check the signed source and specification hashes against the Git revision. Authentication of signer identities and externally distributed trust pins are deployment concerns, not established by this demonstration.

## GitHub Actions (opt-in)

The included `.github/workflows/referee.yml.example` is deliberately inert. To evaluate it in an isolated repository, first review the workflow and its security assumptions; rename it to `.github/workflows/referee.yml` in a trusted base branch. The same exact file is pinned in `.referee/workflow.yml` and `.referee/protected.json`. The job is advisory: do not add it as a required merge check until you have measured its behavior on your project.

It uses protected base code with `pull_request_target` only to treat the proposed head as Git object data. Candidate scripts, dependencies and arbitrary source are **never run**. Only the two exact curated source variants are exercised, using trusted copies. A changed spec, unknown source variant, or symlink yields a manual-review result. Keep read-only token permissions, credential persistence disabled, and never run arbitrary head-supplied code in this workflow. See [GitHub’s workflow security guidance](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions).

## Scope and trust assumptions

- A fixed demonstration grammar, not a general-purpose code reviewer.
- Formal verification evaluates a finite observed table with a separately pinned contract. It does not establish all software behavior or the safety of all model outputs.
- Eri receipts and STRATA history support evidence integrity, not real-world truth or trust in identities; the Lean checker has a distinct role.
- Release pins identify the review inputs and trusted local tools, not a universal immutable execution snapshot or a sandbox for hostile code.
- The demo generates ephemeral keys; do not commit credentials or local stores.
- Neither live business data nor production deployment is used.

## License

This repository is licensed under the [Apache License 2.0](LICENSE). Dependency projects retain their own licenses.
