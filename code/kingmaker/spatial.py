"""The spatial half: electorates, platforms, power as barycentric weight, and cost.

Power (paper Def. 4.2) is the vector ``phi`` on the simplex with

    y* = Z phi,

so it lives in the same space as the vote vector ``v`` and the two can be compared
directly. Everything the paper measures is a functional of the pair ``(phi, v)``:

    kappa_p = phi_p / v_p                     power per vote      (Def. 5.3)
    PD      = 1/2 ||phi - v||_1               power disproportionality (Def. 5.4)
    PD      = E + R                           exclusion + rent    (Prop. 5.6)
    Regret  = n ||Z(phi - v) + g||^2          quadratic welfare loss (Thm. 7.1)

The last identity is exact, which is why this module carries both a *direct* social
cost computation and the closed form -- the tests check they agree.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional, Tuple

import numpy as np

__all__ = [
    "Electorate", "sincere_votes", "representation_gap", "granularity",
    "policy", "kappa", "power_disproportionality", "exclusion", "rent",
    "social_cost", "optimal_policy", "regret", "regret_closed_form", "distortion",
    "influence", "influence_closed_form", "pull", "power_from_policy",
    "platform_sensitivity",
]


# --- the electorate ----------------------------------------------------------

@dataclass(frozen=True)
class Electorate:
    """Voters at ``x`` (n, d) choosing among parties with platforms ``Z`` (d, m)."""
    x: np.ndarray          # (n, d) voter ideal points
    Z: np.ndarray          # (d, m) party platforms, columns are platforms

    def __post_init__(self) -> None:
        if self.x.ndim != 2 or self.Z.ndim != 2:
            raise ValueError("x must be (n,d) and Z must be (d,m)")
        if self.x.shape[1] != self.Z.shape[0]:
            raise ValueError(f"dimension mismatch: x is {self.x.shape}, Z is {self.Z.shape}")

    @property
    def n(self) -> int:
        return self.x.shape[0]

    @property
    def d(self) -> int:
        return self.x.shape[1]

    @property
    def m(self) -> int:
        return self.Z.shape[1]

    @property
    def mean(self) -> np.ndarray:
        """The utilitarian optimum under quadratic utilities."""
        return self.x.mean(axis=0)

    @property
    def variance(self) -> float:
        """sigma^2 = mean squared distance from the mean ideal point."""
        return float(((self.x - self.mean) ** 2).sum(axis=1).mean())

    @classmethod
    def line(cls, x: np.ndarray, z: np.ndarray) -> "Electorate":
        """Convenience constructor for the one-dimensional case."""
        return cls(np.asarray(x, float).reshape(-1, 1),
                   np.asarray(z, float).reshape(1, -1))


def sincere_votes(el: Electorate) -> np.ndarray:
    """Vote shares when every voter picks the nearest platform (paper Def. 3.3)."""
    d2 = ((el.x[:, None, :] - el.Z.T[None, :, :]) ** 2).sum(axis=2)   # (n, m)
    choice = d2.argmin(axis=1)
    return np.bincount(choice, minlength=el.m) / el.n


def representation_gap(el: Electorate, v: np.ndarray) -> np.ndarray:
    """g = Zv - xbar (paper Def. 3.4). Zero iff platforms are 'faithful'."""
    return el.Z @ np.asarray(v, float) - el.mean


def granularity(el: Electorate, assignment: Optional[np.ndarray] = None) -> float:
    """Mean distance from a voter to its own party's platform."""
    if assignment is None:
        d2 = ((el.x[:, None, :] - el.Z.T[None, :, :]) ** 2).sum(axis=2)
        assignment = d2.argmin(axis=1)
    return float(np.linalg.norm(el.x - el.Z.T[assignment], axis=1).mean())


# --- power and its functionals -----------------------------------------------

def policy(Z: np.ndarray, phi: np.ndarray) -> np.ndarray:
    """y* = Z phi."""
    return np.asarray(Z, float) @ np.asarray(phi, float)


def kappa(phi: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Power per vote. Parties with no votes get nan (the ratio is undefined)."""
    phi = np.asarray(phi, float)
    v = np.asarray(v, float)
    out = np.full_like(v, np.nan)
    nz = v > 0
    out[nz] = phi[nz] / v[nz]
    return out


def power_disproportionality(phi: np.ndarray, v: np.ndarray) -> float:
    """PD = 1/2 ||phi - v||_1, the Loosemore--Hanby index applied to power."""
    return 0.5 * float(np.abs(np.asarray(phi, float) - np.asarray(v, float)).sum())


def exclusion(phi: np.ndarray, v: np.ndarray, tol: float = 1e-12) -> float:
    """E = vote mass of parties with zero power."""
    phi = np.asarray(phi, float)
    v = np.asarray(v, float)
    return float(v[phi <= tol].sum())


def rent(phi: np.ndarray, v: np.ndarray, tol: float = 1e-12) -> float:
    """R = mass by which *government* members are pushed below their vote share."""
    phi = np.asarray(phi, float)
    v = np.asarray(v, float)
    inside = phi > tol
    return float(np.clip(v[inside] - phi[inside], 0, None).sum())


# --- welfare -----------------------------------------------------------------

def social_cost(el: Electorate, y: np.ndarray, q: int = 2) -> float:
    """sum_i ||y - x_i||^q. q=2 is the quadratic case, q=1 the metric case."""
    y = np.atleast_1d(np.asarray(y, float))
    dists = np.linalg.norm(el.x - y[None, :], axis=1)
    return float((dists ** q).sum())


def optimal_policy(el: Electorate, q: int = 2, iters: int = 256) -> np.ndarray:
    """The social-cost minimiser: the mean (q=2) or the geometric median (q=1)."""
    if q == 2:
        return el.mean
    # Weiszfeld, with the usual guard against landing exactly on a data point.
    y = el.mean.copy()
    for _ in range(iters):
        diff = el.x - y[None, :]
        dist = np.linalg.norm(diff, axis=1)
        dist = np.maximum(dist, 1e-12)
        w = 1.0 / dist
        new = (w[:, None] * el.x).sum(axis=0) / w.sum()
        if np.allclose(new, y, atol=1e-14):
            break
        y = new
    return y


def regret(el: Electorate, phi: np.ndarray, q: int = 2) -> float:
    """Directly computed welfare loss: SC(y*) - min_y SC(y)."""
    y = policy(el.Z, phi)
    return social_cost(el, y, q) - social_cost(el, optimal_policy(el, q), q)


def regret_closed_form(el: Electorate, phi: np.ndarray, v: np.ndarray) -> float:
    """Paper Thm. 7.1: Regret = n ||Z(phi - v) + g||^2. Exact for q=2."""
    phi = np.asarray(phi, float)
    v = np.asarray(v, float)
    g = representation_gap(el, v)
    return float(el.n * np.linalg.norm(el.Z @ (phi - v) + g) ** 2)


def distortion(el: Electorate, phi: np.ndarray, q: int = 2) -> float:
    """SC(y*) / min_y SC(y)."""
    y = policy(el.Z, phi)
    return social_cost(el, y, q) / social_cost(el, optimal_policy(el, q), q)


# --- marginal influence ------------------------------------------------------

def influence(phi_of_v: Callable[[np.ndarray], np.ndarray], Z: np.ndarray,
              v: np.ndarray, p: int, eps: float = 1e-6) -> float:
    """Paper Def. 4.4, by finite difference.

    Transfers mass ``eps`` to party ``p``, drawn from the others in proportion to
    their shares, and returns the norm of the resulting policy displacement per unit
    mass.
    """
    v = np.asarray(v, float)
    step = -v * eps / (1.0 - v[p])
    step[p] = eps
    y0 = policy(Z, phi_of_v(v))
    y1 = policy(Z, phi_of_v(v + step))
    return float(np.linalg.norm(y1 - y0) / eps)


def influence_closed_form(kap: np.ndarray, Z: np.ndarray, phi: np.ndarray,
                          v: np.ndarray, p: int, compensated: bool = True) -> float:
    """Paper Prop. 4.5: I_p = kappa_p ||z_p - y*|| / (1 - v_p).

    The ``1/(1 - v_p)`` factor is the one the paper absorbs into ``kappa`` for small
    ``v_p``; set ``compensated=False`` to drop it and get the boxed form.
    """
    y = policy(Z, phi)
    base = float(kap[p] * np.linalg.norm(np.asarray(Z, float)[:, p] - y))
    return base / (1.0 - float(v[p])) if compensated else base


def pull(el: Electorate, phi: np.ndarray) -> np.ndarray:
    """Paper Def. 8.1: pi_ip = <x_i - y*, z_p - y*>, shape (n, m)."""
    y = policy(el.Z, phi)
    return (el.x - y[None, :]) @ (el.Z - y[:, None])


# --- inverting y* -> phi (paper Def. 4.2 and its m > d+1 caveat) -------------

def power_from_policy(Z: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Recover barycentric coordinates of ``y`` in the platforms.

    Unique when the platforms are affinely independent (so ``m <= d+1``). Otherwise
    returns the minimum-norm solution of ``Z phi = y, sum phi = 1`` -- the fix the
    paper's discussion section proposes for the over-determined case. Does *not*
    enforce ``phi >= 0``; callers that need a genuine simplex point should check.
    """
    Z = np.asarray(Z, float)
    y = np.atleast_1d(np.asarray(y, float))
    A = np.vstack([Z, np.ones(Z.shape[1])])
    b = np.concatenate([y, [1.0]])
    return np.linalg.lstsq(A, b, rcond=None)[0]


def platform_sensitivity(protocol, s: np.ndarray, Z: np.ndarray, p: int,
                         h: float = 1e-5, **kw) -> np.ndarray:
    """d y* / d z_p, the (d, d) Jacobian of the outcome in party p's platform.

    This is the object \\citet{napel2006} call *ex-post sensitivity* and treat as the
    definition of power. It matters because of Barry's (1980) "is it better to be
    powerful or lucky?" objection: a barycentric coefficient read off a single
    realised ``y*`` is a decomposition of an outcome, and a party can sit near the
    outcome by luck. A derivative cannot be luck -- it says the outcome *moves* when
    the party moves.

    Whenever the protocol is affine in the platforms with weights not themselves
    depending on them, this Jacobian is ``phi_p * I`` and the two notions coincide.
    Translation-equivariance then forces ``sum_p d y*/d z_p = I``, which is the same
    conservation that puts ``phi`` on the simplex.
    """
    Z = np.asarray(Z, float)
    d = Z.shape[0]
    J = np.empty((d, d))
    for k in range(d):
        Zp, Zm = Z.copy(), Z.copy()
        Zp[k, p] += h
        Zm[k, p] -= h
        yp = Zp @ np.asarray(protocol(s, z=Zp, **kw), float)
        ym = Zm @ np.asarray(protocol(s, z=Zm, **kw), float)
        J[:, k] = (yp - ym) / (2 * h)
    return J
