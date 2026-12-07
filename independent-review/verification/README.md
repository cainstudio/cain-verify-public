# Verification

- `build_index.py` — rebuilds `SCIENTIFIC_EVIDENCE_INDEX.json` from the vendored
  files, including hashes, manifests, Merkle roots, seal file hashes and seal
  verdict/authorisation fields.
- `verify_chain.py` — one-command check of every hash, manifest, Merkle root,
  preregistration hash, seal file hash and seal verdict semantics, plus each
  vendor verifier. It also checks that the superseded `OMEGA-000002016` label is
  never presented as current and that the KSR-83 denial is disclosed. Output:
  `VERIFICATION_REPORT.json`.

Run `../setup.sh` for the full sequence.
