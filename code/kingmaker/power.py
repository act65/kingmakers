"""Power as counterfactual responsiveness (paper, the definition section).

A party's power is the extent to which the outcome depends on what the party
wants: *had p wanted otherwise, the outcome would have been otherwise*. This is the
sensitivity approach of Napel and Widgren (2004), who define ex post power as the
derivative of the equilibrium outcome in a player's ideal point. Here the outcome is
a bundle of issues, so the derivative is a difference:

    r_pj  =  E[y_j | p wants 1 on j]  -  E[y_j | p wants 0 on j]

with everything else held fixed and the mechanism re-solved. ``r_pj`` lies in
[-1, 1]; it is 1 when the outcome on ``j`` follows ``p`` whatever ``p`` wants, 0
when it ignores ``p``, and negative when ``p``'s wish is counterproductive.

Three numbers per party and issue, tied by an identity (Barry's equation):

    success_pj  =  E[1 - |y_j - z_pj|]           p gets what it wants
    luck_pj     =  the same, had p wanted the opposite of what it does
                   (p would have got its *actual* wish anyway)
    success_pj  =  r_pj + luck_pj

Aggregated by the party's own salience:

    Pi_p = sum_j lam_pj r_pj         power: the share of its own agenda p controls
    S_p  = sum_j lam_pj success_pj   = 1 - E L_p(y)
    Luck_p = S_p - Pi_p

A *mechanism* is any function from a ``Game`` to an expected policy in [0,1]^J.
The bargaining equilibrium is one; the benchmarks below are others.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

import numpy as np

from kingmaker.bargain import Game, Solution, solve
from kingmaker.games import simple_game

__all__ = ["PowerReport", "power", "bargaining", "random_dictator", "floor_voting",
           "social_optimum", "regret"]

Mechanism = Callable[[Game], np.ndarray]


@dataclass
class PowerReport:
    r: np.ndarray            # (m, J) responsiveness
    success: np.ndarray      # (m, J)
    luck: np.ndarray         # (m, J)
    Pi: np.ndarray           # (m,) power, own-salience weighted
    S: np.ndarray            # (m,) success
    Luck: np.ndarray         # (m,)
    y: np.ndarray            # (J,) baseline expected policy
    cf_n: int = 0            # counterfactual equilibrium computations (bargaining only)
    cf_max_eps: float = 0.0  # largest exploitability among them
    cf_deadlock: int = 0     # how many ended with no government

    def kappa(self, v: Optional[np.ndarray] = None, s: Optional[np.ndarray] = None) -> np.ndarray:
        """Power per vote. Random party dictatorship gives exactly 1 for everyone."""
        v = s if v is None else v
        return np.divide(self.Pi, v, out=np.zeros_like(self.Pi), where=np.asarray(v) > 0)


def power(g: Game, mechanism: Optional[Mechanism] = None, base: Optional[Solution] = None,
          **solver_kw) -> PowerReport:
    """Responsiveness, success and luck for every party and issue.

    ``mechanism`` defaults to the bargaining equilibrium, with counterfactual solves
    warm-started from the baseline equilibrium ``base`` (solved here if not given).
    """
    if mechanism is None:
        base = solve(g, **solver_kw) if base is None else base
        y0 = base.y_mean
        audit = {"n": 0, "eps": 0.0, "dead": 0}

        def mech(h: Game) -> np.ndarray:
            sol = solve(h, V0=base.V, **solver_kw)
            audit["n"] += 1
            audit["eps"] = max(audit["eps"], float(sol.eps))
            audit["dead"] += int(sol.deadlock)
            return sol.y_mean
    else:
        mech = mechanism
        audit = {"n": 0, "eps": 0.0, "dead": 0}
        y0 = mech(g)
    m, J = g.m, g.J
    r = np.zeros((m, J))
    for p in range(m):
        for j in range(J):
            y_flip = mech(g.with_platform(p, j, 1.0 - g.z[p, j]))[j]
            hi, lo = (y0[j], y_flip) if g.z[p, j] == 1 else (y_flip, y0[j])
            r[p, j] = hi - lo
    success = 1.0 - np.abs(y0[None, :] - g.z)
    luck = success - r
    Pi = (g.lam * r).sum(axis=1)
    S = (g.lam * success).sum(axis=1)
    return PowerReport(r=r, success=success, luck=luck, Pi=Pi, S=S, Luck=S - Pi, y=y0,
                       cf_n=audit["n"], cf_max_eps=audit["eps"], cf_deadlock=audit["dead"])


# --- mechanisms --------------------------------------------------------------

def bargaining(g: Game) -> np.ndarray:
    """Expected policy of the bargaining equilibrium, solved cold."""
    return solve(g).y_mean


def random_dictator(g: Game) -> np.ndarray:
    """Draw a party with probability equal to its seat share; implement its platform.

    The power-proportional benchmark: ``r_pj = s_p`` for every issue, so
    ``Pi_p = s_p`` and power per vote is 1 across the board.
    """
    return g.s @ g.z / g.s.sum()


def floor_voting(g: Game) -> np.ndarray:
    """Each issue decided separately by a seat-weighted majority of platforms.

    The fully unbundled benchmark: a minority government that assembles a majority
    issue by issue. A party moves an issue only when it is pivotal *on that issue*.
    """
    share = g.s @ g.z / g.s.sum()
    return np.where(np.isclose(share, g.quota), 0.5, (share > g.quota).astype(float))


# --- welfare -----------------------------------------------------------------

def social_optimum(g: Game, v: Optional[np.ndarray] = None) -> np.ndarray:
    """The bundle minimising ``sum_p v_p L_p(y)``: a vote- and salience-weighted majority.

    Parties stand in for their voters here, so this is the welfare optimum when each
    party's loss is the mean loss of its own voters.
    """
    v = g.s if v is None else np.asarray(v, float)
    net = (v[:, None] * g.lam * (2.0 * g.z - 1.0)).sum(axis=0)
    return (net > 0).astype(float)


def regret(g: Game, y: np.ndarray, v: Optional[np.ndarray] = None) -> float:
    """``sum_p v_p [L_p(y) - L_p(y_opt)]``, which equals ``sum_j M_j |y_j - y_opt_j|``
    with ``M_j`` the absolute net margin on issue ``j``."""
    v = g.s if v is None else np.asarray(v, float)
    margin = np.abs((v[:, None] * g.lam * (2.0 * g.z - 1.0)).sum(axis=0))
    return float(margin @ np.abs(np.asarray(y, float) - social_optimum(g, v)))
