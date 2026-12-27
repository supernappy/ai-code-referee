# Source release validation

The separate clean source candidate was tested end-to-end locally with newly installed pinned dependencies and a newly generated synthetic Git repository. Results from the demonstration:

- Original fixture: FINDING; 201 violations in 504 selected observations.
- Proposed correction: PASS_BOUNDED; zero violations in 504 selected observations.
- Changed specification: REVIEW_REQUIRED_POLICY_CHANGE; candidate code was not executed.

All three Eri/STRATA evidence reports verified independently and were checked against their actual local Git revisions. Both recognized reviews ran the four-case finite-grid battery (2,016 observations total) and independently rechecked it. The standalone demo asserted all three exact outcomes successfully. No history, run logs, test artifacts, private keys, or preexisting repository identifiers are included in this distribution. The workflow example is inactive by default. These are bounded integration results, not general-purpose verification or a security audit.
