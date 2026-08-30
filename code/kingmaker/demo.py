"""Reproduce every headline number in papers/kingmakers, from the model.

    python -m kingmaker.demo        (from the code/ directory)
"""
from __future__ import annotations

import numpy as np

from kingmaker.apportionment import bonus, gallagher
from kingmaker.games import (INDICES, arbiters, banzhaf, is_arbiter,
                             max_pivot_multiplicity, pivot_multiplicity,
                             simple_game)
from kingmaker.protocols import arbiter_auction, index_protocol
from kingmaker.scenarios import (ELECTION_SEATS, ELECTIONS, knife_edge,
                                 substitutable_pivots, symmetric_centrist,
                                 unique_pivot)
from kingmaker.spatial import (distortion, exclusion, kappa,
                               power_disproportionality, regret_closed_form, rent)
from kingmaker import theory


def rule(title: str) -> None:
    print(f"\n{title}\n" + "-" * len(title))


def main() -> None:
    np.set_printoptions(precision=4, suppress=True)

    rule("Sec. 1  The 49/49/2 chamber")
    sc = knife_edge()
    G = simple_game(sc.v)
    print(f"  votes            {sc.v}")
    print(f"  arbiters         {[sc.labels[i] for i in arbiters(G, 3)]}  (all three)")
    for name, f in INDICES.items():
        print(f"    {name:15s} {f(G, 3)}")
    k = kappa(banzhaf(G, 3), sc.v)
    print(f"  kappa            {k}")
    print(f"  a vote for K is worth {k[2] / k[0]:.1f}x a vote for A")

    rule("Sec. 5  Exclusion, rent, and why both are needed")
    phi = np.array([0.5, 0.0, 0.5])            # coalition {A, K}, equal split
    print(f"  phi              {phi}")
    print(f"  PD = {power_disproportionality(phi, sc.v):.4f}"
          f"  =  E {exclusion(phi, sc.v):.4f} + R {rent(phi, sc.v):.4f}")
    print(f"  kappa_K          {kappa(phi, sc.v)[2]:.1f}"
          "   <- the scandal is here, not in R")

    rule("Sec. 6.2  Hung parliaments and the kappa tail")
    for m in (3, 4, 5, 6, 8):
        print(f"  m={m}: Pr[hung] = {theory.hung_probability(m):.3f}")
    for K in (2, 5, 25):
        print(f"  Pr[kappa_max >= {K:2d}] = {theory.kappa_tail(K):.5f}")
    print(f"  (closed form valid from K = {theory.kappa_tail_valid_from};"
          " below that, dictators contribute too)")

    rule("Sec. 6.3  Quantisation: phi is pinned while v shrinks")
    for eps in (0.10, 0.02, 0.002, 0.0002):
        v = np.array([eps, (1 - eps) / 2, (1 - eps) / 2])
        print(f"  v_K={eps:<7} phi_K={banzhaf(simple_game(v), 3)[0]:.4f}"
              f"   kappa_K={kappa(index_protocol(v), v)[0]:9.1f}")

    rule("Sec. 6.4  Bargaining beats the indices threefold")
    eps = 0.02
    s = np.array([(1 - eps) / 2, (1 - eps) / 2, eps])
    z = np.array([0.0, 1.0, 0.4])
    ki = kappa(index_protocol(s), s)[2]
    kb = kappa(arbiter_auction(s, z, b=1.0), s)[2]
    print(f"  power index    kappa_K = {ki:6.1f}   (assumes symmetry inside the coalition)")
    print(f"  arbiter auction kappa_K = {kb:6.1f}   (Bertrand competition for the pivot)")
    print(f"  ratio {kb / ki:.1f}x -- and it holds for ANY office rent b > 0")

    rule("Sec. 6.5  Splitting the kingmaker destroys its power")
    cordon = [(0, 1)]                          # the two big blocs will not coalesce
    a, b = unique_pivot(), substitutable_pivots()
    print(f"  {a.v} -> mu(A) = {pivot_multiplicity(0b001, simple_game(a.v), 3, cordon)}"
          "  (monopolist pivot)")
    print(f"  {b.v} -> mu(A) = "
          f"{pivot_multiplicity(0b0001, simple_game(b.v), 4, cordon)}"
          "  (competing pivots, rent collapses)")

    rule("Sec. 7  What it costs")
    el = knife_edge().electorate(n=1_000_000)
    phi_idx = np.array([1 / 3, 1 / 3, 1 / 3])
    print(f"  sigma^2                     {el.variance:.4f}")
    print(f"  regret (closed form)/n      {regret_closed_form(el, phi_idx, sc.v) / el.n:.4f}")
    print(f"  distortion, phi = index     {distortion(el, phi_idx, q=2):.2f}")
    print(f"  distortion, arbiter extracts {distortion(el, np.array([0., 0., 1.]), q=2):.1f}")
    sym = symmetric_centrist()
    print(f"  symmetric centrist: kappa_K = {kappa(phi_idx, sym.v)[1]:.1f}"
          f" but regret = {regret_closed_form(sym.electorate(), phi_idx, sym.v):.2e}")

    rule("Sec. 9.3  The majority-bonus frontier")
    v3 = np.array([0.40, 0.30, 0.30])
    for bb in (0.0, 0.05, 0.10, 1 / 6):
        print(f"  b={bb:.3f}: Pr[hung]={theory.bonus_hung_probability(bb):.4f}"
              f"   Gallagher={gallagher(v3, bonus(v3, bb)):5.2f}")
    print("  for scale: NZ 2023 = 2.63, Canada 2025 = 5.01, UK 2024 = 23.64")

    rule("Real elections")
    for key in ("NZ2017", "NZ1996"):
        e = ELECTIONS[key]
        s_ = ELECTION_SEATS[key]
        G_ = simple_game(s_)
        phi_ = banzhaf(G_, len(s_))
        k_ = kappa(phi_, e.v)
        print(f"\n  {e.name}")
        print(f"    {'party':<12}{'votes':>8}{'seats':>8}{'phi':>8}{'kappa':>8}")
        for i, lbl in enumerate(e.labels):
            star = "  <- arbiter" if is_arbiter(i, G_, len(s_)) else ""
            print(f"    {lbl:<12}{e.v[i]:8.3f}{s_[i]:8.3f}{phi_[i]:8.3f}"
                  f"{k_[i]:8.2f}{star}")
        print(f"    Gallagher (seats vs votes) {gallagher(e.v, s_):5.2f}"
              f"   PD (power vs votes) {100 * power_disproportionality(phi_, e.v):5.2f}"
              "   <- seats proportional, power not")

    rule("Why the cordon matters: NZ 2017 with National-Green ruled out")
    s_ = ELECTION_SEATS["NZ2017"]
    e = ELECTIONS["NZ2017"]
    G_ = simple_game(s_)
    m_ = len(s_)
    print("  arithmetically, National + Green = 64 seats, so the index calls Green")
    print("  an arbiter too. Rule that pairing out and the structure changes:")
    for name, cordon in (("no cordon", None), ("Nat-Green excluded", [(0, 3)])):
        print(f"    {name:<20} max pivot multiplicity = "
              f"{max_pivot_multiplicity(G_, m_, cordon)}")
    print("  A pre-electoral commitment is exactly a cordon, and Prop. 6.9 says it")
    print("  cuts both ways: it can free a bloc from a pivot, or hand one a monopoly.")


if __name__ == "__main__":
    main()
