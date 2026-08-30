"""Government-formation protocols: maps from seats (and platforms) to power ``phi``.

Each protocol returns a power vector on the simplex; the policy is always
``y* = Z phi``. Grouped by which of the paper's axioms they satisfy:

    proportional_executive   power-proportional; not majoritarian
    random_dictatorship      power-proportional in expectation; not majoritarian
    median_party             majoritarian-ish; positional, not combinatorial
    index_protocol           majoritarian; game-measurable  -> Thm 6.4 bites
    coalition_nash           majoritarian; game-measurable
    arbiter_auction          majoritarian; Bertrand bidding -> Thm 6.7 bites harder

``arbiter_auction`` is solved *numerically* on a grid rather than assumed. That was
worth doing: the draft's Prop. 6.8 claimed a *partial*-extraction regime for small
office rents, and the grid search refutes it. ``(z_K, z_K)`` is an equilibrium for
every ``b > 0``, and it is the only one in the continuum limit -- the apparent
partial-extraction equilibria are a discretisation artefact that collapses onto
``z_K`` as the grid is refined. See ``auction_equilibria`` and the tests.
"""
from __future__ import annotations

from typing import Callable, Dict, Optional, Sequence, Tuple

import numpy as np

from kingmaker.games import INDICES, minimal_winning, members, simple_game

__all__ = [
    "proportional_executive", "random_dictatorship", "sample_dictator",
    "median_party", "index_protocol", "coalition_nash", "best_minimal_winning",
    "arbiter_auction", "auction_equilibria", "PROTOCOLS",
]


# --- power-proportional benchmarks -------------------------------------------

def proportional_executive(s: np.ndarray, **_) -> np.ndarray:
    """Gamma^prop: every party's platform weighs its seat share. phi = s."""
    return np.asarray(s, float).copy()


def random_dictatorship(s: np.ndarray, **_) -> np.ndarray:
    """Gamma^RD in expectation: E[phi] = s."""
    return np.asarray(s, float).copy()


def sample_dictator(s: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """One realisation of Gamma^RD: a vertex of the simplex."""
    s = np.asarray(s, float)
    phi = np.zeros_like(s)
    phi[rng.choice(len(s), p=s / s.sum())] = 1.0
    return phi


# --- positional --------------------------------------------------------------

def median_party(s: np.ndarray, z: np.ndarray, **_) -> np.ndarray:
    """Gamma^med: all weight on the party holding the median legislator (1-D)."""
    s = np.asarray(s, float)
    z = np.asarray(z, float).ravel()
    order = np.argsort(z)
    cum = np.cumsum(s[order])
    winner = order[int(np.searchsorted(cum, 0.5 * s.sum(), side="left"))]
    phi = np.zeros_like(s)
    phi[winner] = 1.0
    return phi


# --- game-measurable (the ones Thm 6.4 covers) -------------------------------

def index_protocol(s: np.ndarray, index: str = "banzhaf", quota: float = 0.5,
                   **_) -> np.ndarray:
    """phi = a classical power index of the simple game induced by ``s``."""
    s = np.asarray(s, float)
    G = simple_game(s, quota)
    return INDICES[index](G, len(s))


def best_minimal_winning(s: np.ndarray, z: np.ndarray, quota: float = 0.5) -> int:
    """The minimal winning coalition of least ideological spread (Axelrod-flavoured)."""
    s = np.asarray(s, float)
    z = np.asarray(z, float).ravel()
    G = simple_game(s, quota)
    mw = minimal_winning(G, len(s))
    if not mw:
        raise ValueError("no winning coalition exists")
    return min(mw, key=lambda S: (max(z[list(members(S, len(s)))])
                                  - min(z[list(members(S, len(s)))])))


def coalition_nash(s: np.ndarray, z: np.ndarray, quota: float = 0.5,
                   coalition: Optional[int] = None,
                   within: str = "equal", **_) -> np.ndarray:
    """Gamma^NB: pick a minimal winning coalition, then split power inside it.

    ``within='equal'``      -- symmetric Nash bargaining: every partner gets 1/|C|.
                               This is what the power indices implicitly assume.
    ``within='seats'``      -- weights proportional to seats inside the coalition
                               (the paper's ``phi^fair``, which sets rent R = 0).
    """
    s = np.asarray(s, float)
    C = best_minimal_winning(s, z, quota) if coalition is None else coalition
    mem = list(members(C, len(s)))
    phi = np.zeros_like(s)
    if within == "equal":
        phi[mem] = 1.0 / len(mem)
    elif within == "seats":
        phi[mem] = s[mem] / s[mem].sum()
    else:
        raise ValueError(f"unknown within-coalition rule {within!r}")
    return phi


# --- the arbiter auction (paper Sec. 6.4), solved numerically ----------------

def _auction_payoffs(yA: float, yB: float, zA: float, zB: float, zK: float,
                     b: float) -> Tuple[float, float]:
    """Payoffs to (A, B) when they offer ``yA, yB`` and K takes the closer one.

    Ties are split, so the payoff is the average over the two winners.
    """
    dA, dB = abs(yA - zK), abs(yB - zK)
    if dA < dB:
        return b - (yA - zA) ** 2, -(yA - zB) ** 2
    if dB < dA:
        return -(yB - zA) ** 2, b - (yB - zB) ** 2
    pA = 0.5 * (b - (yA - zA) ** 2) + 0.5 * (-(yB - zA) ** 2)
    pB = 0.5 * (-(yA - zB) ** 2) + 0.5 * (b - (yB - zB) ** 2)
    return pA, pB


def auction_equilibria(zA: float, zB: float, zK: float, b: float,
                       grid: Optional[np.ndarray] = None,
                       lo: Optional[float] = None, hi: Optional[float] = None,
                       n_grid: int = 241) -> list:
    """Brute-force every pure-strategy Nash equilibrium of the offer game on a grid.

    Returns a list of ``(yA, yB, y_implemented)`` triples. Deliberately exhaustive
    rather than clever: the point is to *find out* what the equilibria are, not to
    assume them.

    Note the discretisation effect. On a grid of spacing ``h``, undercutting the
    rival costs a policy step ``h``, worth about ``2|y - z| h`` to the deviator; when
    that exceeds ``b`` the undercutting stops early and spurious partial-extraction
    equilibria appear. They vanish as ``h -> 0``, so refine the grid before drawing
    conclusions about small ``b``.
    """
    if grid is None:
        lo = min(zA, zB, zK) if lo is None else lo
        hi = max(zA, zB, zK) if hi is None else hi
        grid = np.linspace(lo, hi, n_grid)

    nG = len(grid)
    payA = np.empty((nG, nG))
    payB = np.empty((nG, nG))
    for i, ya in enumerate(grid):
        for j, yb in enumerate(grid):
            payA[i, j], payB[i, j] = _auction_payoffs(ya, yb, zA, zB, zK, b)

    bestA = payA.max(axis=0)          # over A's choices, for each of B's
    bestB = payB.max(axis=1)          # over B's choices, for each of A's
    out = []
    for i in range(nG):
        for j in range(nG):
            if payA[i, j] >= bestA[j] - 1e-12 and payB[i, j] >= bestB[i] - 1e-12:
                dA, dB = abs(grid[i] - zK), abs(grid[j] - zK)
                y = grid[i] if dA < dB else (grid[j] if dB < dA else grid[i])
                out.append((float(grid[i]), float(grid[j]), float(y)))
    return out


def arbiter_auction(s: np.ndarray, z: np.ndarray, b: float = 1.0,
                    blocs: Tuple[int, int] = (0, 1), arbiter: int = 2,
                    **_) -> np.ndarray:
    """Gamma^arb: two blocs bid policy concessions for the arbiter's support.

    The outcome is ``y* = z_K``, i.e. ``phi = e_K``, for **any** office rent
    ``b > 0`` -- no condition on the policy stakes is needed. The reason is that a
    losing bloc's relevant comparison is not "govern versus nothing" but "govern at
    ``y`` versus the rival governing at essentially the same ``y``"; matching the
    rival's offer and winning beats losing at that offer by exactly ``b``. So the
    undercutting never stops short of the arbiter's ideal point.

    ``b <= 0`` removes the office motive and the argument collapses (every offer is
    then an equilibrium), so it is rejected.
    """
    s = np.asarray(s, float)
    z = np.asarray(z, float).ravel()
    if b <= 0:
        raise ValueError("arbiter extraction needs a strictly positive office rent")
    phi = np.zeros_like(s)
    phi[arbiter] = 1.0
    return phi


PROTOCOLS: Dict[str, Callable[..., np.ndarray]] = {
    "proportional": proportional_executive,
    "random_dictator": random_dictatorship,
    "median_party": median_party,
    "banzhaf": lambda s, **kw: index_protocol(s, index="banzhaf", **kw),
    "shapley": lambda s, **kw: index_protocol(s, index="shapley_shubik", **kw),
    "coalition_nash": coalition_nash,
    "arbiter_auction": arbiter_auction,
}
