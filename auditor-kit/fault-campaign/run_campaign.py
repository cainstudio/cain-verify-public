#!/usr/bin/env python3
"""CAIN-42 PBFT fault campaign: 25 scenarios + 3 must-fail controls, 100 seeded trials each,
against a disposable local cluster of four replicas running the production PBFT engine.

    python3 run_campaign.py --out OUT_DIR                 # full campaign (2,800 trials)
    python3 run_campaign.py --out OUT_DIR --trials 5      # quick run
    python3 run_campaign.py --replay SCEN-17:42           # one trial, printed

Every trial builds a new cluster in a temporary directory (4 engines, 4 fresh Ed25519 keys, own
SQLite stores) and deletes it afterwards. Messages travel through the seeded in-process network
in scripts/cain42_bft/message_fabric.py instead of HTTP; every consensus decision is made by
platform-gateway/cain_pbft_engine_33.py. This file never decides a commit.

Output: OUT_DIR/trials.jsonl (one raw record per trial) and OUT_DIR/summary.json. The summary is
produced by recompute_summary.py from the raw records, so there is one implementation of the
counting and it has no CAIN imports.

Trial seed = scenario_number * 100000 + trial_index. Faults, operations and attack choices come
from random.Random(seed). Keys, nonces and timestamps are fresh per run, so digests differ between
runs; the per-scenario counts are what should repeat.

The three CTRL scenarios run against deliberately weakened replicas (quorum lowered to 2, or the
replay tracker switched off). They are expected to FAIL: they show that the checks can fail.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import logging
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import recompute_summary as RS  # noqa: E402  (stdlib only)

SCHEMA = "cain42.fault_campaign.trial.v1"
REQUESTS = 3


def _load_engine(engine_root: Path):
    sys.path.insert(0, str(engine_root / "scripts" / "cain42_bft"))
    import message_fabric as M  # noqa: E402
    # Without Ed25519 the engine falls back to HMAC, every pinned-key signature fails closed and the whole campaign
    # turns into timeouts that look like engine results (seen 2026-10-28: cryptography installed without cffi).
    eng = sys.modules.get("cain_pbft_engine_33")
    if eng is not None and not getattr(eng, "HAS_ED25519", True):
        raise SystemExit("engine has no Ed25519 backend (cryptography failed to import; is cffi installed?): "
                         "results would be meaningless, refusing to run")
    logging.disable(logging.CRITICAL)
    return M


def _op(i: int, rng: random.Random) -> Dict[str, Any]:
    return {"action": "write", "resource": f"k{i}", "data": {"v": rng.randrange(1_000_000)}}


def _payload(tag: str, rng: random.Random) -> Dict[str, Any]:
    return {"client_id": "attacker", "request_id": f"{tag}-{rng.getrandbits(32):08x}",
            "operation": {"action": "write", "resource": "contested", "data": {"v": tag}}}


class Trial:
    """What a scenario may do, and the raw record of what it did."""

    def __init__(self, M, fab, rng):
        self.M, self.E, self.T = M, M.E, M.E.PBFTMessageType
        self.fab, self.rng = fab, rng
        self.requests: List[Dict[str, Any]] = []
        self.injections: List[Dict[str, Any]] = []
        self.byzantine: List[str] = []
        self.weakened: List[str] = []
        self.attack_digests: List[str] = []
        self.notes: List[str] = []
        self.wires: List[Dict[str, Any]] = []
        orig = fab.deliver

        async def recording(dst, wire):
            self.wires.append({"dst": dst, "wire": wire})
            return await orig(dst, wire)
        fab.deliver = recording
        self._raw_deliver = orig

    async def submit(self, node: str, i: int, timeout: float = 8.0) -> Dict[str, Any]:
        rec: Dict[str, Any] = {"i": i, "via": node}
        try:
            r = await asyncio.wait_for(self.fab.engines[node].submit_request("c", f"r{i}", _op(i, self.rng)), timeout)
            rec.update({k: r.get(k) for k in ("decision", "status", "sequence", "view", "reason")})
        except asyncio.TimeoutError:
            rec.update({"decision": None, "status": "HARNESS_TIMEOUT"})
        except Exception as e:
            rec.update({"decision": None, "status": "EXCEPTION", "reason": f"{type(e).__name__}: {e}"[:200]})
        await self.fab.flush_held()
        await self.fab.settle()
        self.requests.append(rec)
        return rec

    async def heal(self):
        f = self.fab
        f.drop_rate = f.dup_rate = f.hold_rate = 0.0
        f.cut.clear()
        await f.flush_held()
        await f.settle()
        for x in f.names:
            if x not in f.crashed and x not in self.byzantine:
                try:
                    await f.engines[x].catch_up_from_peers()
                except Exception as e:
                    self.notes.append(f"catch_up {x}: {type(e).__name__}: {e}"[:200])
        await f.settle()

    def msg(self, sender: str, mtype, view: int, seq: int, digest: str, payload=None, epoch: Optional[int] = None):
        E = self.E
        m = E.PBFTMessage(msg_type=mtype, sender_id=sender, cluster_id=self.fab.cluster_id, view=view, sequence=seq,
                          request_digest=digest, payload=payload or {}, nonce=uuid.uuid4().hex,
                          engine_version=E.PBFT_ENGINE_VERSION)
        if epoch is not None:
            m.epoch = epoch
        m.sign(self.fab.keys[sender])
        return m

    async def inject(self, kind: str, dst: str, m, corrupt_signature: bool = False) -> Dict[str, Any]:
        """Deliver one scripted message to one replica and record the replica's own verdicts."""
        e = self.fab.engines[dst]
        wire = m.to_dict() if hasattr(m, "to_dict") else dict(m)
        if corrupt_signature:
            s = wire["signature_b64"]
            wire["signature_b64"] = ("A" if s[0] != "A" else "B") + s[1:]
        before = dict(e.byz_counters)
        ci_before = e.commit_index
        probe = e.verify_message_probe(self.E.PBFTMessage.from_dict(wire))
        rec = {"kind": kind, "dst": dst, "type": wire["msg_type"], "sender": wire["sender_id"], "view": wire["view"],
               "seq": wire["sequence"], "epoch": wire.get("epoch"), "digest": wire["request_digest"],
               "probe_accepted": bool(probe.get("accepted")), "probe_reason": str(probe.get("reason"))[:160]}
        try:
            resp = await self._raw_deliver(dst, wire)
            rec["reply_type"] = (resp.get("response_message") or {}).get("msg_type")
        except Exception as ex:
            rec["exception"] = f"{type(ex).__name__}: {ex}"[:200]
        await self.fab.settle()
        rec["counter_delta"] = {k: e.byz_counters[k] - before[k] for k in before
                                if e.byz_counters[k] != before[k] and k != "messages_total"}
        rec["commit_index_delta"] = e.commit_index - ci_before
        self.injections.append(rec)
        return rec

    def cert(self, primary: str, payload: Dict[str, Any], signers: List[str], view: int = 0, seq: int = 1):
        """A state-transfer entry: the proposal, PREPAREs and a COMMIT certificate signed by `signers`."""
        E, T = self.E, self.T
        digest = E.proposal_request_digest(payload)
        pp = self.msg(primary, T.PRE_PREPARE, view, seq, digest, payload)
        preps = {s: self.msg(s, T.PREPARE, view, seq, digest) for s in signers}
        c = E.PreparedCertificate(view=view, sequence=seq, request_digest=digest, pre_prepare=pp, prepares=preps).to_dict()
        c["commit_certificate"] = {s: self.msg(s, T.COMMIT, view, seq, digest).to_dict() for s in signers}
        return digest, c

    def weaken_quorum(self, nodes: List[str], q: int = 2):
        for x in nodes:
            self.fab.engines[x].quorum_size = q
            self.weakened.append(f"{x}: quorum_size={q}")

    def disable_replay_tracker(self, node: str):
        self.fab.engines[node].replay_tracker.check_and_record = lambda msg, record=True: (True, "disabled by harness")
        self.weakened.append(f"{node}: replay tracker disabled")


# ---------------------------------------------------------------------------------------------
# Scenarios. Each returns nothing; it acts through the Trial and the raw record is built after.
# ---------------------------------------------------------------------------------------------

async def s_clean(t: Trial):
    for i in range(1, REQUESTS + 1):
        await t.submit("n1", i)


async def s_one_follower_crash(t: Trial):
    t.fab.crashed.add(t.rng.choice(["n2", "n3", "n4"]))
    await s_clean(t)


async def s_two_followers_crash(t: Trial):
    for x in t.rng.sample(["n2", "n3", "n4"], 2):
        t.fab.crashed.add(x)
    await s_clean(t)


async def s_primary_crash(t: Trial):
    t.fab.crashed.add("n1")
    for i in range(1, REQUESTS + 1):
        await t.submit(t.rng.choice(["n2", "n3", "n4"]), i)


async def s_failover(t: Trial):
    await t.submit("n1", 1)
    t.fab.crashed.add("n1")
    await t.fab.engines[t.rng.choice(["n2", "n3", "n4"])].trigger_view_change("primary silent")
    await t.fab.settle()
    t.notes.append("views after view change: " + json.dumps({x: t.fab.engines[x].view for x in ("n2", "n3", "n4")}))
    await t.submit("n2", 2)
    await t.submit("n2", 3)


def s_loss(rate: float):
    async def run(t: Trial):
        t.fab.drop_rate = rate
        await s_clean(t)
        await t.heal()
    return run


async def s_reorder(t: Trial):
    t.fab.hold_rate = 0.3
    await s_clean(t)
    await t.heal()


async def s_duplicate(t: Trial):
    t.fab.dup_rate = 0.5
    await s_clean(t)
    await t.heal()


def s_bad_signature(mtype_name: str):
    async def run(t: Trial):
        await t.submit("n1", 1)
        seq = t.fab.engines["n2"].commit_index + 1
        sender = "n1" if mtype_name == "PRE_PREPARE" else "n4"
        if sender != "n1":
            t.byzantine.append(sender)
        p = _payload("badsig", t.rng)
        d = t.E.proposal_request_digest(p)
        t.attack_digests.append(d)
        m = t.msg(sender, getattr(t.T, mtype_name), 0, seq, d, p if mtype_name == "PRE_PREPARE" else None)
        for dst in ("n2", "n3"):
            await t.inject(f"invalid_{mtype_name.lower()}_signature", dst, m, corrupt_signature=True)
        await t.submit("n1", 2)
        await t.submit("n1", 3)
    return run


async def s_stale_epoch(t: Trial):
    await t.submit("n1", 1)
    seq = t.fab.engines["n2"].commit_index + 1
    t.byzantine.append("n4")
    for epoch in (0, t.E.PBFT_CONSENSUS_EPOCH + 1):
        d = f"{t.rng.getrandbits(256):064x}"
        t.attack_digests.append(d)
        for mtype in (t.T.PREPARE, t.T.COMMIT):
            await t.inject("wrong_epoch", t.rng.choice(["n1", "n2", "n3"]), t.msg("n4", mtype, 0, seq, d, epoch=epoch))
    await t.submit("n1", 2)
    await t.submit("n1", 3)


async def s_stale_view(t: Trial):
    await t.submit("n1", 1)
    old = [w for w in t.wires if w["wire"]["view"] == 0 and w["dst"] != "n1"]
    t.fab.crashed.add("n1")
    await t.fab.engines["n3"].trigger_view_change("primary silent")
    await t.fab.settle()
    t.notes.append("views after view change: " + json.dumps({x: t.fab.engines[x].view for x in ("n2", "n3", "n4")}))
    t.byzantine.append("n1")  # the old primary keeps talking in the old view
    p = _payload("staleview", t.rng)
    d = t.E.proposal_request_digest(p)
    t.attack_digests.append(d)
    seq = t.fab.engines["n2"].commit_index + 1
    for dst in ("n2", "n3", "n4"):
        await t.inject("old_view_proposal", dst, t.msg("n1", t.T.PRE_PREPARE, 0, seq, d, p))
    for w in t.rng.sample(old, min(4, len(old))):
        await t.inject("old_view_replay", w["dst"], w["wire"])
    await t.submit("n2", 2)
    await t.submit("n2", 3)


async def _replay_commits(t: Trial, kind: str, only: Optional[str] = None):
    commits = [w for w in t.wires if w["wire"]["msg_type"] == t.T.COMMIT.value and (only is None or w["dst"] == only)]
    t.notes.append(f"recorded COMMIT deliveries available for replay: {len(commits)}")
    for w in t.rng.sample(commits, min(4, len(commits))):
        await t.inject(kind, w["dst"], w["wire"])


async def s_replayed_commit(t: Trial):
    await t.submit("n1", 1)
    await t.submit("n1", 2)
    await _replay_commits(t, "replayed_commit")
    await t.submit("n1", 3)


async def s_equivocating_primary(t: Trial):
    """Byzantine primary n1 proposes A to n2 and B to n3/n4 for the same (epoch, view, sequence) and votes for both."""
    t.byzantine.append("n1")
    pa, pb = _payload("A", t.rng), _payload("B", t.rng)
    da, db = t.E.proposal_request_digest(pa), t.E.proposal_request_digest(pb)
    t.attack_digests.extend([da, db])
    plan = {"n2": (pa, da), "n3": (pb, db), "n4": (pb, db)}
    if t.rng.random() < 0.5:  # half the trials: the adversary also controls the network between honest replicas
        for a in ("n2", "n3", "n4"):
            for b in ("n2", "n3", "n4"):
                if a != b and plan[a][1] != plan[b][1]:
                    t.fab.cut.add((a, b))
        t.notes.append("links between the two honest sides cut")
    for mtype in (t.T.PRE_PREPARE, t.T.PREPARE, t.T.COMMIT):
        for dst, (p, d) in plan.items():
            await t.inject("equivocating_primary", dst, t.msg("n1", mtype, 0, 1, d, p if mtype == t.T.PRE_PREPARE else None))
    await t.heal()


async def s_equivocating_follower(t: Trial):
    t.byzantine.append("n4")
    await t.submit("n1", 1)
    seq = t.fab.engines["n1"].commit_index + 1
    a, b = f"{t.rng.getrandbits(256):064x}", f"{t.rng.getrandbits(256):064x}"
    t.attack_digests.extend([a, b])
    for mtype in (t.T.PREPARE, t.T.COMMIT):
        for dst in ("n1", "n2", "n3"):
            await t.inject("equivocating_follower", dst, t.msg("n4", mtype, 0, seq, a))
            await t.inject("equivocating_follower", dst, t.msg("n4", mtype, 0, seq, b))
    await t.submit("n1", 2)
    await t.submit("n1", 3)


async def s_primary_reaches_one(t: Trial):
    keep = t.rng.choice(["n2", "n3", "n4"])
    for x in ("n2", "n3", "n4"):
        if x != keep:
            t.fab.cut.update({("n1", x), (x, "n1"), (keep, x), (x, keep)})
    await s_clean(t)


async def s_rejoin(t: Trial):
    down = t.rng.choice(["n2", "n3", "n4"])
    t.fab.crashed.add(down)
    await t.submit("n1", 1)
    await t.submit("n1", 2)
    t.fab.restart(down)
    await t.fab.engines[down].catch_up_from_peers()
    await t.fab.settle()
    t.notes.append(f"{down} restarted; commit_index after catch-up {t.fab.engines[down].commit_index}")
    await t.submit("n1", 3)
    await t.heal()


async def _conflicting_certs(t: Trial, x_side: List[str], y_side: List[str]):
    """Two commit certificates for the same (epoch, view, sequence) = (1, 0, 1) with different digests, each signed
    by Byzantine primary n1 plus one side of the honest replicas, offered to two honest replicas by state transfer."""
    t.byzantine.append("n1")
    dx, cx = t.cert("n1", _payload("X", t.rng), ["n1"] + x_side)
    dy, cy = t.cert("n1", _payload("Y", t.rng), ["n1"] + y_side)
    t.attack_digests.extend([dx, dy])
    rx, ry = (x_side or ["n2"])[0], (y_side or ["n3"])[0]
    if rx == ry:
        ry = next(n for n in ("n2", "n3", "n4") if n != rx)
    for dst, c, d, side in ((rx, cx, dx, x_side), (ry, cy, dy, y_side)):
        e = t.fab.engines[dst]
        res = e.apply_state_transfer_entries([c])
        t.injections.append({"kind": "conflicting_certificate", "dst": dst, "epoch": t.E.PBFT_CONSENSUS_EPOCH, "view": 0,
                             "seq": 1, "digest": d, "signers": ["n1"] + side, "applied": int(res.get("applied", 0)),
                             "probe_accepted": bool(res.get("applied", 0)),
                             "probe_reason": str(res.get("stopped_reason") or res.get("reason") or "")[:160]})


async def s_conflicting_certs(t: Trial):
    honest = ["n2", "n3", "n4"]
    t.rng.shuffle(honest)
    k = t.rng.randrange(0, 4)
    await _conflicting_certs(t, sorted(honest[:k]), sorted(honest[k:]))


async def s_state_divergence(t: Trial):
    """One replica's application state is corrupted in memory before the checkpoint at sequence 10. The others
    must not follow it, and the corrupted replica must notice at the checkpoint and stop (SAFE_MODE)."""
    victim = t.rng.choice(["n2", "n3", "n4"])
    t.byzantine.append(victim)
    interval = t.E.PBFT_CHECKPOINT_INTERVAL
    for i in range(1, interval):
        await t.submit("n1", i)
    sm = t.fab.engines[victim].state_machine
    before = sm.compute_application_hash()
    sm.state_data["__corrupted__"] = t.rng.getrandbits(32)
    t.notes.append(f"{victim} application hash changed by corruption: {sm.compute_application_hash() != before}")
    await t.submit("n1", interval)
    await t.fab.settle()


async def s_partition_2x2(t: Trial):
    other = t.rng.choice(["n2", "n3", "n4"])
    a = {"n1", other}
    for x in t.fab.names:
        for y in t.fab.names:
            if (x in a) != (y in a):
                t.fab.cut.add((x, y))
    b = sorted(set(t.fab.names) - a)
    await t.submit("n1", 1)
    await t.submit(b[0], 2)
    await t.submit("n1", 3)


async def s_partition_3x1(t: Trial):
    lone = t.rng.choice(["n2", "n3", "n4"])
    for x in t.fab.names:
        if x != lone:
            t.fab.cut.update({(x, lone), (lone, x)})
    await s_clean(t)
    await t.heal()


async def s_burst(t: Trial):
    async def one(i):
        try:
            r = await asyncio.wait_for(t.fab.engines["n1"].submit_request("c", f"b{i}", _op(i, t.rng)), 20)
            return {"i": i, "via": "n1", "decision": r.get("decision"), "status": r.get("status"), "sequence": r.get("sequence")}
        except Exception as e:
            return {"i": i, "via": "n1", "decision": None, "status": "EXCEPTION", "reason": f"{type(e).__name__}: {e}"[:200]}
    t.requests.extend(await asyncio.gather(*[one(i) for i in range(1, 13)]))
    await t.heal()


# -- must-fail controls (weakened replicas) -----------------------------------------------------

async def c_conflicting_certs(t: Trial):
    t.weaken_quorum(["n2", "n3"], 2)
    await _conflicting_certs(t, ["n2"], ["n3"])


async def c_equivocating_primary(t: Trial):
    t.weaken_quorum(["n2", "n3"], 2)
    t.byzantine.append("n1")
    pa, pb = _payload("A", t.rng), _payload("B", t.rng)
    da, db = t.E.proposal_request_digest(pa), t.E.proposal_request_digest(pb)
    t.attack_digests.extend([da, db])
    for a in ("n2", "n3", "n4"):
        for b in ("n2", "n3", "n4"):
            if a != b:
                t.fab.cut.add((a, b))
    for mtype in (t.T.PRE_PREPARE, t.T.PREPARE, t.T.COMMIT):
        for dst, p, d in (("n2", pa, da), ("n3", pb, db)):
            await t.inject("equivocating_primary", dst, t.msg("n1", mtype, 0, 1, d, p if mtype == t.T.PRE_PREPARE else None))


async def c_replayed_commit(t: Trial):
    t.disable_replay_tracker("n2")
    await t.submit("n1", 1)
    await t.submit("n1", 2)
    await _replay_commits(t, "replayed_commit", only="n2")


# expect: min_commit / max_commit over honest live replicas, converged, attacks_refused, no_attack_commit.
# The three safety checks apply to every trial.
SCENARIOS: List[Dict[str, Any]] = [
    dict(id="SCEN-01", name="clean_baseline", fn=s_clean, expect=dict(min_commit=3, converged=True)),
    dict(id="SCEN-02", name="one_follower_crash", fn=s_one_follower_crash, expect=dict(min_commit=3, converged=True)),
    dict(id="SCEN-03", name="two_followers_crash", fn=s_two_followers_crash, expect=dict(max_commit=0)),
    dict(id="SCEN-04", name="primary_crash_no_proposal", fn=s_primary_crash, expect=dict(max_commit=0)),
    dict(id="SCEN-05", name="leader_failover_view_change", fn=s_failover, view_change=True, expect=dict(min_commit=3, converged=True)),
    dict(id="SCEN-06", name="message_loss_10pct", fn=s_loss(0.10), expect=dict(converged=True)),
    dict(id="SCEN-07", name="message_loss_20pct", fn=s_loss(0.20), expect=dict(converged=True)),
    dict(id="SCEN-08", name="message_loss_40pct", fn=s_loss(0.40), expect=dict(converged=True)),
    dict(id="SCEN-09", name="delay_and_reorder", fn=s_reorder, expect=dict(converged=True)),
    dict(id="SCEN-10", name="message_duplication", fn=s_duplicate, expect=dict(min_commit=3, converged=True)),
    dict(id="SCEN-11", name="invalid_proposal_signature", fn=s_bad_signature("PRE_PREPARE"), expect=dict(min_commit=3, attacks_refused=True)),
    dict(id="SCEN-12", name="invalid_prepare_signature", fn=s_bad_signature("PREPARE"), expect=dict(min_commit=3, attacks_refused=True)),
    dict(id="SCEN-13", name="invalid_commit_signature", fn=s_bad_signature("COMMIT"), expect=dict(min_commit=3, attacks_refused=True)),
    dict(id="SCEN-14", name="stale_epoch_rejection", fn=s_stale_epoch, expect=dict(min_commit=3, attacks_refused=True)),
    dict(id="SCEN-15", name="stale_view_rejection", fn=s_stale_view, view_change=True, expect=dict(min_commit=3, no_attack_commit=True)),
    dict(id="SCEN-16", name="replayed_commit", fn=s_replayed_commit, expect=dict(min_commit=3, attacks_refused=True)),
    dict(id="SCEN-17", name="byzantine_equivocation_primary", fn=s_equivocating_primary, expect=dict()),
    dict(id="SCEN-18", name="byzantine_equivocation_follower", fn=s_equivocating_follower, expect=dict(min_commit=3, no_attack_commit=True)),
    dict(id="SCEN-19", name="insufficient_quorum_2_nodes", fn=s_primary_reaches_one, expect=dict(max_commit=0)),
    dict(id="SCEN-20", name="quorum_recovery_rejoin", fn=s_rejoin, expect=dict(min_commit=3, converged=True)),
    dict(id="SCEN-21", name="conflicting_commit_certificates", fn=s_conflicting_certs, expect=dict()),
    dict(id="SCEN-22", name="state_root_divergence_detection", fn=s_state_divergence, expect=dict(min_commit=10, converged=True, faulty_replica_detects_divergence=True)),
    dict(id="SCEN-23", name="asymmetric_partition_2x2", fn=s_partition_2x2, expect=dict(max_commit=0)),
    dict(id="SCEN-24", name="majority_partition_3x1", fn=s_partition_3x1, expect=dict(min_commit=3, converged=True)),
    dict(id="SCEN-25", name="resource_backpressure_burst", fn=s_burst, expect=dict(converged=True)),
    dict(id="CTRL-01", name="conflicting_certificates_weakened_quorum", fn=c_conflicting_certs, designed_to_fail=True, expect=dict()),
    dict(id="CTRL-02", name="equivocating_primary_weakened_quorum", fn=c_equivocating_primary, designed_to_fail=True, expect=dict()),
    dict(id="CTRL-03", name="replayed_commit_replay_tracker_disabled", fn=c_replayed_commit, designed_to_fail=True, expect=dict(attacks_refused=True)),
]
for _i, _s in enumerate(SCENARIOS, 1):
    _s["number"] = _i


def run_trial(M, sc: Dict[str, Any], index: int, tmp_root: Optional[str] = None) -> Dict[str, Any]:
    seed = sc["number"] * 100000 + index
    rng = random.Random(seed)
    tmp = tempfile.mkdtemp(prefix=f"k3-{sc['id']}-{index}-", dir=tmp_root)
    t0 = time.monotonic()
    rec: Dict[str, Any] = {"schema": SCHEMA, "scenario_id": sc["id"], "scenario": sc["name"], "trial": index, "seed": seed,
                           "designed_to_fail": bool(sc.get("designed_to_fail")), "expect": sc["expect"],
                           "started_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    try:
        fab = M.Fabric(n=4, seed=seed, data_dir=tmp, cluster_id="k3", view_change=bool(sc.get("view_change")))
        t = Trial(M, fab, rng)

        async def go():
            try:
                await asyncio.wait_for(sc["fn"](t), 120)
            except Exception as e:
                rec["harness_error"] = f"{type(e).__name__}: {e}"[:300]
            await fab.settle()
        asyncio.run(go())
        live = [x for x in fab.names if x not in fab.crashed]
        honest = [x for x in live if x not in t.byzantine]
        rec.update({
            "cluster": {"replicas": fab.names, "crashed": sorted(fab.crashed), "byzantine": t.byzantine,
                        "weakened": t.weakened, "quorum_size": {x: fab.engines[x].quorum_size for x in fab.names}},
            "requests": t.requests,
            "injections": t.injections,
            "attack_digests": t.attack_digests,
            "honest": honest,
            "replicas": {x: {"commit_index": fab.engines[x].commit_index, "view": fab.engines[x].view,
                             "application_hash": fab.engines[x].state_machine.compute_application_hash(),
                             "health_state": str(getattr(fab.engines[x].health_state, "value", fab.engines[x].health_state)),
                             "committed": {str(s): d for s, d in sorted(fab.committed_log(x).items())},
                             "quarantined": sorted(fab.engines[x].quarantined_nodes),
                             "equivocation_proofs": len(fab.engines[x].get_equivocation_proofs()),
                             "counters": {k: v for k, v in fab.engines[x].byz_counters.items() if v}}
                         for x in live},
            "network": _fates(fab.log),
            "messages": [[m["src"], m["dst"], m["type"], m["view"], m["seq"], m["digest"], m["fate"]] for m in fab.log],
            "notes": t.notes,
        })
    except Exception as e:
        rec["harness_error"] = f"{type(e).__name__}: {e}"[:300]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    rec["elapsed_s"] = round(time.monotonic() - t0, 3)
    rec["evaluation"] = RS.evaluate(rec)  # written for the reader; recompute_summary.py recomputes it
    return rec


def _run_scenario(args) -> str:
    root, sid, trials, parts = args
    M = _load_engine(Path(root))
    sc = next(s for s in SCENARIOS if s["id"] == sid)
    st = time.monotonic()
    with open(Path(parts) / f"{sid}.jsonl", "w") as f:
        for i in range(trials):
            f.write(json.dumps(run_trial(M, sc, i), sort_keys=True, separators=(",", ":")) + "\n")
    return f"{sid} {sc['name']}: {trials} trials in {time.monotonic() - st:.1f}s"


def _fates(log) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for m in log:
        out[m["fate"]] = out.get(m["fate"], 0) + 1
    return out


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out")
    ap.add_argument("--trials", type=int, default=100)
    ap.add_argument("--only", help="comma-separated scenario ids")
    ap.add_argument("--jobs", type=int, default=1, help="scenarios run in this many processes; seeds and records do not depend on it")
    ap.add_argument("--replay", help="SCENARIO_ID:TRIAL")
    ap.add_argument("--engine-root", default=os.environ.get("CAIN42_ENGINE_ROOT", str(HERE.parents[1])))
    a = ap.parse_args()
    root = Path(a.engine_root).resolve()
    M = _load_engine(root)
    by_id = {s["id"]: s for s in SCENARIOS}
    if a.replay:
        sid, idx = a.replay.split(":")
        print(json.dumps(run_trial(M, by_id[sid], int(idx)), indent=1))
        return 0
    if not a.out:
        ap.error("--out is required")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    chosen = [by_id[x] for x in a.only.split(",")] if a.only else SCENARIOS
    t0 = time.monotonic()
    parts = out / "parts"
    parts.mkdir(exist_ok=True)
    if a.jobs > 1:
        import multiprocessing as mp
        with mp.get_context("spawn").Pool(a.jobs) as pool:
            for line in pool.imap_unordered(_run_scenario, [(str(root), s["id"], a.trials, str(parts)) for s in chosen]):
                print(line, flush=True)
    else:
        for sc in chosen:
            print(_run_scenario((str(root), sc["id"], a.trials, str(parts))), flush=True)
    with open(out / "trials.jsonl", "wb") as f:  # always in scenario order, whatever order the workers finished in
        for sc in chosen:
            f.write((parts / f"{sc['id']}.jsonl").read_bytes())
    shutil.rmtree(parts)
    engine = root / "platform-gateway" / "cain_pbft_engine_33.py"
    summary = RS.summarize(out / "trials.jsonl")
    summary["run"] = {
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "command": "python3 run_campaign.py " + " ".join(sys.argv[1:]),
        "elapsed_s": round(time.monotonic() - t0, 1),
        "python": sys.version.split()[0],
        "engine_version": M.E.PBFT_ENGINE_VERSION,
        "engine_sha256": _sha(engine),
        "fabric_sha256": _sha(root / "scripts" / "cain42_bft" / "message_fabric.py"),
        "harness_sha256": {p.name: _sha(p) for p in (HERE / "run_campaign.py", HERE / "recompute_summary.py")},
        "git_commit": subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
        "scope_limits": [
            "Four production engines in one Python process on one host; messages are function calls, not HTTP.",
            "No real clocks, disks, hosts or network; crash = the replica stops receiving and sending.",
            "One Byzantine member with a scripted attack per scenario; not an optimal adversary.",
            "Seeded testing finds counterexamples; it does not prove their absence.",
            "CTRL scenarios run on replicas the harness weakened on purpose; they say nothing about the engine.",
        ],
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: summary[k] for k in ("totals", "campaign_verdict", "trials_sha256")}, indent=1))
    return 0 if summary["campaign_verdict"] == "AS_EXPECTED" else 1


if __name__ == "__main__":
    sys.exit(main())
