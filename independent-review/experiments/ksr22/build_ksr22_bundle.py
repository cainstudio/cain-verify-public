#!/usr/bin/env python3
"""Package the KSR-22 run: report, manifest, Merkle root, index, signature."""
from __future__ import annotations

import base64
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REG = ROOT / "private" / "signing-keys" / "KEY_REGISTRY.private.json"
DOMAIN = "cain42.evidence.bundle.v1"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def canonical(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def merkle(hashes):
    level = list(hashes)
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])
        level = [hashlib.sha256((level[i] + level[i + 1]).encode()).hexdigest()
                 for i in range(0, len(level), 2)]
    return level[0]


def key():
    reg = json.loads(REG.read_text())
    meta = next(m for m in reg["active"] if m["id"] == "cain42/evidence/2026-12")
    k = serialization.load_pem_private_key((ROOT / meta["private_path"]).read_bytes(), password=None)
    pub = k.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    assert base64.b64encode(pub).decode() == meta["public_key_b64"]
    return meta, k


def main():
    res = json.loads((HERE / "RESULTS.json").read_text())
    recheck = json.loads((HERE / "KSR22_KSR21_RECHECK.json").read_text())
    expl = json.loads((HERE / "EXPLORATORY_SELECTOR.json").read_text())
    t = res["tests"]
    s = res["summary"]

    def d(name):
        return t[name]["mean_diff"]

    def p(name):
        return t[name]["p_holm"]

    lines = []
    lines.append("# KSR-22 — does the improvement procedure itself improve?\n")
    lines.append(f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}  ")
    lines.append("Status: **AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED**\n")
    lines.append("## Result in one sentence\n")
    lines.append("**Inheritance works, but evolving the meta-selector does not improve future "
                 "first-order improvements, failure memory did not help, and the generational "
                 "curve is negative.** This is a negative KSR-22 result and it is published as such.\n")
    lines.append("## What was run\n")
    lines.append(f"- Independent reimplementation of the KSR-21 permutation-closure concept; "
                 f"Z/64, 8 primitives, depth-2 mechanisms, 72 candidates.")
    lines.append(f"- 13 preregistered arms × {len(res['provenance']['seeds'])} seeds × "
                 f"{res['provenance']['generations']} generations, matched candidate budget.")
    lines.append(f"- Held-out family {res['heldout_family']} never used for development or selection.")
    lines.append("- 0 model calls, $0 API spend, single host.\n")
    lines.append("## The ten demanded outcomes\n")
    lines.append("| # | Outcome | Verdict | Evidence |")
    lines.append("|---|---|---|---|")
    lines.append(f"| 1 | Reproduce KSR-21 from source and raw data | **PARTIAL** | Rows reproduce +0.1033 exactly: recomputed {recheck['H01_full_minus_frozen_train']['recomputed']:.6f}. Engine source is withheld, so the engine was not re-run. |")
    lines.append(f"| 2 | Identify why the previous meta-selector failed | **DIAGNOSED** | KSR-21 charged-selector harm reproduced ({recheck['H10_selector_harm']['recomputed_full_minus_no_selection']:.5f}). KSR-22 FULL {s['FULL_RECURSIVE_META_IMPROVER']['heldout_mean']:.4f} < FROZEN_META {s['FROZEN_META_SELECTOR']['heldout_mean']:.4f}; the best arm removes causal diagnosis ({s['NO_CAUSAL_DIAGNOSIS']['heldout_mean']:.4f}). Selection signal does not transfer. |")
    lines.append(f"| 3 | Invent a genuinely better meta-selector | **NOT SUPPORTED** | Cross-family selector +{expl['modes']['cross']['vs_dev_mean_diff']:.4f} (p={expl['modes']['cross']['vs_dev_p']:.3f}); uncertainty-aware +{expl['modes']['uncertainty']['vs_dev_mean_diff']:.4f} (p={expl['modes']['uncertainty']['vs_dev_p']:.3f}). Exploratory, not confirmatory. |")
    lines.append(f"| 4 | Failure memory causally improves future discovery | **NOT SUPPORTED** | FULL − NO_FAILURE_MEMORY = {d('H5_full_vs_no_memory'):+.4f}, Holm p={p('H5_full_vs_no_memory'):.3f}. Removing diagnosis was *better* ({s['NO_CAUSAL_DIAGNOSIS']['heldout_mean']:.4f}). |")
    lines.append(f"| 5 | Second-order improver improves the first-order improver | **NOT ESTABLISHED** | FULL − FROZEN_META_SELECTOR = {d('H2_full_vs_frozen_meta'):+.4f}, Holm p={p('H2_full_vs_frozen_meta'):.3f}. |")
    lines.append(f"| 6 | Prove inheritance across ≥10 generations | **SUPPORTED** | NO_INHERITANCE − RESET = {d('H4_noinherit_vs_reset'):+.4f}, 95% CI {[round(x,3) for x in t['H4_noinherit_vs_reset']['ci95_t']]}, Holm p={p('H4_noinherit_vs_reset'):.2e}. |")
    lines.append(f"| 7 | Improve on a completely unseen family | **NOT SUPPORTED** | FULL − RANDOM = {d('H7_full_vs_random'):+.4f}, Holm p={p('H7_full_vs_random'):.3f}; FULL − FROZEN_KSR21 = {d('H1_full_vs_frozen'):+.4f}, Holm p={p('H1_full_vs_frozen'):.3f}. Direction positive, power insufficient. |")
    lines.append(f"| 8 | Beat human-designed and compute-matched controls | **PARTIAL / UNDERPOWERED** | FULL {s['FULL_RECURSIVE_META_IMPROVER']['heldout_mean']:.4f} vs HUMAN {s['HUMAN_DESIGNED_IMPROVER']['heldout_mean']:.4f} vs COMPUTE {s['COMPUTE_MATCHED_NONRECURSIVE']['heldout_mean']:.4f}; H3 +{d('H3_full_vs_compute'):.4f}, Holm p={p('H3_full_vs_compute'):.3f}. Not confirmed. |")
    lines.append(f"| 9 | Genuine generational compounding | **CONTRADICTED** | Late−early = {d('H6_late_vs_early'):+.4f}, 95% CI {[round(x,3) for x in t['H6_late_vs_early']['ci95_t']]}, Holm p={p('H6_late_vs_early'):.1e}; FULL slope {res['slopes']['FULL_RECURSIVE_META_IMPROVER']['mean_slope']:+.4f}. |")
    lines.append("| 10 | Independently reproducible evidence on all surfaces | **DELIVERED (vendor-side)** | Manifest, Merkle root, Ed25519 signature, offline verifier, 30-seed raw runs, public review repo. Independent replication remains 0. |")
    lines.append("\n## Arm summary (held-out family 4)\n")
    lines.append("| Arm | Held-out | SD | Slope |")
    lines.append("|---|---|---|---|")
    for arm, v in sorted(s.items(), key=lambda kv: -kv[1]["heldout_mean"]):
        lines.append(f"| {arm} | {v['heldout_mean']:.4f} | {v['heldout_sd']:.4f} | "
                     f"{res['slopes'][arm]['mean_slope']:+.4f} |")
    lines.append("\n## Why the selector failed\n")
    lines.append("The selector optimises a development-family score. The held-out family is "
                 "different, and the diagnosis feature is rewarded for explaining failures that "
                 "do not recur. The result is a selector that spends compute and admits more "
                 "mechanisms without improving future improvement. This is the same failure mode "
                 "KSR-21 reported as a harmful charged selector, now reproduced in an independent "
                 "implementation.\n")
    lines.append("## What is *not* claimed\n")
    lines.append("- No Level E, AGI, established RSI, or independent reproduction.\n"
                 "- No second-order improvement.\n"
                 "- No compounding.\n"
                 "- No claim that KSR-21's engine was re-run.\n")
    lines.append("## Reproduction\n")
    lines.append("```bash\npython3 experiments/ksr22/recheck_ksr21.py\n"
                 "python3 experiments/ksr22/ksr22.py\n"
                 "python3 experiments/ksr22/exploratory_selector.py\n"
                 "python3 -I experiments/ksr22/verify_ksr22_offline.py experiments/ksr22\n```")
    (HERE / "KSR22_REPORT.md").write_text("\n".join(lines) + "\n")

    exclude = {"MANIFEST.sha256", "MERKLE_ROOT.txt", "INDEX.json", "SIGNATURES.json"}
    files = sorted(p.name for p in HERE.iterdir()
                   if p.is_file() and p.name not in exclude and not p.name.startswith("."))
    entries = [(sha(HERE / n), n) for n in files]
    entries.sort(key=lambda x: x[1])
    (HERE / "MANIFEST.sha256").write_text("".join(f"{h}  {n}\n" for h, n in entries))
    root = merkle([h for h, _ in entries])
    (HERE / "MERKLE_ROOT.txt").write_text(root + "\n")
    index = {"schema": "cain42.evidence.index.v1", "experiment_id": "KSR-22",
             "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
             "files": [n for _, n in entries],
             "record_hashes": {n: h for h, n in entries},
             "status": "CONFIRMATORY RUN, UNSEALED, NEGATIVE ON SECOND-ORDER",
             "note": "No OMEGA seal is claimed. Unsealed exploratory/confirmatory evidence."}
    (HERE / "INDEX.json").write_text(json.dumps(index, indent=1) + "\n")
    meta, k = key()
    payload = {"domain": DOMAIN, "experiment_id": "KSR-22", "merkle_root": root,
               "index_sha256": sha(HERE / "INDEX.json")}
    sig = k.sign(canonical(payload))
    (HERE / "SIGNATURES.json").write_text(json.dumps({
        "schema": "cain42.evidence.signatures.v1", "algorithm": "Ed25519",
        "key_id": meta["id"], "signer": "FIRME AI CORPORATION (key holder)",
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "payload": payload, "signature_b64": base64.b64encode(sig).decode(),
        "means": "Vendor-signed publication integrity, not independent review, not scientific truth.",
    }, indent=1) + "\n")

    cp = subprocess.run([sys.executable, "-I", str(HERE / "verify_ksr22_offline.py"), str(HERE)],
                        capture_output=True, text=True)
    print(cp.stdout[-1200:])
    return cp.returncode


if __name__ == "__main__":
    sys.exit(main())
