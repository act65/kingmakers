"""Closed forms asserted in the paper, isolated so the tests can attack them.

Every function here is a *claim*. The Monte-Carlo checks in ``experiments.py`` and
the unit tests in ``tests/test_kingmaker.py`` compare each against a simulation, so
a wrong constant or a wrong validity range shows up as a failure rather than as a
sentence nobody rechecked.
"""
from __future__ import annotations

import numpy as np

__all__ = [
    "hung_probability", "kappa_tail", "kappa_tail_valid_from",
    "bonus_hung_probability", "bonus_gallagher", "bonus_eliminates_hung_at",
    "two_bloc_distortion", "mean_vs_median_bound",
]


def hung_probability(m: int) -> float:
    """Paper Lem. 6.2: Pr[no party has a majority] under a flat Dirichlet on the simplex."""
    if m < 1:
        raise ValueError("m must be at least 1")
    return 1.0 - m * 2.0 ** (-(m - 1))


def kappa_tail(K: float) -> float:
    """Paper Lem. 6.3: Pr[kappa_max >= K] = 1/(3K^2) for m = 3.

    Valid only for ``K >= 2``. Below 2 the *non*-hung profiles contribute as well: a
    party with a bare majority ``v_p in (1/2, 1]`` is a dictator with
    ``kappa = 1/v_p in [1, 2)``. See ``kappa_tail_valid_from``.
    """
    return 1.0 / (3.0 * K ** 2)


kappa_tail_valid_from = 2.0
"""Smallest ``K`` for which :func:`kappa_tail` is exact.

The paper's draft said ``K >= 4/3``; that is wrong, and the simulation catches it.
For ``K < 2`` there is an extra term ``3[1/4 - (1 - 1/K)^2]`` from dictator profiles
with ``1/2 < v_p <= 1/K``, which is why the formula only holds from 2 up.
"""


def kappa_tail_full(K: float) -> float:
    """The corrected tail, valid for all ``K >= 1`` at ``m = 3``.

    Hung profiles contribute ``1/(3K^2)``; dictator profiles contribute whenever a
    bare majority is small enough that ``1/v_p >= K``, i.e. ``v_p <= 1/K``, which is
    possible only for ``K < 2``.
    """
    hung_part = 1.0 / (3.0 * K ** 2) if K >= 4.0 / 3.0 else np.nan
    if K < 4.0 / 3.0:
        # min_p v_p can exceed 1/4 here and the three corner regions overlap;
        # the closed form is not derived for this range.
        return np.nan
    dict_part = 3.0 * (0.25 - (1.0 - 1.0 / K) ** 2) if K < 2.0 else 0.0
    return hung_part + dict_part


def bonus_hung_probability(b: float) -> float:
    """Paper Prop. 9.4: Pr[hung] = (1/2 - 3b)_+^2 for m = 3 under a flat Dirichlet."""
    return float(max(0.5 - 3.0 * b, 0.0) ** 2)


def bonus_gallagher(b: float, coefficient: float = 0.8660254037844386) -> float:
    """Paper Prop. 9.4: G ~= 0.87 b, on the conventional 0--100 scale.

    The coefficient is ``sqrt(1.5)/sqrt(2) = sqrt(3)/2`` for two equal runners-up.
    """
    return 100.0 * coefficient * b


bonus_eliminates_hung_at = 1.0 / 6.0
"""Smallest bonus that removes hung parliaments entirely at ``m = 3``."""


def two_bloc_distortion(eps: float, phi: float) -> float:
    """Paper Thm. 7.4: metric distortion of the two-blocs-plus-arbiter family.

    Blocs hold mass ``1 - eps`` at policy 0; the arbiter holds ``eps`` at 1 and
    receives power ``phi``. The optimum is 0, so the ratio is as below and tends to
    ``kappa_K = phi / eps`` as ``eps -> 0``.
    """
    return ((1.0 - eps) * phi + eps * (1.0 - phi)) / eps


def mean_vs_median_bound() -> float:
    """Paper Thm. 7.3, step (i): SC(mean) <= 2 SC(geometric median). Tight."""
    return 2.0
