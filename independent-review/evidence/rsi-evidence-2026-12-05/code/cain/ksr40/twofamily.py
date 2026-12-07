"""KSR-40 two-family complementary substrate.

Why the previous substrates failed the complementarity gate
-----------------------------------------------------------
In the KSR-39 permutation world every policy draws on the same mechanism and
mining is effectively free, so one fixed policy is strong on both families
(headroom 0.068). A shared budget alone did not fix it (headroom 0.052).

This world makes the two families compete for one hard library cap:

  Family A (breadth)  targets are compositions of primitive pairs.
                      Best strategy: enumerate many primitive pairs (cheap, wide).

  Family B (depth)    targets are (m_i o m_j) o (m_k o m_l) over seed motifs.
                      Best strategy: spend budget composing the specific motif
                      intermediates; breadth items crowd them out of the cap.

A breadth policy fills the cap with primitive pairs and cannot hold the motif
intermediates; a depth policy holds the intermediates and covers few primitive
pairs. The best fixed policy is mediocre on both; the per-mission oracle is not.

Construction is deterministic in (salt, world_id). The mission family is never
exposed; the selector sees only development tasks.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

import numpy as np

M = 16
N_PRIM = 6
N_MOTIF = 8
BREADTH_N = 32
DEPTH_N = 32
DEV_N = 40
GENS = 4
TOTAL_BUDGET = 96          # shared across the mission
CAP = 24                   # added items, on top of the seed library
MINE_COST = 1
SYNTH_COST = 4


def _rng(*parts):
    seed = hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()
    return np.random.default_rng(int(seed[:16], 16))


def then(f, g):
    return g[f]


def h(x):
    return x.tobytes()


@dataclass(frozen=True)
class Task:
    target: np.ndarray
    kind: str          # "breadth" | "depth"


def _perm(r):
    return r.permutation(M).astype(np.uint8)


class TwoFamilyWorld:
    def __init__(self, salt: str, world_id: int):
        self.salt = salt
        self.world_id = world_id
        self.family = "A" if world_id % 2 == 0 else "B"
        r = _rng(salt, world_id, "twofamily")
        self.prims = [_perm(r) for _ in range(N_PRIM)]
        self.motifs = []
        seen = {h(p) for p in self.prims}
        while len(self.motifs) < N_MOTIF:
            x = _perm(r)
            if h(x) not in seen:
                seen.add(h(x))
                self.motifs.append(x)
        seed = self.prims + self.motifs

        base = {h(x) for x in seed}
        for x in seed:
            for y in seed:
                base.add(h(then(x, y)))

        # Breadth: depth-3 over primitives. The initial closure only reaches
        # depth-2, so a (p_i o p_j) intermediate must be materialised into the
        # library before the target is solvable. Primitive-pair mining supplies
        # exactly that intermediate.
        breadth, seen_b = [], set()
        for i in range(N_PRIM):
            for j in range(N_PRIM):
                if i == j:
                    continue
                mid = then(self.prims[i], self.prims[j])
                for k in range(N_PRIM):
                    if k == j:
                        continue
                    t = then(mid, self.prims[k])
                    ht = h(t)
                    if ht in base or ht in seen_b:
                        continue
                    seen_b.add(ht)
                    breadth.append(Task(t, "breadth"))
        self.breadth = breadth[:BREADTH_N]

        breadth_h = {h(t.target) for t in self.breadth}
        depth, used = [], set()
        tries = 0
        while len(depth) < DEPTH_N and tries < 6000:
            tries += 1
            i, j, k, l = (int(x) for x in r.integers(0, N_MOTIF, 4))
            a = then(self.motifs[i], self.motifs[j])
            b = then(self.motifs[k], self.motifs[l])
            if h(a) in breadth_h or h(b) in breadth_h:
                continue
            t = then(a, b)
            if h(t) in used or h(t) in base:
                continue
            used.add(h(t))
            depth.append(Task(t, "depth"))
        self.depth = depth

        self.sealed_breadth = self.breadth
        self.sealed_depth = self.depth
        self.sealed_primary = self.breadth + self.depth
        self.seed = seed

    def dev(self, gen: int):
        """Family-weighted development tasks. Labels are not exposed."""
        r = _rng(self.salt, self.world_id, "dev", gen)
        main = self.breadth if self.family == "A" else self.depth
        other = self.depth if self.family == "A" else self.breadth
        n_main = int(DEV_N * 0.75)
        idx_m = r.choice(len(main), size=min(n_main, len(main)), replace=False)
        idx_o = r.choice(len(other), size=min(DEV_N - len(idx_m), len(other)), replace=False)
        out = [main[int(i)] for i in idx_m] + [other[int(i)] for i in idx_o]
        perm = r.permutation(len(out))
        return [out[int(i)] for i in perm]


def closure(lib) -> set:
    s = {h(x) for x in lib}
    n = len(lib)
    for i in range(n):
        for j in range(n):
            s.add(h(then(lib[i], lib[j])))
    return s


def capability(lib, tasks) -> float:
    if not tasks:
        return 0.0
    s = closure(lib)
    return sum(1 for t in tasks if h(t.target) in s) / len(tasks)


# ------------------------------------------------------------------ policies
@dataclass(frozen=True)
class Genome:
    mine_share: float      # 0..1 of shared budget to breadth mining
    synth_share: float     # 0..1 to depth synthesis
    order: str             # "mine_first" | "synth_first"

    def __str__(self):
        return f"m{self.mine_share:.2f}-s{self.synth_share:.2f}-{self.order}"


def _observed(lib, dev, obs_n, obs_noise, obs_seed, world, genome):
    import random as _random
    r = _random.Random(f"{obs_seed}|{world.salt}|{world.world_id}|{genome}")
    sample = dev if not obs_n or obs_n >= len(dev) else r.sample(dev, obs_n)
    v = capability(lib, sample)
    if obs_noise:
        v += r.gauss(0.0, obs_noise)
    return max(0.0, min(1.0, v))


def run(world, genome: Genome, budget: int = TOTAL_BUDGET, cap_added: int = CAP,
        gens: int = GENS, obs_n: int | None = None, obs_noise: float = 0.0,
        obs_seed: int = 0) -> dict:
    """Shared-budget mission. Mining and synthesis both draw on one pool.

    obs_n / obs_noise model an *evidence-limited selector*: it sees the policy's
    development score on a small, noisy sample instead of the full dev set. The
    policy itself still uses full dev; only the selector's observation is limited.
    """
    seed = list(world.seed)
    added: list = []
    lib_hashes = {h(z) for z in seed}
    remaining = budget
    dev = world.dev(1)
    dev_hashes = {h(t.target) for t in dev}
    base_solved = len(dev_hashes & closure(seed))
    base_closure = closure(seed)
    per_gen = budget / gens

    def current():
        return seed + added[-(cap_added):]

    def add_item(x):
        added.append(x)
        lib_hashes.add(h(x))

    def mine(n_limit, gen_budget):
        nonlocal remaining
        spent = 0
        for x in world.prims:
            for y in world.prims:
                if spent >= n_limit or remaining <= 0 or spent >= gen_budget:
                    return spent
                t = then(x, y)
                if h(t) in lib_hashes:
                    continue
                add_item(t)
                remaining -= MINE_COST
                spent += MINE_COST
        return spent

    def new_dev_hits(c):
        hits = set()
        hc = h(c)
        if hc in dev_hashes:
            hits.add(hc)
        for z in current():
            k1 = h(then(c, z))
            if k1 in dev_hashes:
                hits.add(k1)
            k2 = h(then(z, c))
            if k2 in dev_hashes:
                hits.add(k2)
        kc = h(then(c, c))
        if kc in dev_hashes:
            hits.add(kc)
        return hits

    solved = set(dev_hashes & base_closure)
    motif_pairs = [then(a, b) for a in world.motifs for b in world.motifs]

    def pair_potential(c):
        """How many dev targets c could complete with one more motif pair."""
        n = 0
        for d in motif_pairs:
            if h(then(c, d)) in dev_hashes or h(then(d, c)) in dev_hashes:
                n += 1
        return n

    def synth(n_limit, gen_budget):
        nonlocal remaining, solved
        spent = 0
        for _ in range(n_limit):
            if remaining < SYNTH_COST or spent + SYNTH_COST > gen_budget:
                break
            best, best_score = None, 0.0
            for c in motif_pairs:
                if h(c) in lib_hashes:
                    continue
                immediate = len(new_dev_hits(c) - solved)
                score = 10.0 * immediate + pair_potential(c)
                if score > best_score:
                    best, best_score = c, score
            if best is None:
                break
            add_item(best)
            solved |= new_dev_hits(best)
            remaining -= SYNTH_COST
            spent += SYNTH_COST
        return spent

    for g in range(1, gens + 1):
        gen_budget = min(per_gen, remaining)
        share = max(1e-9, genome.mine_share + genome.synth_share)
        mine_b = gen_budget * genome.mine_share / share
        synth_b = gen_budget * genome.synth_share / share
        if genome.order == "mine_first":
            mine(int(mine_b // MINE_COST), mine_b)
            synth(int(synth_b // SYNTH_COST), synth_b)
        else:
            synth(int(synth_b // SYNTH_COST), synth_b)
            mine(int(mine_b // MINE_COST), mine_b)
        if remaining <= 0:
            break

    lib = current()
    b = capability(lib, world.sealed_breadth)
    d = capability(lib, world.sealed_depth)
    return {
        "family": world.family,
        "breadth": round(b, 6),
        "depth": round(d, 6),
        "primary": round(capability(lib, world.sealed_primary), 6),
        "score": round(b if world.family == "A" else d, 6),
        "other": round(d if world.family == "A" else b, 6),
        "dev": round(capability(lib, dev), 6),
        "dev_obs": round(_observed(lib, dev, obs_n, obs_noise, obs_seed, world, genome), 6),
        "items": len(lib), "spent": budget - remaining,
    }


def panel() -> list:
    out = []
    for mine in (0.0, 0.25, 0.5, 0.75, 1.0):
        for synth in (0.0, 0.25, 0.5, 0.75, 1.0):
            if mine == 0.0 and synth == 0.0:
                continue
            for order in ("mine_first", "synth_first"):
                out.append(Genome(mine, synth, order))
    return out
