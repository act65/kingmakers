"""Experiments for the paper. Each writes one JSON file under ``results/``.

    uv run python code/experiments/run.py NAME [--workers N]

Units of work (one preference profile, one grid cell) are cached under
``results/cache/NAME/`` as they finish, so a preempted run resumes where it stopped.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code"))

from kingmaker import triad                                   # noqa: E402
from kingmaker.bargain import Game, loss, solve               # noqa: E402
from kingmaker.games import banzhaf, banzhaf_feasible, shapley_shubik, simple_game  # noqa: E402
from kingmaker.power import (floor_voting, power, random_dictator, regret,  # noqa: E402
                             social_optimum)

RESULTS = ROOT / "results"


# --- plumbing -----------------------------------------------------------------

EPS_OK = 1e-3      # solves with larger exploitability are counted and left out of averages


def _cached(name: str, key: dict, fn):
    d = RESULTS / "cache" / name
    d.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha1(json.dumps(key, sort_keys=True).encode()).hexdigest()[:16]
    f = d / f"{h}.json"
    if f.exists():
        return json.loads(f.read_text())
    out = fn(**key)
    out["_key"] = key
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(out))
    tmp.replace(f)
    return out


def _run_unit(args):
    name, fn_name, key = args
    return _cached(name, key, globals()[fn_name])


def _map(name: str, fn_name: str, keys, workers: int):
    out = []
    t0 = time.time()
    if workers <= 1:
        for i, k in enumerate(keys):
            out.append(_run_unit((name, fn_name, k)))
        return out
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_run_unit, (name, fn_name, k)) for k in keys]
        for i, f in enumerate(as_completed(futs)):
            out.append(f.result())
            if (i + 1) % max(1, len(keys) // 20) == 0:
                print(f"[{name}] {i + 1}/{len(keys)}  {time.time() - t0:.0f}s", flush=True)
    return out


def _source() -> dict:
    """The commit this tree was synced from, as vm-run records it; 'unknown' elsewhere."""
    f = ROOT / ".vm-run-source"
    if not f.exists():
        return {"commit": "unknown", "uncommitted_files": "unknown"}
    kv = dict(t.split("=", 1) for t in f.read_text().split() if "=" in t)
    return {k: kv.get(k, "unknown") for k in ("branch", "commit", "uncommitted_files")}


def _stamp(name: str) -> None:
    """Record, per experiment, the commit that produced results/NAME.json."""
    f = RESULTS / "provenance.json"
    d = json.loads(f.read_text()) if f.exists() else {}
    d[name] = {**_source(), "written": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    f.write_text(json.dumps(d, indent=1, sort_keys=True))


def _save(name: str, payload) -> None:
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"{name}.json").write_text(json.dumps(payload, indent=1))
    _stamp(name)
    print(f"wrote results/{name}.json")


def _audit(sol, rep) -> dict:
    """Convergence record of one unit: the baseline solve and its counterfactual solves."""
    return {"eps": float(sol.eps), "deadlock": bool(sol.deadlock), "cf_n": int(rep.cf_n),
            "cf_max_eps": float(rep.cf_max_eps), "cf_deadlock": int(rep.cf_deadlock)}


def _ok(u: dict) -> bool:
    """A unit is used if a government forms and every solve behind it converged."""
    return (not u["deadlock"]) and u["eps"] <= EPS_OK and u.get("cf_max_eps", 0.0) <= EPS_OK


def _counts(us) -> dict:
    us = list(us)
    return {"n_units": len(us), "n_used": int(sum(_ok(u) for u in us)),
            "n_deadlock": int(sum(u["deadlock"] for u in us)),
            "n_unconverged": int(sum((u["eps"] > EPS_OK or u.get("cf_max_eps", 0.0) > EPS_OK)
                                     and not u["deadlock"] for u in us)),
            "n_solves": int(sum(1 + u.get("cf_n", 0) for u in us)),
            "n_cf_deadlock": int(sum(u.get("cf_deadlock", 0) for u in us if _ok(u))),
            "max_eps": float(max([max(u["eps"], u.get("cf_max_eps", 0.0)) for u in us if _ok(u)]
                                 or [0.0]))}


def _lst(x):
    return np.asarray(x, float).round(6).tolist()


def _report(g: Game, mechanism=None) -> dict:
    rep = power(g, mechanism)
    return {"Pi": _lst(rep.Pi), "S": _lst(rep.S), "Luck": _lst(rep.Luck), "y": _lst(rep.y)}


def random_profile(m: int, J: int, seed: int, alpha: float = 1.0):
    """Platforms i.i.d. fair coins, saliences Dirichlet(alpha)."""
    rng = np.random.default_rng(seed)
    z = rng.integers(0, 2, size=(m, J)).astype(float)
    lam = rng.dirichlet(np.full(J, alpha), size=m)
    return z, lam


# --- E1: canonical cases --------------------------------------------------------

def canonical(workers: int = 1) -> None:
    """Every measure on the cases a definition of power must get right."""
    J = 12
    cases = {}
    common = dict(J=J, jitter=0.3, seed=7, delta=0.99, b=0.3)
    cases["cordoned triad, no blame"] = triad.make(beta=0.0, **common)
    cases["cordoned triad, blame 2"] = triad.make(beta=2.0, **common)
    cases["triad, niche pivot (c=1/2, k=0.8)"] = triad.make(beta=1.0, c=0.5, k=0.8, **common)
    cases["triad without cordon"] = triad.make(beta=2.0, cordon=False, **common)
    g = cases["cordoned triad, blame 2"]
    # the rival bloc removed as an option: K may deal with A only
    cases["pivot with one suitor (K-B excluded)"] = Game(
        z=g.z, lam=g.lam, s=g.s, b=g.b, beta=g.beta, delta=g.delta,
        cordon=((0, 1), (1, 2)), labels=g.labels)
    cases["majority party (55/30/15)"] = Game(
        z=g.z, lam=g.lam, s=np.array([0.55, 0.30, 0.15]), b=g.b, beta=1.0,
        delta=g.delta, labels=g.labels)
    out = {}
    for name, game in cases.items():
        G = simple_game(game.s)
        sol = solve(game)
        out[name] = {
            "s": _lst(game.s), "labels": list(game.labels),
            "banzhaf": _lst(banzhaf(G, game.m)), "shapley": _lst(shapley_shubik(G, game.m)),
            "banzhaf_feasible": _lst(banzhaf_feasible(G, game.m, game.cordon)),
            "bargaining": _report(game),
            "floor_voting": _report(game, floor_voting),
            "random_dictator": _report(game, random_dictator),
            "in_gov": _lst(sol.in_gov), "eps": sol.eps, "deadlock": bool(sol.deadlock),
            "regret_bargaining": regret(game, sol.y_mean),
            "regret_floor": regret(game, floor_voting(game)),
        }
        print(name, out[name]["bargaining"]["Pi"], "eps", sol.eps)
    _save("canonical", out)


# --- E2: phase diagram ----------------------------------------------------------

def _phase_point(b: float, beta: float, c: float, k: float, Q_K: float = 0.5) -> dict:
    """The patient limit: concession, the pivot's shares of each block, its power."""
    ell = triad.limit_concession(b, beta, c, k)
    # a government forms iff the pivot's deal beats the status quo for the pivot
    if b - (1 + beta) * triad.frontier(ell, c, k) < -Q_K - 1e-12:
        return {"forms": False}
    t = (1 - c) / 2
    if c > 0 and k / c >= (1 - k) / (1 - c):
        f3 = min(1.0, ell / c); f2 = max(0.0, ell - c) / t
    elif c > 0:
        f2 = min(1.0, ell / t); f3 = max(0.0, ell - t) / c
    else:
        f2, f3 = min(1.0, ell / t), 0.0
    return {"forms": True, "ell": ell, "f2": f2, "f3": f3,
            "Pi_K": k * f3 + (1 - k) * f2 if c > 0 else f2,
            "pivot_loss": triad.frontier(ell, c, k)}


def _phase_solver_point(b: float, beta: float, c: float, k: float, delta: float, J: int,
                        seed: int) -> dict:
    g = triad.make(J=J, c=c, k=k if c > 0 else None, b=b, beta=beta, delta=delta,
                   jitter=0.05, seed=seed)
    sol = solve(g)
    if sol.deadlock:
        return {"forms": False}
    rep = power(g)
    return {"forms": True, "Pi": _lst(rep.Pi), "S": _lst(rep.S), "eps": sol.eps,
            "in_gov": _lst(sol.in_gov), "regret": regret(g, sol.y_mean)}


def phase(workers: int = 1) -> None:
    """Pivot power over (office rent, blame): closed form, with solver spot checks."""
    bs = np.linspace(0.0, 1.0, 81)
    betas = np.linspace(0.0, 6.0, 121)
    out = {"b": _lst(bs), "beta": _lst(betas), "panels": {}}
    for label, (c, k) in {"opposed": (0.0, 0.0), "niche": (0.2, 0.8),
                          "centrist": (0.2, 0.1)}.items():
        grid = [[_phase_point(float(b), float(be), c, k) for be in betas] for b in bs]
        out["panels"][label] = {"c": c, "k": k, "grid": grid}
    # solver spot checks along b = 0.3, finite patience, generic saliences
    keys = [dict(b=0.3, beta=float(be), c=c, k=k, delta=0.995, J=20, seed=s)
            for (c, k) in [(0.0, 0.0), (0.2, 0.8)]
            for be in (0.0, 0.5, 1.0, 1.5, 2.0, 2.2)
            for s in range(4)]
    out["solver"] = _map("phase", "_phase_solver_point", keys, workers)
    _save("phase", out)


# --- E3: patience and recognition ------------------------------------------------

def patience(workers: int = 1) -> None:
    """The pivot's loss against delta, for uniform and seat-proportional recognition."""
    deltas = 1 - np.logspace(-0.7, -4, 40)
    out = {"delta": _lst(deltas), "curves": {}, "solver": []}
    for b, beta in [(0.3, 1.0), (0.3, 2.0), (0.3, 0.0)]:
        for name, rK in [("uniform", 1 / 3), ("seats", 0.02)]:
            ys = [triad.solve_symmetric(b, beta, float(d), rho_K=rK).pivot_loss(0, 0, rK)
                  for d in deltas]
            out["curves"][f"b={b},beta={beta},{name}"] = {
                "loss": _lst(ys), "limit": 0.5 - triad.limit_concession(b, beta)}
    for rho in ("uniform", "seats"):
        for d in (0.8, 0.9, 0.97, 0.99, 0.997, 0.999):
            sol = solve(triad.make(J=40, b=0.3, beta=2.0, delta=d, rho=rho))
            out["solver"].append({"rho": rho, "delta": d, "loss": float(sol.exp_loss[2]),
                                  "eps": sol.eps})
    _save("patience", out)


# --- E5: ex ante power in real seat distributions --------------------------------

CHAMBERS = {
    # seats; cordon pairs by index. Sources: official results (see paper appendix).
    "NZ 2017": dict(labels=["National", "Labour", "NZ First", "Green", "ACT"],
                    seats=[56, 46, 9, 8, 1], votes=[44.45, 36.89, 7.20, 6.27, 0.50],
                    cordon=[(0, 1), (0, 3)], main=[(0, 1)]),
    "NZ 1996": dict(labels=["National", "Labour", "NZ First", "Alliance", "ACT", "United"],
                    seats=[44, 37, 17, 13, 8, 1], votes=[33.84, 28.19, 13.35, 10.10, 6.10, 0.88],
                    cordon=[(0, 1), (0, 3), (1, 4)], main=[(0, 1)]),
    "49/49/2": dict(labels=["A", "B", "K"], seats=[49, 49, 2], votes=[49, 49, 2],
                    cordon=[(0, 1)]),
    "46/44/10": dict(labels=["A", "B", "K"], seats=[46, 44, 10], votes=[46, 44, 10],
                     cordon=[(0, 1)]),
    "46/44/5/5": dict(labels=["A", "B", "K1", "K2"], seats=[46, 44, 5, 5],
                      votes=[46, 44, 5, 5], cordon=[(0, 1)]),
}


def _cordon_of(ch: dict, cordon) -> tuple:
    if cordon == "main":
        return tuple(map(tuple, ch["main"]))
    return tuple(map(tuple, ch["cordon"])) if cordon else ()


def _chamber_unit(chamber: str, seed: int, J: int, b: float, beta: float, delta: float,
                  cordon, alpha: float) -> dict:
    """``cordon`` is True (all assumed cordons), False (none) or "main" (the two largest only)."""
    ch = CHAMBERS[chamber]
    s = np.array(ch["seats"], float) / sum(ch["seats"])
    z, lam = random_profile(len(s), J, seed, alpha)
    g = Game(z=z, lam=lam, s=s, b=b, beta=beta, delta=delta,
             cordon=_cordon_of(ch, cordon))
    t0 = time.time()
    sol = solve(g)
    rep = power(g, base=sol)
    v = np.array(ch["votes"], float) / 100.0
    # regret on the issues where the third party's position is the minority one
    yopt = social_optimum(g, v)
    margin = np.abs((v[:, None] * lam * (2.0 * z - 1.0)).sum(axis=0))
    minority = z[2] != yopt
    return {"Pi": _lst(rep.Pi), "S": _lst(rep.S), "Luck": _lst(rep.Luck),
            "in_gov": _lst(sol.in_gov), **_audit(sol, rep),
            "regret": regret(g, sol.y_mean, v), "regret_floor": regret(g, floor_voting(g), v),
            "regret_minority": float(margin[minority] @ np.abs(sol.y_mean - yopt)[minority]),
            "margin_minority": float(margin[minority].sum() / margin.sum()),
            "regret_rd": float(sum(v[p] * regret(g, z[p], v) for p in range(len(s))) / v.sum()),
            "Pi_floor": _lst(power(g, floor_voting).Pi), "seconds": time.time() - t0}


def chambers(workers: int = 1, n: int = 80, J: int = 8) -> None:
    """Ex ante power: the expectation of Pi over random preference profiles."""
    keys = [dict(chamber=ch, seed=sd, J=J, b=0.3, beta=beta, delta=0.95, cordon=cordon, alpha=1.0)
            for ch in CHAMBERS
            for cordon in ((True, False, "main") if "main" in CHAMBERS[ch] else (True, False))
            for beta in (0.0, 1.0) for sd in range(n)]
    units = _map("chambers", "_chamber_unit", keys, workers)
    out = {}
    for u in units:
        k = u["_key"]
        tag = f"{k['chamber']}|cordon={k['cordon']}|beta={k['beta']}"
        out.setdefault(tag, []).append({x: u[x] for x in u if x != "_key"})
    summary = {}
    for tag, us in out.items():
        ch = CHAMBERS[tag.split("|")[0]]
        s = np.array(ch["seats"], float) / sum(ch["seats"])
        G = simple_game(s)
        mode = tag.split("|")[1].split("=")[1]
        cord = _cordon_of(ch, {"True": True, "False": False}.get(mode, mode))
        ok = [u for u in us if _ok(u)]
        def stat(field):
            a = np.array([u[field] for u in ok], float)
            return {"mean": _lst(a.mean(axis=0)), "se": _lst(a.std(axis=0) / np.sqrt(len(a)))}
        summary[tag] = {
            "labels": ch["labels"], "seats": _lst(s), "votes": _lst(np.array(ch["votes"]) / 100),
            "banzhaf": _lst(banzhaf(G, len(s))),
            "banzhaf_feasible": _lst(banzhaf_feasible(G, len(s), cord)),
            "n": len(us), "n_formed": len(ok), **_counts(us),
            **{f: stat(f) for f in ("Pi", "S", "Luck", "in_gov", "Pi_floor", "regret",
                                    "regret_floor", "regret_rd", "regret_minority",
                                    "margin_minority")},
        }
    _save("chambers", summary)


# --- E4: power across the simplex -------------------------------------------------

def _simplex_unit(v: list, seed: int, rho: str, delta: float, cordon: bool, J: int,
                  b: float, beta: float) -> dict:
    s = np.array(v, float)
    z, lam = random_profile(3, J, seed)
    g = Game(z=z, lam=lam, s=s, b=b, beta=beta, delta=delta, rho=rho,
             cordon=((0, 1),) if cordon else ())
    sol = solve(g)
    rep = power(g, base=sol)
    return {"Pi": _lst(rep.Pi), "S": _lst(rep.S), **_audit(sol, rep)}


def simplex(workers: int = 1, n: int = 60, J: int = 8) -> None:
    """Ex ante power as a function of the vote vector, three parties.

    With uniform recognition the game depends on ``v`` only through the winning
    sets, so one representative per cell suffices. With seat-proportional
    recognition and impatient parties power varies inside the hung cell, and we
    trace it along the line v = ((1 - x)/2, (1 - x)/2, x).
    """
    reps = {"hung": [0.4, 0.35, 0.25], "A majority": [0.6, 0.3, 0.1],
            "B majority": [0.3, 0.6, 0.1], "K majority": [0.2, 0.2, 0.6]}
    keys, tags = [], []
    for cordon in (True, False):
        for cell, v in reps.items():
            for sd in range(n):
                keys.append(dict(v=v, seed=sd, rho="uniform", delta=0.95, cordon=cordon,
                                 J=J, b=0.3, beta=1.0))
    xs = [0.01, 0.02, 0.04, 0.07, 0.1, 0.15, 0.2, 0.25, 0.3, 0.33]
    for delta in (0.8, 0.95, 0.995):
        for x in xs:
            for sd in range(n):
                keys.append(dict(v=[(1 - x) / 2, (1 - x) / 2, x], seed=sd, rho="seats",
                                 delta=delta, cordon=True, J=J, b=0.3, beta=1.0))
    units = _map("simplex", "_simplex_unit", keys, workers)
    cells, line = {}, {}
    for u in units:
        k = u["_key"]
        if not _ok(u):
            continue
        if k["rho"] == "uniform":
            cell = [c for c, v in reps.items() if v == k["v"]][0]
            cells.setdefault(f"{cell}|cordon={k['cordon']}", []).append(u["Pi"])
        else:
            line.setdefault(f"{k['delta']}|{k['v'][2]}", []).append(u["Pi"])
    out = {"cells": {t: {"Pi": _lst(np.mean(a, axis=0)), "se": _lst(np.std(a, axis=0) / np.sqrt(len(a))),
                         "n": len(a)} for t, a in cells.items()},
           "line": {t: {"Pi": _lst(np.mean(a, axis=0)), "se": _lst(np.std(a, axis=0) / np.sqrt(len(a))),
                        "n": len(a)} for t, a in line.items()},
           "xs": xs, **_counts(units), "deadlocks": int(sum(u["deadlock"] for u in units))}
    _save("simplex", out)


# --- E6: the legal threshold ---------------------------------------------------------

TAUS = [0.0, 0.02, 0.03, 0.04, 0.05, 0.06, 0.08, 0.10]
BASE = [0.36, 0.30, 0.12, 0.09, 0.07, 0.06]


def _threshold_unit(seed: int, J: int, b: float, beta: float, delta: float, conc: float) -> dict:
    """One electorate: a vote vector and a preference profile, at every threshold."""
    rng = np.random.default_rng(10_000 + seed)
    v = rng.dirichlet(conc * np.array(BASE))
    order = np.argsort(-v)
    m = len(v)
    z, lam = random_profile(m, J, seed)
    big = (int(order[0]), int(order[1]))          # the two largest will not govern together
    full = Game(z=z, lam=lam, s=v)
    memo, rows = {}, {}
    for tau in TAUS:
        alive = tuple(int(p) for p in range(m) if v[p] >= tau)
        if alive not in memo:
            idx = list(alive)
            s = v[idx] / v[idx].sum()
            cordon = ((idx.index(big[0]), idx.index(big[1])),) if all(x in idx for x in big) else ()
            g = Game(z=z[idx], lam=lam[idx], s=s, b=b, beta=beta, delta=delta, cordon=cordon)
            sol = solve(g)
            rep = power(g, base=sol)
            Pi = np.zeros(m); Pi[idx] = rep.Pi
            y = sol.y_mean
            S = 1.0 - loss(full, y)
            memo[alive] = {"Pi": _lst(Pi), "S": _lst(S), "regret": regret(full, y, v),
                           "hung": bool(s.max() <= 0.5), **_audit(sol, rep), "n_alive": len(idx),
                           "wasted": float(1.0 - v[idx].sum())}
        rows[str(tau)] = memo[alive]
    return {"v": _lst(v), "rows": rows}


def thresholds(workers: int = 1, n: int = 200, J: int = 8) -> None:
    keys = [dict(seed=sd, J=J, b=0.3, beta=1.0, delta=0.95, conc=40.0) for sd in range(n)]
    units = _map("thresholds", "_threshold_unit", keys, workers)
    out = {"taus": TAUS, "rows": {}}
    for tau in TAUS:
        acc = {k: [] for k in ("PD", "kappa_max", "zero_power", "wasted", "hung", "regret",
                               "total_power", "small_kappa")}
        for u in units:
            r = u["rows"][str(tau)]
            if not _ok(r):
                continue
            v, Pi = np.array(u["v"]), np.array(r["Pi"])
            acc["PD"].append(0.5 * np.abs(Pi - v).sum())
            acc["kappa_max"].append(float(np.max(Pi / v)))
            acc["zero_power"].append(float(v[Pi < 0.02].sum()))
            acc["wasted"].append(r["wasted"])
            acc["hung"].append(float(r["hung"]))
            acc["regret"].append(r["regret"])
            acc["total_power"].append(float(Pi.sum()))
            small = v < 0.15
            acc["small_kappa"].append(float(Pi[small].sum() / v[small].sum()) if small.any() else np.nan)
        out["rows"][str(tau)] = {k: {"mean": float(np.nanmean(a)), "se": float(np.nanstd(a) / np.sqrt(len(a)))}
                                 for k, a in acc.items()}
        out["rows"][str(tau)]["n"] = len(acc["PD"])
    # one record per distinct parliament of each electorate (thresholds that admit the
    # same parties share a parliament)
    games = [r for u in units for r in {json.dumps(r, sort_keys=True): r
                                        for r in u["rows"].values()}.values()]
    out.update(_counts(games))
    out["n_electorates"] = len(units)
    out["deadlocks"] = out["n_deadlock"]
    _save("thresholds", out)


# --- E7: how opposed the two large parties are ------------------------------------------

def _opposition_unit(q: float, seed: int, cordon: bool, J: int, b: float, beta: float,
                     delta: float) -> dict:
    """Hung three-party chamber. On each issue party B opposes party A with probability
    ``q`` and otherwise takes an independent position; ``q = 0`` is the i.i.d. profile used
    elsewhere and ``q = 1`` is two blocs that disagree on everything."""
    z, lam = random_profile(3, J, seed)
    rng = np.random.default_rng(50_000 + seed)
    opp = rng.random(J) < q
    z[1] = np.where(opp, 1.0 - z[0], z[1])
    g = Game(z=z, lam=lam, s=np.array([0.4, 0.35, 0.25]), b=b, beta=beta, delta=delta,
             cordon=((0, 1),) if cordon else ())
    sol = solve(g)
    rep = power(g, base=sol)
    return {"Pi": _lst(rep.Pi), "S": _lst(rep.S), "in_gov": _lst(sol.in_gov),
            "regret": regret(g, sol.y_mean), **_audit(sol, rep)}


def opposition(workers: int = 1, n: int = 80, J: int = 8) -> None:
    """Does the cordon matter when the parties it separates are opposed anyway?"""
    qs = [0.0, 0.25, 0.5, 0.75, 0.9, 1.0]
    keys = [dict(q=q, seed=sd, cordon=c, J=J, b=0.3, beta=1.0, delta=0.95)
            for q in qs for c in (True, False) for sd in range(n)]
    units = _map("opposition", "_opposition_unit", keys, workers)
    rows = {}
    for u in units:
        if _ok(u):
            rows.setdefault(f"{u['_key']['q']}|cordon={u['_key']['cordon']}", []).append(u)
    out = {"qs": qs, **_counts(units), "rows": {}}
    for tag, us in rows.items():
        def stat(f):
            a = np.array([u[f] for u in us], float)
            return {"mean": _lst(a.mean(axis=0)), "se": _lst(a.std(axis=0) / np.sqrt(len(a)))}
        out["rows"][tag] = {"n": len(us), **{f: stat(f) for f in ("Pi", "S", "in_gov", "regret")}}
    _save("opposition", out)


# --- E9: a pivot that leans towards one bloc ---------------------------------------------

def _lean_unit(n_near: int, seed: int, cordon: bool, sal: str, J: int, b: float, beta: float,
               delta: float) -> dict:
    """Two blocs opposed on every issue and a third party that agrees with the first bloc on
    ``n_near`` of the ``J`` issues (a random set) and with the second on the rest.
    ``n_near = J/2`` is the symmetric triad; ``n_near = J`` is a clone of the first bloc.
    ``sal`` is "random" (Dirichlet saliences, as elsewhere) or "even" (nearly uniform)."""
    rng = np.random.default_rng(70_000 + seed)
    zA = rng.integers(0, 2, size=J).astype(float)
    near = np.zeros(J, bool)
    near[rng.permutation(J)[:n_near]] = True
    z = np.stack([zA, 1.0 - zA, np.where(near, zA, 1.0 - zA)])
    if sal == "random":
        lam = rng.dirichlet(np.ones(J), size=3)
    else:
        lam = np.exp(0.05 * rng.standard_normal((3, J)))
        lam /= lam.sum(axis=1, keepdims=True)
    g = Game(z=z, lam=lam, s=np.array([0.4, 0.35, 0.25]), b=b, beta=beta, delta=delta,
             cordon=((0, 1),) if cordon else ())
    sol = solve(g)
    rep = power(g, base=sol)
    return {"Pi": _lst(rep.Pi), "S": _lst(rep.S), "in_gov": _lst(sol.in_gov),
            "regret": regret(g, sol.y_mean), **_audit(sol, rep)}


def _rows(units, tag, fields):
    rows = {}
    for u in units:
        if _ok(u):
            rows.setdefault(tag(u["_key"]), []).append(u)
    out = {}
    for t, us in rows.items():
        def stat(f):
            a = np.array([u[f] for u in us], float)
            return {"mean": _lst(a.mean(axis=0)), "se": _lst(a.std(axis=0) / np.sqrt(len(a)))}
        out[t] = {"n": len(us), **{f: stat(f) for f in fields}}
    return out


def lean(workers: int = 1, n: int = 60, J: int = 12) -> None:
    """Power of the third party as its platform moves from the middle to one bloc."""
    ns = list(range(J // 2, J + 1))
    variants = [("even", True, 0.95), ("even", True, 0.99), ("random", True, 0.95),
                ("random", False, 0.95)]
    keys = [dict(n_near=k, seed=sd, cordon=c, sal=sal, J=J, b=0.3, beta=1.0, delta=dl)
            for sal, c, dl in variants for k in ns for sd in range(n)]
    units = _map("lean", "_lean_unit", keys, workers)
    tag = lambda k: f"{k['sal']}|cordon={k['cordon']}|delta={k['delta']}|{k['n_near']}"
    _save("lean", {"J": J, "ns": ns, "b": 0.3, "beta": 1.0,
                   "variants": [list(v) for v in variants], **_counts(units),
                   "rows": _rows(units, tag, ("Pi", "S", "in_gov", "regret"))})


# --- E10: a centre of several parties -----------------------------------------------------

CENTRES = {"symmetric": (0.45, 0.45), "asymmetric": (0.46, 0.44)}


def _centre_unit(design: str, n_centre: int, seed: int, J: int, b: float, beta: float,
                 delta: float) -> dict:
    """Two cordoned blocs opposed on every issue, and a centre holding the remaining tenth
    of the seats split equally among ``n_centre`` parties with independent random platforms.
    With equal blocs each needs a majority of the centre parties; with 46 and 44 seats the
    larger bloc needs fewer of them than the smaller."""
    sA, sB = CENTRES[design]
    m = 2 + n_centre
    z, lam = random_profile(m, J, 90_000 + seed)
    z[1] = 1.0 - z[0]
    s = np.array([sA, sB] + [(1.0 - sA - sB) / n_centre] * n_centre)
    g = Game(z=z, lam=lam, s=s, b=b, beta=beta, delta=delta, cordon=((0, 1),))
    sol = solve(g)
    rep = power(g, base=sol)
    G = simple_game(s)
    return {"Pi": _lst(rep.Pi), "S": _lst(rep.S), "in_gov": _lst(sol.in_gov),
            "regret": regret(g, sol.y_mean),
            "banzhaf_feasible": _lst(banzhaf_feasible(G, m, ((0, 1),))), **_audit(sol, rep)}


def centre(workers: int = 1, n: int = 48, J: int = 8) -> None:
    """Does a pivot keep its power when it has to share the middle?"""
    ncs = [1, 2, 3, 4, 5]
    keys = [dict(design=d, n_centre=k, seed=sd, J=J, b=0.3, beta=1.0, delta=0.95)
            for d in CENTRES for k in ncs for sd in range(n)]
    units = _map("centre", "_centre_unit", keys, workers)
    tag = lambda k: f"{k['design']}|{k['n_centre']}"
    _save("centre", {"ncs": ncs, "designs": {d: list(v) for d, v in CENTRES.items()},
                     **_counts(units),
                     "rows": _rows(units, tag, ("Pi", "S", "in_gov", "regret",
                                                "banzhaf_feasible"))})


# --- E8: strategic voting --------------------------------------------------------------

def _softmax_draws(vbar: np.ndarray, eps: np.ndarray, sigma: float) -> np.ndarray:
    x = np.log(vbar)[None, :] + sigma * eps
    x -= x.max(axis=1, keepdims=True)
    w = np.exp(x)
    return w / w.sum(axis=1, keepdims=True)


def _voting_outcomes(kind: str, J: int = 12, b: float = 0.3, beta: float = 1.0):
    """Loss of each voter type in each cell of the three-party chamber.

    ``ally``:  A, B and a small party K that will govern with A only. Intended shares
               are set by the lead of the bloc A + K over B, so A alone trails B.
    ``pivot``: A, B and a small party K that will govern with either.
    In both, K dissents from A and B together on a block of consensus issues.
    """
    g = triad.make(J=J, c=1 / 3, k=0.7, b=b, beta=beta, delta=0.95, jitter=0.2, seed=3)
    if kind == "ally":
        z = g.z.copy()
        z[2, : J - J // 3] = z[0, : J - J // 3]          # K agrees with A wherever A and B differ
        g = Game(z=z, lam=g.lam, s=g.s, b=b, beta=beta, delta=0.95,
                 cordon=((0, 1), (1, 2)), labels=g.labels)
    hung = solve(g)
    assert not hung.deadlock
    L = {"A": loss(g, g.z[0]), "B": loss(g, g.z[1]), "hung": hung.exp_loss, "eps": hung.eps}
    return g, L


def _expected_loss(kind: str, L: dict, vbar: np.ndarray, eps: np.ndarray, sigma: float,
                   tau: float) -> np.ndarray:
    """(3,) expected loss of each voter type when intended shares are ``vbar``."""
    v = _softmax_draws(vbar, eps, sigma)
    k_in = v[:, 2] >= tau
    s = np.where(k_in[:, None], v, np.c_[v[:, 0], v[:, 1], np.zeros(len(v))])
    s = s / s.sum(axis=1, keepdims=True)
    a_maj, b_maj = s[:, 0] > 0.5, s[:, 1] > 0.5
    hung = ~(a_maj | b_maj)
    out = np.zeros(3)
    # when K is out of parliament one of A, B has a majority (ties have measure zero)
    out += a_maj.mean() * L["A"] + b_maj.mean() * L["B"]
    # hung: the bargaining equilibrium of the chamber (A + K only, for the ally)
    out += hung.mean() * L["hung"]
    return out, {"A": float(a_maj.mean()), "B": float(b_maj.mean()), "hung": float(hung.mean()),
                 "K_in": float(k_in.mean())}


def voting(workers: int = 1) -> None:
    """Who gains from voting for the small party, and what the electorate does about it.

    Vote shares are uncertain (logistic-normal around the intended shares), so the
    expected outcome is smooth in intentions even though the outcome is a step
    function of the realised vote. The marginal value of a vote is a sum over the
    walls between cells, each weighted by the chance of landing on it.
    """
    rng = np.random.default_rng(0)
    eps = rng.standard_normal((200_000, 3))
    sigma, eta, tol = 0.06, 2e-3, 1.0
    out = {"sigma": sigma, "tol": tol, "scenarios": {}}
    for kind in ("ally", "pivot"):
        g, L = _voting_outcomes(kind)
        sc = {"loss_cells": {k: _lst(v) for k, v in L.items() if k != "eps"}, "eps": L["eps"]}
        for tau in (0.0, 0.05):
            rows = []
            for xK in np.linspace(0.01, 0.12, 45):
                for lead in (0.0, 0.02):
                    if kind == "ally":     # lead of the bloc A + K over B
                        vbar = np.array([(1 + lead) / 2 - xK, (1 - lead) / 2, xK])
                    else:                  # lead of A over B
                        rest = 1.0 - xK
                        vbar = np.array([rest / 2 + lead / 2, rest / 2 - lead / 2, xK])
                    base, cells = _expected_loss(kind, L, vbar, eps, sigma, tau)
                    gains = {}
                    for src, name in ((0, "A"), (1, "B")):
                        d = np.zeros(3); d[2] += eta; d[src] -= eta
                        moved, _ = _expected_loss(kind, L, vbar + d, eps, sigma, tau)
                        gains[name] = float(-(moved[src] - base[src]) / eta)   # gain to that type
                    rows.append({"xK": float(xK), "lead": lead, "gain_A_to_K": gains["A"],
                                 "gain_B_to_K": gains["B"], "loss": _lst(base), **cells})
            sc[f"tau={tau}"] = rows
        # equilibrium lending: the share of A's supporters who vote K, by K's sincere size
        eq = []
        for tau in (0.0, 0.05):
            for sK in np.linspace(0.01, 0.09, 33):
                sA = 0.51 - sK if kind == "ally" else (1 - sK) / 2 + 0.015

                def gain(x):
                    vbar = np.array([sA * (1 - x), 1 - sK - sA, sK + sA * x])
                    base, _ = _expected_loss(kind, L, vbar, eps, sigma, tau)
                    d = np.array([-eta, 0.0, eta])
                    moved, _ = _expected_loss(kind, L, vbar + d, eps, sigma, tau)
                    return -(moved[0] - base[0]) / eta
                # A supporter lends while the marginal gain exceeds ``tol``. Lending can be
                # self-confirming (a lent vote is wasted unless enough others lend), so we
                # record the smallest and the largest stable level.
                xs = np.linspace(0.0, 0.3, 61)
                gs = np.array([gain(x) for x in xs])
                above = gs > tol
                down = [i for i in range(1, len(xs)) if above[i - 1] and not above[i]]
                x_low = 0.0 if not above[0] else float(xs[down[0]] if down else xs[-1])
                x_high = float(xs[down[-1]]) if down else (float(xs[-1]) if above.any() else 0.0)
                eq.append({"tau": tau, "sincere_K": float(sK), "lend_low": x_low,
                           "lend_high": x_high, "vote_K_low": float(sK + sA * x_low),
                           "vote_K_high": float(sK + sA * x_high)})
        sc["equilibrium"] = eq
        out["scenarios"][kind] = sc
    _save("voting", out)


def timing(workers: int = 1) -> None:
    for name, key in (("chamber NZ 2017", lambda: _chamber_unit("NZ 2017", 0, 8, 0.3, 1.0, 0.95, True, 1.0)),
                      ("chamber NZ 1996", lambda: _chamber_unit("NZ 1996", 0, 8, 0.3, 1.0, 0.95, True, 1.0)),
                      ("chamber 46/44/5/5", lambda: _chamber_unit("46/44/5/5", 0, 8, 0.3, 1.0, 0.95, True, 1.0)),
                      ("chamber NZ 2017 no cordon", lambda: _chamber_unit("NZ 2017", 0, 8, 0.3, 1.0, 0.95, False, 1.0)),
                      ("simplex", lambda: _simplex_unit([0.4, 0.35, 0.25], 0, "seats", 0.95, True, 8, 0.3, 1.0)),
                      ("threshold", lambda: _threshold_unit(0, 8, 0.3, 1.0, 0.95, 40.0))):
        t0 = time.time(); u = key()
        print(name, f"{time.time() - t0:.1f}s", {k: u[k] for k in ("Pi", "eps") if k in u}, flush=True)


COMMANDS = {f.__name__: f for f in (canonical, phase, patience, chambers, simplex,
                                    opposition, lean, centre, thresholds, voting, timing)}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("name", choices=sorted(COMMANDS))
    ap.add_argument("--workers", type=int, default=1)
    a = ap.parse_args()
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    COMMANDS[a.name](workers=a.workers)
