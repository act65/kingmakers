"""The cordoned triad: two blocs that will not govern together, and a pivot.

The canonical kingmaker configuration, with enough structure to be solved by hand.
Issues come in three kinds, by who sides with whom:

    T1   K sides with A against B          bloc mass t = (1 - c) / 2
    T2   K sides with B against A          bloc mass t
    T3   A and B agree, K dissents         bloc mass c     ("consensus" issues)

The blocs spread their salience evenly (mass ``c`` on T3, ``t`` on each of T1, T2).
The pivot puts mass ``k`` on T3 and ``(1 - k) / 2`` on each of T1 and T2. ``k > c``
makes the pivot a *niche* party: what it cares about most is exactly what both
blocs oppose. T1 and T2 are where the pivot is the issue-by-issue median; T3 is
where it is a minority of one.

``solve_symmetric`` is the closed form of the symmetric stationary equilibrium, at
any discount factor. ``limit_concession`` is its patient limit.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

import numpy as np

from kingmaker.bargain import Game

__all__ = ["make", "limit_concession", "solve_symmetric", "TriadEq", "frontier", "rival_loss"]

A, B, K = 0, 1, 2


def make(J: int = 40, c: float = 0.0, k: Optional[float] = None, v_K: float = 0.02,
         cordon: bool = True, jitter: float = 0.0, seed: int = 0, **kw) -> Game:
    """The triad as a ``Game``. Issues are ordered T1, T2, T3.

    ``jitter`` multiplies saliences by log-normal noise, which breaks the ties that
    make the proposer's knapsack degenerate when saliences are exactly uniform.
    """
    n3 = int(round(c * J))
    n1 = (J - n3) // 2
    n2 = J - n3 - n1
    if n1 != n2:
        raise ValueError("J - c J must be even so that T1 and T2 have equal mass")
    zA = np.zeros(J)
    zB = np.r_[np.ones(n1 + n2), np.zeros(n3)]
    zK = np.r_[np.zeros(n1), np.ones(n2), np.ones(n3)]
    lam = np.full((3, J), 1.0 / J)
    if k is not None and n3:
        lam[K] = np.r_[np.full(n1 + n2, (1.0 - k) / (n1 + n2)), np.full(n3, k / n3)]
    if jitter:
        rng = np.random.default_rng(seed)
        lam = lam * np.exp(jitter * rng.standard_normal(lam.shape))
        lam /= lam.sum(axis=1, keepdims=True)
    s = np.array([(1.0 - v_K) / 2.0, (1.0 - v_K) / 2.0, v_K])
    return Game(z=np.array([zA, zB, zK]), lam=lam, s=s,
                cordon=((A, B),) if cordon else (), labels=("A", "B", "K"), **kw)


# --- the two piecewise-linear maps the equilibrium is built from --------------

def _niche_first(c: float, k: float) -> bool:
    """Does the pivot buy consensus issues before contested ones?

    It buys in decreasing order of its own salience per unit of the bloc's:
    ``k / c`` on T3 against ``((1-k)/2) / ((1-c)/2)`` on T2.
    """
    if c <= 0:
        return False
    return k / c >= (1.0 - k) / (1.0 - c)


def frontier(ell: float, c: float, k: float) -> float:
    """The pivot's loss when its partner bloc concedes a loss of ``ell``."""
    t = (1.0 - c) / 2.0
    kt = (1.0 - k) / 2.0
    if c <= 0:
        return kt * (1.0 - min(ell, t) / t) if t > 0 else 0.0
    if _niche_first(c, k):
        if ell <= c:
            return kt + k * (1.0 - ell / c)
        return kt * (1.0 - min(ell - c, t) / t)
    if ell <= t:
        return k + kt * (1.0 - ell / t)
    return k * (1.0 - min(ell - t, c) / c)


def rival_loss(ell: float, c: float, k: float) -> float:
    """A bloc's loss from the *rival's* deal, when the rival concedes ``ell``.

    In opposition a bloc loses every contested issue the pivot does not buy back
    for its side, and every consensus issue the pivot buys from the rival.
    """
    t = (1.0 - c) / 2.0
    if c <= 0:
        return 2.0 * t - min(ell, t)
    if _niche_first(c, k):
        return 2.0 * t + ell if ell <= c else 2.0 * t + c - min(ell - c, t)
    return 2.0 * t - ell if ell <= t else t + min(ell - t, c)


def limit_concession(b: float, beta: float, c: float = 0.0, k: float = 0.0) -> float:
    """The bloc's concession in the patient limit ``delta -> 1``.

    Each bloc concedes until governing on those terms is exactly as good as
    watching the rival govern on the same terms:

        b - (1 + beta) ell  =  - rival_loss(ell).

    With no consensus issues this is ``(1 + b) / (2 + beta)``, capped at 1/2. A
    conceded *contested* issue is deterred twice -- by blame, and because in
    opposition the bloc would have lost it anyway only if the pivot sided against
    it. A conceded *consensus* issue is deterred by blame alone, since the rival
    would concede it too: hence ``(b + 1 - c) / beta`` while the pivot is still
    buying consensus issues. Participation (governing must beat the status quo) is
    checked separately, in ``solve_symmetric``.
    """
    t = (1.0 - c) / 2.0
    cap = c + t
    if c > 0 and _niche_first(c, k):
        first = (b + 1.0 - c) / beta if beta > 0 else np.inf
        if first <= c:
            return first
        return min(cap, c + (b + 1.0 - (1.0 + beta) * c) / (2.0 + beta))
    first = (b + 2.0 * t) / (2.0 + beta)
    if first <= t:
        return first
    if c <= 0:
        return t
    # contested issues exhausted; consensus issues next, deterred by blame alone:
    # (1 + beta)(t + x) = b + t + x  gives  ell = t + x = b / beta
    return min(cap, b / beta) if beta > 0 else cap


@dataclass
class TriadEq:
    ell_K: float       # bloc's loss in the deal the pivot proposes
    ell_X: float       # bloc's loss in the deal the bloc proposes
    V_K: float
    V_X: float
    forms: bool        # False if no government beats the status quo for both sides

    def pivot_loss(self, c: float, k: float, rho_K: float) -> float:
        return rho_K * frontier(self.ell_K, c, k) + (1 - rho_K) * frontier(self.ell_X, c, k)


def solve_symmetric(b: float, beta: float, delta: float, c: float = 0.0, k: float = 0.0,
                    rho_K: float = 1.0 / 3.0, Q_X: float = 0.5, Q_K: float = 0.5) -> TriadEq:
    """The symmetric no-delay stationary equilibrium, exactly, at any ``delta``.

    Unknowns: ``ell_K`` (what the pivot extracts when it proposes) and ``ell_X``
    (what a bloc gives up when it proposes). Each proposer holds its partner to the
    partner's floor ``w = delta V - (1 - delta) Q``; the pivot mixes evenly between
    the blocs. The maps are piecewise linear, so the fixed point is found by
    bisection on the two monotone conditions rather than by enumerating pieces.
    """
    t = (1.0 - c) / 2.0
    cap = c + t
    r = rho_K

    def values(lk: float, lx: float) -> Tuple[float, float]:
        VK = r * (b - (1 + beta) * frontier(lk, c, k)) + (1 - r) * (b - (1 + beta) * frontier(lx, c, k))
        VX = (r * (0.5 * (b - (1 + beta) * lk) - 0.5 * rival_loss(lk, c, k))
              + (1 - r) * (0.5 * (b - (1 + beta) * lx) - 0.5 * rival_loss(lx, c, k)))
        return VK, VX

    def inner(lx: float) -> float:
        """Given the blocs' own proposals, the pivot's extraction ``ell_K``."""
        def gap(lk: float) -> float:
            _, VX = values(lk, lx)
            return (b - (1 + beta) * lk) - (delta * VX - (1 - delta) * Q_X)
        if gap(cap) >= 0:
            return cap                       # the bloc accepts everything
        lo, hi = 0.0, cap
        if gap(lo) < 0:
            return np.nan
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if gap(mid) >= 0 else (lo, mid)
        return lo

    def outer_gap(lx: float) -> float:
        lk = inner(lx)
        if np.isnan(lk):
            return np.nan
        VK, _ = values(lk, lx)
        return (b - (1 + beta) * frontier(lx, c, k)) - (delta * VK - (1 - delta) * Q_K)

    # the bloc concedes as little as the pivot will accept: smallest lx with gap >= 0
    if outer_gap(0.0) >= 0:
        lx = 0.0
    else:
        lo, hi = 0.0, cap
        if np.isnan(outer_gap(hi)) or outer_gap(hi) < 0:
            return TriadEq(np.nan, np.nan, -Q_K, -Q_X, False)
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            g = outer_gap(mid)
            lo, hi = (lo, mid) if (not np.isnan(g) and g >= 0) else (mid, hi)
        lx = hi
    lk = inner(lx)
    if np.isnan(lk):
        return TriadEq(np.nan, np.nan, -Q_K, -Q_X, False)
    VK, VX = values(lk, lx)
    # participation: each proposer must prefer its own proposal to waiting
    wK = delta * VK - (1 - delta) * Q_K
    wX = delta * VX - (1 - delta) * Q_X
    ok = (b - (1 + beta) * frontier(lk, c, k) >= wK - 1e-9) and (b - (1 + beta) * lx >= wX - 1e-9)
    if not ok:
        return TriadEq(np.nan, np.nan, -Q_K, -Q_X, False)
    return TriadEq(lk, lx, VK, VX, True)
