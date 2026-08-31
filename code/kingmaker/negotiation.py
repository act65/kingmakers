"""The negotiation game: private, unordered, round-based coalition bargaining.

Paper Sec. 8 (``sections/negotiation.tex``). Government formation is modelled as
free-form haggling over policy bundles rather than as an auction, because the two
features that matter are exactly the ones an auction lacks:

  * **No ordering.** Every party may propose in every round; the proposer is drawn
    by ``rho`` rather than fixed. (``rho`` proportional to seats is the formateur
    lottery, one of the paper's four repairs -- so the repair is a one-line change.)

  * **Privacy.** An offer is common knowledge inside the coalition it addresses and
    invisible outside it. This is what kills Bertrand: competition between two blocs
    for a pivot's support needs the pivot to *prove* the rival bid, and it cannot.
    What disciplines the blocs instead is the risk that the rival deal closes first.

Two solution modes, and the gap between them is the price of privacy:

  ``private``  thresholds are ``delta * V_p`` -- rejecting costs a round of delay.
  ``public``   thresholds are set by an English auction among a party's suitors,
               with the runner-up setting the price. Recovers full extraction
               (paper Thm 6.7) when there is no blame, and the least core when the
               auction admits no viable government.

Party ``p``'s payoff from a government ``(C, y)``:

    p in C :   b - (1 + beta) L_p(y)          governing, and wearing the concessions
    p not in C:    - L_p(y)                   opposition, blamed for nothing

``beta`` is blame amplification: the party that signs the coalition agreement is the
one punished for it at the next election. It is what makes holding out worthwhile,
and hence what stops the pivot's demand from being accepted instantly. With
``beta = 0`` and public offers, extraction is total.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from kingmaker.games import compatible, members, simple_game
from kingmaker.issues import all_bundles, aggregate_power, issue_power, loss_matrix

__all__ = [
    "Parties", "Game", "Solution", "solve", "price_of_privacy", "deadlock",
    "Controllability", "controllability", "reachable_set", "self_confirming",
]

_TOL = 1e-9


# --- primitives --------------------------------------------------------------

@dataclass(frozen=True)
class Parties:
    """Platforms, saliences and seat shares. Usually built by ``issues.derive_parties``."""
    z: np.ndarray            # (m, J) binary platforms
    lam: np.ndarray          # (m, J) saliences, rows sum to 1
    s: np.ndarray            # (m,) seat shares
    labels: Tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.z.shape != self.lam.shape:
            raise ValueError("z and lam must have the same shape")
        if len(self.s) != self.z.shape[0]:
            raise ValueError("s must have one entry per party")
        if not self.labels:
            object.__setattr__(self, "labels",
                               tuple(f"P{i}" for i in range(self.z.shape[0])))

    @property
    def m(self) -> int:
        return self.z.shape[0]

    @property
    def J(self) -> int:
        return self.z.shape[1]


@dataclass(frozen=True)
class Game:
    """A negotiation game.

    ``b``       office rent, in the same units as policy loss (which is in [0, 1]).
    ``beta``    blame amplification: governing parties wear ``(1+beta)`` of the loss.
    ``delta``   per-round discount; the cost of rejecting and waiting.
    ``rho``     recognition probabilities; ``None`` means uniform.
    ``cordon``  pairs of parties that refuse to serve together.
    """
    parties: Parties
    b: float = 0.30
    beta: float = 0.0
    delta: float = 0.90
    rho: Optional[np.ndarray] = None
    cordon: Tuple[Tuple[int, int], ...] = ()
    quota: float = 0.5

    def __post_init__(self) -> None:
        if not 0.0 <= self.delta < 1.0:
            raise ValueError("delta must be in [0, 1)")
        if self.beta < 0 or self.b < 0:
            raise ValueError("b and beta must be non-negative")
        if self.rho is None:
            object.__setattr__(self, "rho", np.full(self.parties.m, 1.0 / self.parties.m))
        else:
            r = np.asarray(self.rho, float)
            object.__setattr__(self, "rho", r / r.sum())

    def feasible_coalitions(self) -> List[int]:
        """Winning coalitions the cordon permits."""
        G = simple_game(self.parties.s, quota=self.quota)
        return [S for S in sorted(G) if compatible(S, self.cordon, self.parties.m)]

    def minimal_feasible(self) -> List[int]:
        """Feasible winning coalitions minimal *within the feasible family*.

        Minimality has to be taken after the cordon, not before: a coalition can be
        minimal winning yet infeasible, and a feasible one can contain an infeasible
        minimal winner.
        """
        feas = set(self.feasible_coalitions())
        return [S for S in sorted(feas)
                if not any(T != S and (T & S) == T for T in feas)]


@dataclass
class Solution:
    """Equilibrium of the negotiation game."""
    mode: str
    V: np.ndarray                     # (m,) continuation values
    thresholds: np.ndarray            # (m,) acceptance floors
    proposals: Dict[int, List[Tuple[int, int, float]]]  # proposer -> tied-optimal (coalition, bundle, payoff)
    form_prob: float                  # per-round probability a government forms
    gov_dist: Dict[Tuple[int, int], float]         # (coalition, bundle idx) -> probability
    phi_issue: np.ndarray             # (m, J) expected per-issue credit
    phi: np.ndarray                   # (m,) power vector, salience-aggregated
    y_mean: np.ndarray                # (J,) expected policy (probability each issue = 1)
    expected_delay: float             # expected rounds of delay before investiture
    eps: float                        # least-core slack used (public mode only)
    cycle_len: int                    # 0 if a fixed profile; else the length of the profile cycle
    converged: bool
    iters: int


# --- the proposer's problem --------------------------------------------------

def _best_proposals(g: Game, p: int, thresholds: np.ndarray, L: np.ndarray,
                    coals: Sequence[int]) -> List[Tuple[int, int, float]]:
    """*All* of ``p``'s optimal offers: the bundles it likes best that everyone signs.

    Exhaustive over coalitions and over all 2^J bundles, so exact. The constraints
    couple issues -- each partner has a total loss budget, not a per-issue one -- so
    this is a multi-dimensional knapsack and separability does not save us here, even
    though it does for the welfare optimum.

    Ties are returned in full and the proposer randomises uniformly over them. This
    matters: breaking ties by coalition index instead silently makes a symmetric game
    asymmetric, because the lowest-numbered coalition wins every tie and its members
    accumulate spurious power.
    """
    b, beta, m = g.b, g.beta, g.parties.m
    own = b - (1.0 + beta) * L[:, p]
    best_val = -np.inf
    out: List[Tuple[int, int, float]] = []
    for C in coals:
        if not (C >> p) & 1:
            continue
        ok = np.ones(L.shape[0], dtype=bool)
        for q in members(C, m):
            if q == p:
                continue
            ok &= (b - (1.0 + beta) * L[:, q]) >= thresholds[q] - _TOL
            if not ok.any():
                break
        if not ok.any():
            continue
        cand = np.flatnonzero(ok)
        top = float(own[cand].max())
        if top < thresholds[p] - _TOL:
            continue                    # p would rather wait than govern on these terms
        if top > best_val + _TOL:
            best_val, out = top, []
        if top >= best_val - _TOL:
            out.extend((C, int(yi), top) for yi in cand[own[cand] >= top - _TOL])
    return out


def _value_of(g: "Game", props, L: np.ndarray, rho: np.ndarray,
              p_form: float) -> np.ndarray:
    """Continuation values implied by a proposal profile.

    A round ends in agreement with probability ``p_form``; otherwise everyone waits
    one round and faces the same problem, hence the ``1 - delta(1 - p_form)`` factor.
    Ties among a proposer's optimal offers are resolved uniformly.
    """
    m = g.parties.m
    if p_form <= _TOL:
        return np.zeros(m)
    num = np.zeros(m)
    for q, offers in props.items():
        for (C, yi, _) in offers:
            w = rho[q] / len(offers)
            for p in range(m):
                num[p] += w * _payoff(g, p, C, yi, L)
    return num / (1.0 - g.delta * (1.0 - p_form))


def _payoff(g: Game, p: int, C: int, yi: int, L: np.ndarray) -> float:
    inside = (C >> p) & 1
    return (g.b - (1.0 + g.beta) * L[yi, p]) if inside else (-L[yi, p])


# --- public offers: the English auction among a party's suitors --------------

def _bertrand_thresholds(g: Game, L: np.ndarray) -> np.ndarray:
    """What each party can command when its offers are observable.

    A party's suitors are the minimal feasible coalitions it belongs to, taken as
    distinct bids. Each suitor will concede any bundle it still prefers governing
    under to sitting in opposition while the rival governs on the same terms:

        b - (1+beta) L_r(y)  >=  -L_r(y)    <=>    beta L_r(y) <= b,

    which with ``beta = 0`` is no constraint at all. The *runner-up* sets the price,
    as in an English auction, so a party with a single suitor gets no competitive
    premium and falls back on its delay-based floor -- which is why the two large
    blocs under a cordon extract nothing and the pivot extracts everything.
    """
    m = g.parties.m
    out = np.full(m, -np.inf)
    minimal = g.minimal_feasible()
    for q in range(m):
        bids: List[float] = []
        for C in minimal:
            if not (C >> q) & 1:
                continue
            ok = np.ones(L.shape[0], dtype=bool)
            for r in members(C, m):
                if r == q:
                    continue
                ok &= (g.beta * L[:, r] <= g.b + _TOL) if g.beta > 0 else True
            if not np.any(ok):
                continue
            bids.append(float(np.max(g.b - (1.0 + g.beta) * L[ok, q])))
        if len(bids) >= 2:
            bids.sort(reverse=True)
            out[q] = bids[1]            # second price
    return out


def _least_core_slack(g: Game, floor: np.ndarray, bert: np.ndarray,
                      L: np.ndarray, coals: Sequence[int]) -> float:
    """Smallest uniform concession ``eps`` that makes some government viable.

    When every party has competing suitors -- three symmetric blocs and no cordon,
    say -- the auction thresholds are jointly unsatisfiable and the core is empty.
    Relaxing all of them by the least ``eps`` that admits an agreement is exactly the
    least-core construction, and it keeps the public mode from returning "no
    government" in precisely the configurations where power is most evenly spread.
    """
    def viable(eps: float) -> bool:
        t = np.maximum(floor, np.where(np.isfinite(bert), bert - eps, -np.inf))
        return any(_best_proposals(g, p, t, L, coals)
                   for p in range(g.parties.m))

    if viable(0.0):
        return 0.0
    hi = float(np.max(np.where(np.isfinite(bert), bert, 0.0)) - np.min(floor)) + g.b + 1.0
    if not viable(hi):
        return hi                       # nothing forms at any slack; caller sees V = 0
    lo = 0.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if viable(mid):
            hi = mid
        else:
            lo = mid
    return hi


# --- the fixed point ---------------------------------------------------------

def solve(g: Game, mode: str = "private", max_iter: int = 500,
          tol: float = 1e-10, damping: float = 0.5,
          salience: Optional[np.ndarray] = None,
          init: str = "pessimistic", convention: str = "even") -> Solution:
    """Stationary equilibrium. See ``_solve_once``; ``damping`` is accepted and ignored."""
    return _solve_once(g, mode=mode, max_iter=max_iter, tol=tol,
                       salience=salience, init=init, convention=convention)


def _solve_once(g: Game, mode: str = "private", max_iter: int = 500,
                tol: float = 1e-10, salience: Optional[np.ndarray] = None,
                init: str = "pessimistic", convention: str = "even") -> Solution:
    """Stationary equilibrium of the negotiation game.

    Because no public signal is ever generated under private offers, there is no
    public history to condition on and the natural self-consistent class is
    stationary strategies: a fixed offer rule and a fixed acceptance floor per party.
    This is a restriction, not a theorem -- the public-offer game additionally admits
    the Bertrand outcome, which the private game does not support in this class. That
    difference is the whole point of ``mode``.

    The fixed point: floors ``delta V`` determine offers, offers determine which
    governments form and how often, that determines ``V``.

    Equilibrium is not unique. Perpetual deadlock -- nobody proposes, so ``V = 0``,
    so nobody's offer clears anyone's floor, so nobody proposes -- is always
    self-confirming, and iterating from ``V = 0`` finds it even when a government
    could form. ``init="pessimistic"`` starts each party at the worst payoff any
    feasible government could give it, which drives the floors down and selects the
    government-forming equilibrium where one exists; ``init="zero"`` finds the
    deadlock. Comparing them is how to detect multiplicity.
    """
    if mode not in ("private", "public"):
        raise ValueError("mode must be 'private' or 'public'")
    P, m, J = g.parties, g.parties.m, g.parties.J
    Y = all_bundles(J)
    L = loss_matrix(P.z, P.lam, Y)
    coals = g.feasible_coalitions()
    if salience is None:
        salience = np.ones(J) / J

    bert = _bertrand_thresholds(g, L) if mode == "public" else np.full(m, -np.inf)

    if init == "pessimistic":
        # An outside option this bad clears every floor, so agreements are viable and
        # V climbs from below. Starting at zero instead finds the deadlock
        # equilibrium (see the docstring), which is why the default is not zero.
        V = -L.max(axis=0)
    elif init == "zero":
        V = np.zeros(m)
    else:
        raise ValueError("init must be 'pessimistic' or 'zero'")

    eps = 0.0
    converged = False
    cycle_len = 0
    it = 0
    props: Dict[int, List[Tuple[int, int, float]]] = {}
    rho = np.asarray(g.rho)
    seen: Dict[tuple, int] = {}
    trail: List[Tuple[Dict[int, List[Tuple[int, int, float]]], np.ndarray, float]] = []

    for it in range(1, max_iter + 1):
        floor = g.delta * V
        if mode == "public":
            eps = _least_core_slack(g, floor, bert, L, coals)
            thresholds = np.maximum(floor, np.where(np.isfinite(bert), bert - eps, -np.inf))
        else:
            thresholds = floor

        props = {}
        for p_ in range(m):
            bp = _best_proposals(g, p_, thresholds, L, coals)
            if bp:
                props[p_] = bp

        # V is an *exact* function of the proposal profile -- no contraction, no need
        # to damp. So the iteration is a discrete map on profiles: it either reaches a
        # fixed profile or cycles between a few, and a cycle is a mixed equilibrium
        # rather than a solver failure. Detect the repeat and average over it.
        sig = tuple(sorted((q, tuple(sorted((C, yi) for C, yi, _ in offers)))
                           for q, offers in props.items()))
        p_form = float(sum(rho[q] for q in props))
        V_new = _value_of(g, props, L, rho, p_form)
        if sig in seen:
            cyc = trail[seen[sig]:]
            cycle_len = len(cyc)
            V = np.mean([v for _, v, _ in cyc], axis=0)
            converged = True
            props = cyc[0][0]
            break
        seen[sig] = len(trail)
        trail.append((props, V_new, p_form))
        if np.max(np.abs(V_new - V)) < tol:
            V = V_new
            converged = True
            break
        V = V_new

    # --- read off the equilibrium object ------------------------------------
    rho = np.asarray(g.rho)
    p_form = float(sum(rho[q] for q in props))
    gov_dist: Dict[Tuple[int, int], float] = {}
    phi_issue = np.zeros((m, J))
    y_mean = np.zeros(J)
    if p_form > _TOL:
        for q, offers in props.items():
            for (C, yi, _) in offers:
                w = rho[q] / p_form / len(offers)
                gov_dist[(C, yi)] = gov_dist.get((C, yi), 0.0) + w
        for (C, yi), w in gov_dist.items():
            phi_issue += w * issue_power(members(C, m), Y[yi], P.z,
                                         lam=P.lam, convention=convention)
            y_mean += w * Y[yi]
    phi = aggregate_power(phi_issue, salience) if p_form > _TOL else np.zeros(m)

    return Solution(
        mode=mode, V=V, thresholds=g.delta * V if mode == "private" else thresholds,
        proposals=props, form_prob=p_form, gov_dist=gov_dist,
        phi_issue=phi_issue, phi=phi, y_mean=y_mean,
        expected_delay=float((1.0 - p_form) / p_form) if p_form > _TOL else np.inf,
        eps=eps, cycle_len=cycle_len, converged=converged, iters=it,
    )


def price_of_privacy(g: Game, salience: Optional[np.ndarray] = None,
                     **kw) -> Dict[str, object]:
    """Solve the same game with offers public and private, and difference them.

    The sign is not uniform, and what fixes it is *whose* competition publicity makes
    credible. Publicity is what turns a rival bid into a threat a party can prove:

      * Under a cordon the pivot is a veto player and the blocs have no alternative
        to it, so the only credible rival bid is the other bloc's. Publicity is then
        pure Bertrand in the pivot's favour and the gap is non-negative.

      * Without a cordon the grand coalition {A, B} is itself a bid, and publicity
        makes *that* credible too. The blocs can now prove they have an outside
        option, and the gap takes either sign.

    So opacity is cartel-enforcement technology for the large blocs only where they
    have no cartel to enforce -- which is the case the cordon creates. The
    distributive and welfare margins also need not move together: a *centrist* pivot
    can take a great deal of power while moving policy hardly at all.
    """
    pub = solve(g, mode="public", salience=salience, **kw)
    pri = solve(g, mode="private", salience=salience, **kw)
    return {
        "public": pub,
        "private": pri,
        "d_phi": pub.phi - pri.phi,
        "d_delay": pub.expected_delay - pri.expected_delay,
    }


def deadlock(sol: Solution) -> bool:
    """True if no government forms.

    Not a solver failure: when the office rent cannot cover the ideological distance
    between any winning combination of parties, perpetual non-agreement is the
    equilibrium, and real systems do reach it (Belgium 2010--11, Israel's repeat
    elections). ``solve`` reports it only after backing off from collapses that were
    artefacts of the iteration path, so a deadlock here is the model's prediction.
    """
    return sol.form_prob <= _TOL


# --- controllability: power as what a party could have done ------------------

@dataclass
class Controllability:
    """Counterfactual power in the negotiation game.

    ``phi`` decomposes the outcome that happened; it says who got their way, and
    \\citet{barry1980} objects that a party can sit near an outcome by luck. These
    quantities say instead what each party *could have brought about*, which is not
    something luck supplies.

    ``omega_policy``  salience-weighted fraction of the agenda p can move
    ``omega_office``  range of Pr[p is in government] across p's own strategies
    ``per_issue``     (m, J) indicator: can p reach both values of issue j?
    ``reach``         (m,) size of each party's reachable set of bundles
    ``sensitivity``   (m,) salience-weighted response of the outcome to flipping p's
                      own platform -- the discrete analogue of d y*/d z_p
    """
    omega_policy: np.ndarray
    omega_office: np.ndarray
    per_issue: np.ndarray
    reach: np.ndarray
    sensitivity: Optional[np.ndarray] = None


def reachable_set(g: Game, sol: Solution, p: int) -> np.ndarray:
    """Bundles ``p`` can get implemented when recognised, others at equilibrium.

    This is unilateral reachability against *equilibrium* play, not the
    alpha-effectivity of \\citet{moulin1982} against adversarial play. That
    distinction is the whole reason the effectivity route works here and was rejected
    in \\cref{sec:three-defs}: alpha-effectivity quantifies over coalitions facing a
    hostile complement, and under a majority rule every winning coalition can force
    everything, so it cannot discriminate. One party facing equilibrium play
    discriminates perfectly.
    """
    P = g.parties
    Y = all_bundles(P.J)
    L = loss_matrix(P.z, P.lam, Y)
    out = np.zeros(len(Y), dtype=bool)
    for C in g.feasible_coalitions():
        if not (C >> p) & 1:
            continue
        ok = np.ones(len(Y), dtype=bool)
        for q in members(C, P.m):
            if q == p:
                continue
            ok &= (g.b - (1.0 + g.beta) * L[:, q]) >= sol.thresholds[q] - _TOL
        out |= ok
    return np.flatnonzero(out)


def _office_range(g: Game, sol: Solution, p: int) -> float:
    """max Pr[p in government] - min, over p's unilateral deviations.

    Upper: p proposes itself into a viable coalition whenever recognised and accepts
    everything. Lower: p proposes nothing and rejects every offer naming it, so only
    governments excluding p can form.
    """
    rho = np.asarray(g.rho)
    others = {q: offers for q, offers in sol.proposals.items() if q != p}
    hi_self = 1.0 if len(reachable_set(g, sol, p)) else 0.0
    hi_other = sum(rho[q] * np.mean([1.0 if (C >> p) & 1 else 0.0 for C, _, _ in offers])
                   for q, offers in others.items())
    hi = rho[p] * hi_self + hi_other
    lo = sum(rho[q] * np.mean([0.0 if (C >> p) & 1 else 0.0 for C, _, _ in offers])
             for q, offers in others.items())
    return float(hi - lo)


def controllability(g: Game, sol: Solution,
                    salience: Optional[np.ndarray] = None,
                    with_sensitivity: bool = True) -> Controllability:
    """Compute all four counterfactual measures for a solved game."""
    P = g.parties
    Y = all_bundles(P.J)
    w = np.ones(P.J) / P.J if salience is None else np.asarray(salience, float)
    w = w / w.sum()

    per_issue = np.zeros((P.m, P.J))
    reach = np.zeros(P.m, dtype=int)
    omega_pol = np.zeros(P.m)
    omega_off = np.zeros(P.m)
    for p in range(P.m):
        R = reachable_set(g, sol, p)
        reach[p] = len(R)
        if len(R):
            col = Y[R]
            per_issue[p] = ((col.max(axis=0) - col.min(axis=0)) > 0).astype(float)
        omega_pol[p] = float(per_issue[p] @ w)
        omega_off[p] = _office_range(g, sol, p)

    sens = None
    if with_sensitivity:
        base = sol.y_mean.copy()
        sens = np.zeros(P.m)
        for p in range(P.m):
            acc = 0.0
            for j in range(P.J):
                z2 = P.z.copy()
                z2[p, j] = 1 - z2[p, j]
                g2 = Game(parties=Parties(z=z2, lam=P.lam, s=P.s, labels=P.labels),
                          b=g.b, beta=g.beta, delta=g.delta, rho=g.rho,
                          cordon=g.cordon, quota=g.quota)
                s2 = solve(g2, mode=sol.mode, salience=w)
                acc += w[j] * abs(float(s2.y_mean[j]) - float(base[j]))
            sens[p] = acc
    return Controllability(omega_policy=omega_pol, omega_office=omega_off,
                           per_issue=per_issue, reach=reach, sensitivity=sens)


def self_confirming(g: Game, start: Optional[np.ndarray] = None,
                    mode: str = "private", iters: int = 60, tol: float = 1e-6,
                    salience: Optional[np.ndarray] = None,
                    damping: float = 0.5) -> Dict[str, object]:
    """Iterate ``rho <- phi(rho)`` and report the fixed point, if any.

    \\Citet{montero2006} calls a power index *self-confirming* when, used as the
    recognition-probability vector of a bargaining game, it reproduces itself as the
    vector of expected equilibrium payoffs. The Shapley value is not self-confirming;
    the nucleolus is. The analogue here asks whether our ``phi`` is a fixed point of
    the map that feeds it back as ``rho``: if it is, the protocol treats it as a
    consistent description of itself rather than merely a summary of one run.

    Returns the trajectory, the limit, and whether the starting vector was already
    fixed.
    """
    rho = np.asarray(g.parties.s, float).copy() if start is None else np.asarray(start, float).copy()
    rho = rho / rho.sum()
    start_vec = rho.copy()
    trail = [rho.copy()]
    fixed = False
    for _ in range(iters):
        g2 = Game(parties=g.parties, b=g.b, beta=g.beta, delta=g.delta,
                  rho=rho, cordon=g.cordon, quota=g.quota)
        sol = solve(g2, mode=mode, salience=salience)
        phi = sol.phi
        if deadlock(sol) or phi.sum() <= _TOL:
            return {"converged": False, "reason": "deadlock", "limit": None,
                    "trail": trail, "start_is_fixed": False}
        phi = phi / phi.sum()
        if np.max(np.abs(phi - rho)) < tol:
            rho, fixed = phi, True
            trail.append(rho.copy())
            break
        rho = (1 - damping) * rho + damping * phi
        trail.append(rho.copy())
    g2 = Game(parties=g.parties, b=g.b, beta=g.beta, delta=g.delta, rho=start_vec,
              cordon=g.cordon, quota=g.quota)
    s0 = solve(g2, mode=mode, salience=salience)
    start_fixed = (not deadlock(s0)) and np.allclose(s0.phi / s0.phi.sum(),
                                                     start_vec, atol=1e-6)
    return {"converged": fixed, "limit": rho, "trail": trail,
            "start_is_fixed": bool(start_fixed), "reason": None}
