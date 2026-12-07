#!/usr/bin/env python3
"""Small, dependency-free statistics toolkit used by the independent review package.

Everything here is implemented from first principles (or from the standard
library) so that a reviewer can audit the code path and so that the analysis
does not import any CAIN engine module.

Included:
  * paired differences, mean, sample SD, Cohen's dz
  * two-sided paired t test (regularized incomplete beta)
  * t-based confidence interval
  * deterministic bootstrap confidence interval for a mean
  * exact sign-flip permutation test (n <= 20) and Monte-Carlo fallback
  * Holm-Bonferroni correction
  * a power / minimum-detectable-effect approximation for a paired design

This module is deliberately conservative: it reports the exact method used in
the output JSON so a reviewer can replace any component with their own.
"""
from __future__ import annotations

import functools
import math
import random
from typing import Iterable, Sequence


# --------------------------------------------------------------------------
# descriptive
# --------------------------------------------------------------------------

def mean(xs: Sequence[float]) -> float:
    if not xs:
        raise ValueError("mean of empty sequence")
    return sum(xs) / len(xs)


def sd(xs: Sequence[float]) -> float:
    n = len(xs)
    if n < 2:
        return 0.0
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))


def paired_diff(a: Sequence[float], b: Sequence[float]) -> list[float]:
    if len(a) != len(b):
        raise ValueError("paired samples must have equal length")
    return [x - y for x, y in zip(a, b)]


def effect_size_dz(a: Sequence[float], b: Sequence[float]) -> float:
    d = paired_diff(a, b)
    s = sd(d)
    return 0.0 if s == 0 else mean(d) / s


# --------------------------------------------------------------------------
# Student t distribution
# --------------------------------------------------------------------------

def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction for the incomplete beta function (Lentz)."""
    MAXIT = 300
    EPS = 3.0e-14
    FPMIN = 1.0e-300
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < FPMIN:
        d = FPMIN
    d = 1.0 / d
    h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < EPS:
            break
    return h


def _betai(a: float, b: float, x: float) -> float:
    """Regularized incomplete beta I_x(a,b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
        + a * math.log(x) + b * math.log1p(-x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def t_sf(t: float, df: int) -> float:
    """Upper-tail P(T >= t) for Student t with df degrees of freedom."""
    if df <= 0:
        raise ValueError("df must be positive")
    if t == 0:
        return 0.5
    x = df / (df + t * t)
    tail = 0.5 * _betai(df / 2.0, 0.5, x)
    return tail if t > 0 else 1.0 - tail


def t_two_sided_p(t: float, df: int) -> float:
    return min(1.0, 2.0 * t_sf(abs(t), df))


@functools.lru_cache(maxsize=256)
def t_quantile(q: float, df: int) -> float:
    """Quantile of Student t (q in (0,1))."""
    if not 0.0 < q < 1.0:
        raise ValueError("q must be in (0,1)")
    lo, hi = 0.0, 200.0
    for _ in range(120):
        mid = 0.5 * (lo + hi)
        if 1.0 - t_sf(mid, df) < q:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def paired_t_test(a: Sequence[float], b: Sequence[float]) -> dict:
    d = paired_diff(a, b)
    n = len(d)
    if n < 2:
        raise ValueError("need at least two pairs")
    m = mean(d)
    s = sd(d)
    se = s / math.sqrt(n)
    t = 0.0 if se == 0 else m / se
    p = 1.0 if se == 0 else t_two_sided_p(t, n - 1)
    return {
        "n": n,
        "mean_diff": m,
        "sd_diff": s,
        "se": se,
        "t": t,
        "df": n - 1,
        "p_two_sided": p,
        "dz": effect_size_dz(a, b),
    }


def t_ci(a: Sequence[float], b: Sequence[float], level: float = 0.95) -> list[float]:
    d = paired_diff(a, b)
    n = len(d)
    m = mean(d)
    s = sd(d)
    se = s / math.sqrt(n)
    if se == 0:
        return [m, m]
    crit = t_quantile(1.0 - (1.0 - level) / 2.0, n - 1)
    return [m - crit * se, m + crit * se]


def one_sample_t_test(xs: Sequence[float]) -> dict:
    """Two-sided one-sample t test of mean(xs) == 0."""
    n = len(xs)
    if n < 2:
        raise ValueError("need at least two observations")
    m = mean(xs)
    s = sd(xs)
    se = s / math.sqrt(n)
    t = 0.0 if se == 0 else m / se
    p = 1.0 if se == 0 else t_two_sided_p(t, n - 1)
    crit = t_quantile(0.975, n - 1)
    return {"n": n, "mean": m, "sd": s, "se": se, "t": t,
            "df": n - 1, "p_two_sided": p,
            "mean_diff": m, "sd_diff": s,
            "ci95_t": [m - crit * se, m + crit * se],
            "dz": 0.0 if s == 0 else m / s}


def two_sided_one_sample(xs: Sequence[float]) -> float:
    """Convenience alias returning only the two-sided p-value."""
    return one_sample_t_test(xs)["p_two_sided"]


# --------------------------------------------------------------------------
# resampling
# --------------------------------------------------------------------------

def bootstrap_mean_ci(
    xs: Sequence[float],
    level: float = 0.95,
    resamples: int = 10000,
    seed: int = 424242,
) -> list[float]:
    if not xs:
        raise ValueError("empty sample")
    rng = random.Random(seed)
    n = len(xs)
    means = []
    for _ in range(resamples):
        means.append(sum(xs[rng.randrange(n)] for _ in range(n)) / n)
    means.sort()
    alpha = (1.0 - level) / 2.0
    lo = means[max(0, int(alpha * resamples) - 1)]
    hi = means[min(resamples - 1, int((1.0 - alpha) * resamples))]
    return [lo, hi]


def sign_flip_p(
    a: Sequence[float],
    b: Sequence[float],
    exact_limit: int = 20,
    monte_carlo: int = 200000,
    seed: int = 424242,
) -> dict:
    """Two-sided paired sign-flip test.

    Exact enumeration for n <= exact_limit (2**n sign patterns); otherwise a
    deterministic Monte-Carlo estimate.  Reports the method used.
    """
    d = paired_diff(a, b)
    n = len(d)
    obs = abs(mean(d))
    if n <= exact_limit:
        total = 1 << n
        hits = 0
        # enumerate all sign vectors
        for mask in range(total):
            s = 0.0
            for i, x in enumerate(d):
                s += -x if (mask >> i) & 1 else x
            if abs(s / n) + 1e-15 >= obs:
                hits += 1
        return {
            "method": "exact_sign_flip",
            "n": n,
            "patterns": total,
            "p_two_sided": hits / total,
        }
    rng = random.Random(seed)
    hits = 0
    for _ in range(monte_carlo):
        s = 0.0
        for x in d:
            s += -x if rng.getrandbits(1) else x
        if abs(s / n) + 1e-15 >= obs:
            hits += 1
    return {
        "method": "monte_carlo_sign_flip",
        "n": n,
        "resamples": monte_carlo,
        "p_two_sided": (hits + 1) / (monte_carlo + 1),
    }


# --------------------------------------------------------------------------
# multiple comparisons and design
# --------------------------------------------------------------------------

def holm(pvalues: Iterable[float]) -> list[float]:
    """Holm-Bonferroni adjusted p-values, preserving input order."""
    ps = list(pvalues)
    m = len(ps)
    order = sorted(range(m), key=lambda i: ps[i])
    adjusted = [1.0] * m
    running = 0.0
    for rank, idx in enumerate(order):
        val = (m - rank) * ps[idx]
        running = max(running, val)
        adjusted[idx] = min(1.0, running)
    return adjusted


def mde_paired(sd_diff: float, n: int, alpha: float = 0.05, power: float = 0.80) -> float:
    """Approximate minimum detectable mean paired difference (two-sided)."""
    if n < 2 or sd_diff <= 0:
        return 0.0
    z_alpha = 1.959963984540054
    z_power = 0.8416212335729143
    return (z_alpha + z_power) * sd_diff / math.sqrt(n)


def required_n(sd_diff: float, delta: float, alpha: float = 0.05, power: float = 0.80) -> int:
    if sd_diff <= 0 or delta <= 0:
        return 0
    z_alpha = 1.959963984540054
    z_power = 0.8416212335729143
    return int(math.ceil(((z_alpha + z_power) * sd_diff / delta) ** 2))


def decide(effect: float, p_holm: float, sesoi: float, n: int, sd_diff: float) -> str:
    """The review package's decision vocabulary (matches the KSR reports)."""
    if abs(effect) <= 1e-15 and sd_diff == 0.0:
        return "IDENTICAL"
    if effect < 0 and p_holm < 0.05:
        return "NEGATIVE"
    if p_holm < 0.05 and abs(effect) >= sesoi:
        return "CONFIRMED"
    if p_holm < 0.05 and abs(effect) < sesoi:
        return "SIGNIFICANT_BELOW_SESOI"
    if n < required_n(sd_diff, sesoi):
        return "UNDERPOWERED"
    return "INFORMATIVE_NULL"
