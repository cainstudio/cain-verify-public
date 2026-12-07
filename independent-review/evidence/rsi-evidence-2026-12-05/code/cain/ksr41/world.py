"""KSR-41: a response-identifiable world for cost-sensitive routing.

Static features do not reveal the mission's kind. The kind is assigned by an
independent hash, and is inferable only from how candidate operators *respond*
to a probe. Probing costs budget; the remaining budget is deployed on the chosen
operator. The fixed portfolio cannot route, so it is the correct strong control.

Families (hidden kinds)
  A  breadth-dominant   best operator: breadth mining
  B  depth-dominant     best operator: depth synthesis
  C  mixed              best operator: balanced

Operators are the KSR-40 genomes. Probe = one generation at the probe budget;
deploy = four generations at the remaining budget. Score is the kind's sealed
bank.
"""
from __future__ import annotations

import hashlib

import numpy as np

from cain.ksr40.twofamily import DEV_N, Genome, TwoFamilyWorld, h, run, then

BUDGET = 96
PROBE = 16
BUDGETS = (BUDGET, BUDGET - PROBE, BUDGET - 2 * PROBE, BUDGET - 3 * PROBE)

OPS = (
    Genome(1.00, 0.00, "mine_first"),     # breadth
    Genome(0.00, 1.00, "synth_first"),    # depth
    Genome(0.50, 0.50, "synth_first"),    # balanced
)
KINDS = ("A", "B", "C")


def kind_of(salt: str, wid: int) -> str:
    d = hashlib.sha256(f"kind|{salt}|{wid}".encode()).digest()[0]
    return KINDS[d % 3]


class KindWorld(TwoFamilyWorld):
    """TwoFamilyWorld with a hidden, response-identifiable kind and a mixed bank."""

    def __init__(self, salt: str, wid: int):
        super().__init__(salt, wid)
        self.kind = kind_of(salt, wid)
        self.mixed = self.breadth + self.depth

    def dev(self, gen: int):
        r = np.random.default_rng(
            int(hashlib.sha256(f"{self.salt}|{self.world_id}|kdev|{gen}".encode())
                .hexdigest()[:16], 16))
        if self.kind == "A":
            main, other, n_main = self.breadth, self.depth, int(DEV_N * 0.8)
        elif self.kind == "B":
            main, other, n_main = self.depth, self.breadth, int(DEV_N * 0.8)
        else:
            main, other, n_main = self.mixed, self.mixed, DEV_N
        idx_m = r.choice(len(main), size=min(n_main, len(main)), replace=False)
        idx_o = r.choice(len(other), size=min(DEV_N - len(idx_m), len(other)), replace=False)
        out = [main[int(i)] for i in idx_m] + [other[int(i)] for i in idx_o]
        perm = r.permutation(len(out))
        return [out[int(i)] for i in perm]

    def endpoint(self, r: dict) -> float:
        return {"A": r["breadth"], "B": r["depth"], "C": r["primary"]}[self.kind]


def probe_response(world: KindWorld, op: int, probe: int = PROBE) -> float:
    r = run(world, OPS[op], budget=probe, gens=1)
    return float(r["dev"])


def deploy_score(world: KindWorld, op: int, budget: int) -> float:
    r = run(world, OPS[op], budget=budget, gens=4)
    return float(world.endpoint(r))


class MissionBank:
    """All probe responses and deploy scores for one mission."""

    def __init__(self, salt: str, wid: int):
        self.salt = salt
        self.wid = wid
        w = KindWorld(salt, wid)
        self.kind = w.kind
        self.probes = [probe_response(w, k) for k in range(len(OPS))]
        self.deploy = {k: {b: deploy_score(w, k, b) for b in BUDGETS}
                       for k in range(len(OPS))}

    def to_dict(self):
        return {"salt": self.salt, "world_id": self.wid, "kind": self.kind,
                "probes": [round(x, 6) for x in self.probes],
                "deploy": {str(k): {str(b): v for b, v in d.items()}
                           for k, d in self.deploy.items()}}
