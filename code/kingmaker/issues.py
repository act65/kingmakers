"""Multi-issue policy space: voters, parties derived from voters, per-issue power.

The spatial model in ``spatial.py`` has one policy space and defines power as a
barycentric weight (paper Def. 4.2). That definition needs the outcome to lie in the
convex hull of the platforms (Ass. 4.9) and needs ``m <= d+1`` for uniqueness. Both
fail as soon as policy is a *bundle of issues* that a coalition can pick apart:

    two binary issues, z_A = (0,0), z_B = (1,1).  The hull is the diagonal.
    A log-rolled agreement at (0,1) is not on it.

Issue-by-issue haggling is not compromise along a line, and that is exactly the
kingmaker's instrument -- it trades away issues it does not care about to buy the
ones it does. So here policy is ``y in {0,1}^J``, and power is defined *per issue*
and then aggregated by social salience:

    phi^(j)_p = share of credit for issue j resolving to z_pj
    phi       = sum_j w_j phi^(j),     w_j = social salience of issue j

Each ``phi^(j)`` is in the simplex by construction, so ``phi`` is too. No affine
independence, no hull assumption, and no restriction on ``m`` -- the m > d+1 hole in
Def. 4.2 simply does not arise. The one-issue continuous case is the limit that
recovers the barycentric definition.

Everything a party is gets derived from its voters, so the model has no free
parameters describing party motives beyond the office rent:

    z_pj    = salience-weighted majority of p's voters on issue j
    lam_pj  = |net salience-weighted margin of p's voters on j|

A party split down the middle on ``j`` has ``lam_pj = 0`` and no position on ``j``
worth defending, which is the property we want.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Sequence, Tuple

import numpy as np

__all__ = [
    "IssueElectorate", "Cluster", "make_electorate",
    "voter_losses", "social_cost", "optimal_bundle", "social_salience",
    "assign", "lloyd", "derive_parties", "issue_power", "aggregate_power",
    "all_bundles", "loss_matrix",
]


# --- the electorate ----------------------------------------------------------

@dataclass(frozen=True)
class IssueElectorate:
    """``n`` voters with binary positions ``x`` and per-issue saliences ``w``.

    ``x`` is (n, J) in {0,1}; ``w`` is (n, J) non-negative with rows summing to 1,
    so every voter has the same total stake and utilities are comparable.
    """
    x: np.ndarray
    w: np.ndarray

    def __post_init__(self) -> None:
        if self.x.shape != self.w.shape:
            raise ValueError(f"x is {self.x.shape} but w is {self.w.shape}")
        if self.x.ndim != 2:
            raise ValueError("x must be (n, J)")
        if not np.all(np.isin(self.x, (0, 1))):
            raise ValueError("x must be binary")
        if not np.allclose(self.w.sum(axis=1), 1.0):
            raise ValueError("each voter's salience must sum to 1")

    @property
    def n(self) -> int:
        return self.x.shape[0]

    @property
    def J(self) -> int:
        return self.x.shape[1]


@dataclass(frozen=True)
class Cluster:
    """A preference bloc: mass, centre in {0,1}^J, and how tight it is.

    ``flip`` is the per-issue probability a member departs from the centre, so it
    controls *separation*: small flip means the cluster sits well away from the rest
    of the electorate. Separation, not mass, is what earns a cluster its own party
    under an optimal quantiser -- a small bloc gets a codepoint when it is far from
    everyone else, however smooth or lumpy the remaining density is.

    ``salience`` is the mean salience profile (defaults to uniform) and ``conc`` the
    Dirichlet concentration around it: low ``conc`` gives voters who each care
    intensely about a few issues, high ``conc`` gives voters who weigh all issues
    alike.
    """
    mass: float
    centre: np.ndarray
    flip: float = 0.1
    salience: Optional[np.ndarray] = None
    conc: float = 20.0
    label: str = ""


def make_electorate(clusters: Sequence[Cluster], n: int,
                    rng: np.random.Generator) -> Tuple[IssueElectorate, np.ndarray]:
    """Sample ``n`` voters from a mixture of clusters.

    Returns the electorate and the (n,) array of cluster labels, which is the
    ground truth an optimal party system would like to recover.
    """
    masses = np.array([c.mass for c in clusters], dtype=float)
    if not np.isclose(masses.sum(), 1.0):
        raise ValueError(f"cluster masses sum to {masses.sum()}, not 1")
    J = len(clusters[0].centre)

    which = rng.choice(len(clusters), size=n, p=masses)
    x = np.empty((n, J), dtype=np.int8)
    w = np.empty((n, J), dtype=float)
    for k, c in enumerate(clusters):
        idx = np.flatnonzero(which == k)
        if idx.size == 0:
            continue
        centre = np.asarray(c.centre, dtype=np.int8)
        flips = rng.random((idx.size, J)) < c.flip
        x[idx] = np.where(flips, 1 - centre, centre)
        base = np.ones(J) / J if c.salience is None else np.asarray(c.salience, float)
        base = base / base.sum()
        w[idx] = rng.dirichlet(c.conc * J * base, size=idx.size)
    return IssueElectorate(x=x, w=w), which


# --- welfare -----------------------------------------------------------------

def voter_losses(el: IssueElectorate, y: np.ndarray) -> np.ndarray:
    """(n,) salience-weighted disagreement of each voter with bundle ``y``."""
    y = np.asarray(y).reshape(1, -1)
    return (el.w * (el.x != y)).sum(axis=1)


def social_cost(el: IssueElectorate, y: np.ndarray) -> float:
    """Mean voter loss. This is the welfare objective throughout."""
    return float(voter_losses(el, y).mean())


def optimal_bundle(el: IssueElectorate) -> np.ndarray:
    """Issue-by-issue salience-weighted majority: the welfare optimum.

    Separability makes this exact -- there is no need to search 2^J bundles, because
    each issue can be decided on its own.
    """
    net = (el.w * (2 * el.x - 1)).sum(axis=0)
    return (net > 0).astype(np.int8)


def social_salience(el: IssueElectorate) -> np.ndarray:
    """(J,) mean salience per issue, normalised. The weights that aggregate power.

    Deliberately the *electorate's* salience, not any party's: power is measured in
    the currency the voters care about, so capturing an issue nobody prioritises
    counts for little.
    """
    w = el.w.mean(axis=0)
    return w / w.sum()


# --- the optimal party system (Level 0) --------------------------------------

def assign(el: IssueElectorate, Z: np.ndarray) -> np.ndarray:
    """(n,) index of each voter's nearest platform in salience-weighted Hamming.

    This is sincere voting: vote for whoever agrees with you on the issues you
    weight most.
    """
    # cost[i, p] = sum_j w_ij * 1[x_ij != z_pj]
    diff = (el.x[:, None, :] != Z[None, :, :])         # (n, m, J)
    cost = (el.w[:, None, :] * diff).sum(axis=2)       # (n, m)
    return cost.argmin(axis=1)


def lloyd(el: IssueElectorate, m: int, rng: np.random.Generator,
          iters: int = 100, restarts: int = 8) -> Tuple[np.ndarray, np.ndarray]:
    """Lloyd's algorithm on salience-weighted Hamming: the Level-0 party system.

    Chooses ``m`` platforms minimising mean voter-to-own-platform loss, which is the
    granularity of Def. 4.4 transplanted to issue space. This is the *ideal* party
    system -- the best possible representation, before any bargaining happens. The
    gap between what it achieves and what the negotiation game delivers is the price
    of the government-formation stage.

    Returns ``(Z, a)``: platforms (m, J) and the assignment (n,).
    """
    best: Optional[Tuple[float, np.ndarray, np.ndarray]] = None
    for _ in range(restarts):
        Z = el.x[rng.choice(el.n, size=m, replace=False)].astype(np.int8).copy()
        a = assign(el, Z)
        for _ in range(iters):
            Z_new = Z.copy()
            for p in range(m):
                idx = np.flatnonzero(a == p)
                if idx.size == 0:
                    # A dead codepoint helps nobody; restart it on the worst-served
                    # voter, which is the standard k-means repair.
                    diff = (el.x[:, None, :] != Z[None, :, :])
                    worst = (el.w[:, None, :] * diff).sum(axis=2).min(axis=1).argmax()
                    Z_new[p] = el.x[worst]
                    continue
                net = (el.w[idx] * (2 * el.x[idx] - 1)).sum(axis=0)
                Z_new[p] = (net > 0).astype(np.int8)
            a_new = assign(el, Z_new)
            if np.array_equal(Z_new, Z) and np.array_equal(a_new, a):
                Z, a = Z_new, a_new
                break
            Z, a = Z_new, a_new
        diff = (el.x != Z[a])
        cost = float((el.w * diff).sum(axis=1).mean())
        if best is None or cost < best[0]:
            best = (cost, Z, a)
    assert best is not None
    return best[1], best[2]


def derive_parties(el: IssueElectorate, Z: np.ndarray, a: np.ndarray,
                   normalise: bool = True) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Platforms, saliences and vote shares implied by an assignment.

    ``lam_pj = |mean over p's voters of w_ij (2 x_ij - 1)|`` -- the *net* intensity,
    so a party evenly split on ``j`` has no position on ``j`` to defend. With
    ``normalise`` the rows sum to 1, which puts every party's total policy stake on
    the same scale as every other's and makes the office rent ``b`` directly
    interpretable as a quantity of policy loss.

    Returns ``(z, lam, s)``.
    """
    m = Z.shape[0]
    lam = np.zeros((m, el.J))
    z = np.zeros((m, el.J), dtype=np.int8)
    s = np.zeros(m)
    for p in range(m):
        idx = np.flatnonzero(a == p)
        s[p] = idx.size / el.n
        if idx.size == 0:
            z[p] = Z[p]
            continue
        net = (el.w[idx] * (2 * el.x[idx] - 1)).mean(axis=0)
        z[p] = (net > 0).astype(np.int8)
        lam[p] = np.abs(net)
    if normalise:
        tot = lam.sum(axis=1, keepdims=True)
        lam = np.divide(lam, tot, out=np.full_like(lam, 1.0 / el.J), where=tot > 0)
    return z, lam, s


# --- power, per issue --------------------------------------------------------

def issue_power(C: Sequence[int], y: np.ndarray, z: np.ndarray,
                lam: Optional[np.ndarray] = None,
                convention: str = "even") -> np.ndarray:
    """(m, J) credit matrix: who got their way on each issue.

    Credit for issue ``j`` goes to the coalition members whose platform matches the
    agreed bundle, split by ``convention``:

    ``even``      equally among them.
    ``salience``  in proportion to ``lam_pj``, so a member that agrees but does not
                  care collects almost nothing.

    The gap between the two is Def. 4.2's standing defect -- being in the room versus
    getting your way -- surfacing where it can finally be measured. ``even``
    systematically *understates* a pivot's extraction, because a large partner that
    happens to share the pivot's position on an issue it is indifferent about still
    takes half the credit.

    If no member of ``C`` matches on ``j`` (possible off the equilibrium path, never
    at an efficient agreement), credit is spread over ``C``.
    """
    if convention not in ("even", "salience"):
        raise ValueError("convention must be 'even' or 'salience'")
    if convention == "salience" and lam is None:
        raise ValueError("the salience convention needs lam")
    m, J = z.shape
    phi = np.zeros((m, J))
    C = list(C)
    for j in range(J):
        winners = [p for p in C if z[p, j] == y[j]]
        if not winners:
            winners = C
        if convention == "even":
            for p in winners:
                phi[p, j] = 1.0 / len(winners)
        else:
            wt = np.array([lam[p, j] for p in winners], dtype=float)
            wt = np.full(len(winners), 1.0 / len(winners)) if wt.sum() <= 0 else wt / wt.sum()
            for p, u in zip(winners, wt):
                phi[p, j] = u
    return phi


def aggregate_power(phi_issue: np.ndarray, w: np.ndarray) -> np.ndarray:
    """(m,) power vector: per-issue credit averaged by social salience ``w``.

    Lands in the simplex because each column of ``phi_issue`` does and ``w`` is a
    convex weight -- so it can be compared with the vote share exactly as in Def. 4.2,
    and ``kappa``, ``PD``, ``E`` and ``R`` from ``spatial.py`` all apply unchanged.
    """
    return phi_issue @ (w / w.sum())


# --- bundle enumeration (used by the bargaining solver) ----------------------

def all_bundles(J: int) -> np.ndarray:
    """(2^J, J) uint8 matrix of every policy bundle.

    Exhaustive, so the negotiation solver is exact rather than heuristic. Fine to
    about J = 18; beyond that the proposer's problem needs a real knapsack.
    """
    if J > 20:
        raise ValueError(f"2^{J} bundles is too many; use a heuristic proposer")
    idx = np.arange(1 << J, dtype=np.uint32)
    return ((idx[:, None] >> np.arange(J, dtype=np.uint32)[None, :]) & 1).astype(np.uint8)


def loss_matrix(z: np.ndarray, lam: np.ndarray, Y: np.ndarray) -> np.ndarray:
    """(2^J, m) matrix ``L[y, p] = sum_j lam_pj 1[y_j != z_pj]``.

    Vectorised by splitting on the platform: an issue where ``z_pj = 0`` costs ``p``
    when ``y_j = 1``, and vice versa.
    """
    Yf = Y.astype(float)
    m = z.shape[0]
    L = np.empty((Y.shape[0], m))
    for p in range(m):
        pos = lam[p] * (1 - z[p])      # cost incurred when y_j = 1
        neg = lam[p] * z[p]            # cost incurred when y_j = 0
        L[:, p] = Yf @ pos + (1.0 - Yf) @ neg
    return L
