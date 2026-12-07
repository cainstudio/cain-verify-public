# Verifier

`cain42_verify.py`: a single file, Python standard library only, about 700 lines. Read it before you run it.

- Exit codes and verdicts: see the module docstring or `QUICKSTART.md`. Output schema: `SCHEMAS/verdict.schema.json`.
- The pipeline order is archive safety → manifest → signature → contents and identity → evidence → claims → untrusted-text scan. A later stage never overrides an earlier failure. A skipped mandatory check is never a pass.
- Ed25519 follows RFC 8032 and is verification-only. It rejects non-canonical S, undecodable points and wrong lengths.
- The verifier never extracts, imports or executes anything from the package.
- `--check-result RESULT.json` checks that a saved result belongs to the given archive and has not been edited.
- Writing your own verifier is encouraged. `ASSURANCE_MODEL.md`, `SCHEMAS/` and the fixtures with their expected verdicts are the specification.
