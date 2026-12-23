"""Figures and generated tables for the paper, from ``results/*.json``.

    uv run python code/experiments/figures.py

Writes ``paper/figures/*.pdf`` and ``paper/generated/*.tex``. Nothing here computes
a result: every number is read from a results file.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

ROOT = Path(__file__).resolve().parents[2]
RES, FIG, GEN = ROOT / "results", ROOT / "paper" / "figures", ROOT / "paper" / "generated"

# Colour follows the entity: bloc A, bloc B, pivot K. Further series take the
# remaining slots in order.
BLUE, ORANGE, AQUA, YELLOW, MAGENTA = "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"
PARTY = {"A": BLUE, "B": ORANGE, "K": AQUA}
INK, INK2, GRID, NULL = "#191919", "#666666", "#e6e6e6", "#d9d9d9"
SEQ = LinearSegmentedColormap.from_list("seq", ["#cce3fd", "#84b9f3", "#257de0", "#0e3d7e"])

plt.rcParams.update({
    "font.size": 8.5, "axes.edgecolor": INK2, "axes.labelcolor": INK2, "text.color": INK,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.axisbelow": True, "lines.linewidth": 1.8, "legend.frameon": False,
    "axes.titlesize": 9, "axes.titlecolor": INK, "figure.dpi": 150, "savefig.bbox": "tight",
})


def load(name):
    f = RES / f"{name}.json"
    return json.loads(f.read_text()) if f.exists() else None


def save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{name}.pdf")
    plt.close(fig)
    print("wrote", f"paper/figures/{name}.pdf")


def fmt(x, nd=2):
    return f"{x:.{nd}f}"


# --- canonical cases --------------------------------------------------------------

def canonical():
    d = load("canonical")
    if d is None:
        return
    show = ["cordoned triad, no blame", "cordoned triad, blame 2",
            "triad, niche pivot (c=1/2, k=0.8)", "pivot with one suitor (K-B excluded)",
            "majority party (55/30/15)"]
    titles = ["Cordon, no blame", "Cordon, blame $\\beta=2$", "Niche pivot",
              "Pivot with one suitor", "Majority party"]
    fig, axes = plt.subplots(1, 5, figsize=(7.4, 1.9), sharey=True)
    for ax, key, title in zip(axes, show, titles):
        r = d[key]["bargaining"]
        for i, lab in enumerate(d[key]["labels"]):
            pi, luck = max(r["Pi"][i], 0.0), max(r["Luck"][i], 0.0)
            ax.bar(i, pi, width=0.62, color=PARTY[lab], label="power" if i == 0 else None)
            ax.bar(i, luck, width=0.62, bottom=pi + 0.012, color=PARTY[lab], alpha=0.3,
                   label="luck" if i == 0 else None)
        ax.set_xticks(range(3), d[key]["labels"])
        ax.set_title(title, fontsize=8)
        ax.set_ylim(0, 1.05)
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("success = power + luck")
    axes[0].text(0, 0.47, "luck", ha="center", va="bottom", fontsize=7, color=INK2)
    axes[0].text(2, 0.5, "power", ha="center", va="center", fontsize=7, color="white")
    save(fig, "power-luck")

    rows = []
    for key in d:
        c = d[key]
        for i, lab in enumerate(c["labels"]):
            rows.append(" & ".join([
                key if i == 0 else "", lab, fmt(c["s"][i]), fmt(c["banzhaf"][i]),
                fmt(c["bargaining"]["S"][i]), fmt(c["bargaining"]["Pi"][i]),
                fmt(c["bargaining"]["Luck"][i]), fmt(c["floor_voting"]["Pi"][i]),
                fmt(c["random_dictator"]["Pi"][i])]) + r" \\")
        rows.append(r"\addlinespace")
    body = "\n".join(rows[:-1])
    GEN.mkdir(parents=True, exist_ok=True)
    (GEN / "canonical.tex").write_text(
        "\\begin{tabular}{@{}llrrrrrrr@{}}\n\\toprule\n"
        " & & & & \\multicolumn{3}{c}{Bargaining} & Floor & Random \\\\\n"
        "\\cmidrule(lr){5-7}\n"
        "Case & Party & Seats & Banzhaf & Success & Power & Luck & power & dictator \\\\\n\\midrule\n"
        + body.replace("c=1/2, k=0.8", "$c=\\tfrac12$, $k=0.8$") + "\n\\bottomrule\n\\end{tabular}\n")
    print("wrote paper/generated/canonical.tex")


# --- phase diagram -----------------------------------------------------------------

def phase():
    d = load("phase")
    if d is None:
        return
    b, beta = np.array(d["b"]), np.array(d["beta"])
    fig, axes = plt.subplots(1, 3, figsize=(7.4, 2.5), sharey=True)
    names = {"opposed": "No consensus issues ($c=0$)", "niche": "Niche pivot ($c=0.2$, $k=0.8$)",
             "centrist": "Centrist pivot ($c=0.2$, $k=0.1$)"}
    for ax, (key, title) in zip(axes, names.items()):
        grid = d["panels"][key]["grid"]
        Z = np.array([[g["Pi_K"] if g["forms"] else np.nan for g in row] for row in grid])
        ax.set_facecolor(NULL)
        im = ax.pcolormesh(beta, b, Z, cmap=SEQ, vmin=0, vmax=1, shading="auto", rasterized=True)
        cs = ax.contour(beta, b, np.nan_to_num(Z, nan=-1), levels=[0.5, 0.75, 0.999],
                        colors="white", linewidths=0.8)
        ax.clabel(cs, fmt={0.5: "0.5", 0.75: "0.75", 0.999: "1"}, fontsize=6.5)
        ax.set_title(title, fontsize=8)
        ax.set_xlabel("blame $\\beta$")
        ax.grid(False)
    axes[0].set_ylabel("office rent $b$")
    axes[0].text(5.9, 0.04, "no government", ha="right", fontsize=7, color=INK2)
    fig.colorbar(im, ax=axes, fraction=0.025, pad=0.02, label="pivot's power $\\Pi_K$")
    save(fig, "phase")

    # line cut at b = 0.3 with solver checks
    fig, ax = plt.subplots(figsize=(3.5, 2.4))
    ib = int(np.argmin(np.abs(b - 0.3)))
    for key, col, lab in (("opposed", AQUA, "$c=0$"), ("niche", MAGENTA, "niche pivot")):
        row = d["panels"][key]["grid"][ib]
        y = np.array([g["Pi_K"] if g["forms"] else np.nan for g in row])
        ax.plot(beta, y, color=col)
        ok = np.flatnonzero(~np.isnan(y))
        ax.text(beta[ok[-1]] + 0.08, y[ok[-1]], lab, color=INK, fontsize=7.5, va="center")
    pts = {}
    for u in d["solver"]:
        if u["forms"]:
            k = u["_key"]
            pts.setdefault((k["c"], k["beta"]), []).append(u["Pi"][2])
    for (c, be), vals in pts.items():
        ax.plot(be, np.mean(vals), "o", ms=4.5, color=AQUA if c == 0 else MAGENTA,
                markeredgecolor="white", markeredgewidth=0.8)
    ax.set_xlim(0, 4.2)
    ax.set_ylim(0, 1.05)
    ax.set_xlabel("blame $\\beta$   (office rent $b=0.3$)")
    ax.set_ylabel("pivot's power $\\Pi_K$")
    save(fig, "phase-cut")


# --- patience -----------------------------------------------------------------------

def patience():
    d = load("patience")
    if d is None:
        return
    x = 1 - np.array(d["delta"])
    fig, ax = plt.subplots(figsize=(3.5, 2.4))
    for name, col in (("uniform", BLUE), ("seats", ORANGE)):
        c = d["curves"][f"b=0.3,beta=2.0,{name}"]
        ax.plot(x, c["loss"], color=col)
        lab = "uniform recognition" if name == "uniform" else "recognition $\\propto$ seats"
        ax.text(x[0] * 1.05, c["loss"][0], lab, fontsize=7.5, va="center", ha="right")
        pts = [(1 - u["delta"], u["loss"]) for u in d["solver"] if u["rho"] == name]
        ax.plot(*zip(*pts), "o", ms=4.5, color=col, markeredgecolor="white", markeredgewidth=0.8)
    lim = d["curves"]["b=0.3,beta=2.0,uniform"]["limit"]
    ax.axhline(lim, color=INK2, lw=0.9, ls=(0, (4, 3)))
    ax.text(x[-1], lim + 0.004, "patient limit", fontsize=7.5, color=INK2, ha="right", va="bottom")
    ax.set_xscale("log")
    ax.invert_xaxis()
    ax.set_xlabel("impatience $1-\\delta$")
    ax.set_ylabel("pivot's policy loss")
    save(fig, "patience")


# --- simplex --------------------------------------------------------------------------

def simplex():
    d = load("simplex")
    if d is None:
        return
    xs = d["xs"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.0, 2.4))
    hung = d["cells"]["hung|cordon=True"]["Pi"]
    a1.axhline(hung[2], color=INK2, lw=0.9, ls=(0, (4, 3)))
    a1.text(xs[-1], hung[2] + 0.015, "uniform recognition", fontsize=7.5, color=INK2, ha="right")
    for delta, col in (("0.8", YELLOW), ("0.95", ORANGE), ("0.995", BLUE)):
        y = [d["line"][f"{delta}|{x}"]["Pi"][2] for x in xs]
        a1.plot(xs, y, color=col, marker="o", ms=3.5)
        a1.text(xs[0] - 0.004, y[0], f"$\\delta={delta}$", fontsize=7.5, ha="right", va="center")
        a2.plot(xs, np.array(y) / np.array(xs), color=col, marker="o", ms=3.5)
    a2.plot(xs, hung[2] / np.array(xs), color=INK2, lw=0.9, ls=(0, (4, 3)))
    a1.set_xlim(-0.05, 0.34)
    a1.set_ylim(0, 1)
    a1.set_xlabel("third party's vote share $v_3$")
    a1.set_ylabel("its ex ante power $\\bar\\Pi_3$")
    a1.set_title("Power, recognition $\\propto$ seats")
    a2.set_yscale("log")
    a2.axhline(1, color=INK2, lw=0.6)
    a2.text(xs[-1], 1.08, "proportional", fontsize=7.5, color=INK2, ha="right")
    a2.set_xlabel("third party's vote share $v_3$")
    a2.set_ylabel("power per vote $\\bar\\Pi_3/v_3$")
    a2.set_title("Power per vote")
    save(fig, "power-per-vote")


# --- chambers ---------------------------------------------------------------------------

def chambers():
    d = load("chambers")
    if d is None:
        return
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.5), sharey=True)
    for ax, ch in zip(axes, ("NZ 2017", "NZ 1996")):
        c = d[f"{ch}|cordon=True|beta=1.0"]
        n = len(c["labels"])
        x = np.arange(n)
        w = 0.26
        ax.bar(x - w - 0.01, c["votes"], w, color=NULL, label="vote share")
        ax.bar(x, c["banzhaf"], w, color=YELLOW, label="Banzhaf index")
        ax.bar(x + w + 0.01, c["Pi"]["mean"], w, color=BLUE, label="power $\\bar\\Pi$",
               yerr=2 * np.array(c["Pi"]["se"]), error_kw={"lw": 0.8, "ecolor": INK2})
        ax.set_xticks(x, c["labels"], fontsize=7.5)
        ax.set_title(ch)
        ax.grid(axis="x", visible=False)
    axes[0].legend(fontsize=7.5, loc="upper right")
    axes[0].set_ylabel("share")
    save(fig, "chambers")

    rows = []
    for tag, c in d.items():
        ch, cordon, beta = tag.split("|")
        for i, lab in enumerate(c["labels"]):
            rows.append(" & ".join([
                ch if i == 0 else "", ("yes" if "True" in cordon else "no") if i == 0 else "",
                beta.split("=")[1] if i == 0 else "", lab, fmt(c["votes"][i], 3),
                fmt(c["banzhaf"][i]), fmt(c["Pi"]["mean"][i]), fmt(c["S"]["mean"][i]),
                fmt(c["in_gov"]["mean"][i]),
                fmt(c["Pi"]["mean"][i] / c["votes"][i], 1)]) + r" \\")
        rows.append(r"\addlinespace")
    (GEN / "chambers.tex").write_text(
        "\\begin{tabular}{@{}lllllrrrrr@{}}\n\\toprule\n"
        "Chamber & Cordon & $\\beta$ & Party & Votes & Banzhaf & $\\bar\\Pi$ & $\\bar S$ & "
        "$\\Pr[\\text{gov}]$ & $\\bar\\Pi/v$ \\\\\n\\midrule\n" + "\n".join(rows[:-1])
        + "\n\\bottomrule\n\\end{tabular}\n")
    print("wrote paper/generated/chambers.tex")


# --- thresholds ---------------------------------------------------------------------------

def thresholds():
    d = load("thresholds")
    if d is None:
        return
    taus = d["taus"]
    panels = [("hung", "Pr[hung parliament]"), ("wasted", "votes without seats"),
              ("zero_power", "votes with no power"), ("small_kappa", "power per vote, small parties"),
              ("regret", "welfare regret")]
    fig, axes = plt.subplots(1, 5, figsize=(7.4, 1.8))
    for ax, (key, title) in zip(axes, panels):
        m = np.array([d["rows"][str(t)][key]["mean"] for t in taus])
        se = np.array([d["rows"][str(t)][key]["se"] for t in taus])
        ax.fill_between(100 * np.array(taus), m - 2 * se, m + 2 * se, color=BLUE, alpha=0.18, lw=0)
        ax.plot(100 * np.array(taus), m, color=BLUE, marker="o", ms=3)
        ax.set_title(title, fontsize=7.5)
        ax.set_xlabel("threshold (%)")
        ax.set_ylim(bottom=0)
    fig.subplots_adjust(wspace=0.45)
    save(fig, "thresholds")


# --- voting -----------------------------------------------------------------------------------

def voting():
    d = load("voting")
    if d is None:
        return
    fig, axes = plt.subplots(1, 3, figsize=(7.4, 2.3))
    for ax, kind, title in zip(axes[:2], ("ally", "pivot"),
                               ("Small ally of bloc A", "Pivot between the blocs")):
        for tau, col in (("0.0", YELLOW), ("0.05", BLUE)):
            rows = [r for r in d["scenarios"][kind][f"tau={tau}"] if r["lead"] == 0.03]
            x = [100 * r["xK"] for r in rows]
            y = [r["gain_A_to_K"] for r in rows]
            ax.plot(x, y, color=col)
            i = int(np.argmax(np.abs(y)))
            ax.text(x[i], y[i], " no threshold" if tau == "0.0" else " 5% threshold",
                    fontsize=7.5, va="bottom")
        ax.axhline(0, color=INK2, lw=0.6)
        ax.set_title(title, fontsize=8.5)
        ax.set_xlabel("small party's intended share (%)")
    axes[0].set_ylabel("gain to an A supporter\nfrom voting for the small party")
    ax = axes[2]
    for tau, col in ((0.0, YELLOW), (0.05, BLUE)):
        rows = [r for r in d["scenarios"]["ally"]["equilibrium"] if r["tau"] == tau]
        ax.plot([100 * r["sincere_K"] for r in rows], [100 * r["vote_K"] for r in rows], color=col)
    ax.plot([1, 9], [1, 9], color=INK2, lw=0.6, ls=(0, (4, 3)))
    ax.text(8.9, 8.3, "sincere", fontsize=7.5, color=INK2, ha="right")
    ax.axhline(5, color=INK2, lw=0.5)
    ax.set_title("Equilibrium vote for the ally", fontsize=8.5)
    ax.set_xlabel("ally's sincere support (%)")
    ax.set_ylabel("ally's vote (%)")
    fig.subplots_adjust(wspace=0.42)
    save(fig, "voting")


if __name__ == "__main__":
    for f in (canonical, phase, patience, simplex, chambers, thresholds, voting):
        f()
