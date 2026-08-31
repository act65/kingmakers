"""Verification of the multi-issue setting and the negotiation game.

Run from the code/ directory:  python -m pytest tests/test_negotiation.py -q

Covers ``kingmaker.issues`` (policy as a bundle of issues, per-issue power, the
Level-0 party system) and ``kingmaker.negotiation`` (private unordered round-based
coalition bargaining). Each test names the claim it checks. Where the paper asserts
a comparative static, the test sweeps the parameter and demands monotonicity over
the whole range rather than checking two points.
"""
import itertools

import numpy as np
import pytest

from kingmaker.games import members, simple_game
from kingmaker.issues import (Cluster, IssueElectorate, aggregate_power,
                              all_bundles, assign, derive_parties, issue_power,
                              lloyd, loss_matrix, make_electorate,
                              optimal_bundle, social_cost, social_salience,
                              voter_losses)
from kingmaker.negotiation import (Game, Parties, controllability, deadlock,
                                   price_of_privacy, reachable_set,
                                   self_confirming, solve)

J = 12
ALT = np.array([1, 0] * (J // 2), dtype=np.int8)
ZERO = np.zeros(J, dtype=np.int8)
ONE = np.ones(J, dtype=np.int8)


def knife_edge_game(v_K=0.02, b=0.30, beta=0.0, delta=0.9, cordon=((0, 1),),
                    lam=None, z=None, **kw):
    """The 49/49/2 chamber in issue space: two opposed blocs and a small completer."""
    s = np.array([(1 - v_K) / 2, (1 - v_K) / 2, v_K])
    z = np.array([ZERO, ONE, ALT], dtype=np.int8) if z is None else np.asarray(z, np.int8)
    lam = np.full((3, J), 1 / J) if lam is None else lam
    P = Parties(z=z, lam=lam, s=s, labels=("A", "B", "K"))
    return Game(parties=P, b=b, beta=beta, delta=delta, cordon=tuple(cordon), **kw)


def toy_electorate(n=600, seed=0):
    """Two large opposed blocs plus a small, well-separated minority."""
    rng = np.random.default_rng(seed)
    clusters = [
        Cluster(mass=0.47, centre=ZERO, flip=0.10, label="left"),
        Cluster(mass=0.47, centre=ONE, flip=0.10, label="right"),
        Cluster(mass=0.06, centre=ALT, flip=0.02, label="minority"),
    ]
    return make_electorate(clusters, n, rng)


# =============================================================================
# issues.py -- the setting
# =============================================================================

class TestElectorate:
    def test_rejects_malformed_input(self):
        x = np.array([[0, 1], [1, 0]])
        with pytest.raises(ValueError):
            IssueElectorate(x=x, w=np.ones((2, 3)))            # shape mismatch
        with pytest.raises(ValueError):
            IssueElectorate(x=np.array([[0, 2]]), w=np.array([[.5, .5]]))   # not binary
        with pytest.raises(ValueError):
            IssueElectorate(x=x, w=np.ones((2, 2)))            # rows do not sum to 1

    def test_cluster_masses_must_be_a_distribution(self):
        with pytest.raises(ValueError):
            make_electorate([Cluster(0.5, ZERO)], 10, np.random.default_rng(0))

    def test_sampled_masses_match_the_mixture(self):
        el, which = toy_electorate(n=20_000, seed=1)
        got = np.array([(which == k).mean() for k in range(3)])
        # 3 sigma on a multinomial with n = 20000
        assert np.allclose(got, [0.47, 0.47, 0.06], atol=0.012)

    def test_salience_rows_are_normalised(self):
        el, _ = toy_electorate()
        assert np.allclose(el.w.sum(axis=1), 1.0)


class TestWelfare:
    def test_voter_loss_is_salience_weighted_disagreement(self):
        el, _ = toy_electorate(n=50)
        y = ALT
        want = np.array([sum(el.w[i, j] for j in range(J) if el.x[i, j] != y[j])
                         for i in range(el.n)])
        assert np.allclose(voter_losses(el, y), want)

    def test_optimal_bundle_beats_every_alternative(self):
        """Separability makes issue-by-issue weighted majority exactly optimal."""
        rng = np.random.default_rng(3)
        small = 8
        x = rng.integers(0, 2, size=(200, small))
        w = rng.dirichlet(np.ones(small), size=200)
        el = IssueElectorate(x=x.astype(np.int8), w=w)
        best = optimal_bundle(el)
        c_best = social_cost(el, best)
        for y in all_bundles(small):
            assert social_cost(el, y) >= c_best - 1e-12

    def test_social_salience_is_a_distribution(self):
        el, _ = toy_electorate()
        w = social_salience(el)
        assert np.isclose(w.sum(), 1.0) and np.all(w >= 0)


class TestLevelZero:
    def test_assign_matches_brute_force(self):
        el, _ = toy_electorate(n=100)
        Z = np.array([ZERO, ONE, ALT], dtype=np.int8)
        got = assign(el, Z)
        for i in range(el.n):
            costs = [(el.w[i] * (el.x[i] != Z[p])).sum() for p in range(3)]
            assert costs[got[i]] == pytest.approx(min(costs))

    def test_lloyd_is_a_fixed_point(self):
        """One more assign/update round must not move the answer."""
        el, _ = toy_electorate(n=400, seed=5)
        rng = np.random.default_rng(5)
        Z, a = lloyd(el, 3, rng)
        Z2 = Z.copy()
        for p in range(3):
            idx = np.flatnonzero(a == p)
            net = (el.w[idx] * (2 * el.x[idx] - 1)).sum(axis=0)
            Z2[p] = (net > 0).astype(np.int8)
        assert np.array_equal(Z, Z2)
        assert np.array_equal(assign(el, Z), a)

    def test_lloyd_beats_random_codebooks(self):
        el, _ = toy_electorate(n=400, seed=6)
        rng = np.random.default_rng(6)
        Z, a = lloyd(el, 3, rng)
        cost = float((el.w * (el.x != Z[a])).sum(axis=1).mean())
        for _ in range(30):
            R = rng.integers(0, 2, size=(3, J)).astype(np.int8)
            b = assign(el, R)
            assert float((el.w * (el.x != R[b])).sum(axis=1).mean()) >= cost - 1e-12

    def test_separated_minority_earns_its_own_party(self):
        """Separation, not mass, is what buys a small cluster a codepoint.

        The minority is 6% of the electorate but sits far from both blocs, so an
        optimal 3-party system spends a platform on it. That is the paper's point:
        MMP represents such a bloc *correctly*, and the damage is done later, at the
        bargaining stage.
        """
        el, which = toy_electorate(n=1500, seed=7)
        Z, a = lloyd(el, 3, np.random.default_rng(7))
        minority = np.flatnonzero(which == 2)
        served = a[minority]
        # the minority is concentrated on one platform, and that platform is not
        # the one serving either large bloc
        dominant = np.bincount(served, minlength=3).argmax()
        assert (served == dominant).mean() > 0.9
        for k in (0, 1):
            big = a[np.flatnonzero(which == k)]
            assert (big == dominant).mean() < 0.1


class TestDeriveParties:
    def test_platform_is_the_weighted_majority_of_own_voters(self):
        el, _ = toy_electorate(n=500, seed=8)
        Z, a = lloyd(el, 3, np.random.default_rng(8))
        z, lam, s = derive_parties(el, Z, a)
        for p in range(3):
            idx = np.flatnonzero(a == p)
            net = (el.w[idx] * (2 * el.x[idx] - 1)).mean(axis=0)
            assert np.array_equal(z[p], (net > 0).astype(np.int8))

    def test_a_party_split_on_an_issue_has_no_salience_on_it(self):
        """lam_pj = 0 exactly when p's voters cancel out on j."""
        x = np.array([[1, 0], [0, 0]], dtype=np.int8)
        w = np.full((2, 2), 0.5)
        el = IssueElectorate(x=x, w=w)
        Z = np.zeros((1, 2), dtype=np.int8)
        a = np.zeros(2, dtype=int)
        z, lam, s = derive_parties(el, Z, a, normalise=False)
        assert lam[0, 0] == pytest.approx(0.0)      # one voter each way
        assert lam[0, 1] > 0                        # both voters agree

    def test_shares_and_saliences_are_distributions(self):
        el, _ = toy_electorate(n=400, seed=9)
        Z, a = lloyd(el, 3, np.random.default_rng(9))
        z, lam, s = derive_parties(el, Z, a)
        assert np.isclose(s.sum(), 1.0)
        assert np.allclose(lam.sum(axis=1), 1.0)


class TestPerIssuePower:
    def test_bundles_enumerate_correctly(self):
        Y = all_bundles(4)
        assert Y.shape == (16, 4)
        assert len({tuple(r) for r in Y}) == 16
        assert np.array_equal(Y[0], [0, 0, 0, 0])
        assert np.array_equal(Y[5], [1, 0, 1, 0])   # 5 = 0b0101, bit j = issue j

    def test_loss_matrix_matches_brute_force(self):
        rng = np.random.default_rng(10)
        small, m = 6, 4
        z = rng.integers(0, 2, size=(m, small)).astype(np.int8)
        lam = rng.dirichlet(np.ones(small), size=m)
        Y = all_bundles(small)
        L = loss_matrix(z, lam, Y)
        for yi in rng.choice(len(Y), 20, replace=False):
            for p in range(m):
                want = sum(lam[p, j] for j in range(small) if Y[yi, j] != z[p, j])
                assert L[yi, p] == pytest.approx(want)

    def test_credit_columns_are_distributions(self):
        z = np.array([ZERO, ONE, ALT], dtype=np.int8)
        phi = issue_power([0, 2], ALT, z)
        assert np.allclose(phi.sum(axis=0), 1.0)
        assert phi[1].sum() == 0.0                  # not in the coalition

    def test_aggregate_power_lands_in_the_simplex(self):
        """The whole point of the per-issue definition: no hull, no m <= d+1."""
        rng = np.random.default_rng(11)
        for _ in range(20):
            m = rng.integers(2, 8)
            z = rng.integers(0, 2, size=(m, J)).astype(np.int8)
            C = sorted(rng.choice(m, size=rng.integers(1, m + 1), replace=False))
            y = rng.integers(0, 2, size=J).astype(np.int8)
            w = rng.dirichlet(np.ones(J))
            phi = aggregate_power(issue_power(C, y, z), w)
            assert np.isclose(phi.sum(), 1.0)
            assert np.all(phi >= -1e-12)

    def test_even_split_understates_a_pivot_that_a_partner_is_indifferent_to(self):
        """Being in the room versus getting your way, measured.

        A shares K's position on issue 0 but does not care about it; K does. The
        even-split convention hands A half the credit anyway, so it reads K's
        extraction as smaller than the salience convention does.
        """
        # both parties hold position 1 on issue 0; only party 1 cares about it
        z = np.array([[1, 1], [1, 0]], dtype=np.int8)
        lam = np.array([[0.01, 0.99], [0.99, 0.01]])
        y = np.array([1, 1], dtype=np.int8)
        even = issue_power([0, 1], y, z)
        sal = issue_power([0, 1], y, z, lam=lam, convention="salience")
        assert even[0, 0] == pytest.approx(0.5) and even[1, 0] == pytest.approx(0.5)
        assert sal[0, 0] == pytest.approx(0.01) and sal[1, 0] == pytest.approx(0.99)
        assert np.allclose(sal.sum(axis=0), 1.0)

    def test_salience_convention_needs_saliences(self):
        z = np.array([[1, 0]], dtype=np.int8)
        with pytest.raises(ValueError):
            issue_power([0], np.array([1, 0], np.int8), z, convention="salience")
        with pytest.raises(ValueError):
            issue_power([0], np.array([1, 0], np.int8), z, convention="nonsense")


# =============================================================================
# negotiation.py -- the game
# =============================================================================

class TestGameStructure:
    def test_validation(self):
        P = Parties(z=np.zeros((2, 3), np.int8), lam=np.full((2, 3), 1 / 3),
                    s=np.array([0.5, 0.5]))
        with pytest.raises(ValueError):
            Game(parties=P, delta=1.0)
        with pytest.raises(ValueError):
            Game(parties=P, b=-1)
        with pytest.raises(ValueError):
            Parties(z=np.zeros((2, 3), np.int8), lam=np.ones((2, 4)), s=np.ones(2))
        with pytest.raises(ValueError):
            Parties(z=np.zeros((2, 3), np.int8), lam=np.ones((2, 3)), s=np.ones(3))

    def test_cordon_removes_the_grand_bloc(self):
        g = knife_edge_game(cordon=())
        feas = {frozenset(members(C, 3)) for C in g.feasible_coalitions()}
        assert frozenset({0, 1}) in feas
        g2 = knife_edge_game(cordon=((0, 1),))
        feas2 = {frozenset(members(C, 3)) for C in g2.feasible_coalitions()}
        assert frozenset({0, 1}) not in feas2
        assert feas2 == {frozenset({0, 2}), frozenset({1, 2})}

    def test_minimality_is_taken_after_the_cordon(self):
        """A coalition can be minimal winning yet infeasible.

        With the cordon, {A,B} is gone, so {A,B,K} -- which is *not* minimal winning
        in the raw game, since {A,B} wins -- has to be judged against the surviving
        family. Here it still loses to {A,K}, but the ordering of the two operations
        is what the test pins down.
        """
        g = knife_edge_game(cordon=((0, 1),))
        raw = {frozenset(members(C, 3)) for C in g.minimal_feasible()}
        assert raw == {frozenset({0, 2}), frozenset({1, 2})}

    def test_recognition_probabilities_are_normalised(self):
        g = knife_edge_game(rho=np.array([2.0, 2.0, 1.0]))
        assert np.isclose(np.sum(g.rho), 1.0)


class TestExtraction:
    def test_arbiter_gets_its_exact_platform_when_blame_is_zero(self):
        """Paper Thm 6.7 in issue space: with a cordon and no accountability, the
        pivot's own bundle is implemented, not a compromise."""
        g = knife_edge_game(beta=0.0)
        for mode in ("public", "private"):
            sol = solve(g, mode)
            assert not deadlock(sol)
            for (C, yi), w in sol.gov_dist.items():
                assert np.array_equal(all_bundles(J)[yi], g.parties.z[2])

    def test_power_is_independent_of_the_kingmakers_size(self):
        """Paper Thm 6.4 (quantisation), reproduced in issue space.

        phi_K is pinned by the *structure* of the seat game, so shrinking the pivot
        from 30% to 1% of the vote leaves its power untouched and sends kappa_K to
        infinity. This is the whole scandal, and nothing about the multi-issue
        setting softens it.
        """
        phis = []
        for v_K in (0.01, 0.02, 0.05, 0.10, 0.20, 0.30):
            sol = solve(knife_edge_game(v_K=v_K), "private")
            assert not deadlock(sol)
            phis.append(sol.phi[2])
        assert np.allclose(phis, phis[0])
        kappas = [p / v for p, v in zip(phis, (0.01, 0.02, 0.05, 0.10, 0.20, 0.30))]
        assert kappas[0] > 20 * kappas[-1]

    def test_symmetric_game_gives_symmetric_power(self):
        """A regression test: breaking proposer ties by coalition index instead of
        randomising over them made this game come out (0.50, 0.33, 0.17)."""
        z = np.zeros((3, J), np.int8)
        z[0, :4] = 1
        z[1, 4:8] = 1
        z[2, 8:] = 1
        P = Parties(z=z, lam=np.full((3, J), 1 / J), s=np.full(3, 1 / 3))
        g = Game(parties=P, b=0.30, beta=0.0, delta=0.9)
        for mode in ("public", "private"):
            sol = solve(g, mode)
            assert not deadlock(sol)
            assert np.allclose(sol.phi, 1 / 3, atol=1e-9)

    def test_power_sums_to_one_whenever_a_government_forms(self):
        rng = np.random.default_rng(12)
        checked = 0
        for _ in range(25):
            m = int(rng.integers(3, 5))
            z = rng.integers(0, 2, size=(m, J)).astype(np.int8)
            s = rng.dirichlet(np.ones(m))
            P = Parties(z=z, lam=rng.dirichlet(np.ones(J), size=m), s=s)
            g = Game(parties=P, b=float(rng.uniform(0.1, 0.6)),
                     beta=float(rng.uniform(0, 1.5)), delta=0.9)
            sol = solve(g, "private")
            assert sol.converged
            if not deadlock(sol):
                assert np.isclose(sol.phi.sum(), 1.0)
                checked += 1
        assert checked > 5


class TestComparativeStatics:
    """The frictions have to move extraction in the direction the paper claims."""

    def _sweep(self, values, make, mode="private"):
        out = []
        for v in values:
            sol = solve(make(v), mode)
            assert sol.converged
            if not deadlock(sol):
                out.append((v, sol.phi[2]))
        return out

    def test_accountability_reduces_extraction(self):
        """Higher blame beta means each bloc will concede less, so the pivot takes
        less. This is the paper's non-institutional repair."""
        got = self._sweep(np.linspace(0.0, 2.0, 9),
                          lambda beta: knife_edge_game(b=0.5, beta=beta))
        assert len(got) >= 5
        phis = [p for _, p in got]
        assert all(a >= b - 1e-9 for a, b in zip(phis, phis[1:])), got
        assert phis[0] > phis[-1] + 1e-6

    def test_office_rent_increases_extraction(self):
        """A larger prize buys off the blocs' reluctance, so the pivot gets more."""
        got = self._sweep([0.15, 0.2, 0.3, 0.4, 0.5, 0.7, 1.0],
                          lambda b: knife_edge_game(b=b, beta=1.0))
        assert len(got) >= 4
        phis = [p for _, p in got]
        assert all(a <= b + 1e-9 for a, b in zip(phis, phis[1:])), got
        assert phis[-1] > phis[0] + 1e-6

    def test_patience_increases_extraction(self):
        """Delay is the only thing disciplining the pivot under private offers, so
        as delay stops hurting (delta -> 1) extraction rises."""
        got = self._sweep([0.3, 0.5, 0.7, 0.85, 0.95, 0.99],
                          lambda d: knife_edge_game(b=0.5, beta=1.0, delta=d))
        assert len(got) >= 4
        phis = [p for _, p in got]
        assert all(a <= b + 1e-9 for a, b in zip(phis, phis[1:])), got


class TestDeadlock:
    def test_deadlock_when_the_rent_cannot_cover_the_distance(self):
        """Not a solver failure: if no winning combination can agree on any bundle
        all of them prefer to the status quo, perpetual non-agreement is the
        equilibrium. Belgium 2010-11 is the real-world instance."""
        sol = solve(knife_edge_game(b=0.05, beta=3.0), "private")
        assert sol.converged and deadlock(sol)
        assert np.allclose(sol.V, 0.0)
        assert sol.expected_delay == np.inf

    def test_deadlock_is_verified_against_the_permissive_thresholds(self):
        """At zero thresholds, an agreement must give every member of some winning
        coalition a non-negative payoff. Check directly that none does."""
        g = knife_edge_game(b=0.05, beta=3.0)
        Y, L = all_bundles(J), None
        L = loss_matrix(g.parties.z, g.parties.lam, Y)
        found = False
        for C in g.feasible_coalitions():
            ok = np.ones(len(Y), bool)
            for q in members(C, 3):
                ok &= (g.b - (1 + g.beta) * L[:, q]) >= 0
            found |= bool(ok.any())
        assert not found

    def test_deadlock_is_a_second_equilibrium_even_when_a_government_could_form(self):
        """Multiplicity, and why the default initialisation is pessimistic.

        Nobody proposes -> V = 0 -> no offer clears anyone's floor -> nobody
        proposes. That is self-confirming in any game, so iterating from V = 0 finds
        it even where a government-forming equilibrium exists.
        """
        g = knife_edge_game(b=0.10, beta=0.0)
        for mode in ("private", "public"):
            assert not deadlock(solve(g, mode, init="pessimistic")), mode
            assert deadlock(solve(g, mode, init="zero")), mode

    def test_multiplicity_is_common_not_a_corner_case(self):
        """Enough of the parameter grid has both equilibria that the initialisation
        is a modelling choice, not an implementation detail."""
        both = 0
        for b in (0.1, 0.15, 0.2, 0.3, 0.5):
            for beta in (0.0, 0.5, 1.0):
                g = knife_edge_game(b=b, beta=beta)
                pess, zero = (solve(g, "private", init=i)
                              for i in ("pessimistic", "zero"))
                both += deadlock(zero) and not deadlock(pess)
        assert both >= 3

    def test_bad_init_is_rejected(self):
        with pytest.raises(ValueError):
            solve(knife_edge_game(), init="optimistic")
        with pytest.raises(ValueError):
            solve(knife_edge_game(), mode="semi-public")


class TestPrivacy:
    def test_under_a_cordon_publicity_never_helps_the_blocs(self):
        """With a cordon the blocs have no alternative to the pivot, so the only
        credible rival bid is the other bloc's and publicity is pure Bertrand in the
        pivot's favour."""
        rng = np.random.default_rng(13)
        compared = 0
        for _ in range(25):
            g = knife_edge_game(b=float(rng.uniform(0.2, 0.8)),
                                beta=float(rng.uniform(0.0, 1.0)),
                                cordon=((0, 1),))
            r = price_of_privacy(g)
            if deadlock(r["public"]) or deadlock(r["private"]):
                continue
            assert r["public"].phi[2] >= r["private"].phi[2] - 1e-9
            compared += 1
        assert compared >= 8

    def test_without_a_cordon_publicity_can_arm_the_blocs_instead(self):
        """The sign reverses, because {A, B} is itself a bid and publicity makes it
        credible. So opacity protects the large parties only where they have no
        cartel available to enforce -- which is precisely what a cordon creates.
        """
        gaps = []
        for b in (0.2, 0.3, 0.4, 0.5, 0.7):
            for beta in (0.0, 0.5, 1.0):
                r = price_of_privacy(knife_edge_game(b=b, beta=beta, cordon=()))
                if deadlock(r["public"]) or deadlock(r["private"]):
                    continue
                gaps.append(r["public"].phi[2] - r["private"].phi[2])
        assert min(gaps) < -1e-6, gaps      # publicity can hurt the pivot
        assert max(gaps) > 1e-6, gaps       # and can still help it

    def test_a_veto_player_makes_privacy_worthless(self):
        """With a cordon the pivot sits in every possible government, so it risks no
        exclusion and delay costs it almost nothing. Its private continuation value
        is already near the Bertrand ceiling, and publicity adds nothing.
        """
        r = price_of_privacy(knife_edge_game(b=0.30, beta=0.0))
        assert np.allclose(r["d_phi"], 0.0, atol=1e-9)

    def test_privacy_bites_when_the_pivot_can_be_excluded(self):
        """Drop the cordon and the two blocs can govern together, so the pivot faces
        real exclusion risk -- and now what it can prove about rival offers matters.
        """
        g = knife_edge_game(b=0.30, beta=0.0, cordon=())
        r = price_of_privacy(g)
        assert not deadlock(r["public"]) and not deadlock(r["private"])
        assert r["public"].phi[2] != pytest.approx(r["private"].phi[2])


class TestRepairs:
    def test_formateur_lottery_reduces_extraction(self):
        """rho proportional to seats is the Snyder-Ting-Ansolabehere repair, and in
        this model it is a one-line change to the recognition rule."""
        uniform = solve(knife_edge_game(b=0.5, beta=0.5), "private")
        s = np.array([0.49, 0.49, 0.02])
        by_seats = solve(knife_edge_game(b=0.5, beta=0.5, rho=s), "private")
        assert not deadlock(uniform) and not deadlock(by_seats)
        assert by_seats.phi[2] < uniform.phi[2]

    def test_no_two_small_parties_can_each_hold_a_bloc(self):
        """Splitting the kingmaker cannot work symmetrically.

        If K1 single-handedly completes A and K2 single-handedly completes B then
        A + K1 > 1/2 and B + K2 > 1/2, so the four shares exceed 1. At most one bloc
        ever gets a completer of its own -- which is why the successors end up
        complements rather than substitutes.
        """
        rng = np.random.default_rng(14)
        for _ in range(3000):
            s = rng.dirichlet(np.ones(4))
            A, B, K1, K2 = s
            assert not (A + K1 > 0.5 and B + K2 > 0.5)
            assert not (A + K2 > 0.5 and B + K1 > 0.5)

    def test_splitting_the_kingmaker_redistributes_rather_than_collapses(self):
        """Paper Cor. 6.10 claims the rent collapses. It does not.

        46/44/10 against 46/44/5/5 with the same platform for the successors. Each
        successor takes less than the undivided pivot did, but the total taken does
        not fall -- because K1 and K2 are substitutes for A and *complements* for B,
        which needs both of them.
        """
        one = knife_edge_game(v_K=0.10, z=[ZERO, ONE, ALT], b=0.30, beta=0.0)
        one.parties.s[:] = [0.46, 0.44, 0.10]
        s_one = solve(one, "private")

        z4 = np.array([ZERO, ONE, ALT, ALT], dtype=np.int8)
        P4 = Parties(z=z4, lam=np.full((4, J), 1 / J),
                     s=np.array([0.46, 0.44, 0.05, 0.05]),
                     labels=("A", "B", "K1", "K2"))
        g4 = Game(parties=P4, b=0.30, beta=0.0, delta=0.9, cordon=((0, 1),))
        s_two = solve(g4, "private")

        assert not deadlock(s_one) and not deadlock(s_two)
        each = s_two.phi[2]
        total = s_two.phi[2] + s_two.phi[3]
        assert each < s_one.phi[2] - 1e-6            # per party, the take falls
        assert total >= s_one.phi[2] - 1e-6          # in total, it does not

    def test_split_successors_are_complements_for_the_smaller_bloc(self):
        """The structural reason the rent survives the split."""
        s = np.array([0.46, 0.44, 0.05, 0.05])
        G = simple_game(s)
        win = lambda *ps: sum(1 << p for p in ps) in G
        assert win(0, 2) and win(0, 3)               # A can take either alone
        assert not win(1, 2) and not win(1, 3)       # B can take neither alone
        assert win(1, 2, 3)                          # B needs both


class TestSolver:
    def test_converges_across_a_parameter_grid(self):
        grid = itertools.product((0.0, 0.5, 1.0, 2.0), (0.1, 0.3, 0.5, 0.8),
                                 ("public", "private"))
        for beta, b, mode in grid:
            sol = solve(knife_edge_game(b=b, beta=beta), mode)
            assert sol.converged, (beta, b, mode)

    def test_is_deterministic(self):
        g = knife_edge_game(b=0.4, beta=0.5)
        a, b = solve(g, "private"), solve(g, "private")
        assert np.allclose(a.V, b.V) and np.allclose(a.phi, b.phi)

    def test_expected_delay_matches_the_formation_probability(self):
        sol = solve(knife_edge_game(b=0.4, beta=0.5), "private")
        assert sol.expected_delay == pytest.approx((1 - sol.form_prob) / sol.form_prob)

    def test_credit_convention_is_threaded_through(self):
        lam = np.full((3, J), 1 / J)
        lam[0] = np.r_[np.full(J // 2, 1.9 / J), np.full(J // 2, 0.1 / J)]
        lam[0] /= lam[0].sum()
        g = knife_edge_game(b=0.3, beta=0.0, lam=lam)
        even = solve(g, "private", convention="even")
        sal = solve(g, "private", convention="salience")
        assert np.isclose(sal.phi.sum(), 1.0)
        assert not np.allclose(even.phi, sal.phi)


# =============================================================================
# Controllability: power as what a party could have brought about
# =============================================================================

class TestControllability:
    def test_a_cordon_leaves_the_large_blocs_with_no_policy_power_at_all(self):
        """The headline, and the reason a counterfactual measure is worth having.

        phi says the two blocs hold 12.5% of the power each. Every counterfactual
        says they hold none: their reachable set is the single bundle z_K, they can
        move no issue, and flipping their own platform moves nothing. That gap is
        Barry's (1980) luck objection made concrete -- phi is crediting them for an
        outcome they had no capacity to alter.
        """
        g = knife_edge_game(beta=0.0)
        sol = solve(g, "private")
        c = controllability(g, sol)
        for p in (0, 1):
            assert c.reach[p] == 1
            assert c.omega_policy[p] == pytest.approx(0.0)
            assert c.sensitivity[p] == pytest.approx(0.0)
            assert sol.phi[p] > 0.1                    # ...yet phi credits them
        assert c.reach[2] == 2 ** J
        assert c.omega_policy[2] == pytest.approx(1.0)

    def test_removing_the_cordon_gives_the_blocs_their_control_back(self):
        base = knife_edge_game(beta=0.0)
        free = knife_edge_game(beta=0.0, cordon=())
        cb = controllability(base, solve(base, "private"), with_sensitivity=False)
        cf = controllability(free, solve(free, "private"), with_sensitivity=False)
        for p in (0, 1):
            assert cb.reach[p] == 1 and cf.reach[p] > 1000
            assert cf.omega_policy[p] > cb.omega_policy[p]

    def test_office_and_policy_control_come_apart(self):
        """Under a cordon the blocs control whether they govern but not what the
        government does -- Prop. 5.6's centrist-takes-office prediction, measured."""
        g = knife_edge_game(beta=0.0)
        c = controllability(g, solve(g, "private"), with_sensitivity=False)
        for p in (0, 1):
            assert c.omega_policy[p] == pytest.approx(0.0)
            assert c.omega_office[p] > 0.1

    def test_controllability_is_not_conserved(self):
        """The design decision, pinned as a test. phi sums to 1 by construction;
        Omega does not, and must not be normalised -- an unconserved measure is what
        distinguishes 'everyone has control' from 'one party has all of it'."""
        g = knife_edge_game(beta=0.0, cordon=())
        sol = solve(g, "private")
        c = controllability(g, sol, with_sensitivity=False)
        assert np.isclose(sol.phi.sum(), 1.0)
        assert c.omega_policy.sum() > 2.0

    def test_reachable_sets_are_monotone_in_the_partners_floor(self):
        """Lower acceptance floors mean more bundles a proposer can pass."""
        loose = knife_edge_game(b=0.7, beta=0.0)
        tight = knife_edge_game(b=0.2, beta=0.0)
        for g in (loose, tight):
            assert not deadlock(solve(g, "private"))
        rl = len(reachable_set(loose, solve(loose, "private"), 2))
        rt = len(reachable_set(tight, solve(tight, "private"), 2))
        assert rl >= rt


# =============================================================================
# Montero's self-confirming criterion
# =============================================================================

class TestSelfConfirming:
    def test_power_responds_to_the_recognition_rule(self):
        """Non-vacuity: if phi ignored rho, every vector would be a fixed point."""
        g = knife_edge_game(b=0.3, beta=0.0)
        out = []
        for rho in (np.full(3, 1 / 3), np.array([0.49, 0.49, 0.02]),
                    np.array([0.05, 0.05, 0.90])):
            s = solve(knife_edge_game(b=0.3, beta=0.0, rho=rho), "private")
            assert not deadlock(s)
            out.append(s.phi[2])
        assert max(out) - min(out) > 0.1

    def test_seat_proportional_recognition_is_never_self_confirming(self):
        """Montero (2006) calls an index self-confirming if, used as the recognition
        vector, it reproduces itself as the equilibrium payoff vector. The seat share
        never is here -- so even a protocol engineered to recognise parties in
        proportion to their seats does not deliver power in proportion to seats.
        That is the paper's thesis restated as a fixed-point failure.
        """
        checked = 0
        for b in (0.2, 0.3, 0.5, 0.8):
            for beta in (0.0, 0.5, 1.0):
                for cordon in (((0, 1),), ()):
                    g = knife_edge_game(b=b, beta=beta, cordon=cordon)
                    r = self_confirming(g)
                    if r["reason"] == "deadlock":
                        continue
                    checked += 1
                    assert not r["start_is_fixed"], (b, beta, cordon)
        assert checked >= 10

    def test_formateur_lottery_by_seats_cuts_the_pivots_take(self):
        """rho proportional to seats against uniform rho -- the Snyder-Ting-
        Ansolabehere repair, quantified in this protocol."""
        s = np.array([0.49, 0.49, 0.02])
        uni = solve(knife_edge_game(b=0.3, beta=0.0), "private")
        seat = solve(knife_edge_game(b=0.3, beta=0.0, rho=s), "private")
        assert not deadlock(uni) and not deadlock(seat)
        assert seat.phi[2] < uni.phi[2] - 0.1

    def test_self_confirming_reports_deadlock_rather_than_a_bogus_limit(self):
        r = self_confirming(knife_edge_game(b=0.05, beta=3.0))
        assert r["reason"] == "deadlock" and r["limit"] is None
