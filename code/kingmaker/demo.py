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
from kingmaker.issues import all_bundles
from kingmaker.negotiation import (Game, Parties, deadlock, price_of_privacy,
                                   solve)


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

    rule("Albarello (2024): what the data say about phi")
    print("  107 European coalitions: seat-proportional weights rejected (p<0.001);")
    print("  EQUAL weights among coalition partners cannot be rejected; supporting and")
    print("  opposition parties get nothing measurable.  Applied to NZ:")
    GOV = {"NZ2017": ["Labour", "NZ First"], "NZ1996": ["National", "NZ First"]}
    for key in ("NZ2017", "NZ1996"):
        e, s_ = ELECTIONS[key], ELECTION_SEATS[key]
        v, labs = e.v, list(e.labels)
        phi_eq = np.zeros(len(v))
        for q in GOV[key]:
            phi_eq[labs.index(q)] = 1 / len(GOV[key])
        phi_bz = banzhaf(simple_game(s_), len(s_))
        seated = np.asarray(s_) > 0
        print(f"    {e.name}")
        print(f"      Gallagher among seat-winners      {gallagher(v[seated]/v[seated].sum(), np.asarray(s_)[seated]):5.2f}")
        print(f"      Gallagher incl. the unrepresented {gallagher(v, s_):5.2f}"
              "   <- the threshold is the seat cost")
        print(f"      PD, Banzhaf weights              {100*power_disproportionality(phi_bz, v):6.1f}")
        print(f"      PD, Albarello equal weights      {100*power_disproportionality(phi_eq, v):6.1f}"
              f"   kappa_NZF = {phi_eq[labs.index('NZ First')]/v[labs.index('NZ First')]:.1f}")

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


def negotiation() -> None:
    """Sec. 8: the multi-issue negotiation game."""
    J = 12
    Z = np.array([np.zeros(J), np.ones(J), [1, 0] * (J // 2)], dtype=np.int8)
    lam = np.full((3, J), 1 / J)

    def game(v_K=0.02, **kw):
        s = np.array([(1 - v_K) / 2, (1 - v_K) / 2, v_K])
        kw.setdefault("b", 0.30)
        kw.setdefault("beta", 0.0)
        kw.setdefault("delta", 0.9)
        kw.setdefault("cordon", ((0, 1),))
        return Game(parties=Parties(z=Z, lam=lam, s=s, labels=("A", "B", "K")), **kw)

    rule("Sec. 8.1  Log-rolling leaves the hull, so barycentric power is undefined")
    print("  z_A=(0,0), z_B=(1,1): the hull is the diagonal; a log-rolled (0,1) is off it.")
    print("  Per-issue power needs no hull and no m <= d+1 -- Prop. 8.5.")

    rule("Sec. 8.6  Extraction is exact, and independent of the pivot's size")
    sol = solve(game(), "private")
    y = all_bundles(J)[next(iter(sol.gov_dist))[1]]
    print(f"  agreed bundle == K's platform:  {np.array_equal(y, Z[2])}")
    print(f"  {'v_K':>6}{'phi_K':>9}{'kappa_K':>10}")
    for v_K in (0.01, 0.02, 0.05, 0.10, 0.20, 0.30):
        s_ = solve(game(v_K=v_K), "private")
        print(f"  {v_K:6.2f}{s_.phi[2]:9.3f}{s_.phi[2] / v_K:10.1f}")
    print("  phi_K is pinned by the seat game; kappa_K blows up as v_K -> 0.")

    rule("Sec. 8.6  Comparative statics: what moves extraction")
    def sweep(name, key, values, **fixed):
        cells = []
        for v in values:
            s_ = solve(game(**{**fixed, key: v}), "private")
            cells.append(f"{v:.2f}:{'--' if deadlock(s_) else f'{s_.phi[2]:.2f}'}")
        print(f"  {name:<16}" + "  ".join(cells))

    sweep("blame beta", "beta", (0.0, 0.5, 1.0, 1.5, 2.0), b=0.5)
    sweep("office rent b", "b", (0.2, 0.3, 0.5, 0.7, 1.0), beta=1.0)
    sweep("patience delta", "delta", (0.3, 0.5, 0.7, 0.9, 0.99), b=0.5, beta=1.0)
    print("  accountability cuts extraction; office rent and patience raise it.")

    rule("Sec. 8.5  The price of privacy: the sign depends on the cordon")
    print(f"  {'':10}{'b':>5}{'beta':>6}{'public':>9}{'private':>9}{'gap':>9}")
    for tag, cordon in (("cordon", ((0, 1),)), ("no cordon", ())):
        for bb, be in ((0.30, 0.0), (0.50, 0.5), (0.70, 0.0)):
            r = price_of_privacy(game(b=bb, beta=be, cordon=cordon))
            if deadlock(r["public"]) or deadlock(r["private"]):
                continue
            pub, pri = r["public"].phi[2], r["private"].phi[2]
            print(f"  {tag:10}{bb:5.2f}{be:6.2f}{pub:9.3f}{pri:9.3f}{pub - pri:+9.3f}")
    print("  With a cordon the blocs have no alternative to K, so publicity is pure")
    print("  Bertrand in K's favour and the gap is never negative. Without one, {A,B}")
    print("  is itself a bid -- publicity makes THAT credible too, and the sign flips.")

    rule("Sec. 8.6  Splitting the pivot redistributes; it does not collapse the rent")
    one = game(v_K=0.10)
    one.parties.s[:] = [0.46, 0.44, 0.10]
    s1 = solve(one, "private")
    z4 = np.vstack([Z, Z[2:3]])
    P4 = Parties(z=z4, lam=np.full((4, J), 1 / J),
                 s=np.array([0.46, 0.44, 0.05, 0.05]), labels=("A", "B", "K1", "K2"))
    s2 = solve(Game(parties=P4, b=0.30, beta=0.0, delta=0.9, cordon=((0, 1),)), "private")
    print(f"  46/44/10    phi_K  = {s1.phi[2]:.3f}")
    print(f"  46/44/5/5   phi_Ki = {s2.phi[2]:.3f} each, {s2.phi[2] + s2.phi[3]:.3f} together")
    print("  Lemma 8.16: no two small parties can each hold a bloc, so the successors")
    print("  are substitutes for A and complements for B. Cor. 6.10 overstates the repair.")


if __name__ == "__main__":
    main()
    negotiation()
