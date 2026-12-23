"""Simple games from seat shares, and the classical power indices.

This is the combinatorial half of the model: the map

    seat shares  s  -->  simple game  G_s = { S : s(S) > 1/2 }  -->  power  phi

Everything downstream of ``simple_game`` sees only *which coalitions win*, never the
weights that produced them. That is the whole content of the quantisation theorem
(paper Thm 6.4): the first arrow is a step function, so any ``phi`` computed from
``G_s`` alone is locally constant in ``s`` while ``s`` varies continuously, and the
ratio phi_p / v_p therefore blows up wherever a cell reaches down to v_p = 0.

Coalitions are encoded as bitmasks (ints), so ``S`` contains player ``p`` iff
``S >> p & 1``. Everything here is exponential in ``m``; intended for m <= ~12.
"""
from __future__ import annotations

from itertools import permutations
from math import factorial
from typing import Callable, Dict, Iterator, List, Optional, Sequence, Tuple

import numpy as np

__all__ = [
    "coalitions", "members", "simple_game", "is_winning", "winning_coalitions",
    "minimal_winning", "is_critical", "critical_players", "is_dummy",
    "is_veto_player", "banzhaf", "shapley_shubik", "deegan_packel", "holler",
    "johnston", "INDICES", "is_arbiter", "arbiters", "pivot_multiplicity",
    "max_pivot_multiplicity", "game_signature", "compatible", "feasible_winning",
]


# --- coalition plumbing ------------------------------------------------------

def coalitions(m: int) -> Iterator[int]:
    """All 2^m coalitions of an m-player game, as bitmasks."""
    return iter(range(1 << m))


def members(S: int, m: int) -> Tuple[int, ...]:
    """The players in coalition ``S``."""
    return tuple(p for p in range(m) if (S >> p) & 1)


def _weight(S: int, s: np.ndarray) -> float:
    tot = 0.0
    for p in range(len(s)):
        if (S >> p) & 1:
            tot += s[p]
    return tot


def simple_game(s: Sequence[float], quota: float = 0.5) -> frozenset:
    """The set of winning coalitions: ``{ S : s(S) > quota }``.

    ``quota`` is a *share*, so the default 0.5 is a strict majority. Ties at exactly
    the quota lose, matching "more than half the seats".
    """
    s = np.asarray(s, dtype=float)
    m = len(s)
    return frozenset(S for S in coalitions(m) if _weight(S, s) > quota)


def is_winning(S: int, G: frozenset) -> bool:
    return S in G


def winning_coalitions(G: frozenset) -> List[int]:
    return sorted(G)


def minimal_winning(G: frozenset, m: int) -> List[int]:
    """Winning coalitions with no winning proper subset."""
    out = []
    for S in sorted(G):
        if all((S & ~(1 << p)) not in G for p in members(S, m)):
            out.append(S)
    return out


def is_critical(p: int, S: int, G: frozenset) -> bool:
    """``p`` turns ``S`` from winning to losing by leaving."""
    return (S in G) and ((S & ~(1 << p)) not in G)


def critical_players(S: int, G: frozenset, m: int) -> Tuple[int, ...]:
    return tuple(p for p in members(S, m) if is_critical(p, S, G))


def is_dummy(p: int, G: frozenset, m: int) -> bool:
    """``p`` is critical in no winning coalition."""
    return not any(is_critical(p, S, G) for S in G)


def is_veto_player(p: int, G: frozenset, m: int) -> bool:
    """Every winning coalition contains ``p``."""
    return all((S >> p) & 1 for S in G)


# --- power indices -----------------------------------------------------------
#
# All five satisfy the paper's (A3) game-measurability, (A4) anonymity and
# (A5) null-player, so Thm 6.4 covers all of them at once. Each returns a vector
# on the simplex.

def _normalise(raw: np.ndarray) -> np.ndarray:
    tot = raw.sum()
    if tot <= 0:
        # No player is ever critical (e.g. the empty game). Spread uniformly.
        return np.full_like(raw, 1.0 / len(raw))
    return raw / tot


def banzhaf(G: frozenset, m: int) -> np.ndarray:
    """Normalised Banzhaf index: share of critical-membership ("swing") counts."""
    raw = np.zeros(m)
    for S in G:
        for p in members(S, m):
            if (S & ~(1 << p)) not in G:
                raw[p] += 1.0
    return _normalise(raw)


def banzhaf_feasible(G: frozenset, m: int, cordon=()) -> np.ndarray:
    """Banzhaf index counting swings only in coalitions that contain no cordoned pair.

    A member is critical in a feasible winning coalition if the coalition loses without
    it. With no cordon this is :func:`banzhaf`.
    """
    raw = np.zeros(m)
    for S in G:
        if any((S >> a) & 1 and (S >> b) & 1 for a, b in cordon):
            continue
        for p in members(S, m):
            if (S & ~(1 << p)) not in G:
                raw[p] += 1.0
    return _normalise(raw)


def shapley_shubik(G: frozenset, m: int) -> np.ndarray:
    """Shapley--Shubik index: probability of being pivotal in a uniform random order.

    Uses the combinatorial form (sum over coalitions weighted by
    ``|S|!(m-|S|-1)!/m!``) rather than enumerating m! permutations.
    """
    raw = np.zeros(m)
    fact = factorial(m)
    for p in range(m):
        for S in coalitions(m):
            if (S >> p) & 1:
                continue
            if (S not in G) and ((S | (1 << p)) in G):
                k = bin(S).count("1")
                raw[p] += factorial(k) * factorial(m - k - 1) / fact
    return _normalise(raw)


def deegan_packel(G: frozenset, m: int) -> np.ndarray:
    """Deegan--Packel: each minimal winning coalition splits one unit equally."""
    mw = minimal_winning(G, m)
    raw = np.zeros(m)
    for S in mw:
        mem = members(S, m)
        for p in mem:
            raw[p] += 1.0 / len(mem)
    return _normalise(raw)


def holler(G: frozenset, m: int) -> np.ndarray:
    """Holler's public good index: share of minimal winning coalitions containing p."""
    mw = minimal_winning(G, m)
    raw = np.zeros(m)
    for S in mw:
        for p in members(S, m):
            raw[p] += 1.0
    return _normalise(raw)


def johnston(G: frozenset, m: int) -> np.ndarray:
    """Johnston: each vulnerable coalition splits a unit among its critical members."""
    raw = np.zeros(m)
    for S in G:
        crit = critical_players(S, G, m)
        if not crit:
            continue
        for p in crit:
            raw[p] += 1.0 / len(crit)
    return _normalise(raw)


INDICES: Dict[str, Callable[[frozenset, int], np.ndarray]] = {
    "banzhaf": banzhaf,
    "shapley_shubik": shapley_shubik,
    "deegan_packel": deegan_packel,
    "holler": holler,
    "johnston": johnston,
}


# --- ideological feasibility -------------------------------------------------
#
# Arithmetic is not the only constraint on a government: two blocs may simply refuse
# to serve together (a cordon sanitaire, or mutual exclusion between the two large
# parties). That restriction lives *outside* the simple game, because removing
# {A,B,K} while keeping {A,K} would make the game non-monotone and break the power
# indices. So we keep G monotone and filter separately.

def compatible(S: int, cordon: Optional[Sequence[Tuple[int, int]]], m: int) -> bool:
    """True unless ``S`` contains both members of some mutually-excluding pair."""
    if not cordon:
        return True
    for p, q in cordon:
        if ((S >> p) & 1) and ((S >> q) & 1):
            return False
    return True


def feasible_winning(G: frozenset, m: int,
                     cordon: Optional[Sequence[Tuple[int, int]]] = None) -> List[int]:
    """Winning coalitions that no cordon rules out."""
    return [S for S in sorted(G) if compatible(S, cordon, m)]


# --- kingmaker structure -----------------------------------------------------

def is_arbiter(k: int, G: frozenset, m: int) -> bool:
    """Paper Def. 5.1: ``k`` can choose between two disjoint blocs.

    True iff there are winning ``C1, C2`` with ``C1 & C2 == {k}`` and ``k`` critical
    in both -- i.e. the rest of the chamber splits into two blocs, neither winning
    alone, each winning with ``k``.
    """
    bit = 1 << k
    cands = [S for S in G if (S & bit) and is_critical(k, S, G)]
    for i, C1 in enumerate(cands):
        for C2 in cands[i:]:
            if (C1 & C2) == bit:
                return True
    return False


def arbiters(G: frozenset, m: int) -> Tuple[int, ...]:
    return tuple(k for k in range(m) if is_arbiter(k, G, m))


def pivot_multiplicity(A: int, G: frozenset, m: int,
                       cordon: Optional[Sequence[Tuple[int, int]]] = None) -> int:
    """Paper Def. 5.2: how many single parties can complete the losing bloc ``A``.

    With a ``cordon``, a completer only counts if the resulting government is
    ideologically feasible -- which is what makes the two large blocs in Cor. 6.10
    unable to simply coalesce with each other.
    """
    if A in G and compatible(A, cordon, m):
        return 0
    return sum(1 for k in range(m)
               if not ((A >> k) & 1)
               and (A | (1 << k)) in G
               and compatible(A | (1 << k), cordon, m))


def max_pivot_multiplicity(G: frozenset, m: int,
                           cordon: Optional[Sequence[Tuple[int, int]]] = None) -> int:
    """Largest ``mu(A)`` over losing coalitions ``A`` that some single party completes.

    The design variable of paper Prop. 6.9: rent falls as this rises, because the
    bloc can play its candidate pivots off against each other.
    """
    best = 0
    for A in coalitions(m):
        if A in G and compatible(A, cordon, m):
            continue
        best = max(best, pivot_multiplicity(A, G, m, cordon))
    return best


def game_signature(G: frozenset, m: int) -> Tuple[int, ...]:
    """A canonical fingerprint of the simple game, for testing that ``G`` is constant.

    Two seat vectors have the same signature iff they induce literally the same set
    of winning coalitions. Used to exhibit the cells on which the quantisation
    theorem's ``phi`` is pinned.
    """
    return tuple(sorted(G))
