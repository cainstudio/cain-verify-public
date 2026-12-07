# CAIN-42 — RSI evidence package (2026-12-05)

**Status: AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED**

This is a curated, self-contained package of the experiments run in this session.
It contains **positive and negative** results and the audits that produced them.
It does not modify any historical KSR evidence.

## Headline findings

| Finding | Result |
|---|---|
| Complementary two-family substrate | **PASS**: complementarity 0.339, 95% CI [0.172, 0.344], gate 0.15 |
| Shared budget | **PASS** (max spent 96/96) |
| Compounding beyond the best fixed composition | **Not established**: CHAIN − BEST_FIXED_PORTFOLIO = −0.014 (INFORMATIVE_NULL) |
| Deterministic schedule (KSR-46) | Fixed phase table matches the chain exactly |
| Drifting HMM (KSR-47) | **Negative**: chain 0.460 vs fixed mixture 0.634 |
| Meta-learned hyperparameters (KSR-47b) | **Null**: +0.0005, MDE 0.0025 |
| Program synthesis vs uniform at equal depth/budget (KSR-49) | **Null**: +0.0008, MDE 0.0335 |
| Learned MI prior vs uniform needle search (KSR-50) | **CONFIRMED**: +0.1905, CI [0.159, 0.222], MDE 0.0449 |
| Meta-learned prior width vs best fixed width (KSR-50b) | **Null**: +0.0033, MDE 0.097 |

## What this establishes

- A genuinely complementary substrate exists and is measurable.
- A learned prior finds a needle that uniform search at equal depth and budget
  cannot.
- The current engine reliably reaches the best fixed member of a closed mechanism
  class (composition, schedule, HMM, program search) and **does not exceed it**.

## What this does not establish

- AGI, established RSI, Level E, or exponential intelligence growth.
- Compounding beyond the strongest fixed member of the mechanism class.
- External reproduction: **0**.

## Index

- `reports/` — per-experiment reports and independent audits.
- `artifacts/` — raw JSON evidence, gates, manifests, and audits.
- `code/` — the scripts and modules that produced the results.

Key audits:

- `reports/KSR43-INDEPENDENT-AUDIT.md` — the ladder control correction.
- `reports/KSR44-INDEPENDENT-AUDIT.md` — fixed L5 ties the chain.
- `reports/KSR46-FIXED-CYCLE-AUDIT.md` — a fixed phase table matches the chain.
- `reports/KSR47-DRIFTING-HMM-RESULT.md` — the fixed mixture wins.
- `reports/KSR49-EQUAL-DEPTH-CONTROL.md` — equal-depth program search is null.
- `reports/KSR50-NEEDLE-PRIOR.md` — the learned-prior positive result.
- `reports/KSR50B-META-PRIOR.md` — the meta-prior null.

## Reproduction

The code under `code/` is a copy of the working tree at generation time. To
reproduce the main results:

```bash
python3 code/scripts/ksr50/needle_prior.py --seeds 20 --n 40 --k 4 --evals 3000
python3 code/scripts/ksr50/meta_prior.py --salts 10 --evals 120
python3 code/scripts/ksr47/drifting_hmm.py --salts 12 --epochs 16 --sigma 0.9
python3 code/scripts/ksr47/meta_hyper.py --salts 12 --epochs 16
python3 code/scripts/ksr49/program_search.py --gens 5 --n 16 --workers 3
```

## Integrity

- `MANIFEST.json` lists every file with its SHA-256 and byte count.
- No credentials, private keys, `.env` files, or tokens are included.
- Some KSR-4x directories in the source repository also contain artifacts from
  concurrent sessions; this package includes only the files produced by this
  session and the audits that reference the others.

**External reproduction: NONE.**
