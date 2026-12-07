# Distributed-systems fault model, evidence and limits

## Claimed model
PBFT-style replicated decision log. n = 3f + 1 = 4 replicas, f = 1, quorum 2f + 1 = 3. Ed25519-signed protocol messages. Sequence numbers, views and epochs. A commit certificate (QC) carries at least 3 distinct replica signatures over the same (cluster, epoch, view, sequence, request digest).

## Evidence in this package
| Item | Shows | Does not show |
|---|---|---|
| `EVIDENCE/quorum_certificate_sample.json` + `cluster_keys.json` (checked automatically) | 3 of 4 replica keys signed one decision on 2026-09-27 | That the 4 keys are on 4 independent hosts or held by independent parties (they are self-published by one operator); current liveness; safety |
| `EVIDENCE/fault_campaign/` (checked automatically: the summary is recomputed from 2,800 raw trial records) | 25 scenarios x 100 seeded trials on 4 replicas of the production engine: 2,500 PASS, 0 safety violations (no two honest replicas committed different digests at one sequence; equal commit index always meant equal state; no honest replica quarantined). Equivocating primary, conflicting certificates at (epoch 1, view 0, sequence 1), replayed COMMITs, bad signatures, wrong epoch, stale view, partitions, loss, reorder, duplication, crash/restart, state corruption. 3 must-fail controls on deliberately weakened replicas: 300/300 FAIL, so the checks can see the faults | Four engines in one process on one host, messages as function calls (no real network, clock, disk or host faults); one scripted Byzantine member, not an optimal adversary; run by the developer; re-running needs the private engine source; liveness under loss depends on host load (SCEN-08: 43 of 300 requests allowed at 40% loss) |
| GATE-1 entry in `EVIDENCE/platform_release_gates.json` | A live probe of cluster cain-mr-01 at capture time, the campaign record above, and the WAL tests, each with its time | A probe is one moment; the probe target is the developer's gateway |
| GATE-2 (BLOCKED) | Every validator runs on one provider | — |

## Failure-domain reality (do not infer independence from replica count)
- The developer reports that cluster `cain-mr-02` runs 4 hosts in 4 regions of **one provider** (Vultr, AS20473). Region separation within one provider still leaves shared control-plane, billing, account and operator failure domains.
- A further local cluster runs as containers on one VPS. Containers on one machine are **one** failure domain.
- There is no hardware root of trust (no TEE/TPM attestation) for replica keys.
- All three public domains are served from one server.

## Properties to test (see FULL_AUDIT_RUNBOOK.md §C)
Safety: no two QCs for different digests at the same (epoch, view, sequence). Liveness with at most f faults under partial synchrony. Equivocation is detected and attributed. Replays are rejected by (epoch, view, sequence, nonce). View change preserves prepared values. Restart replays the WAL without forking. Divergent state is detected. Evidence on all honest replicas stays consistent.

## What would clear GATE-2
Validators on at least two independent providers (preferably ≥ 3), with separate accounts and administrators, keys generated on their hosts, and a published soak result in which an independent party observed fault injection across providers.
