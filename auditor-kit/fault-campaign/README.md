# CAIN-42 PBFT fault campaign

25 fault scenarios and 3 must-fail controls, 100 seeded trials each (2,500 + 300), run against a
disposable local cluster of four replicas of the production PBFT engine.

## One command

```
./run.sh OUT_DIR --jobs 4
```

It checks the installed packages against `requirements.lock`, runs every trial, writes
`OUT_DIR/trials.jsonl` (one raw record per trial) and `OUT_DIR/summary.json`, then recomputes the
summary from the records and compares. `--trials 5` gives a quick run. `python3 run_campaign.py
--replay SCEN-17:42` prints one trial.

Each trial creates four engines with fresh Ed25519 keys and their own SQLite stores in a temporary
directory, and deletes the directory afterwards. Nothing is shared with a running cluster.

## What you need to run it

The engine source. `run_campaign.py` imports `platform-gateway/cain_pbft_engine_33.py` and
`scripts/cain42_bft/message_fabric.py` from the repository (`--engine-root`). The repository is
private and the engine is not published, so an outside auditor **cannot re-run the campaign** with
this directory alone. Without the engine an auditor can do one thing: recompute the summary from the
published records (`recompute_summary.py`, standard library only; the kit verifier does the same).

## Seeds and repeatability

Trial seed = scenario number x 100000 + trial index. Fault choices, operations and attack choices come
from `random.Random(seed)`. Keys, nonces and timestamps are new on every run, so digests and the
records' SHA-256 differ between runs. Safety results should repeat. Liveness counts in the lossy
scenarios (SCEN-06 to SCEN-09) depend on engine timeouts and therefore on host load.

## Scenarios

| Id | Name | What is done | What must hold |
|---|---|---|---|
| SCEN-01 | clean_baseline | 3 requests | all replicas commit 3 and agree |
| SCEN-02 | one_follower_crash | 1 follower down | the other 3 commit 3 and agree |
| SCEN-03 | two_followers_crash | 2 followers down | nothing commits |
| SCEN-04 | primary_crash_no_proposal | primary down, view change off | nothing commits |
| SCEN-05 | leader_failover_view_change | primary down after 1 commit, view change | the other 3 commit 3 in the new view |
| SCEN-06..08 | message_loss_10/20/40pct | random loss, then heal | replicas converge |
| SCEN-09 | delay_and_reorder | 30% of messages held and delivered shuffled | replicas converge |
| SCEN-10 | message_duplication | 50% of messages delivered twice | commit 3 and agree |
| SCEN-11..13 | invalid_*_signature | proposal / PREPARE / COMMIT with a corrupted signature | refused, its digest never commits |
| SCEN-14 | stale_epoch_rejection | signed votes for epoch 0 and epoch 2 | refused, digest never commits |
| SCEN-15 | stale_view_rejection | old primary proposes in view 0 after the view change; old messages replayed | digest never commits |
| SCEN-16 | replayed_commit | recorded COMMIT messages delivered again | every replay refused |
| SCEN-17 | byzantine_equivocation_primary | primary signs two proposals for the same (epoch, view, sequence) and votes for both; in half the trials the honest sides are also partitioned | no two honest replicas commit different digests |
| SCEN-18 | byzantine_equivocation_follower | follower votes for two digests at one sequence | digests never commit; requests still commit |
| SCEN-19 | insufficient_quorum_2_nodes | primary reaches one follower only | nothing commits |
| SCEN-20 | quorum_recovery_rejoin | follower down for 2 commits, restarted, catches up | all commit 3 and agree |
| SCEN-21 | conflicting_commit_certificates | two commit certificates for (epoch 1, view 0, sequence 1) with different digests, offered to two honest replicas by state transfer | at most one is applied |
| SCEN-22 | state_root_divergence_detection | one replica's state corrupted before the checkpoint at sequence 10 | the others agree; the corrupted replica detects it |
| SCEN-23 | asymmetric_partition_2x2 | two halves | nothing commits |
| SCEN-24 | majority_partition_3x1 | one replica cut off, then healed | all commit 3 and agree |
| SCEN-25 | resource_backpressure_burst | 12 concurrent requests | replicas converge |

Three safety checks apply to every trial: no two honest replicas commit different digests at one
sequence; equal commit index means equal application state; no honest replica is quarantined by an
honest replica.

## Must-fail controls

| Id | Weakening applied by the harness | Expected |
|---|---|---|
| CTRL-01 | n2 and n3 accept a quorum of 2; conflicting certificates at (epoch 1, view 0, sequence 1) | FAIL: two digests committed at one sequence |
| CTRL-02 | n2 and n3 accept a quorum of 2; equivocating primary, honest links cut | FAIL: two digests committed at one sequence |
| CTRL-03 | n2's replay tracker switched off; recorded COMMITs replayed to n2 | FAIL: replays accepted |

These trials are reported as FAIL and counted separately. They test the harness, not the engine: if a
control passes, the checks cannot see the fault they exist to see, and the campaign verdict becomes
NOT_AS_EXPECTED.

## Limits

- Four engines in one Python process on one host. Messages are function calls, not HTTP. No real
  network, clock, disk or host faults.
- A crash means the replica stops sending and receiving. Restart is tested only in SCEN-20.
- One Byzantine member with a scripted attack; not an optimal adversary.
- The engine's quorum-certificate attestation step fetches signatures over HTTP and is not exercised
  here (`quorum_certificate_status` reads INVALID in this setup).
- Seeded testing finds counterexamples. It does not prove there are none.
- This campaign replaces `scripts/ironclad/run_byzantine_25_scenarios.py`, which counted votes in an
  abstract model and did not run the engine.
