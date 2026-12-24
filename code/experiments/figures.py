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
    out = f"{x:.{nd}f}"
    return out[1:] if out.startswith("-") and float(out) == 0 else out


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
    from matplotlib.patches import Patch
    axes[-1].legend(handles=[Patch(color=INK2, label="power"),
                             Patch(color=INK2, alpha=0.3, label="luck")],
                    loc="upper right", fontsize=7, frameon=False, handlelength=1.2)
    save(fig, "power-luck")

    SHORT = {"cordoned triad, no blame": "Cordon, no blame",
             "cordoned triad, blame 2": "Cordon, blame $\\beta=2$",
             "triad, niche pivot (c=1/2, k=0.8)": "Niche pivot",
             "triad without cordon": "No cordon",
             "pivot with one suitor (K-B excluded)": "Pivot with one suitor",
             "majority party (55/30/15)": "Majority party"}
    rows = []
    for key in d:
        c = d[key]
        for i, lab in enumerate(c["labels"]):
            rows.append(" & ".join([
                SHORT[key] if i == 0 else "", lab, fmt(c["s"][i]), fmt(c["banzhaf"][i]),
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
        cs = ax.contour(beta, b, np.ma.masked_invalid(Z), levels=[0.75, 0.999],
                        colors="white", linewidths=0.8)
        ax.clabel(cs, fmt={0.75: "0.75", 0.999: "1"}, fontsize=6.5)
        ax.set_title(title, fontsize=8)
        ax.set_xlabel("blame $\\beta$")
        ax.grid(False)
    axes[0].set_ylabel("office rent $b$")
    axes[0].text(5.9, 0.04, "no government", ha="right", fontsize=7, color=INK2)
    fig.colorbar(im, ax=axes, fraction=0.025, pad=0.02, label="pivot's extraction power")
    save(fig, "phase")

    # line cut at b = 0.3 with solver checks
    fig, ax = plt.subplots(figsize=(3.5, 2.4))
    ib = int(np.argmin(np.abs(b - 0.3)))
    for key, col, lab, k in (("opposed", AQUA, "$c=0$", 0.0), ("niche", MAGENTA, "niche pivot", 0.8)):
        row = d["panels"][key]["grid"][ib]
        ext = np.array([g["Pi_K"] if g["forms"] else np.nan for g in row])
        full = np.array([k * g["f3"] + (1 - k) * (1 + g["f2"]) / 2 if g["forms"] else np.nan
                         for g in row])
        ax.plot(beta, full, color=col)
        ax.plot(beta, ext, color=col, ls=(0, (3, 2)), lw=1.2)
        ok = np.flatnonzero(~np.isnan(full) & (beta <= 3.3))
        ax.text(beta[ok[-1]] + 0.08, full[ok[-1]] + (0.045 if k else 0.0), lab, color=INK,
                fontsize=7.5, va="center")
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
        i = 2
        ax.text(x[i] * 0.8, c["loss"][i] + 0.004, lab, fontsize=7.5, va="bottom", ha="left")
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
    a1.text(xs[-1], hung[2] - 0.075, "uniform recognition", fontsize=7.5, color=INK2, ha="right")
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
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.6), sharey=True,
                             gridspec_kw={"width_ratios": [5, 6]})
    for ax, ch in zip(axes, ("NZ 2017", "NZ 1996")):
        c = d[f"{ch}|cordon=True|beta=1.0"]
        n = len(c["labels"])
        x = np.arange(n)
        w = 0.2
        ax.bar(x - 1.5 * w, c["votes"], w * 0.94, color=NULL, label="vote share")
        ax.bar(x - 0.5 * w, c["banzhaf"], w * 0.94, color=YELLOW, label="Banzhaf, seats only")
        ax.bar(x + 0.5 * w, c["banzhaf_feasible"], w * 0.94, color=ORANGE,
               label="Banzhaf, with cordons")
        ax.bar(x + 1.5 * w, c["Pi"]["mean"], w * 0.94, color=BLUE, label="power $\\bar\\Pi$",
               yerr=2 * np.array(c["Pi"]["se"]), error_kw={"lw": 0.8, "ecolor": INK2})
        ax.set_xticks(x, c["labels"], fontsize=7)
        ax.set_title(ch)
        ax.grid(axis="x", visible=False)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, fontsize=7.5, loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.1),
               frameon=False)
    axes[0].set_ylabel("share")
    save(fig, "chambers")

    head = ("\\begin{tabular}{@{}lllllrrrrrr@{}}\n\\toprule\n"
            "Chamber & Cordon & $\\beta$ & Party & Votes & Bz & Bz$^{c}$ & $\\bar\\Pi$ & $\\bar S$ & "
            "$\\Pr[\\text{gov}]$ & $\\bar\\Pi/v$ \\\\\n\\midrule\n")
    for name, pick in (("chambers", lambda ch: ch.startswith("NZ")),
                       ("chambers-stylised", lambda ch: not ch.startswith("NZ"))):
        rows = []
        for tag, c in d.items():
            ch, cordon, beta = tag.split("|")
            if not pick(ch):
                continue
            for i, lab in enumerate(c["labels"]):
                rows.append(" & ".join([
                    ch if i == 0 else "",
                    {"True": "all", "False": "none", "main": "main"}[cordon.split("=")[1]] if i == 0 else "",
                    beta.split("=")[1] if i == 0 else "", lab, fmt(c["votes"][i], 3),
                    fmt(c["banzhaf"][i]), fmt(c["banzhaf_feasible"][i]),
                    fmt(c["Pi"]["mean"][i]), fmt(c["S"]["mean"][i]),
                    fmt(c["in_gov"]["mean"][i]),
                    fmt(c["Pi"]["mean"][i] / c["votes"][i], 1)]) + r" \\")
            rows.append(r"\addlinespace")
        (GEN / f"{name}.tex").write_text(
            head + "\n".join(rows[:-1]) + "\n\\bottomrule\n\\end{tabular}\n")
    print("wrote paper/generated/chambers.tex")


# --- opposition ---------------------------------------------------------------------------

def opposition():
    d = load("opposition")
    if d is None:
        return
    qs = d["qs"]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.7), sharey=True)
    for ax, cordon, title in zip(axes, (True, False), ("Cordon between the two large parties",
                                                       "No cordon")):
        for idx, col, lab in ((2, AQUA, "third party"), (0, BLUE, "large parties (mean)")):
            if idx == 2:
                m = np.array([d["rows"][f"{q}|cordon={cordon}"]["Pi"]["mean"][2] for q in qs])
                se = np.array([d["rows"][f"{q}|cordon={cordon}"]["Pi"]["se"][2] for q in qs])
            else:
                m = np.array([np.mean(d["rows"][f"{q}|cordon={cordon}"]["Pi"]["mean"][:2]) for q in qs])
                se = np.array([np.mean(d["rows"][f"{q}|cordon={cordon}"]["Pi"]["se"][:2]) for q in qs])
            ax.fill_between(qs, m - 2 * se, m + 2 * se, color=col, alpha=0.18, lw=0)
            ax.plot(qs, m, color=col, marker="o", ms=3, label=lab)
        ax.set_title(title)
        ax.set_ylim(0, 1)
    fig.supxlabel("probability that the two large parties oppose each other on an issue",
                  fontsize=8.5, color=INK2, y=-0.04)
    axes[0].set_ylabel("ex ante power $\\bar\\Pi$")
    axes[0].legend(fontsize=7.5, loc="center right")
    save(fig, "opposition")


# --- a leaning pivot ----------------------------------------------------------------------

def lean_limit(n_near, J, b, beta, Q=0.5):
    """Patient-limit power of the third party from the partner-choice proposition, uniform
    recognition and salience: the mean over issues of the responsiveness derived in the
    paper's appendix. ``None`` where the proposition's formulas do not apply."""
    def e(n):                                   # share of the disputed issues the pivot wins
        d = (J - n) / J                         # disagreement with the near bloc
        if d <= 0:
            return None
        nu = (2 * n - J) / J
        l_out = (1 + b - (1 + beta) * nu) / (2 + beta)
        l_bil = (b + Q - 0.5 * (2 * b + 2 * Q - (1 + beta) * d)) / (1 + beta)
        return min(1.0, max(l_out, l_bil, 0.0) / d)
    if 2 * n_near == J:
        return (1 + e(n_near)) / 2
    # reversing an agreed position leaves n_near - 1 agreed; a disputed one, the game as is
    agreed = (1 + e(n_near - 1)) / 2 if 2 * (n_near - 1) == J else e(n_near - 1)
    disputed = e(n_near) if n_near < J else 0.0
    return (n_near * agreed + (J - n_near) * disputed) / J


def lean():
    d = load("lean")
    if d is None:
        return
    J, ns = d["J"], d["ns"]
    x = np.array(ns) / J

    def series(variant, field, idx):
        m = np.array([d["rows"][f"{variant}|{n}"][field]["mean"][idx] for n in ns])
        se = np.array([d["rows"][f"{variant}|{n}"][field]["se"][idx] for n in ns])
        return m, se

    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.8), sharey=True)
    ax = axes[0]
    for variant, ls, lab in (("even|cordon=True|delta=0.95", "-", "power, $\\delta=0.95$"),
                             ("even|cordon=True|delta=0.99", "--", "power, $\\delta=0.99$")):
        m, se = series(variant, "Pi", 2)
        ax.fill_between(x, m - 2 * se, m + 2 * se, color=AQUA, alpha=0.15, lw=0)
        ax.plot(x, m, color=AQUA, ls=ls, marker="o", ms=3, label=lab)
    ax.plot(x, [lean_limit(n, J, d["b"], d["beta"]) for n in ns], color=INK, ls=":", lw=1.2,
            marker="x", ms=4, label="power, patient limit (formula)")
    m, _ = series("even|cordon=True|delta=0.99", "S", 2)
    ax.plot(x, m, color=INK2, lw=1.0, label="success, $\\delta=0.99$")
    ax.set_title("The third party, even saliences")
    ax.legend(fontsize=7, loc="lower left")
    ax = axes[1]
    for idx, col, lab in ((2, AQUA, "third party"), (0, BLUE, "near bloc"), (1, ORANGE, "far bloc")):
        m, se = series("random|cordon=True|delta=0.95", "Pi", idx)
        ax.fill_between(x, m - 2 * se, m + 2 * se, color=col, alpha=0.15, lw=0)
        ax.plot(x, m, color=col, marker="o", ms=3, label=lab)
    ax.set_title("All three parties, random saliences")
    ax.legend(fontsize=7, loc="center left")
    for ax in axes:
        ax.set_ylim(0, 1)
    fig.supxlabel("share of issues on which the third party agrees with the near bloc",
                  fontsize=8.5, color=INK2, y=-0.04)
    axes[0].set_ylabel("power $\\bar\\Pi$")
    save(fig, "lean")


# --- a centre of several parties ----------------------------------------------------------

def centre_needs(sA, sB, n):
    w = (1 - sA - sB) / n
    return [next(k for k in range(1, n + 1) if s + k * w > 0.5 + 1e-12) for s in (sA, sB)]


def centre():
    d = load("centre")
    if d is None:
        return
    ncs = d["ncs"]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9), sharey=True)
    for ax, (design, title) in zip(axes, (("symmetric", "Blocs of 45 and 45 seats"),
                                          ("asymmetric", "Blocs of 46 and 44 seats"))):
        rows = [d["rows"][f"{design}|{n}"] for n in ncs]
        for lab, col, get in (
                ("a centre party (mean)", AQUA, lambda v: float(np.mean(v[2:]))),
                ("larger bloc" if design == "asymmetric" else "a bloc (mean)", BLUE,
                 (lambda v: v[0]) if design == "asymmetric" else (lambda v: float(np.mean(v[:2])))),
                ("smaller bloc", ORANGE, (lambda v: v[1]) if design == "asymmetric" else None)):
            if get is None:
                continue
            m = np.array([get(r["Pi"]["mean"]) for r in rows])
            se = np.array([get(r["Pi"]["se"]) for r in rows])
            ax.fill_between(ncs, m - 2 * se, m + 2 * se, color=col, alpha=0.15, lw=0)
            ax.plot(ncs, m, color=col, marker="o", ms=3, label=lab)
        sA, sB = d["designs"][design]
        labels = []
        for n in ncs:
            a, b = centre_needs(sA, sB, n)
            labels.append(f"{n}\n{a}" if a == b else f"{n}\n{a} / {b}")
        ax.set_xticks(ncs, labels)
        ax.set_title(title)
        ax.set_ylim(0, 1)
        ax.legend(fontsize=7, loc="upper right")
    fig.supxlabel("number of centre parties sharing ten seats; below it, how many of them "
                  "a bloc needs (larger / smaller bloc)", fontsize=8.5, color=INK2, y=-0.1)
    axes[0].set_ylabel("ex ante power $\\bar\\Pi$")
    save(fig, "centre")


# --- the cells of a three-party parliament (a diagram; no results file) ---------------------

def cells(name="cells", names=("$A$", "$B$", "$K$"),
          points=(((.49, .49, .02), "49/49/2", 0.36), ((.46, .44, .10), "46/44/10", 0.64)),
          png=False):
    h = np.sqrt(3) / 2
    xy = lambda a, b, k: (b + k / 2, k * h)             # shares of A, B, K
    A, B, K = xy(1, 0, 0), xy(0, 1, 0), xy(0, 0, 1)
    ab, ak, bk = xy(.5, .5, 0), xy(.5, 0, .5), xy(0, .5, .5)
    fig, ax = plt.subplots(figsize=(4.3, 3.6))
    for pts, col in (((A, ab, ak), BLUE), ((B, ab, bk), ORANGE), ((K, ak, bk), AQUA)):
        ax.add_patch(plt.Polygon(pts, facecolor=col, alpha=0.22, edgecolor="none"))
    ax.add_patch(plt.Polygon((ab, ak, bk), facecolor=NULL, alpha=0.55, edgecolor="none"))
    for u, v in ((ab, ak), (ab, bk), (ak, bk)):
        ax.plot(*zip(u, v), color="white", lw=2)
    ax.add_patch(plt.Polygon((A, B, K), fill=False, edgecolor=INK2, lw=0.8))
    for (x, y), n in ((xy(.72, .14, .14), names[0]), (xy(.14, .72, .14), names[1]),
                      (xy(.14, .14, .72), names[2])):
        ax.text(x, y, f"{n} has\na majority", ha="center", va="center", fontsize=7.5, color=INK)
    ax.text(*xy(1 / 3, 1 / 3, 1 / 3), "hung:\nany two\nhave a majority", ha="center",
            va="center", fontsize=7.5, color=INK)
    for (a, b, k), lab, tx in points:
        x, y = xy(a, b, k)
        ax.plot([x], [y], "o", ms=4.5, color=INK, mec="white", mew=0.8)
        ax.annotate(lab, (x, y), (tx, -0.075), fontsize=7.5, color=INK, va="center", ha="center",
                    arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6))
    for (x, y), n, ha, va in ((A, names[0], "left", "top"), (B, names[1], "right", "top"),
                              (K, names[2], "center", "bottom")):
        ax.text(x, y + (-0.03 if va == "top" else 0.02), f"all seats to {n}", ha=ha, va=va,
                fontsize=7.5, color=INK2)
    ax.set_xlim(-0.03, 1.03); ax.set_ylim(-0.1, h + 0.07)
    ax.set_aspect("equal"); ax.axis("off")
    if png:
        fig.savefig(FIG / f"{name}.png", dpi=220)
    save(fig, name)


def blog_cells():
    """The 2026 New Zealand parliament as three groups, for the blog post (not in the paper)."""
    cells(name="blog-cells-2026", names=("the right", "the left", "Opportunity"),
          points=(((65 / 130, 58 / 130, 7 / 130), "2026: 65 / 58 / 7 seats", 0.5),), png=True)


# --- the indifference condition (a diagram of the closed form; no results file) -------------

def indifference(b=0.3):
    l = np.linspace(0, 0.5, 2)
    fig, ax = plt.subplots(figsize=(4.2, 2.7))
    ax.plot(l, -(1 - l), color=ORANGE, label="rival governs on the same terms")
    for beta, ls in ((0, ":"), (1, "-"), (3, "--")):
        ax.plot(l, b - (1 + beta) * l, color=BLUE, ls=ls, label=f"governs, blame $\\beta={beta}$")
        x = min(0.5, (1 + b) / (2 + beta))
        if x < 0.5:
            ax.plot([x], [-(1 - x)], "o", ms=5, color=INK, mec="white", mew=0.8, zorder=5)
            ax.annotate(f"$\\ell^*={x:.2f}$", (x, -(1 - x)), (x - 0.012, -(1 - x) - 0.15),
                        fontsize=7.5, color=INK, ha="right")
    ax.set_xlim(0, 0.5); ax.set_ylim(-1.75, 0.4)
    ax.set_xlabel("concession $\\ell$ (the pivot's whole platform at $0.5$)")
    ax.set_ylabel("a bloc's payoff")
    ax.legend(fontsize=7, loc="lower left")
    save(fig, "indifference")


# --- thresholds ---------------------------------------------------------------------------

def thresholds():
    d = load("thresholds")
    if d is None:
        return
    taus = d["taus"]
    panels = [("hung", "Pr[hung parliament]"), ("wasted", "votes without seats"),
              ("zero_power", "votes with no power"), ("small_kappa", "power per vote, small parties"),
              ("total_power", "total power"), ("regret", "welfare regret")]
    fig, axes = plt.subplots(2, 3, figsize=(7.2, 3.9))
    for ax, (key, title) in zip(axes.flat, panels):
        m = np.array([d["rows"][str(t)][key]["mean"] for t in taus])
        se = np.array([d["rows"][str(t)][key]["se"] for t in taus])
        ax.fill_between(100 * np.array(taus), m - 2 * se, m + 2 * se, color=BLUE, alpha=0.18, lw=0)
        ax.plot(100 * np.array(taus), m, color=BLUE, marker="o", ms=3)
        ax.set_title(title, fontsize=8.5)
        ax.set_ylim(bottom=0)
    for ax in axes[1]:
        ax.set_xlabel("threshold (%)")
    fig.subplots_adjust(wspace=0.32, hspace=0.42)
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
            rows = [r for r in d["scenarios"][kind][f"tau={tau}"] if r["lead"] == 0.02]
            x = [100 * r["xK"] for r in rows]
            y = [r["gain_A_to_K"] for r in rows]
            ax.plot(x, y, color=col, label="no threshold" if tau == "0.0" else "5% threshold")
        ax.axhline(0, color=INK2, lw=0.6)
        ax.set_title(title, fontsize=8.5)
        ax.set_xlabel("small party's intended share (%)")
    axes[1].legend(fontsize=7.5, loc="lower right")
    axes[0].set_ylabel("gain to an A supporter\nfrom voting for the small party")
    ax = axes[2]
    for tau, col in ((0.0, YELLOW), (0.05, BLUE)):
        rows = [r for r in d["scenarios"]["ally"]["equilibrium"] if r["tau"] == tau]
        ax.plot([100 * r["sincere_K"] for r in rows], [100 * r["vote_K_high"] for r in rows],
                color=col)
    ax.plot([1, 9], [1, 9], color=INK2, lw=0.6, ls=(0, (4, 3)))
    ax.text(8.9, 8.3, "sincere", fontsize=7.5, color=INK2, ha="right")
    ax.axhline(5, color=INK2, lw=0.5)
    ax.set_title("Equilibrium vote for the ally", fontsize=8.5)
    ax.set_xlabel("ally's sincere support (%)")
    ax.set_ylabel("ally's vote (%)")
    fig.subplots_adjust(wspace=0.42)
    save(fig, "voting")


# --- numbers quoted in the text ---------------------------------------------------------------

def numbers():
    """Every number the prose quotes, as a LaTeX macro read from a results file."""
    out, eps = [], []
    tally = {"n_units": 0, "n_used": 0, "n_unconverged": 0, "n_deadlock": 0, "n_solves": 0,
             "n_cf_deadlock": 0}

    def count(c):
        for k in tally:
            tally[k] += c.get(k, 0)
        eps.append(c.get("max_eps", 0.0))

    def M(name, value, nd=2):
        out.append(f"\\newcommand{{\\num{name}}}{{{value:.{nd}f}}}")

    d = load("provenance")
    if d is not None:
        src = {(v["commit"], str(v["uncommitted_files"])) for v in d.values()}
        clean = all(u == "0" for _, u in src)
        label = " and ".join(sorted({c for c, _ in src})) if clean else "an uncommitted tree"
        out.append(f"\\newcommand{{\\numCommit}}{{{label}}}")

    d = load("canonical")
    if d is not None:
        nb, bl = d["cordoned triad, no blame"], d["cordoned triad, blame 2"]
        su, ni = d["pivot with one suitor (K-B excluded)"], d["triad, niche pivot (c=1/2, k=0.8)"]
        M("CanonSA", nb["bargaining"]["S"][0]); M("CanonPiA", nb["bargaining"]["Pi"][0])
        M("CanonPiK", nb["bargaining"]["Pi"][2])
        M("CanonPiKblame", bl["bargaining"]["Pi"][2]); M("CanonPiAblame", bl["bargaining"]["Pi"][0])
        M("CanonPiKsuitor", su["bargaining"]["Pi"][2]); M("CanonPiAsuitor", su["bargaining"]["Pi"][0])
        M("CanonPiKniche", ni["bargaining"]["Pi"][2]); M("CanonPiKnicheFloor", ni["floor_voting"]["Pi"][2])
        M("CanonRegretNiche", ni["regret_bargaining"]); M("CanonRegretNicheFloor", ni["regret_floor"])
        eps += [c["eps"] for c in d.values()]
    d = load("simplex")
    if d is not None:
        for tag, name in (("hung|cordon=True", "CellCordon"), ("hung|cordon=False", "CellOpen")):
            pi = d["cells"][tag]["Pi"]
            for lab, x in zip("ABK", pi):
                M(name + lab, x)
            M(name + "Total", sum(pi))
            for lab, x in zip("ABK", d["cells"][tag]["se"]):
                M(name + lab + "se", x)
        out.append(f"\\newcommand{{\\numCellN}}{{{d['cells']['hung|cordon=True']['n']}}}")
        for delta, name in (("0.8", "Low"), ("0.95", "Mid"), ("0.995", "High")):
            xs = d["xs"]
            M(f"Line{name}Small", d["line"][f"{delta}|{xs[0]}"]["Pi"][2])
            M(f"Line{name}Large", d["line"][f"{delta}|{xs[-1]}"]["Pi"][2])
            M(f"Line{name}Kappa", d["line"][f"{delta}|{xs[0]}"]["Pi"][2] / xs[0], 0)
        count(d)
    WORDS = ["Zero", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
             "Ten", "Eleven", "Twelve"]
    d = load("lean")
    if d is not None:
        for variant, name in (("even|cordon=True|delta=0.95", "EvenMid"),
                              ("even|cordon=True|delta=0.99", "EvenHigh"),
                              ("random|cordon=True|delta=0.95", "Rand"),
                              ("random|cordon=False|delta=0.95", "RandOpen")):
            for n in d["ns"]:
                r = d["rows"][f"{variant}|{n}"]
                w = WORDS[n]
                M(f"Lean{name}{w}K", r["Pi"]["mean"][2]); M(f"Lean{name}{w}KS", r["S"]["mean"][2])
                M(f"Lean{name}{w}Near", r["Pi"]["mean"][0]); M(f"Lean{name}{w}Far", r["Pi"]["mean"][1])
                M(f"Lean{name}{w}GovFar", r["in_gov"]["mean"][1])
        for n in d["ns"]:
            M(f"LeanLimit{WORDS[n]}", lean_limit(n, d["J"], d["b"], d["beta"]))
        count(d)
    d = load("centre")
    if d is not None:
        for design, name in (("symmetric", "Sym"), ("asymmetric", "Asym")):
            for n in d["ncs"]:
                r = d["rows"][f"{design}|{n}"]
                w = WORDS[n]
                M(f"Centre{name}{w}K", float(np.mean(r["Pi"]["mean"][2:])))
                M(f"Centre{name}{w}Sum", float(np.sum(r["Pi"]["mean"][2:])))
                M(f"Centre{name}{w}A", r["Pi"]["mean"][0]); M(f"Centre{name}{w}B", r["Pi"]["mean"][1])
                M(f"Centre{name}{w}GovA", r["in_gov"]["mean"][0])
                M(f"Centre{name}{w}BzK", float(np.mean(r["banzhaf_feasible"]["mean"][2:])))
        out.append(f"\\newcommand{{\\numCentreN}}{{{d['rows']['symmetric|1']['n']}}}")
        out.append(f"\\newcommand{{\\numCentreUsed}}{{{d['n_used']}}}")
        out.append(f"\\newcommand{{\\numCentreUnits}}{{{d['n_units']}}}")
        out.append(f"\\newcommand{{\\numCentreMinN}}{{{min(r['n'] for r in d['rows'].values())}}}")
        count(d)
    d = load("opposition")
    if d is not None:
        for q, name in (("0.0", "Indep"), ("0.5", "Half"), ("1.0", "Opposed")):
            for cordon, cn in ((True, "Cordon"), (False, "Open")):
                r = d["rows"][f"{q}|cordon={cordon}"]
                M(f"Opp{name}{cn}K", r["Pi"]["mean"][2])
                M(f"Opp{name}{cn}A", (r["Pi"]["mean"][0] + r["Pi"]["mean"][1]) / 2)
                M(f"Opp{name}{cn}NoK", 1.0 - r["in_gov"]["mean"][2])
        count(d)
    d = load("voting")
    if d is not None:
        ally = d["scenarios"]["ally"]
        M("VoteSigma", d["sigma"]); M("VoteTol", d["tol"], 0)
        M("VotePeak", max(r["gain_A_to_K"] for r in ally["tau=0.05"]), 1)
        eq = [r for r in ally["equilibrium"] if r["tau"] == 0.05]
        coord = [r for r in eq if r["vote_K_high"] > r["sincere_K"] + 0.002]
        uniq = [r for r in eq if r["vote_K_low"] > r["sincere_K"] + 0.002]
        M("VoteCoordLo", 100 * min(r["sincere_K"] for r in coord), 1)
        M("VoteUniqueLo", 100 * min(r["sincere_K"] for r in uniq), 1)
        M("VoteTarget", 100 * max(r["vote_K_high"] for r in coord), 1)
        eps += [sc["eps"] for sc in d["scenarios"].values()]
    d = load("chambers")
    if d is not None:
        for ch, name in (("NZ 2017", "NZseventeen"), ("NZ 1996", "NZninetysix"),
                         ("46/44/10", "Whole"), ("46/44/5/5", "Split"), ("49/49/2", "Triad")):
            for cordon, cn in ((True, ""), (False, "Open"), ("main", "Main")):
                if f"{ch}|cordon={cordon}|beta=1.0" not in d:
                    continue
                c = d[f"{ch}|cordon={cordon}|beta=1.0"]
                for i, lab in enumerate(c["labels"]):
                    key = name + cn + "".join(w for w in lab.replace("1", "one").replace("2", "two").split())
                    M(key + "Pi", c["Pi"]["mean"][i])
                    M(key + "Kappa", c["Pi"]["mean"][i] / c["votes"][i], 1)
                    M(key + "Gov", c["in_gov"]["mean"][i])
                    M(key + "Floor", c["Pi_floor"]["mean"][i])
                    M(key + "Banz", c["banzhaf"][i])
                    M(key + "BanzF", c["banzhaf_feasible"][i])
                M(name + cn + "Total", sum(c["Pi"]["mean"]))
                M(name + cn + "Regret", c["regret"]["mean"], 3)
                M(name + cn + "RegretFloor", c["regret_floor"]["mean"], 3)
                M(name + cn + "RegretRD", c["regret_rd"]["mean"], 3)
                M(name + cn + "RegretMinorityShare",
                  100 * c["regret_minority"]["mean"] / c["regret"]["mean"], 0)
                M(name + cn + "MarginMinorityShare", 100 * c["margin_minority"]["mean"], 0)
        out.append(f"\\newcommand{{\\numChamberN}}{{{next(iter(d.values()))['n']}}}")
        for c in d.values():
            count(c)
    d = load("thresholds")
    if d is not None:
        for tau, name in (("0.0", "Zero"), ("0.05", "Five"), ("0.1", "Ten")):
            r = d["rows"][tau]
            M(f"Thr{name}Hung", r["hung"]["mean"]); M(f"Thr{name}Wasted", 100 * r["wasted"]["mean"], 1)
            M(f"Thr{name}ZeroPower", 100 * r["zero_power"]["mean"], 1)
            M(f"Thr{name}SmallKappa", r["small_kappa"]["mean"], 1)
            M(f"Thr{name}KappaMax", r["kappa_max"]["mean"], 1)
            M(f"Thr{name}PD", r["PD"]["mean"]); M(f"Thr{name}Regret", r["regret"]["mean"], 3)
            M(f"Thr{name}Total", r["total_power"]["mean"])
        out.append(f"\\newcommand{{\\numThrN}}{{{d['n_electorates']}}}")
        count(d)
    for k, name in (("n_units", "Units"), ("n_used", "UnitsUsed"), ("n_unconverged", "UnitsUnconverged"),
                    ("n_deadlock", "UnitsDeadlock"), ("n_solves", "Solves"),
                    ("n_cf_deadlock", "CfDeadlock")):
        out.append(f"\\newcommand{{\\num{name}}}{{{tally[k]:,}}}".replace(",", "{,}"))
    mx = max(eps) if eps else 0.0
    mant, expo = f"{mx:.1e}".split("e")
    out.append(f"\\newcommand{{\\numMaxEps}}{{{mant}\\times10^{{{int(expo)}}}}}")
    GEN.mkdir(parents=True, exist_ok=True)
    (GEN / "numbers.tex").write_text("% generated by code/experiments/figures.py; do not edit\n"
                                     + "\n".join(out) + "\n")
    print("wrote paper/generated/numbers.tex")


if __name__ == "__main__":
    for f in (cells, indifference, canonical, phase, patience, simplex, opposition, lean, centre, chambers, thresholds, voting,
              numbers):
        f()
