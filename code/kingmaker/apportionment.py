"""Apportionment rules and the disproportionality indices they are scored by.

Paper Def. 3.5. Two knobs the reform literature actually turns:

    threshold(v, tau)   drop parties below tau, renormalise    -- Prop. 9.2
    bonus(v, b)         hand the plurality winner b extra seats -- Prop. 9.4

plus the standard seats-versus-votes indices, so the cost of each can be quoted in
the units electoral reformers already use.
"""
from __future__ import annotations

import numpy as np

__all__ = ["proportional", "threshold", "bonus", "gallagher", "loosemore_hanby",
           "GALLAGHER_REFERENCE"]


def proportional(v: np.ndarray) -> np.ndarray:
    """Seats = votes."""
    return np.asarray(v, float).copy()


def threshold(v: np.ndarray, tau: float) -> np.ndarray:
    """Zero out parties below ``tau``, renormalise the survivors.

    Note what this does to power per vote: eliminated voters get kappa = 0, and by
    conservation the survivors' kappa must rise to compensate (Prop. 9.2(2)).
    """
    v = np.asarray(v, float)
    s = np.where(v >= tau, v, 0.0)
    tot = s.sum()
    if tot <= 0:
        raise ValueError(f"threshold {tau} eliminates every party")
    return s / tot


def bonus(v: np.ndarray, b: float) -> np.ndarray:
    """Add ``b`` to the plurality winner, scaling the rest down to keep the sum at 1."""
    v = np.asarray(v, float)
    s = v.copy()
    w = int(np.argmax(v))
    rest = 1.0 - v[w]
    if rest <= 0:
        return s
    s[w] = v[w] + b
    others = np.arange(len(v)) != w
    s[others] = v[others] * (1.0 - b / rest)
    return s


def gallagher(v: np.ndarray, s: np.ndarray) -> float:
    """Gallagher least-squares index, on the conventional 0--100 scale."""
    v = np.asarray(v, float)
    s = np.asarray(s, float)
    return float(100.0 * np.sqrt(0.5 * ((s - v) ** 2).sum()))


def loosemore_hanby(v: np.ndarray, s: np.ndarray) -> float:
    """Loosemore--Hanby index, on the conventional 0--100 scale.

    Applying this same formula to ``phi`` instead of ``s`` gives the paper's power
    disproportionality PD (Def. 5.4) -- the statistic nobody reports.
    """
    v = np.asarray(v, float)
    s = np.asarray(s, float)
    return float(100.0 * 0.5 * np.abs(s - v).sum())


# Reported Gallagher values used to calibrate the majority-bonus frontier
# (paper Sec. 10.3). Verified August 2026; see papers/kingmakers/sections/sources.tex.
GALLAGHER_REFERENCE = {
    "Sweden 2022": 0.64,
    "Netherlands 2025": 0.98,
    "USA House 2024": 1.01,
    "New Zealand 2023": 2.63,
    "Austria 2024": 3.21,
    "Canada 2025": 5.01,
    "Ireland 2024": 5.77,
    "Germany 2025": 6.49,
    "UK 2024": 23.64,
}
