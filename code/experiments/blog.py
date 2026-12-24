"""Figures for the blog post "Proportional seats, disproportionate power" (not used by the paper).

    uv run python code/experiments/blog.py [--workers N]

Computes ex ante power for a five-player reduction of the 2026 New Zealand parliament
(National, ACT, NZ First, Opportunity, and the left as one bloc) and draws three figures.
The election figures are the official count as reported on 8 December 2026.
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code"))
sys.path.insert(0, str(ROOT / "code" / "experiments"))

from kingmaker.bargain import Game, solve          # noqa: E402
from kingmaker.games import simple_game            # noqa: E402
from kingmaker.power import power                  # noqa: E402

OUT = ROOT / "results" / "blog-2026.json"
PARTIES = ["Labour", "National", "Green", "ACT", "NZ First", "Opportunity", "Te Pāti Māori"]
VOTE = [29.88, 28.35, 14.06, 10.54, 9.60, 6.06, 0.63]
SEATS = [36, 40, 17, 13, 12, 7, 5]
PLAYERS = ["National", "ACT", "NZ First", "Opportunity", "Left bloc"]
PSEATS = np.array([40, 13, 12, 7, 58], float)
CORDON = ((4, 0), (4, 1), (4, 2))                  # the left and each party of the right


def _seats():
    s = PSEATS / 130.0
    s[0] -= 1e-9                                   # keep the two 65-seat groups below one half
    s[4] -= 1e-9
    return s


OPEN = ((4, 1), (4, 2))                            # variant: National and the left may govern together


def unit_open(seed: int) -> dict:
    return unit(seed, OPEN)


def unit(seed: int, cordon=CORDON) -> dict:
    rng = np.random.default_rng(seed)
    J = 8
    z = rng.integers(0, 2, size=(5, J)).astype(float)
    lam = rng.dirichlet(np.ones(J), size=5)
    g = Game(z=z, lam=lam, s=_seats(), b=0.3, beta=1.0, delta=0.95, cordon=cordon)
    sol = solve(g)
    rep = power(g, base=sol)
    return {"seed": seed, "Pi": [float(x) for x in rep.Pi], "S": [float(x) for x in rep.S],
            "in_gov": [float(x) for x in sol.in_gov], "eps": float(sol.eps),
            "cf_max_eps": float(rep.cf_max_eps), "deadlock": bool(sol.deadlock)}


def compute(workers: int, n: int = 48) -> dict:
    G = simple_game(_seats())
    feas = [S for S in G if not any((S >> a) & 1 and (S >> b) & 1 for a, b in CORDON)]
    print("feasible coalitions:", [[PLAYERS[i] for i in range(5) if (S >> i) & 1] for S in feas])
    with ProcessPoolExecutor(workers) as ex:
        us = list(ex.map(unit, range(n)))
    ok = [u for u in us if not u["deadlock"] and max(u["eps"], u["cf_max_eps"]) <= 1e-3]
    a = np.array([u["Pi"] for u in ok])
    out = {"players": PLAYERS, "n": n, "n_used": len(ok),
           "Pi": a.mean(axis=0).tolist(), "se": (a.std(axis=0) / np.sqrt(len(ok))).tolist(),
           "S": np.array([u["S"] for u in ok]).mean(axis=0).tolist()}
    with ProcessPoolExecutor(workers) as ex:
        us = list(ex.map(unit_open, range(n)))
    ok = [u for u in us if not u["deadlock"] and max(u["eps"], u["cf_max_eps"]) <= 1e-3]
    a = np.array([u["Pi"] for u in ok])
    out["open"] = {"n_used": len(ok), "Pi": a.mean(axis=0).tolist(),
                   "se": (a.std(axis=0) / np.sqrt(len(ok))).tolist(),
                   "in_gov": np.array([u["in_gov"] for u in ok]).mean(axis=0).tolist()}
    OUT.write_text(json.dumps(out, indent=1))
    print(json.dumps(out))
    return out


def unit_corr(args) -> dict:
    """Positions with a left-right structure. A reference platform is drawn at random. Each
    party of the right takes its side of an issue with probability ``p``, the left takes the
    other side with probability ``p``, and Opportunity is a coin flip. Saliences are random."""
    seed, p, open_ = args
    rng = np.random.default_rng(10_000 + seed)
    J = 8
    ref = rng.integers(0, 2, size=J).astype(float)
    agree = np.array([p, p, p, 0.5, 1.0 - p])           # probability of siding with ref
    z = np.where(rng.random((5, J)) < agree[:, None], ref, 1.0 - ref)
    lam = rng.dirichlet(np.ones(J), size=5)
    g = Game(z=z, lam=lam, s=_seats(), b=0.3, beta=1.0, delta=0.95,
             cordon=OPEN if open_ else CORDON)
    sol = solve(g)
    rep = power(g, base=sol)
    return {"Pi": [float(x) for x in rep.Pi], "in_gov": [float(x) for x in sol.in_gov],
            "eps": float(sol.eps), "cf_max_eps": float(rep.cf_max_eps),
            "deadlock": bool(sol.deadlock)}


def compute_corr(workers: int, n: int = 64, ps=(0.8, 0.95)) -> None:
    out = json.loads(OUT.read_text())
    out["correlated"] = {}
    for p in ps:
        for open_ in (False, True):
            with ProcessPoolExecutor(workers) as ex:
                us = list(ex.map(unit_corr, [(sd, p, open_) for sd in range(n)]))
            ok = [u for u in us if not u["deadlock"] and max(u["eps"], u["cf_max_eps"]) <= 1e-3]
            a = np.array([u["Pi"] for u in ok])
            r = {"n": n, "n_used": len(ok), "n_deadlock": sum(u["deadlock"] for u in us),
                 "Pi": a.mean(axis=0).tolist(), "se": (a.std(axis=0) / np.sqrt(len(ok))).tolist(),
                 "in_gov": np.array([u["in_gov"] for u in ok]).mean(axis=0).tolist()}
            out["correlated"][f"p={p}|{'open' if open_ else 'cordon'}"] = r
            print(p, "open" if open_ else "cordon", json.dumps(r), flush=True)
            OUT.write_text(json.dumps(out, indent=1))


def figures():
    import figures as F
    plt = F.plt
    d = json.loads(OUT.read_text())["correlated"]["p=0.8|cordon"]   # left-right structured positions
    grey = "#b8b8b8"
    # 1. votes to seats
    order = np.argsort(VOTE)[::-1]
    fig, ax = plt.subplots(figsize=(6.4, 2.8))
    x = np.arange(7)
    seat_share = 100 * np.array(SEATS) / 130
    ax.bar(x - 0.2, np.array(VOTE)[order], 0.38, color=grey, label="share of the party vote")
    ax.bar(x + 0.2, seat_share[order], 0.38, color=F.BLUE, label="share of the seats")
    for i, k in enumerate(order):
        ax.text(i + 0.2, seat_share[k] + 0.6, f"{SEATS[k]}", ha="center", fontsize=7.5, color=F.INK)
    ax.set_xticks(x, [PARTIES[k] for k in order], fontsize=7.5)
    ax.set_ylabel("percent"); ax.grid(axis="x", visible=False)
    ax.legend(fontsize=7.5, loc="upper right")
    ax.set_title("Step one: votes become seats (number of seats above each bar)")
    fig.savefig(F.FIG / "blog-step1.png", dpi=220); plt.close(fig)
    # 2. seats to possible governments
    fig, ax = plt.subplots(figsize=(6.4, 1.9))
    strip = [("Labour", 36, F.ORANGE), ("Green", 17, F.ORANGE), ("TPM", 5, F.ORANGE),
             ("Opportunity", 7, F.AQUA), ("NZ First", 12, F.BLUE), ("ACT", 13, F.BLUE),
             ("National", 40, F.BLUE)]
    left = 0
    for name, n, col in strip:
        ax.barh(0, n, left=left, color=col, edgecolor="white", linewidth=1.5, height=0.6)
        ax.text(left + n / 2, 0, f"{name}\n{n}" if n > 8 else f"{n}", ha="center", va="center",
                fontsize=7, color="white" if col != F.AQUA else F.INK)
        left += n
    ax.text(64.3, 0.56, "Opportunity", ha="right", fontsize=7, color=F.INK)
    ax.text(57.6, 0.38, "Te Pāti Māori", ha="right", fontsize=7, color=F.INK)
    ax.plot([65, 65], [-0.4, 0.72], color=F.INK, lw=1.2, ls=(0, (4, 3)))
    ax.text(65, -0.58, "half of 130 seats: a government needs 66", ha="center", fontsize=7.5, color=F.INK)
    ax.text(18, -0.52, "the left: 58", ha="center", fontsize=7.5, color=F.INK2)
    ax.text(112, -0.52, "the right: 65", ha="center", fontsize=7.5, color=F.INK2)
    ax.set_xlim(0, 130); ax.set_ylim(-0.75, 0.78); ax.axis("off")
    ax.set_title("Step two: seats become possible governments")
    fig.savefig(F.FIG / "blog-step2.png", dpi=220); plt.close(fig)
    # 3. votes against power
    votes = [28.35, 10.54, 9.60, 6.06, 29.88 + 14.06 + 0.63]
    names = ["National", "ACT", "NZ First", "Opportunity", "Labour, Greens and\nTe Pāti Māori together"]
    fig, ax = plt.subplots(figsize=(6.4, 2.9))
    x = np.arange(5)
    ax.bar(x - 0.2, votes, 0.38, color=grey, label="share of the party vote (percent)")
    ax.bar(x + 0.2, 100 * np.array(d["Pi"]), 0.38, color=F.BLUE,
           yerr=200 * np.array(d["se"]), error_kw=dict(lw=0.8, ecolor=F.INK2),
           label="power in the model (percent of the maximum)")
    ax.set_xticks(x, names, fontsize=7.5); ax.grid(axis="x", visible=False)
    ax.set_ylim(0, 100); ax.legend(fontsize=7.5, loc="upper center")
    ax.set_title("Step three: possible governments become policy")
    fig.savefig(F.FIG / "blog-step3.png", dpi=220); plt.close(fig)
    print("wrote blog-step1..3.png")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=7)
    ap.add_argument("--figures-only", action="store_true")
    ap.add_argument("--correlated", action="store_true")
    a = ap.parse_args()
    if a.correlated:
        compute_corr(a.workers)
        sys.exit(0)
    if not a.figures_only:
        compute(a.workers)
    figures()
