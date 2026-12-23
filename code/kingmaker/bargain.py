"""Coalition bargaining over a divisible bundle of issues, with a status quo.

This is the model the paper's results are stated for. It differs from the older
``negotiation.py`` in three ways, each made to remove an artefact:

  * **Policy is divisible.** ``y in [0,1]^J``: issue ``j`` can be conceded in part
    (a phased reform, a budget share, a probability). Losses are linear,
    ``L_p(y) = sum_j lam_pj |y_j - z_pj|``. The proposer's problem is then a linear
    programme (a fractional knapsack for two-party coalitions) instead of a search
    over ``2^J`` bundles, and the Pareto frontier between two parties is concave
    with no integrality gaps.

  * **There is a status quo.** Until a government is invested the status quo ``q``
    stays in force and everyone bears ``L_p(q)``. In ``negotiation.py`` delay pays
    0, i.e. "no policy" is every party's bliss point, which makes deadlock an
    equilibrium of every game for a reason that has nothing to do with politics.

  * **Proposers may mix over coalitions.** A pivot that strictly preferred one bloc
    would never deal with the other, whose continuation value would then fall until
    it became the cheaper partner. The equilibrium has the pivot indifferent and
    mixing. We find it by logit-smoothing the choice of coalition and annealing the
    temperature, and we *report the exploitability* ``eps`` of what comes out: the
    most any proposer could gain by a different proposal. Acceptance is exact.

Payoffs are per-period averages. A government ``(C, y)`` invested for good pays

    p in C :      b - (1 + beta) L_p(y)
    p not in C :  - L_p(y)

and a round without agreement pays ``-L_p(q)``. So ``p`` accepts ``(C, y)`` iff

    b - (1 + beta) L_p(y)  >=  w_p := -(1 - delta) L_p(q) + delta V_p .

Seat shares enter in exactly two places: the set of winning coalitions, and (only
if asked) the recognition probabilities. That is the precise sense in which the
game is *quantised* (paper, quantisation theorem).
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import List, Optional, Sequence, Tuple, Union

import numpy as np
from scipy.optimize import linprog, root

from kingmaker.games import compatible, members, simple_game

__all__ = ["Game", "Option", "Solution", "solve", "loss", "pair_deal", "coalition_deal"]

_TOL = 1e-9


# --- primitives --------------------------------------------------------------

@dataclass(frozen=True)
class Game:
    """A bargaining game.

    ``z``       (m, J) platforms in {0, 1}.
    ``lam``     (m, J) saliences, rows summing to 1.
    ``s``       (m,) seat shares.
    ``b``       office rent, in units of policy loss (which lies in [0, 1]).
    ``beta``    blame: a governing party bears ``(1 + beta)`` of its policy loss.
    ``delta``   discount factor per bargaining round.
    ``rho``     recognition probabilities: ``"uniform"``, ``"seats"`` or an array.
    ``cordon``  pairs of parties that will not serve together.
    ``q``       (J,) status quo in [0, 1]; default 1/2 on every issue, which costs
                every party exactly 1/2.
    """
    z: np.ndarray
    lam: np.ndarray
    s: np.ndarray
    b: float = 0.3
    beta: float = 0.0
    delta: float = 0.95
    rho: Union[str, np.ndarray] = "uniform"
    cordon: Tuple[Tuple[int, int], ...] = ()
    q: Optional[np.ndarray] = None
    quota: float = 0.5
    labels: Tuple[str, ...] = ()

    def __post_init__(self) -> None:
        z = np.asarray(self.z, dtype=float)
        lam = np.asarray(self.lam, dtype=float)
        s = np.asarray(self.s, dtype=float)
        if z.shape != lam.shape or z.ndim != 2:
            raise ValueError("z and lam must both be (m, J)")
        if len(s) != z.shape[0]:
            raise ValueError("s needs one entry per party")
        if not np.all((z == 0) | (z == 1)):
            raise ValueError("platforms must be binary")
        if not np.allclose(lam.sum(axis=1), 1.0):
            raise ValueError("each party's salience must sum to 1")
        if not 0.0 <= self.delta < 1.0:
            raise ValueError("delta must lie in [0, 1)")
        if self.b < 0 or self.beta < 0:
            raise ValueError("b and beta must be non-negative")
        object.__setattr__(self, "z", z)
        object.__setattr__(self, "lam", lam)
        object.__setattr__(self, "s", s)
        q = np.full(z.shape[1], 0.5) if self.q is None else np.asarray(self.q, float)
        object.__setattr__(self, "q", q)
        if not self.labels:
            object.__setattr__(self, "labels", tuple(f"P{i}" for i in range(z.shape[0])))
        object.__setattr__(self, "cordon", tuple(tuple(c) for c in self.cordon))

    @property
    def m(self) -> int:
        return self.z.shape[0]

    @property
    def J(self) -> int:
        return self.z.shape[1]

    def recognition(self) -> np.ndarray:
        if isinstance(self.rho, str):
            if self.rho == "uniform":
                return np.full(self.m, 1.0 / self.m)
            if self.rho == "seats":
                return self.s / self.s.sum()
            raise ValueError("rho must be 'uniform', 'seats' or an array")
        r = np.asarray(self.rho, float)
        return r / r.sum()

    def feasible(self) -> List[int]:
        """Winning coalitions the cordon permits, as bitmasks."""
        G = simple_game(self.s, quota=self.quota)
        return [S for S in sorted(G) if compatible(S, self.cordon, self.m)]

    def minimal_feasible(self) -> List[int]:
        """Feasible coalitions with no feasible proper subset.

        A proposer never gains from a non-minimal coalition when ``beta >= 0``: an
        extra partner adds a constraint and nothing else. Restricting to these is
        therefore without loss, and it keeps the linear programmes small.
        """
        feas = set(self.feasible())
        return [S for S in sorted(feas) if not any(T != S and (T & S) == T for T in feas)]

    def with_platform(self, p: int, j: int, value: float) -> "Game":
        z = self.z.copy()
        z[p, j] = value
        return replace(self, z=z)


def loss(g: Game, y: np.ndarray) -> np.ndarray:
    """(m,) losses ``L_p(y) = sum_j lam_pj |y_j - z_pj|``."""
    return (g.lam * np.abs(np.asarray(y, float)[None, :] - g.z)).sum(axis=1)


# --- the proposer's problem --------------------------------------------------

def pair_deal(lam_p: np.ndarray, lam_q: np.ndarray, z_p: np.ndarray, z_q: np.ndarray,
              cap_q: float) -> Optional[np.ndarray]:
    """``p``'s best bundle when its one partner ``q`` will bear a loss of at most ``cap_q``.

    A fractional knapsack. Issues on which the two agree are set at the common
    position. On the rest ``p`` would take everything; it must hand back enough to
    bring ``q``'s loss down to ``cap_q``, and it hands back first the issues that
    cost it least per unit of ``q``'s loss, i.e. in increasing order of
    ``lam_pj / lam_qj``. What ``p`` keeps is what it cares about *relative to its
    partner*: comparative advantage, not absolute salience.
    """
    if cap_q < -_TOL:
        return None
    y = z_p.astype(float).copy()
    dis = np.flatnonzero(z_p != z_q)
    if dis.size == 0:
        return y
    excess = lam_q[dis].sum() - max(cap_q, 0.0)
    if excess <= _TOL:
        return y
    ratio = np.divide(lam_p[dis], lam_q[dis], out=np.full(dis.size, np.inf),
                      where=lam_q[dis] > 0)
    order = dis[np.argsort(ratio, kind="stable")]
    for j in order:
        if excess <= _TOL:
            break
        if lam_q[j] <= 0:
            continue                     # handing it back would not help q
        give = min(1.0, excess / lam_q[j])
        y[j] = z_p[j] + give * (z_q[j] - z_p[j])
        excess -= give * lam_q[j]
    return y


def coalition_deal(g: Game, p: int, C: int, caps: np.ndarray) -> Optional[np.ndarray]:
    """``p``'s best bundle for coalition ``C`` given every partner's loss cap."""
    partners = [r for r in members(C, g.m) if r != p]
    if not partners:
        return g.z[p].copy()
    if any(caps[r] < -_TOL for r in partners):
        return None
    if len(partners) == 1:
        r = partners[0]
        return pair_deal(g.lam[p], g.lam[r], g.z[p], g.z[r], float(caps[r]))
    # L_r(y) = const_r + a_r . y  with  a_rj = lam_rj (1 - 2 z_rj)
    a = g.lam * (1.0 - 2.0 * g.z)
    const = (g.lam * g.z).sum(axis=1)
    res = linprog(c=a[p], A_ub=a[partners],
                  b_ub=np.maximum(caps[partners], 0.0) - const[partners],
                  bounds=[(0.0, 1.0)] * g.J, method="highs")
    if not res.success:
        return None
    return np.clip(res.x, 0.0, 1.0)


# --- equilibrium -------------------------------------------------------------

@dataclass
class Option:
    """One proposal a party makes with positive probability."""
    proposer: int
    coalition: int            # bitmask; 0 means "pass"
    y: Optional[np.ndarray]   # None for a pass
    value: float              # the proposer's payoff from it
    prob: float               # probability the proposer uses it, given recognition


@dataclass
class Solution:
    """A stationary equilibrium (to within ``eps``)."""
    game: Game
    V: np.ndarray                 # (m,) continuation values
    floor: np.ndarray             # (m,) acceptance floors w_p
    options: List[Option]
    form_prob: float              # per-round probability that a government forms
    y_mean: np.ndarray            # (J,) expected policy of the government that forms
    in_gov: np.ndarray            # (m,) probability of being in it
    exp_loss: np.ndarray          # (m,) expected policy loss E L_p(y)
    eps: float                    # largest gain any proposer has from deviating
    iters: int
    converged: bool

    @property
    def deadlock(self) -> bool:
        return self.form_prob <= 1e-6

    @property
    def expected_delay(self) -> float:
        return np.inf if self.deadlock else (1.0 - self.form_prob) / self.form_prob

    def governments(self) -> List[Tuple[float, int, np.ndarray]]:
        """(probability, coalition, bundle), conditional on a government forming."""
        rho = self.game.recognition()
        out = []
        for o in self.options:
            if o.coalition and o.prob > 1e-12:
                out.append((rho[o.proposer] * o.prob / self.form_prob, o.coalition, o.y))
        return out


def _menu(g: Game, floor: np.ndarray, coals: Sequence[int]):
    """Each proposer's candidate proposals at the given floors: (C, y, own value)."""
    caps = (g.b - floor) / (1.0 + g.beta)
    menu = []
    for p in range(g.m):
        row = []
        for C in coals:
            if not (C >> p) & 1:
                continue
            y = coalition_deal(g, p, C, caps)
            if y is None:
                continue
            row.append((C, y, g.b - (1.0 + g.beta) * float(g.lam[p] @ np.abs(y - g.z[p]))))
        menu.append(row)
    return menu


def _mix(values: np.ndarray, tau: float) -> np.ndarray:
    x = (values - values.max()) / max(tau, 1e-12)
    w = np.exp(x)
    return w / w.sum()


def _evaluate(g: Game, V: np.ndarray, tau: float, coals: Sequence[int]):
    """One application of the smoothed best-response map. Returns the implied values."""
    m = g.m
    rho = g.recognition()
    Lq = loss(g, g.q)
    floor = -(1.0 - g.delta) * Lq + g.delta * V
    menu = _menu(g, floor, coals)
    V_new = np.zeros(m)
    options: List[Option] = []
    eps = 0.0
    for p in range(m):
        # passing is always available and is worth the floor
        vals = np.array([v for _, _, v in menu[p]] + [floor[p]])
        sig = _mix(vals, tau)
        eps = max(eps, float(vals.max() - sig @ vals))
        for (C, y, v), pr in zip(menu[p], sig[:-1]):
            options.append(Option(p, C, y, v, float(pr)))
            if pr <= 0:
                continue
            Ly = loss(g, y)
            inside = np.array([(C >> r) & 1 for r in range(m)], dtype=bool)
            u = np.where(inside, g.b - (1.0 + g.beta) * Ly, -Ly)
            V_new += rho[p] * pr * u
        options.append(Option(p, 0, None, float(floor[p]), float(sig[-1])))
        V_new += rho[p] * sig[-1] * floor
    return V_new, floor, options, eps


def solve(g: Game, V0: Optional[np.ndarray] = None,
          taus: Sequence[float] = (3e-2, 1e-2, 3e-3, 1e-3, 3e-4, 1e-4),
          max_iter: int = 400, tol: float = 1e-10, damping: float = 0.2,
          init: str = "pessimistic") -> Solution:
    """Stationary equilibrium: a fixed point of the smoothed best-response map.

    For each temperature in ``taus`` we look for ``V = T_tau(V)``, first by Newton
    (``scipy.optimize.root``; the map is piecewise smooth in ``V``) and, where that
    fails, by damped iteration followed by Newton again. Each temperature starts
    from the previous one's solution, so the mixing probabilities are followed
    continuously as the smoothing is removed. Whatever comes out is then *checked*:
    ``eps`` is the most any proposer could gain by deviating plus the residual of
    the fixed point, so a failure to converge is visible in the result.

    Equilibria are not unique, and the multiplicity is substantive. When blame is
    high a bloc may sign a programme it likes less than the status quo, because
    refusing does not preserve the status quo: it hands the government to the rival
    bloc. If instead everyone expects nobody to sign, nobody does. Both are
    stationary equilibria. ``init="pessimistic"`` starts every party at the worst
    payoff it could receive (-1) and selects the government-forming equilibrium
    where one exists; ``init="status_quo"`` starts at the value of the status quo
    and finds deadlock whenever deadlock is an equilibrium. Comparing the two
    detects the coexistence region.

    ``V0`` warm-starts the search instead. Counterfactual solves in ``power.py``
    warm-start from the baseline equilibrium, which is what "everything else held
    fixed" should mean when equilibria are not unique.
    """
    coals = g.minimal_feasible()
    if V0 is not None:
        V = np.asarray(V0, float).copy()
    elif init == "pessimistic":
        V = np.full(g.m, -1.0)
    elif init == "status_quo":
        V = -loss(g, g.q)
    else:
        raise ValueError("init must be 'pessimistic' or 'status_quo'")
    it_total = 0
    converged = False

    def resid(V_, tau_):
        return _evaluate(g, V_, tau_, coals)[0] - V_

    def iterate(V_, tau_, n):
        nonlocal it_total
        alpha, prev = damping, np.inf
        for _ in range(n):
            it_total += 1
            gap_vec = resid(V_, tau_)
            gap = float(np.max(np.abs(gap_vec)))
            V_ = V_ + alpha * gap_vec
            if gap < tol:
                return V_, True
            if gap > prev * 0.999:
                alpha = max(alpha * 0.97, 0.01)      # oscillating: damp harder
            prev = gap
        return V_, False

    def newton(V_, tau_):
        nonlocal it_total
        res = root(lambda x: resid(x, tau_), V_, method="hybr",
                   options={"xtol": 1e-13, "maxfev": 60 * (g.m + 1)})
        it_total += int(res.nfev)
        ok = float(np.max(np.abs(res.fun))) < 1e-8
        return (res.x if ok else V_), ok

    if V0 is None:
        V, converged = iterate(V, taus[0], 60)       # get into the right basin
    for tau in taus:
        V, converged = newton(V, tau)
        if not converged:
            V, converged = iterate(V, tau, max_iter)
            if not converged:
                V, converged = newton(V, tau)
    V_fix, floor, options, eps = _evaluate(g, V, taus[-1], coals)
    eps = max(eps, float(np.max(np.abs(V_fix - V))))

    rho = g.recognition()
    form = float(sum(rho[o.proposer] * o.prob for o in options if o.coalition))
    y_mean = g.q.copy()
    in_gov = np.zeros(g.m)
    exp_loss = loss(g, g.q)
    if form > 1e-6:
        y_mean = np.zeros(g.J)
        exp_loss = np.zeros(g.m)
        for o in options:
            if not o.coalition or o.prob <= 0:
                continue
            w = rho[o.proposer] * o.prob / form
            y_mean += w * o.y
            exp_loss += w * loss(g, o.y)
            for r in members(o.coalition, g.m):
                in_gov[r] += w
    return Solution(game=g, V=V, floor=floor, options=options, form_prob=form,
                    y_mean=y_mean, in_gov=in_gov, exp_loss=exp_loss, eps=eps,
                    iters=it_total, converged=converged)
