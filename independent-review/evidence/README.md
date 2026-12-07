# Evidence

Vendored published records. No scientific record file was modified.

| Directory | Record | Verifier |
|---|---|---|
| `ksr83/` | KSR-83 certified invention, 16 seeds × 10 arms × 6 generations | `verify_ksr83_offline.py` (22/22) |
| `ksr92/` | KSR-92 shared mechanism discovery, 20 × 10 × 13 | `verify_ksr92_offline.py` (15/15) |
| `rsi-evidence-2026-12-05/` | Curated KSR-39..KSR-50 package | per-experiment; manifest hashes |
| `_removed_unlisted/` | KSR-83 presentation files not listed in the upstream manifest | not evidence; see `docs/PACKAGING_DEVIATIONS.md` |

Each bundle has its own `MANIFEST.sha256` and `MERKLE_ROOT.txt`. See
`SCIENTIFIC_EVIDENCE_INDEX.json` for the full chain.

## Attested copies (`*-attested`)

`ksr83-attested/` and `ksr92-attested/` are byte-identical copies of the
historical bundles plus two non-destructive envelope files:

- `INDEX.json` — experiment id and the manifest's own file hashes.
- `SIGNATURES.json` — detached Ed25519 signature over
  `{"domain":"cain42.evidence.bundle.v1","experiment_id","merkle_root","index_sha256"}`
  made by the key holder's pinned key `cain42/evidence/2026-12`.

The originals are **not modified**: their `MANIFEST.sha256`, `MERKLE_ROOT.txt`
and historical seal still verify. The signature proves publication integrity by
the key holder. It is not an independent signature and it does not make the
scientific claim true. KSR-83's seal is still a DENIAL.
