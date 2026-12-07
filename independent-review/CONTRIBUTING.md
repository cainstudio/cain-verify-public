# Contributing to the Independent Review Package

This repository is for independent review of CAIN-42's published evidence. It is
not the product repository.

## What is welcome

- Reproductions and failed reproductions of the published checks.
- Independent re-analyses with a different statistical method.
- New tests for the record-level verifiers.
- Adversarial tests that make a claim fail.
- Corrections to documentation, hashes or instructions.
- Security findings under coordinated disclosure.

## What is not welcome

- Claims that an external review occurred when it did not.
- Reviewer names or institutional logos without written permission.
- Benchmark wins that were not produced by a run.
- Editing a published evidence record to make a check pass.
- Removing negative results.

## Ground rules

1. **Never weaken a check to make it pass.** A failing check is a finding.
2. **Separate integrity from truth.** A hash match is not a scientific result.
3. **Preserve provenance.** If you change a vendored record, say what and why in
   `docs/PACKAGING_DEVIATIONS.md`.
4. **Publish the null.** A failed attack or a failed replication is a result.
5. **No secrets, no private keys, no customer data.**

## How to submit a review

1. Use `docs/THIRD_PARTY_REVIEW_TEMPLATE.md`.
2. Publish the report under your own control.
3. Open an issue here with a link, or send it to `security@cainstudio.online`.
4. State whether you consent to be listed. If not, you will not be listed.

## How to submit a code change

- Keep it standard-library only unless there is a strong reason.
- Add a test or a reproducible command.
- Run `./setup.sh`.
- Do not reformat vendored evidence.
- Update the relevant JSON schema version if you change an output shape.

## Security

Report vulnerabilities privately to `security@cainstudio.online`. Do not open a
public issue for an unpatched critical exploit. See `docs/SECURITY_REVIEW_SCOPE.md`.
