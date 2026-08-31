"""The toy configurations the paper argues from, plus a few real elections.

Keeping them in one place means the worked numbers quoted in the text
(kappa = 25, distortion = 5.41, ...) are computed from the same objects the tests
and the figures use, so a change to the model cannot silently desync from the prose.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Optional, Sequence

import numpy as np

from kingmaker.spatial import Electorate

__all__ = ["Scenario", "knife_edge", "worked_example", "unique_pivot",
           "substitutable_pivots", "symmetric_centrist", "ELECTIONS", "SCENARIOS"]


@dataclass(frozen=True)
class Scenario:
    """A named vote profile, with optional platforms and an electorate."""
    name: str
    v: np.ndarray
    z: Optional[np.ndarray] = None          # (m,) platforms, 1-D
    labels: Sequence[str] = field(default_factory=tuple)
    note: str = ""

    @property
    def m(self) -> int:
        return len(self.v)

    def electorate(self, n: int = 20000) -> Electorate:
        """Voters massed on their own party's platform, in proportion to the votes.

        This makes platforms exactly faithful (g = 0), which isolates the kingmaker
        term in the regret identity from the representation-gap term.
        """
        if self.z is None:
            raise ValueError(f"scenario {self.name!r} has no platforms")
        counts = np.round(np.asarray(self.v, float) * n).astype(int)
        x = np.repeat(np.asarray(self.z, float), counts)
        return Electorate.line(x, self.z)


# --- the arguments in the text -----------------------------------------------

def knife_edge() -> Scenario:
    """49/49/2: the introduction's example. All three parties are symmetric."""
    return Scenario(
        name="knife-edge 49/49/2",
        v=np.array([0.49, 0.49, 0.02]),
        z=np.array([0.0, 0.1, 1.0]),
        labels=("A", "B", "K"),
        note="Seats perfectly proportional; every index gives 1/3 to each party.",
    )


def worked_example() -> Scenario:
    """The Sec. 7.1 worked number: distortion 5.41 from a 2% party."""
    return knife_edge()


def symmetric_centrist() -> Scenario:
    """A centrist pivot between two symmetric blocs: huge kappa, zero regret.

    The case that keeps the measure honest -- Z(phi - v) cancels, so the welfare cost
    of the power inequality is nil (paper Sec. 7.1, remark 3).
    """
    eps = 0.02
    return Scenario(
        name="symmetric centrist pivot",
        v=np.array([(1 - eps) / 2, eps, (1 - eps) / 2]),
        z=np.array([-1.0, 0.0, 1.0]),
        labels=("Left", "Centre", "Right"),
        note="kappa_K is large but the misallocation is symmetric, so regret is 0.",
    )


def unique_pivot() -> Scenario:
    """Paper Cor. 6.10, before: one small party is the only completer for A."""
    return Scenario(
        name="unique pivot",
        v=np.array([0.46, 0.44, 0.10]),
        z=np.array([0.0, 1.0, 0.6]),
        labels=("A", "B", "K"),
        note="A needs K and only K; the Bertrand argument gives K its ideal point.",
    )


def substitutable_pivots() -> Scenario:
    """Paper Cor. 6.10, after: the same flank mass split in two destroys the rent."""
    return Scenario(
        name="substitutable pivots",
        v=np.array([0.46, 0.44, 0.05, 0.05]),
        z=np.array([0.0, 1.0, 0.6, 0.6]),
        labels=("A", "B", "K1", "K2"),
        note="Either small party completes A, so the two compete the rent away.",
    )


# --- real elections (verified; see papers/kingmakers/sections/sources.tex) ----

ELECTIONS: Dict[str, Scenario] = {
    "NZ2017": Scenario(
        name="New Zealand 2017",
        v=np.array([0.4445, 0.3689, 0.0720, 0.0627, 0.0050, 0.0469]),
        labels=("National", "Labour", "NZ First", "Green", "ACT", "Unrepresented"),
        note="Seats 56/46/9/8/1/0 of 120. NZ First chose Labour after 26 days.",
    ),
    "NZ1996": Scenario(
        name="New Zealand 1996",
        v=np.array([0.3387, 0.2819, 0.1335, 0.1010, 0.0610, 0.0088, 0.0751]),
        labels=("National", "Labour", "NZ First", "Alliance", "ACT", "United",
                "Unrepresented"),
        note="Seats 44/37/17/13/8/1/0 of 120. NZ First chose National after 59 days.",
    ),
}

# The last entry of each is the vote cast for parties that won no seats: 4.69% in
# 2017, 7.51% in 1996. It has to be carried explicitly, not dropped. Without it the
# vote vector is not a distribution while phi is, so PD is not the Loosemore--Hanby
# index of anything and the decomposition PD = E + R (Prop. 5.6) fails outright --
# it did, by 2.3 points on NZ 2017, until this was fixed. Carrying the bloc is also
# what Sec. 10.2 needs: a disenfranchised voter is precisely the kappa = 0 case, and
# a measure that discards those voters flatters every threshold.

# Seat shares actually held, which is what the simple game should be built from.
# (Vote share and seat share differ slightly under MMP: rounding and overhang.)
ELECTION_SEATS: Dict[str, np.ndarray] = {
    "NZ2017": np.array([56, 46, 9, 8, 1, 0], float) / 120.0,
    "NZ1996": np.array([44, 37, 17, 13, 8, 1, 0], float) / 120.0,
}


SCENARIOS = {
    "knife_edge": knife_edge,
    "symmetric_centrist": symmetric_centrist,
    "unique_pivot": unique_pivot,
    "substitutable_pivots": substitutable_pivots,
}
