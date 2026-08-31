"""Monte-Carlo checks and the paper's figures.

    python -m kingmaker.make_figures        (from the code/ directory)

Every figure overlays the paper's closed form on a simulation, so a figure that
looks wrong *is* a failed check. Figures are written to
``papers/kingmakers/figures/``.
"""
from __future__ import annotations

import os
from typing import Dict, Optional, Tuple

import numpy as np

from kingmaker.apportionment import GALLAGHER_REFERENCE, bonus, gallagher, threshold
from kingmaker.games import (banzhaf, is_arbiter, max_pivot_multiplicity,
                             simple_game)
from kingmaker.protocols import index_protocol, median_party, proportional_executive
from kingmaker.scenarios import knife_edge, symmetric_centrist
from kingmaker.spatial import (Electorate, distortion, kappa,
                               power_disproportionality, regret_closed_form,
                               rent, sincere_votes)
from kingmaker import theory

FIGDIR = os.path.join(os.path.dirname(__file__), "..", "..",
                      "papers", "kingmakers", "figures")

# A restrained, colour-blind-safe set: one accent for simulation, one for theory.
SIM = "#4C6EF5"
THEORY = "#E8590C"
MUTED = "#868E96"
FILL = "#DBE4FF"


def _fig(*args, **kwargs):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "figure.dpi": 130, "savefig.dpi": 130, "font.size": 9,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.alpha": 0.25, "grid.linewidth": 0.5,
        "legend.frameon": False,
    })
    return plt.subplots(*args, **kwargs)


def _save(fig, name: str) -> str:
    os.makedirs(FIGDIR, exist_ok=True)
    path = os.path.abspath(os.path.join(FIGDIR, name))
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    import matplotlib.pyplot as plt
    plt.close(fig)
    return path


# --- 1. the simplex ----------------------------------------------------------

def _to_xy(v: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Barycentric -> plane, for a ternary plot."""
    v = np.atleast_2d(v)
    return v[:, 1] + 0.5 * v[:, 2], (np.sqrt(3) / 2) * v[:, 2]


def make_simplex_figure(n_grid: int = 420) -> str:
    """kappa_max over the whole 3-party simplex, with the hung region marked.

    The picture behind Thm. 6.4: inside the hung triangle every index is pinned at
    1/3, so kappa_max = 1/(3 min_p v_p) and blows up as the profile approaches an
    edge of that triangle. Outside it, a dictator has kappa < 2. The discontinuity
    across the boundary is the quantisation.
    """
    import matplotlib.pyplot as plt
    from matplotlib.colors import LogNorm

    xs, ys, ks = [], [], []
    for i in range(n_grid + 1):
        for j in range(n_grid + 1 - i):
            k_ = n_grid - i - j
            v = np.array([i, j, k_], float) / n_grid
            if (v <= 0).any():
                continue
            kmax = (1.0 / (3.0 * v.min())) if v.max() <= 0.5 else (1.0 / v.max())
            x, y = _to_xy(v)
            xs.append(x[0]); ys.append(y[0]); ks.append(kmax)

    fig, ax = _fig(figsize=(5.4, 4.8))
    sc = ax.scatter(xs, ys, c=ks, s=1.4, norm=LogNorm(vmin=1, vmax=60),
                    cmap="magma_r", linewidths=0)
    fig.colorbar(sc, ax=ax, label=r"$\kappa_{\max}$  (power per vote)", shrink=0.82)

    # outline: the simplex, and the medial (hung) triangle
    corners = np.eye(3)
    cx, cy = _to_xy(corners)
    ax.plot(np.append(cx, cx[0]), np.append(cy, cy[0]), color="k", lw=1.0)
    med = np.array([[0.5, 0.5, 0.0], [0.5, 0.0, 0.5], [0.0, 0.5, 0.5]])
    mx, my = _to_xy(med)
    ax.plot(np.append(mx, mx[0]), np.append(my, my[0]), color="k", lw=1.2, ls="--")
    ax.text(0.5, 0.30, "hung\n(no majority)", ha="center", va="center", fontsize=8.5)
    kx, ky = _to_xy(np.array([0.49, 0.49, 0.02]))
    ax.plot(kx, ky, "o", ms=5, mfc="none", mec="k", mew=1.3)
    ax.annotate("49/49/2", (kx[0], ky[0]), textcoords="offset points",
                xytext=(0, -13), ha="center", fontsize=7.8)
    for lbl, pt in zip(("A", "B", "K"), corners):
        x, y = _to_xy(pt)
        ax.annotate(lbl, (x[0], y[0]), textcoords="offset points",
                    xytext=(0, 6 if lbl == "K" else -12), ha="center", fontsize=9)

    ax.set_title(r"Power per vote over the 3-party simplex"
                 "\n"
                 r"hung region has area $1/4$; $\kappa_{\max}=1/(3\min_p v_p)$ inside it",
                 fontsize=9.5)
    ax.set_aspect("equal"); ax.axis("off")
    return _save(fig, "simplex-kappa.png")


# --- 2. hung probability and the kappa tail ----------------------------------

def make_hung_and_tail_figure(N: int = 300_000, seed: int = 0) -> str:
    """Lem. 6.2 and Lem. 6.3, simulation against closed form.

    The right-hand panel is where the draft was wrong: the ``1/(3K^2)`` tail is only
    valid from K = 2 up, because below 2 a bare-majority dictator also clears the
    bar. The shaded strip marks the invalid range.
    """
    rng = np.random.default_rng(seed)
    fig, (a1, a2) = _fig(1, 2, figsize=(8.6, 3.5))

    ms = np.arange(2, 11)
    emp = []
    for m in ms:
        v = rng.dirichlet(np.ones(m), size=N)
        emp.append(float((v.max(axis=1) <= 0.5).mean()))
    a1.plot(ms, [theory.hung_probability(m) for m in ms], "-", color=THEORY,
            lw=2, label=r"$1 - m\,2^{-(m-1)}$")
    a1.plot(ms, emp, "o", color=SIM, ms=4.5, label=f"simulation ($N$={N:,})")
    a1.set_xlabel("number of parties $m$")
    a1.set_ylabel(r"$\Pr[\mathrm{hung}]$")
    a1.set_title("Lem. 6.2  Fragmentation makes hung the default", fontsize=9.5)
    a1.legend(loc="lower right")

    v = rng.dirichlet(np.ones(3), size=4 * N)
    hung = v.max(axis=1) <= 0.5
    kmax = np.where(hung, 1.0 / (3.0 * v.min(axis=1)), 1.0 / v.max(axis=1))
    Ks = np.linspace(1.05, 12, 200)
    a2.plot(Ks, [(kmax >= K).mean() for K in Ks], "-", color=SIM, lw=2,
            label="simulation")
    a2.plot(Ks, [theory.kappa_tail(K) for K in Ks], "--", color=THEORY, lw=2,
            label=r"$1/(3K^2)$")
    a2.axvspan(1.0, theory.kappa_tail_valid_from, color=MUTED, alpha=0.16, lw=0)
    a2.text(1.35, 0.30, "closed form\ninvalid here\n(dictators)", fontsize=7.6,
            color="#495057", ha="center")
    a2.set_xscale("log"); a2.set_yscale("log")
    a2.set_xlabel(r"$K$"); a2.set_ylabel(r"$\Pr[\kappa_{\max}\geq K]$")
    a2.set_title(r"Lem. 6.3  Polynomial tail, $\propto K^{-2}$", fontsize=9.5)
    a2.legend(loc="lower left")
    return _save(fig, "hung-and-tail.png")


# --- 3. the majority-bonus frontier ------------------------------------------

def make_bonus_frontier_figure(N: int = 200_000, seed: int = 1) -> str:
    """Prop. 9.4, and what the bonus costs in units reformers already use."""
    rng = np.random.default_rng(seed)
    v = rng.dirichlet(np.ones(3), size=N)
    bs = np.linspace(0, 0.20, 41)
    emp = [float((v.max(axis=1) + b <= 0.5).mean()) for b in bs]

    fig, (a1, a2) = _fig(1, 2, figsize=(8.8, 3.6))
    a1.plot(bs, [theory.bonus_hung_probability(b) for b in bs], "-", color=THEORY,
            lw=2, label=r"$(1/2-3b)_+^2$")
    a1.plot(bs, emp, "o", color=SIM, ms=3.2, label=f"simulation ($N$={N:,})")
    a1.axvline(1 / 6, color=MUTED, ls=":", lw=1)
    a1.text(1 / 6 - 0.005, 0.085, r"$b=1/6$", rotation=90,
            fontsize=7.6, ha="right", va="center", color="#495057")
    a1.set_xlabel("majority bonus $b$"); a1.set_ylabel(r"$\Pr[\mathrm{hung}]$")
    a1.set_title("Prop. 9.4  The frontier", fontsize=9.5)
    a1.legend()

    # the trade-off actually faced: disproportionality bought vs hung rate avoided
    gs = [theory.bonus_gallagher(b) for b in bs]
    a2.plot(gs, [theory.bonus_hung_probability(b) for b in bs], "-", color=THEORY, lw=2)
    picks = ["Sweden 2022", "New Zealand 2023", "Canada 2025", "Germany 2025"]
    for i, name in enumerate(picks):
        g = GALLAGHER_REFERENCE[name]
        a2.axvline(g, color=MUTED, lw=0.8, alpha=0.7)
        a2.text(g + 0.18, 0.335 - 0.031 * i, name, fontsize=6.8, va="center",
                ha="left", color="#495057")
    a2.annotate(r"$b=1/6$", xy=(theory.bonus_gallagher(1 / 6), 0.0),
                xytext=(theory.bonus_gallagher(1 / 6), 0.075), fontsize=7.6,
                ha="center", color="#495057",
                arrowprops=dict(arrowstyle="->", color="#495057", lw=0.8))
    a2.set_xlim(0, 16); a2.set_ylim(0, 0.35)
    a2.set_xlabel("Gallagher disproportionality bought")
    a2.set_ylabel(r"$\Pr[\mathrm{hung}]$ remaining")
    a2.set_title("What it costs, against real systems", fontsize=9.5)
    return _save(fig, "bonus-frontier.png")


# --- 4. the regret identity and the distortion limit -------------------------

def make_regret_figure(seed: int = 2) -> str:
    """Thm. 7.1 (exact identity) and Thm. 7.4 (distortion -> kappa_K)."""
    rng = np.random.default_rng(seed)
    fig, (a1, a2) = _fig(1, 2, figsize=(8.6, 3.6))

    direct, closed = [], []
    from kingmaker.spatial import regret
    for _ in range(220):
        n, d, m = 250, 2, 4
        x = rng.normal(size=(n, d))
        Z = rng.normal(size=(d, m))
        el = Electorate(x, Z)
        v = sincere_votes(el)
        if (v == 0).any():
            continue
        phi = index_protocol(v)
        direct.append(regret(el, phi, q=2))
        closed.append(regret_closed_form(el, phi, v))
    lim = [0, max(direct) * 1.03]
    a1.plot(lim, lim, "-", color=THEORY, lw=1.5, label=r"$y=x$", zorder=1)
    a1.scatter(closed, direct, s=9, color=SIM, alpha=0.65, linewidths=0, zorder=2,
               label="random electorates")
    a1.set_xlabel(r"$n\,\|Z(\phi-v)+g\|^2$  (closed form)")
    a1.set_ylabel(r"$\mathrm{SC}(y^\star)-\min_y \mathrm{SC}$  (direct)")
    a1.set_title("Thm. 7.1  The regret identity is exact", fontsize=9.5)
    a1.legend(loc="upper left")

    epss = np.logspace(-3.2, -0.8, 30)
    for phi_K, style in ((1 / 3, "--"), (1.0, "-")):
        lbl = (r"$\phi_K=1/3$ (power index)" if phi_K < 1
               else r"$\phi_K=1$ (arbiter extraction)")
        a2.plot(epss, [theory.two_bloc_distortion(e, phi_K) for e in epss],
                style, color=THEORY if phi_K == 1 else SIM, lw=2, label=lbl)
    a2.plot(epss, 1 / epss, ":", color=MUTED, lw=1.2, label=r"$1/\varepsilon$")
    a2.set_xscale("log"); a2.set_yscale("log")
    a2.set_xlabel(r"arbiter's vote share $\varepsilon$")
    a2.set_ylabel("metric distortion")
    a2.set_title(r"Thm. 7.4  Distortion $\to\ \kappa_K$, unbounded", fontsize=9.5)
    a2.legend(loc="upper right")
    return _save(fig, "regret-and-distortion.png")


# --- 5. benign versus malign kingmaking --------------------------------------

def make_benign_malign_figure(seed: int = 3) -> str:
    """Sec. 10.4: a large kappa is not by itself a welfare problem.

    Sweeps a pivot's platform from the centre of the electorate out to the fringe,
    holding its vote share fixed. kappa never moves; regret climbs from nothing.
    """
    fig, (a1, a2) = _fig(1, 2, figsize=(8.6, 3.6))

    eps = 0.02
    v = np.array([(1 - eps) / 2, eps, (1 - eps) / 2])
    offsets = np.linspace(0.0, 1.0, 60)
    ks, rs = [], []
    for off in offsets:
        z = np.array([-1.0, off, 1.0])
        counts = np.round(v * 400_000).astype(int)
        x = np.repeat(z, counts).reshape(-1, 1)
        el = Electorate(x, z.reshape(1, -1))
        phi = np.array([1 / 3, 1 / 3, 1 / 3])
        ks.append(kappa(phi, v)[1])
        rs.append(regret_closed_form(el, phi, v) / el.n)

    a1.plot(offsets, ks, "-", color=SIM, lw=2)
    a1.set_xlabel("pivot's platform (0 = centre, 1 = at the right bloc)")
    a1.set_ylabel(r"$\kappa_K$")
    a1.set_ylim(0, max(ks) * 1.3)
    a1.set_title(r"Power per vote is flat ...", fontsize=9.5)

    a2.plot(offsets, rs, "-", color=THEORY, lw=2)
    a2.set_xlabel("pivot's platform (0 = centre, 1 = at the right bloc)")
    a2.set_ylabel("regret per voter")
    a2.set_title("... but the welfare cost is not", fontsize=9.5)
    fig.suptitle("Sec. 10.4  Positional kingmaking is benign; combinatorial is not",
                 fontsize=10, y=1.04)
    return _save(fig, "benign-vs-malign.png")


# --- 6. the threshold ledger -------------------------------------------------

def make_threshold_figure(n_profiles: int = 2500, m: int = 6, seed: int = 4) -> str:
    """Prop. 9.2: what a legal threshold buys and what it costs.

    The reform case for a threshold is the falling hung rate (left). Against it: the
    votes it throws away, which is exactly the *exclusion* half of PD (middle), and
    pivot multiplicity -- the thing that actually disciplines a kingmaker,
    Prop. 6.9 -- which falls monotonically (right).

    A note on what is *not* plotted. ``max_p kappa_p`` over the surviving parties is
    U-shaped in tau, with a minimum near 4%: raising the bar first removes the tiny
    parties whose small ``v_p`` generated the largest ratios. That statistic
    flatters the threshold by ignoring the voters it disenfranchises, whose power
    per vote drops to zero; PD counts them, which is why PD is plotted instead.
    """
    rng = np.random.default_rng(seed)
    taus = np.linspace(0.0, 0.10, 21)
    profiles = rng.dirichlet(np.full(m, 1.4), size=n_profiles)
    cordon = [(0, 1)]

    hung, pd_, wasted, mult = [], [], [], []
    for tau in taus:
        h = p_ = w = mu = 0.0
        cnt = 0
        for v in profiles:
            try:
                s_ = threshold(v, tau)
            except ValueError:
                continue
            G = simple_game(s_)
            phi = banzhaf(G, m)
            h += float(s_.max() <= 0.5)
            p_ += power_disproportionality(phi, v)
            w += float(v[s_ == 0].sum())
            mu += max_pivot_multiplicity(G, m, cordon)
            cnt += 1
        hung.append(h / cnt); pd_.append(p_ / cnt)
        wasted.append(w / cnt); mult.append(mu / cnt)

    fig, axes = _fig(1, 3, figsize=(10.4, 3.2))
    axes[0].plot(taus * 100, hung, "-", color=SIM, lw=2)
    axes[0].set_ylabel(r"$\Pr[\mathrm{hung}]$")
    axes[0].set_title("the case for a threshold", fontsize=9.5)

    axes[1].plot(taus * 100, pd_, "-", color=THEORY, lw=2, label="PD (power)")
    axes[1].plot(taus * 100, wasted, "--", color=MUTED, lw=1.6,
                 label="wasted votes")
    axes[1].set_ylabel("power disproportionality")
    axes[1].set_title("but it throws votes away", fontsize=9.5)
    axes[1].legend(loc="upper left", fontsize=7.5)

    axes[2].plot(taus * 100, mult, "-", color=THEORY, lw=2)
    axes[2].set_ylabel(r"mean pivot multiplicity $\mu$")
    axes[2].set_title("and removes the pivot's competitors", fontsize=9.5)

    for ax in axes:
        ax.set_xlabel(r"legal threshold $\tau$ (%)")
        ax.axvspan(4, 5, color=MUTED, alpha=0.14, lw=0)
    axes[2].text(4.5, mult[0], "NZ/DE\n4-5%", fontsize=7, ha="center",
                 va="top", color="#495057")
    fig.suptitle("Prop. 9.2  The threshold ledger: one gain, two losses",
                 fontsize=10, y=1.05)
    return _save(fig, "threshold-ledger.png")


ALL_FIGURES = (
    make_simplex_figure,
    make_hung_and_tail_figure,
    make_bonus_frontier_figure,
    make_regret_figure,
    make_benign_malign_figure,
    make_threshold_figure,
)
