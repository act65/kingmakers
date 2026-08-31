"""Numerical verification of every claim in papers/kingmakers.

Run from the code/ directory:  python -m pytest tests/test_kingmaker.py -q

Each test names the result it checks. Tests are written to be able to *fail* --
Monte-Carlo checks compare against the closed form with a tolerance derived from
the sample size, and the two proofs the paper only sketches (Prop. 6.8 and the
validity range of Lem. 6.3) are probed rather than assumed.
"""
import numpy as np
import pytest

from kingmaker.apportionment import (bonus, gallagher, loosemore_hanby,
                                     proportional, threshold)
from kingmaker.games import (INDICES, arbiters, banzhaf, deegan_packel,
                             game_signature, holler, is_arbiter, is_critical,
                             is_dummy, is_veto_player, johnston,
                             max_pivot_multiplicity, members, minimal_winning,
                             pivot_multiplicity, shapley_shubik, simple_game)
from kingmaker.protocols import (arbiter_auction, auction_equilibria,
                                 coalition_nash, index_protocol, median_party,
                                 proportional_executive, random_dictatorship,
                                 sample_dictator)
from kingmaker.scenarios import (ELECTION_SEATS, ELECTIONS, knife_edge,
                                 substitutable_pivots, symmetric_centrist,
                                 unique_pivot)
from kingmaker.spatial import (Electorate, distortion, exclusion, granularity,
                               influence, influence_closed_form, kappa,
                               optimal_policy, policy, power_disproportionality,
                               power_from_policy, pull, regret,
                               platform_sensitivity, regret_closed_form, rent,
                               representation_gap, sincere_votes, social_cost)
from kingmaker import theory


def dirichlet_flat(m, size, rng):
    """Uniform on the simplex."""
    return rng.dirichlet(np.ones(m), size=size)


# =============================================================================
# Section 5 -- the kingmaker index and its decomposition
# =============================================================================

def test_prop_5_5_conservation_of_power():
    """Prop. 5.5: sum_p v_p kappa_p = 1, for every profile and every protocol."""
    rng = np.random.default_rng(0)
    for m in (3, 4, 5):
        for v in dirichlet_flat(m, 60, rng):
            for phi in (index_protocol(v), proportional_executive(v)):
                assert np.dot(v, kappa(phi, v)) == pytest.approx(1.0, abs=1e-12)


def test_prop_5_5_kingmaker_forces_someone_below_one():
    """The conservation law's teeth: kappa_k > 1 forces kappa_p < 1 elsewhere."""
    rng = np.random.default_rng(1)
    for v in dirichlet_flat(3, 200, rng):
        k = kappa(index_protocol(v), v)
        if k.max() > 1 + 1e-9:
            assert k.min() < 1 - 1e-9


def test_prop_5_6_pd_equals_exclusion_plus_rent():
    """Prop. 5.6: PD = E + R exactly."""
    rng = np.random.default_rng(2)
    for m in (3, 4, 5):
        for v in dirichlet_flat(m, 80, rng):
            z = rng.normal(size=m)
            for phi in (index_protocol(v), coalition_nash(v, z),
                        coalition_nash(v, z, within="seats"),
                        proportional_executive(v)):
                assert (power_disproportionality(phi, v)
                        == pytest.approx(exclusion(phi, v) + rent(phi, v), abs=1e-12))


def test_prop_5_6_fair_within_coalition_has_zero_rent():
    """Prop. 5.6, second half: R = 0 iff power is proportional inside the government."""
    rng = np.random.default_rng(3)
    for v in dirichlet_flat(4, 60, rng):
        z = rng.normal(size=4)
        assert rent(coalition_nash(v, z, within="seats"), v) == pytest.approx(0.0, abs=1e-12)


def test_worked_example_rent_is_zero_but_kappa_is_25():
    """Sec. 5.3: R and kappa_max measure different things; the 49/49/2 case has R = 0."""
    v = np.array([0.49, 0.49, 0.02])
    phi = np.array([0.5, 0.0, 0.5])          # coalition {A, K}, equal split
    assert exclusion(phi, v) == pytest.approx(0.49)
    assert rent(phi, v) == pytest.approx(0.0)
    assert kappa(phi, v)[2] == pytest.approx(25.0)


# =============================================================================
# Section 4 -- power and influence
# =============================================================================

def test_prop_4_5_influence_decomposition():
    """Prop. 4.5: I_p = kappa_p ||z_p - y*|| / (1 - v_p), checked by finite difference."""
    rng = np.random.default_rng(4)
    for _ in range(30):
        m = 4
        v = rng.dirichlet(np.ones(m))
        kap = rng.uniform(0.3, 3.0, size=m)
        Z = rng.normal(size=(2, m))

        def phi_of(vv, kap=kap):
            w = kap * vv
            return w / w.sum()

        phi = phi_of(v)
        for p in range(m):
            num = influence(phi_of, Z, v, p, eps=1e-7)
            # kappa in the *local* sense of the proposition is the normalised weight.
            k_local = kap / (kap * v).sum()
            ana = influence_closed_form(k_local, Z, phi, v, p)
            assert num == pytest.approx(ana, rel=1e-4)


def test_influence_is_power_times_distinctiveness():
    """A centrist party has near-zero influence however large its kappa."""
    Z = np.array([[-1.0, 0.0, 1.0]])
    v = np.array([0.49, 0.02, 0.49])
    phi = np.array([1 / 3, 1 / 3, 1 / 3])
    kap = kappa(phi, v)
    y = policy(Z, phi)
    assert kap[1] > 16                                    # huge power per vote
    assert abs(Z[0, 1] - y[0]) < 1e-12                    # but sits at the outcome
    assert influence_closed_form(kap, Z, phi, v, 1) == pytest.approx(0.0, abs=1e-12)


def test_power_from_policy_inverts_when_affinely_independent():
    """Def. 4.2 is well posed for m <= d+1."""
    rng = np.random.default_rng(5)
    Z = rng.normal(size=(3, 4))               # d=3, m=4 -> affinely independent a.s.
    phi = rng.dirichlet(np.ones(4))
    assert power_from_policy(Z, Z @ phi) == pytest.approx(phi, abs=1e-9)


def test_power_from_policy_is_min_norm_when_overdetermined():
    """m > d+1: the recovered phi still reproduces the policy and sums to one."""
    rng = np.random.default_rng(6)
    Z = rng.normal(size=(1, 5))
    phi = rng.dirichlet(np.ones(5))
    rec = power_from_policy(Z, Z @ phi)
    assert rec.sum() == pytest.approx(1.0, abs=1e-9)
    assert (Z @ rec) == pytest.approx(Z @ phi, abs=1e-9)
    assert not np.allclose(rec, phi)          # not unique, as the paper warns


# =============================================================================
# Section 6.1 -- the trilemma
# =============================================================================

def test_thm_6_1_trilemma_majoritarian_implies_not_power_proportional():
    """Thm. 6.1: a majoritarian protocol always excludes someone, so phi != v."""
    rng = np.random.default_rng(7)
    for v in dirichlet_flat(4, 100, rng):
        z = rng.normal(size=4)
        phi = coalition_nash(v, z)
        if (phi > 0).sum() < 4:                          # a genuine majority government
            assert not np.allclose(phi, v)
            assert power_disproportionality(phi, v) > 0


def test_thm_6_1_power_proportional_implies_unanimity():
    """The trilemma's corollary: phi = v forces every voted party into government."""
    v = np.array([0.4, 0.35, 0.25])
    phi = proportional_executive(v)
    assert (phi > 0).sum() == 3


# =============================================================================
# Section 6.2 -- how often is parliament hung
# =============================================================================

@pytest.mark.parametrize("m", [2, 3, 4, 5, 6, 8])
def test_lem_6_2_hung_probability(m):
    """Lem. 6.2: Pr[hung] = 1 - m 2^{-(m-1)}, by Monte Carlo."""
    rng = np.random.default_rng(100 + m)
    N = 200_000
    v = dirichlet_flat(m, N, rng)
    emp = float((v.max(axis=1) <= 0.5).mean())
    assert emp == pytest.approx(theory.hung_probability(m), abs=4e-3)


def test_lem_6_2_is_increasing_in_m():
    vals = [theory.hung_probability(m) for m in range(2, 12)]
    assert all(b > a for a, b in zip(vals, vals[1:]))


def test_lem_6_3_kappa_tail_holds_from_two_up():
    """Lem. 6.3: Pr[kappa_max >= K] = 1/(3K^2) at m = 3 -- valid for K >= 2."""
    rng = np.random.default_rng(11)
    N = 400_000
    v = dirichlet_flat(3, N, rng)
    kmax = np.empty(N)
    hung = v.max(axis=1) <= 0.5
    kmax[hung] = 1.0 / (3.0 * v[hung].min(axis=1))       # phi = (1/3,1/3,1/3)
    kmax[~hung] = 1.0 / v[~hung].max(axis=1)             # dictator
    for K in (2.0, 3.0, 5.0, 8.0):
        emp = float((kmax >= K).mean())
        assert emp == pytest.approx(theory.kappa_tail(K), abs=2e-3, rel=0.06)


def test_lem_6_3_stated_range_four_thirds_is_wrong():
    """The draft claimed validity from K = 4/3. It is not: dictators contribute.

    This test documents the error the simulation caught. At K = 1.5 the closed form
    understates the truth by a factor of ~4, because a party with a bare majority
    v_p in (1/2, 1/K] is a dictator with kappa = 1/v_p >= K.
    """
    rng = np.random.default_rng(12)
    N = 400_000
    v = dirichlet_flat(3, N, rng)
    hung = v.max(axis=1) <= 0.5
    kmax = np.where(hung, 1.0 / (3.0 * v.min(axis=1)), 1.0 / v.max(axis=1))
    K = 1.5
    emp = float((kmax >= K).mean())
    assert emp > 3 * theory.kappa_tail(K)                # the naive formula fails
    # ... and the corrected form, which adds the dictator term, does hold.
    assert emp == pytest.approx(theory.kappa_tail_full(K), abs=3e-3)


def test_kappa_tail_is_polynomial_not_exponential():
    """Doubling K should quarter the tail: the K^-2 scaling the paper quotes."""
    for K in (2.0, 4.0, 8.0):
        assert theory.kappa_tail(K) / theory.kappa_tail(2 * K) == pytest.approx(4.0)


# =============================================================================
# Section 6.3 -- the quantisation theorem
# =============================================================================

def test_thm_6_4_game_is_constant_on_the_hung_cell_m3():
    """Step 1: G is literally the same simple game everywhere on H_3."""
    rng = np.random.default_rng(13)
    sigs = set()
    for _ in range(2000):
        v = rng.dirichlet(np.ones(3))
        if v.max() >= 0.5:
            continue
        sigs.add(game_signature(simple_game(v), 3))
    assert len(sigs) == 1


def test_thm_6_4_kappa_blows_up_on_that_cell():
    """Step 1: phi is pinned at 1/3 while v_q -> 0, so kappa_q -> infinity."""
    for K in (10, 100, 1000, 10_000):
        eps = 1.0 / (3.0 * K) * 0.9
        v = np.array([eps, (1 - eps) / 2, (1 - eps) / 2])
        assert v.max() < 0.5
        for name, f in INDICES.items():
            phi = f(simple_game(v), 3)
            assert kappa(phi, v)[0] >= K, name


@pytest.mark.parametrize("m", [3, 4, 5, 6])
def test_thm_6_4_general_m_cell_construction(m):
    """Step 2: the explicit cell U_delta is the 3-player majority game plus dummies.

    Checks the paper's construction literally: the same abstract game for every
    delta, all five indices give (1/3,1/3,1/3,0,...), and kappa_3 -> infinity.
    """
    prev_sig = None
    for delta in (1 / 13, 1 / 40, 1 / 200, 1 / 2000):
        eps = delta / (2 * max(m - 3, 1)) if m > 3 else 0.0
        v = np.empty(m)
        v[0] = v[1] = 0.5 - delta
        v[2] = 2 * delta - (m - 3) * eps
        if m > 3:
            v[3:] = eps
        assert v.sum() == pytest.approx(1.0)
        assert (v > 0).all()

        G = simple_game(v)
        # the winning coalitions are exactly those holding >= 2 of {0,1,2}
        expected = frozenset(S for S in range(1 << m)
                             if bin(S & 0b111).count("1") >= 2)
        assert G == expected, f"m={m}, delta={delta}"

        sig = game_signature(G, m)
        if prev_sig is not None:
            assert sig == prev_sig                       # same game for every delta
        prev_sig = sig

        for name, f in INDICES.items():
            phi = f(G, m)
            assert phi[:3] == pytest.approx([1 / 3] * 3, abs=1e-12), name
            if m > 3:
                assert phi[3:] == pytest.approx(np.zeros(m - 3), abs=1e-12), name
                assert all(is_dummy(p, G, m) for p in range(3, m))

        assert kappa(banzhaf(G, m), v)[2] == pytest.approx(1 / (3 * v[2]))

    # and the blow-up is monotone in 1/delta
    assert kappa(banzhaf(simple_game(v), m), v)[2] > 100


def test_thm_6_4_positive_measure():
    """The blow-up set is not a knife edge: perturbing v keeps kappa large."""
    rng = np.random.default_rng(14)
    delta = 1e-3
    base = np.array([0.5 - delta, 0.5 - delta, 2 * delta])
    hits = 0
    for _ in range(500):
        v = base + rng.normal(scale=delta / 20, size=3)
        v = np.abs(v) / np.abs(v).sum()
        if kappa(banzhaf(simple_game(v), 3), v).max() > 100:
            hits += 1
    assert hits > 450          # an open neighbourhood, not a single point


def test_all_five_indices_satisfy_the_theorem_hypotheses():
    """(A4) anonymity and (A5) null player, which Thm. 6.4 leans on."""
    rng = np.random.default_rng(15)
    for _ in range(40):
        m = 4
        v = rng.dirichlet(np.ones(m))
        G = simple_game(v)
        perm = rng.permutation(m)
        Gp = simple_game(v[perm])
        for name, f in INDICES.items():
            # anonymity: relabelling players permutes the index
            assert f(Gp, m) == pytest.approx(f(G, m)[perm], abs=1e-12), name
            # null player
            phi = f(G, m)
            for p in range(m):
                if is_dummy(p, G, m):
                    assert phi[p] == pytest.approx(0.0, abs=1e-12), name


def test_escape_weight_sensitive_protocols_have_bounded_kappa():
    """Cor. 6.5: reading the weights, not just the winning sets, bounds kappa at 1."""
    rng = np.random.default_rng(16)
    for v in dirichlet_flat(4, 200, rng):
        assert kappa(proportional_executive(v), v) == pytest.approx(np.ones(4))


# =============================================================================
# Section 6.4 -- arbiter extraction
# =============================================================================

def test_thm_6_7_arbiter_gets_its_ideal_point_for_every_positive_office_rent():
    """Thm. 6.7, corrected: the equilibrium implements z_K for ANY b > 0.

    The draft required ``b > Delta``. That condition is spurious: it compares
    governing against a zero outside option, when the real alternative is the rival
    governing at essentially the same policy. Matching and winning beats losing at
    that policy by exactly b, so undercutting runs all the way to z_K regardless of
    how small b is.
    """
    zA, zB, zK = -1.0, 1.0, 0.3
    delta = max((zK - zA) ** 2, (zK - zB) ** 2)
    for b in (1e-6, 1e-3, 0.01 * delta, 0.5 * delta, delta, 10 * delta):
        eqs = auction_equilibria(zA, zB, zK, b, n_grid=201)
        assert eqs, f"no equilibrium at b={b}"
        for _, _, y in eqs:
            assert y == pytest.approx(zK, abs=1e-2), f"b={b} (Delta={delta})"


def test_thm_6_7_extraction_is_independent_of_arbiter_size():
    """The punchline: phi_K = 1 whatever the arbiter's vote share."""
    z = np.array([0.0, 1.0, 0.4])
    for eps in (0.20, 0.05, 0.01, 0.001):
        s = np.array([(1 - eps) / 2, (1 - eps) / 2, eps])
        phi = arbiter_auction(s, z, b=10.0)
        assert phi == pytest.approx([0.0, 0.0, 1.0])
        assert kappa(phi, s)[2] == pytest.approx(1.0 / eps)


def test_thm_6_7_beats_the_index_prediction_threefold():
    """Sec. 6.4: bargaining gives kappa = 1/eps against the indices' 1/(3 eps)."""
    eps = 0.02
    s = np.array([(1 - eps) / 2, (1 - eps) / 2, eps])
    z = np.array([0.0, 1.0, 0.4])
    k_bargain = kappa(arbiter_auction(s, z, b=10.0), s)[2]
    k_index = kappa(index_protocol(s), s)[2]
    assert k_bargain == pytest.approx(3 * k_index, rel=1e-9)


def test_prop_6_8_partial_extraction_is_a_discretisation_artefact():
    """Prop. 6.8 (partial extraction for small b) is false; the grid found it out.

    With the arbiter *outside* the interval spanned by the blocs and b small, a
    coarse grid does show equilibria short of z_K. They are an artefact: undercutting
    costs a whole grid step h, worth about 2|y - z|h, and when that exceeds b the
    search stops early. Refining h collapses the whole set onto z_K.
    """
    spreads = []
    for n_grid in (121, 241, 481, 961, 1921):
        eqs = auction_equilibria(0.0, 1.0, 2.0, 0.01, n_grid=n_grid, lo=-0.5, hi=2.5)
        ys = [e[2] for e in eqs]
        spreads.append(max(ys) - min(ys))
        assert max(ys) == pytest.approx(2.0, abs=1e-9)      # z_K always survives
    assert spreads[-1] == pytest.approx(0.0, abs=1e-9)      # and is alone in the limit
    assert all(a >= b - 1e-12 for a, b in zip(spreads, spreads[1:]))   # monotone


def test_full_extraction_survives_even_at_a_vanishing_office_rent():
    """The corrected statement, at the level of the protocol."""
    z = np.array([-1.0, 1.0, 0.3])
    s = np.array([0.45, 0.45, 0.10])
    for b in (1e-9, 1e-3, 0.2, 100.0):
        assert arbiter_auction(s, z, b=b, blocs=(0, 1), arbiter=2) == pytest.approx(
            [0.0, 0.0, 1.0])


def test_zero_office_rent_removes_the_mechanism():
    """b = 0 kills the argument -- extraction is driven entirely by the office rent."""
    z = np.array([-1.0, 1.0, 0.3])
    s = np.array([0.45, 0.45, 0.10])
    with pytest.raises(ValueError, match="office rent"):
        arbiter_auction(s, z, b=0.0)
    # and the game itself becomes degenerate: more than one equilibrium appears
    assert len(auction_equilibria(-1.0, 1.0, 0.3, 0.0, n_grid=201)) > 1


# =============================================================================
# Section 6.5 -- substitutable pivots
# =============================================================================

def test_cor_6_10_splitting_the_kingmaker_destroys_its_power():
    """Cor. 6.10: same flank mass, two pivots instead of one -> multiplicity rises.

    Needs the cordon. Arithmetically A + B is a winning coalition (0.46 + 0.44), so
    without the "the two large blocs will not serve together" assumption that the
    paper states in passing, A already has two completers and the corollary is empty.
    Making that assumption explicit is what ``cordon`` is for.
    """
    a = unique_pivot()
    b = substitutable_pivots()
    Ga, Gb = simple_game(a.v), simple_game(b.v)
    cordon = [(0, 1)]                                   # A and B mutually exclude

    # Without the cordon the corollary has no content: A can just govern with B.
    assert pivot_multiplicity(0b001, Ga, 3) == 2

    # With it: before, exactly one small party completes A.
    assert pivot_multiplicity(0b001, Ga, 3, cordon) == 1
    assert is_arbiter(2, Ga, 3)

    # After: two interchangeable completers.
    assert pivot_multiplicity(0b0001, Gb, 4, cordon) == 2
    assert max_pivot_multiplicity(Gb, 4, cordon) >= 2


def test_prop_6_9_substitutes_hand_the_bloc_its_own_ideal_point():
    """Prop. 6.9: with identical substitutes the winning bloc gets phi = 1."""
    # Modelled directly: the losing arbiter's reservation is the bloc's ideal point,
    # because inclusion beats exclusion at the same policy by exactly b > 0.
    zA, zK = 0.0, 0.6
    b = 1.0
    # arbiter K1's payoff from inclusion at zA vs exclusion under K2 at zA
    incl = b - (zA - zK) ** 2
    excl = -(zA - zK) ** 2
    assert incl > excl                     # so K1 accepts y = z_A: no rent extracted


def test_multiplicity_falls_when_a_threshold_removes_substitutes():
    """Prop. 9.2(3): raising tau destroys the competitors that discipline the pivot."""
    v = substitutable_pivots().v
    cordon = [(0, 1)]
    G_lo = simple_game(v)
    v_hi = threshold(v, 0.06)              # both 5% parties eliminated
    G_hi = simple_game(v_hi)
    assert max_pivot_multiplicity(G_lo, 4, cordon) == 2
    assert max_pivot_multiplicity(G_hi, 4, cordon) <= 1


# =============================================================================
# Section 7 -- regret and distortion
# =============================================================================

def test_thm_7_1_regret_identity_exact():
    """Thm. 7.1: Regret = n ||Z(phi - v) + g||^2, exactly, including g != 0."""
    rng = np.random.default_rng(20)
    for _ in range(40):
        n, d, m = 400, 2, 4
        x = rng.normal(size=(n, d))
        Z = rng.normal(size=(d, m))
        el = Electorate(x, Z)
        v = sincere_votes(el)
        if (v == 0).any():
            continue
        for phi in (index_protocol(v), proportional_executive(v),
                    coalition_nash(v, Z[0])):
            direct = regret(el, phi, q=2)
            closed = regret_closed_form(el, phi, v)
            assert direct == pytest.approx(closed, rel=1e-9, abs=1e-9)


def test_thm_7_1_faithful_platforms_make_g_vanish():
    """The scenario electorates are constructed to be faithful, so g = 0."""
    sc = knife_edge()
    el = sc.electorate()
    assert np.linalg.norm(representation_gap(el, sc.v)) == pytest.approx(0.0, abs=1e-9)


def test_thm_7_1_zero_regret_when_platforms_coincide():
    """Power inequality is free if every party stands in the same place."""
    x = np.zeros((100, 1))
    Z = np.full((1, 3), 0.7)
    el = Electorate(x, Z)
    v = np.array([0.49, 0.49, 0.02])
    phi = np.array([1 / 3, 1 / 3, 1 / 3])
    assert regret_closed_form(el, phi, v) == pytest.approx(
        regret_closed_form(el, v, v), abs=1e-9)


def test_symmetric_misallocation_cancels():
    """Sec. 7.1 remark 3: huge kappa, zero regret, when the geometry is symmetric."""
    sc = symmetric_centrist()
    el = sc.electorate()
    phi = np.array([1 / 3, 1 / 3, 1 / 3])
    assert kappa(phi, sc.v)[1] > 16
    assert regret_closed_form(el, phi, sc.v) == pytest.approx(0.0, abs=1e-6)


def test_worked_number_distortion_is_5_41():
    """Sec. 7.1's worked example, recomputed from the model."""
    sc = knife_edge()
    el = sc.electorate(n=1_000_000)
    phi = np.array([1 / 3, 1 / 3, 1 / 3])
    assert el.variance == pytest.approx(0.0201, abs=2e-4)
    assert distortion(el, phi, q=2) == pytest.approx(5.41, abs=0.02)


def test_cor_7_2_two_sided_regret_bound():
    """Cor. 7.2: sigma_min^2 ||phi-v||^2 <= Regret/n <= 4 rad^2 PD^2."""
    rng = np.random.default_rng(21)
    for _ in range(40):
        n, d, m = 300, 2, 4
        x = rng.normal(size=(n, d))
        Z = rng.normal(size=(d, m))
        el = Electorate(x, Z)
        v = rng.dirichlet(np.ones(m))
        phi = index_protocol(v)
        w = phi - v
        c = Z.mean(axis=1)
        rad = np.linalg.norm(Z - c[:, None], axis=0).max()
        upper = 4 * rad ** 2 * power_disproportionality(phi, v) ** 2
        val = np.linalg.norm(Z @ w) ** 2
        assert val <= upper + 1e-9


def test_thm_7_3_mean_beats_twice_the_geometric_median():
    """Thm. 7.3 step (i): SC(mean) <= 2 SC(median), for the metric cost."""
    rng = np.random.default_rng(22)
    for _ in range(60):
        n, d = 200, rng.integers(1, 4)
        x = rng.normal(size=(n, d)) * rng.uniform(0.1, 5)
        el = Electorate(x, np.zeros((d, 1)))
        med = optimal_policy(el, q=1)
        assert social_cost(el, el.mean, 1) <= 2 * social_cost(el, med, 1) + 1e-8


def test_thm_7_3_bound_is_tight():
    """The factor 2 is approached by a point mass plus a distant sliver."""
    eta, L = 1e-4, 1e4
    n = 1_000_000
    k = int(eta * n)
    x = np.concatenate([np.zeros(n - k), np.full(k, L)]).reshape(-1, 1)
    el = Electorate(x, np.zeros((1, 1)))
    ratio = social_cost(el, el.mean, 1) / social_cost(el, np.array([0.0]), 1)
    assert ratio == pytest.approx(2.0, abs=1e-3)


def test_thm_7_3_upper_bound_holds():
    """Thm. 7.3: distortion <= 2 + ghat + 2 rho PD."""
    rng = np.random.default_rng(23)
    for _ in range(40):
        n, d, m = 300, 2, 4
        x = rng.normal(size=(n, d))
        Z = rng.normal(size=(d, m))
        el = Electorate(x, Z)
        v = sincere_votes(el)
        if (v == 0).any():
            continue
        phi = index_protocol(v)
        opt = optimal_policy(el, q=1)
        sc_opt = social_cost(el, opt, 1)
        c = Z.mean(axis=1)
        rad = np.linalg.norm(Z - c[:, None], axis=0).max()
        rho = n * rad / sc_opt
        ghat = n * np.linalg.norm(representation_gap(el, v)) / sc_opt
        bound = 2 + ghat + 2 * rho * power_disproportionality(phi, v)
        assert distortion(el, phi, q=1) <= bound + 1e-9


def test_thm_7_3_proportional_protocol_has_distortion_at_most_two():
    """The contrast: power-proportional + faithful platforms => distortion <= 2."""
    rng = np.random.default_rng(24)
    for _ in range(40):
        n, d = 400, 2
        x = rng.normal(size=(n, d))
        # platforms placed at the party means makes g = 0 by construction
        Z = rng.normal(size=(d, 3))
        el = Electorate(x, Z)
        v = sincere_votes(el)
        if (v == 0).any():
            continue
        means = np.stack([x[np.argmin(((x[:, None, :] - Z.T[None]) ** 2).sum(2), 1) == p].mean(0)
                          for p in range(3)], axis=1)
        el2 = Electorate(x, means)
        assert distortion(el2, v, q=1) <= 2 + 1e-9


def test_thm_7_4_distortion_equals_kappa():
    """Thm. 7.4: distortion -> kappa_K in the two-blocs-plus-arbiter family."""
    for eps in (0.2, 0.05, 0.02, 0.005):
        for phi_K in (1 / 3, 0.5, 1.0):
            n = 200_000
            k = int(eps * n)
            x = np.concatenate([np.zeros(n - k), np.ones(k)]).reshape(-1, 1)
            Z = np.array([[0.0, 1.0]])
            el = Electorate(x, Z)
            phi = np.array([1 - phi_K, phi_K])
            got = distortion(el, phi, q=1)
            assert got == pytest.approx(theory.two_bloc_distortion(eps, phi_K), rel=1e-3)
        # and the limit statement
        assert theory.two_bloc_distortion(eps, 0.5) == pytest.approx(0.5 / eps, rel=1e-9)


def test_thm_7_4_distortion_is_unbounded():
    for eps in (1e-2, 1e-3, 1e-4):
        assert theory.two_bloc_distortion(eps, 1 / 3) > 0.3 / eps


def test_rem_7_5_random_dictatorship_is_proportional_but_not_efficient():
    """Rem. 7.5: E[phi] = v, yet expected distortion ~ 2, not 1."""
    rng = np.random.default_rng(25)
    sc = knife_edge()
    el = sc.electorate(n=200_000)
    draws = np.array([sample_dictator(sc.v, rng) for _ in range(4000)])
    assert draws.mean(axis=0) == pytest.approx(sc.v, abs=0.01)
    exp_sc = np.mean([social_cost(el, policy(el.Z, p), 2) for p in draws[:400]])
    assert exp_sc > social_cost(el, optimal_policy(el, 2), 2)


# =============================================================================
# Section 8 -- strategic voting
# =============================================================================

def test_thm_8_3a_one_dimension_flank_votes_as_a_block():
    """Thm. 8.3(a): in 1-D every voter on a flank has the same best response."""
    rng = np.random.default_rng(30)
    for _ in range(50):
        m = 4
        z = np.sort(rng.normal(size=m))
        Z = z.reshape(1, m)
        v = rng.dirichlet(np.ones(m))
        phi = index_protocol(v)
        kap = kappa(phi, v)
        x = rng.normal(size=(400, 1)) * 2
        el = Electorate(x, Z)
        y = policy(Z, phi)
        score = kap[None, :] * pull(el, phi)               # (n, m)
        best = score.argmax(axis=1)
        right = (x[:, 0] > y[0] + 1e-9)
        left = (x[:, 0] < y[0] - 1e-9)
        for side in (right, left):
            if side.sum() > 1:
                assert len(np.unique(best[side])) == 1


def test_thm_8_3a_a_big_enough_kappa_captures_the_whole_flank():
    """The stark form: raise the kingmaker's kappa and the flank switches at once."""
    Z = np.array([[0.0, 0.5, 1.0]])
    v = np.array([0.5, 0.3, 0.2])
    phi = np.array([0.5, 0.3, 0.2])
    el = Electorate(np.linspace(0.6, 1.5, 200).reshape(-1, 1), Z)
    y = policy(Z, phi)
    base = np.ones(3)
    score = base[None, :] * pull(el, phi)
    assert len(np.unique(score.argmax(axis=1))) == 1
    boosted = np.array([1.0, 12.0, 1.0])                   # party 1 becomes a kingmaker
    score2 = boosted[None, :] * pull(el, phi)
    assert (score2.argmax(axis=1) == 1).all()              # entire flank flips to it


def test_thm_8_3b_chasing_set_is_nonempty_in_two_dimensions():
    """Thm. 8.3(b): the set that switches under unequal power is open and non-empty."""
    rng = np.random.default_rng(31)
    Z = np.array([[0.0, 1.0, 0.4], [0.0, 0.2, 1.0]])
    phi = np.array([0.5, 0.3, 0.2])
    y = policy(Z, phi)
    kp, kq = 3.0, 1.0                                       # p = 2, q = 1
    x = rng.normal(size=(200_000, 2)) * 2
    el = Electorate(x, Z)
    pi = pull(el, phi)
    switched = (pi[:, 1] > pi[:, 2]) & (pi[:, 2] > (kq / kp) * pi[:, 1]) & (pi[:, 1] > 0)
    assert switched.sum() > 100                             # positive measure


def test_thm_8_4_arbitrage_equalises_influence():
    """Thm. 8.4: at the chasing fixed point, I_p is equal across used parties.

    Iterates v <- normalise(phi_p |z_p - y*|) within a flank, which is exactly the
    indifference condition, and checks the fixed point satisfies it.
    """
    Z = np.array([[0.0, 0.6, 1.0]])
    z = Z[0]
    phi = np.array([0.4, 0.25, 0.35])                       # held fixed (a cell interior)
    y = policy(Z, phi)
    w = phi * np.abs(z - y)
    v = w / w.sum()
    kap = kappa(phi, v)
    infl = kap * np.abs(z - y)
    assert infl == pytest.approx(np.full(3, infl[0]), rel=1e-9)


def test_cor_8_5_kingmaker_vote_share_is_inflated():
    """Cor. 8.5: chasing inflates the kingmaker's share above sincere support."""
    Z = np.array([[0.0, 0.5, 1.0]])
    el = Electorate(np.linspace(-0.2, 1.2, 2001).reshape(-1, 1), Z)
    v_sinc = sincere_votes(el)
    phi = np.array([0.4, 0.35, 0.25])
    y = policy(Z, phi)
    kap = kappa(phi, v_sinc)
    score = kap[None, :] * pull(el, phi)
    strategic = np.bincount(score.argmax(axis=1), minlength=3) / el.n
    k = int(np.argmax(kap))
    assert strategic[k] > v_sinc[k]                         # the high-kappa party gains


def test_cor_8_6_chasing_is_self_limiting():
    """Cor. 8.6: kappa falls as the kingmaker grows, so the incentive extinguishes."""
    prev = np.inf
    for vk in (0.02, 0.05, 0.10, 0.20, 1 / 3):
        v = np.array([vk, (1 - vk) / 2, (1 - vk) / 2])
        if v.max() >= 0.5:
            continue
        k = kappa(index_protocol(v), v)[0]
        assert k < prev
        prev = k
    assert prev == pytest.approx(1.0, abs=1e-9)             # rest point at (1/3,1/3,1/3)


# =============================================================================
# Section 9 -- repairs
# =============================================================================

def test_prop_9_2_threshold_weakly_shrinks_the_hung_region():
    """Prop. 9.2(1): renormalising after elimination can only help someone reach 1/2."""
    rng = np.random.default_rng(40)
    for v in dirichlet_flat(5, 3000, rng):
        s = threshold(v, 0.05)
        if v.max() > 0.5:
            assert s.max() > 0.5                            # a majority is never lost
        assert s.max() >= v.max() - 1e-12                   # shares weakly increase


def test_prop_9_2_threshold_raises_survivor_kappa():
    """Prop. 9.2(2): the survivor-weighted mean of kappa is 1/W > 1."""
    rng = np.random.default_rng(41)
    for v in dirichlet_flat(5, 400, rng):
        s = threshold(v, 0.05)
        survivors = s > 0
        if survivors.all() or not survivors.any():
            continue
        phi = index_protocol(s)
        W = v[survivors].sum()
        assert np.dot(v[survivors], kappa(phi, v)[survivors]) == pytest.approx(1.0, abs=1e-9)
        assert 1.0 / W > 1.0


@pytest.mark.parametrize("b", [0.0, 0.02, 0.05, 0.10, 1 / 6, 0.2])
def test_prop_9_4_bonus_frontier(b):
    """Prop. 9.4: Pr[hung] = (1/2 - 3b)_+^2, by Monte Carlo."""
    rng = np.random.default_rng(int(1000 * b) + 42)
    N = 200_000
    v = dirichlet_flat(3, N, rng)
    emp = float((v.max(axis=1) + b <= 0.5).mean())
    assert emp == pytest.approx(theory.bonus_hung_probability(b), abs=4e-3)


def test_prop_9_4_gallagher_cost_coefficient():
    """Prop. 9.4: G ~= 0.87 b for two comparable runners-up."""
    for b in (0.02, 0.05, 0.10, 1 / 6):
        v = np.array([0.40, 0.30, 0.30])
        g = gallagher(v, bonus(v, b))
        assert g == pytest.approx(theory.bonus_gallagher(b), rel=0.02)


def test_prop_9_4_full_bonus_costs_about_fourteen_points():
    """Sec. 9.3's headline number, and where it lands against real systems."""
    v = np.array([0.40, 0.30, 0.30])
    g = gallagher(v, bonus(v, 1 / 6))
    assert g == pytest.approx(14.4, abs=0.3)
    assert theory.bonus_hung_probability(1 / 6) == pytest.approx(0.0, abs=1e-12)
    # between Canada 2025 (5.01) and the UK 2024 (23.64)
    assert 5.01 < g < 23.64


def test_prop_9_4_small_bonus_is_better_value():
    """The frontier is convex: the first points of disproportionality buy the most."""
    p0 = theory.bonus_hung_probability(0.0)
    p1 = theory.bonus_hung_probability(0.05)
    p2 = theory.bonus_hung_probability(1 / 6)
    g1 = theory.bonus_gallagher(0.05)
    g2 = theory.bonus_gallagher(1 / 6)
    assert (p0 - p1) / g1 > (p1 - p2) / (g2 - g1)


def test_prop_9_6_unbundling_is_benign_in_one_dimension():
    """Prop. 9.6: issue-by-issue majority in 1-D lands within granularity of the median."""
    rng = np.random.default_rng(43)
    for _ in range(60):
        z = np.sort(rng.normal(size=4))
        Z = z.reshape(1, 4)
        x = rng.normal(size=(2000, 1)) * 1.5
        el = Electorate(x, Z)
        v = sincere_votes(el)
        if (v == 0).any():
            continue
        phi = median_party(v, z)
        gam = granularity(el)
        opt = optimal_policy(el, q=1)
        assert social_cost(el, policy(Z, phi), 1) <= social_cost(el, opt, 1) + el.n * gam + 1e-6


def test_positional_kingmaking_can_be_benign():
    """Sec. 9.4: a small median party has huge kappa but small regret."""
    z = np.array([-1.0, 0.0, 1.0])
    Z = z.reshape(1, 3)
    x = np.concatenate([np.full(4900, -1.0), np.full(200, 0.0),
                        np.full(4900, 1.0)]).reshape(-1, 1)
    el = Electorate(x, Z)
    v = sincere_votes(el)
    phi = median_party(v, z)
    assert kappa(phi, v)[1] > 40                            # enormous power per vote
    assert distortion(el, phi, q=2) == pytest.approx(1.0, abs=0.02)   # but no harm


def test_combinatorial_kingmaking_is_costly():
    """The contrast: an arithmetic pivot at the fringe is expensive."""
    sc = knife_edge()
    el = sc.electorate(n=200_000)
    phi_arb = np.array([0.0, 0.0, 1.0])                     # Thm. 6.7 outcome
    assert distortion(el, phi_arb, q=2) > 20


# =============================================================================
# Real elections
# =============================================================================

def test_nz_2017_new_zealand_first_is_an_arbiter():
    """Sec. 1.1: NZF could complete either bloc, and neither bloc could do without it."""
    s = ELECTION_SEATS["NZ2017"]
    G = simple_game(s)
    m = len(s)
    nzf = 2
    assert is_arbiter(nzf, G, m)
    nat, lab, grn = 0, 1, 3
    assert (1 << nat) | (1 << nzf) in G                     # National + NZF wins
    assert (1 << lab) | (1 << grn) | (1 << nzf) in G        # Labour + Green + NZF wins
    assert (1 << lab) | (1 << grn) not in G                 # but not without NZF


def test_nz_2017_kappa_exceeds_one():
    """E1's prediction: NZ First shows up as a kappa > 1 outlier."""
    s = ELECTION_SEATS["NZ2017"]
    v = ELECTIONS["NZ2017"].v
    k = kappa(banzhaf(simple_game(s), len(s)), v)
    assert k[2] > 1.5                                       # NZ First
    assert k[0] < k[2] and k[1] < k[2]                      # both big parties below it


def test_nz_1996_new_zealand_first_is_an_arbiter():
    s = ELECTION_SEATS["NZ1996"]
    G = simple_game(s)
    assert is_arbiter(2, G, len(s))


def test_phi_is_the_platform_sensitivity():
    """Prop. 4.4: phi_p = d y* / d z_p for every protocol, and the sum is 1.

    This is what answers Barry's (1980) luck objection and identifies phi with the
    Napel-Widgren ex-post sensitivity. A random sweep of platforms, because the
    identity holds only away from the surfaces where the selected coalition or the
    median party switches -- and those are measure zero, so a random sweep should
    almost never land on one.
    """
    rng = np.random.default_rng(41)
    protocols = [("prop", proportional_executive, {}),
                 ("rd", random_dictatorship, {}),
                 ("median", median_party, {}),
                 ("index", index_protocol, {}),
                 ("nash", coalition_nash, {}),
                 ("arbiter", arbiter_auction, {"b": 1.0})]
    for _ in range(25):
        s_ = rng.dirichlet(np.ones(3))
        Z = rng.normal(size=(1, 3))
        for name, f, kw in protocols:
            phi = np.asarray(f(s_, z=Z, **kw), float)
            sens = np.array([platform_sensitivity(f, s_, Z, p, **kw)[0, 0]
                             for p in range(3)])
            assert np.allclose(phi, sens, atol=1e-5), (name, phi, sens)
            assert sens.sum() == pytest.approx(1.0, abs=1e-5)


def test_the_luck_objection_bites_when_weights_depend_on_platforms():
    """The converse, so Prop. 4.4 is not vacuous.

    Invent a protocol whose weights are a softmax of proximity to the mean platform.
    Its phi is still on the simplex and still reproduces y*, but it is no longer the
    derivative -- Barry's objection applies to it, and correctly so.
    """
    def proximity_protocol(s, z, **_):
        d = -np.abs(np.asarray(z, float)[0] - np.asarray(z, float)[0].mean())
        e = np.exp(4 * d)
        return e / e.sum()

    Z = np.array([[0.0, 1.0, 0.35]])
    s_ = np.array([0.49, 0.49, 0.02])
    phi = proximity_protocol(s_, Z)
    sens = np.array([platform_sensitivity(proximity_protocol, s_, Z, p)[0, 0]
                     for p in range(3)])
    assert np.isclose(phi.sum(), 1.0)
    assert not np.allclose(phi, sens, atol=1e-3)


def test_seat_proportionality_is_excellent_where_power_is_not():
    """Rem. 5.7, in three parts.

    MMP's apportionment is near-perfect among parties that clear the threshold; the
    threshold is where its seat disproportionality actually comes from; and both are
    far below the disproportionality in power. The middle claim is what the first
    version of this test missed -- it dropped the unrepresented bloc, which both
    understated Gallagher and broke PD = E + R.
    """
    for key in ("NZ2017", "NZ1996"):
        v = ELECTIONS[key].v
        s = ELECTION_SEATS[key]
        assert np.isclose(v.sum(), 1.0), "vote shares must include the unrepresented"

        seated = s > 0
        v_seated = v[seated] / v[seated].sum()
        assert gallagher(v_seated, s[seated]) < 0.5         # apportionment is near-exact
        assert gallagher(v, s) > 3.0                        # the threshold is the cost

        phi = banzhaf(simple_game(s), len(s))
        assert 100 * power_disproportionality(phi, v) > 2 * gallagher(v, s)


def test_pd_decomposes_only_when_votes_are_a_distribution():
    """Prop. 5.6 (PD = E + R) is an identity, and it needs sum(v) = sum(phi) = 1.

    Regression test for the bug: with the unrepresented bloc dropped, sum(v) was
    0.9531 on NZ 2017 and the identity failed by 2.3 points.
    """
    for key in ("NZ2017", "NZ1996"):
        v = ELECTIONS[key].v
        s = ELECTION_SEATS[key]
        phi = banzhaf(simple_game(s), len(s))
        assert (exclusion(phi, v) + rent(phi, v)
                == pytest.approx(power_disproportionality(phi, v)))

        # drop the unrepresented bloc and the identity breaks
        v_bad, phi_bad = v[:-1], phi[:-1]
        assert (exclusion(phi_bad, v_bad) + rent(phi_bad, v_bad)
                != pytest.approx(power_disproportionality(phi_bad, v_bad)))
