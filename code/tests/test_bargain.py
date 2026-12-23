"""The bargaining game, the triad closed forms and the power measures.

Each test names the claim in the paper it checks. Closed forms are compared with the
general solver, which knows nothing about them.
"""
import numpy as np
import pytest

from kingmaker import triad
from kingmaker.bargain import Game, coalition_deal, loss, pair_deal, solve
from kingmaker.power import (floor_voting, power, random_dictator, regret,
                             social_optimum)

A, B, K = 0, 1, 2


# --- the proposer's problem ---------------------------------------------------

class TestProposer:
    def test_knapsack_matches_linear_programme(self):
        """The two-party fast path and the general LP are the same optimisation."""
        rng = np.random.default_rng(0)
        for _ in range(50):
            J = 9
            z = rng.integers(0, 2, size=(3, J)).astype(float)
            lam = rng.dirichlet(np.ones(J), size=3)
            g = Game(z=z, lam=lam, s=np.array([0.4, 0.35, 0.25]))
            cap = rng.uniform(0, 0.6)
            y = pair_deal(lam[0], lam[1], z[0], z[1], cap)
            # same problem through the LP, by adding a third partner with no constraint
            caps = np.array([0.0, cap, 10.0])
            y_lp = coalition_deal(g, 0, 0b111, caps)
            assert loss(g, y)[1] <= cap + 1e-9
            assert loss(g, y)[0] == pytest.approx(loss(g, y_lp)[0], abs=1e-7)

    def test_pivot_keeps_issues_by_comparative_advantage(self):
        """What the proposer keeps is ordered by lam_p / lam_q, not by lam_p."""
        lam_p = np.array([0.5, 0.3, 0.2])
        lam_q = np.array([0.8, 0.1, 0.1])      # q cares enormously about issue 0
        z_p, z_q = np.ones(3), np.zeros(3)
        y = pair_deal(lam_p, lam_q, z_p, z_q, cap_q=0.2)
        # p keeps issues 1 and 2 (ratios 3 and 2) and hands back issue 0 (ratio 0.625),
        # although issue 0 is the one p cares about most
        assert y[1] == 1.0 and y[2] == 1.0 and y[0] == 0.0

    def test_single_party_majority_dictates(self):
        g = Game(z=np.array([[1, 0, 1], [0, 1, 0.0]]), lam=np.full((2, 3), 1 / 3),
                 s=np.array([0.6, 0.4]))
        sol = solve(g)
        assert np.allclose(sol.y_mean, g.z[0])
        assert sol.in_gov[0] == pytest.approx(1.0) and sol.in_gov[1] == pytest.approx(0.0)


# --- the triad: closed form against the solver --------------------------------

GRID = [(0.3, 0.0), (0.3, 1.0), (0.3, 2.0), (0.0, 1.0), (0.6, 3.0), (0.1, 0.5)]


class TestTriadClosedForm:
    @pytest.mark.parametrize("b,beta", GRID)
    @pytest.mark.parametrize("delta", [0.8, 0.95, 0.99])
    def test_symmetric_equilibrium_exact_at_any_delta(self, b, beta, delta):
        """Thm (symmetric triad): the closed form is the solver's equilibrium."""
        g = triad.make(J=40, b=b, beta=beta, delta=delta)
        sol = solve(g)
        eq = triad.solve_symmetric(b, beta, delta)
        assert eq.forms and not sol.deadlock
        assert sol.eps < 1e-6
        assert sol.exp_loss[K] == pytest.approx(eq.pivot_loss(0.0, 0.0, 1 / 3), abs=2e-4)
        assert sol.V[K] == pytest.approx(eq.V_K, abs=2e-4)
        assert sol.V[A] == pytest.approx(eq.V_X, abs=2e-4)

    @pytest.mark.parametrize("b,beta", GRID)
    def test_patient_limit(self, b, beta):
        """Cor: as delta -> 1 the bloc concedes min(1/2, (1+b)/(2+beta))."""
        eq = triad.solve_symmetric(b, beta, 1 - 1e-6)
        want = min(0.5, (1 + b) / (2 + beta))
        assert triad.limit_concession(b, beta) == pytest.approx(want)
        assert eq.ell_K == pytest.approx(want, abs=1e-4)
        assert eq.ell_X == pytest.approx(want, abs=1e-4)

    def test_full_extraction_iff_rent_covers_blame(self):
        """Cor: the pivot gets its whole platform iff b >= beta * d, with d = 1/2."""
        for b in (0.1, 0.3, 0.6):
            for beta in (0.0, 0.5, 1.0, 2.0, 3.0):
                full = triad.limit_concession(b, beta) >= 0.5 - 1e-12
                assert full == (b >= beta * 0.5)

    @pytest.mark.parametrize("c,k,b,beta", [(0.2, 0.8, 0.3, 1.0), (0.2, 0.8, 0.3, 4.0),
                                           (0.1, 0.6, 0.2, 2.0), (0.2, 0.1, 0.3, 1.0),
                                           (0.3, 0.9, 0.5, 3.0)])
    def test_consensus_issues_closed_form(self, c, k, b, beta):
        """Thm with consensus issues: niche-first and contested-first, any delta."""
        for delta in (0.9, 0.99):
            g = triad.make(J=40, c=c, k=k, b=b, beta=beta, delta=delta)
            sol = solve(g)
            eq = triad.solve_symmetric(b, beta, delta, c=c, k=k)
            assert eq.forms == (not sol.deadlock)
            if eq.forms:
                assert sol.exp_loss[K] == pytest.approx(eq.pivot_loss(c, k, 1 / 3), abs=5e-4)

    def test_consensus_concessions_are_deterred_by_blame_alone(self):
        """The (b + 1 - c)/beta regime: no factor of 2 in the denominator."""
        b, c, k = 0.3, 0.2, 0.8
        for beta in (6.0, 8.0, 10.0):
            assert beta * c >= b + 1 - c
            assert triad.limit_concession(b, beta, c, k) == pytest.approx((b + 1 - c) / beta)
        # and below that, the niche demand is met in full
        assert triad.limit_concession(b, 2.0, c, k) > c

    def test_deadlock_and_government_can_coexist(self):
        """High blame: a government forms only because each bloc fears the other's."""
        g = triad.make(J=40, c=0.2, k=0.8, b=0.3, beta=4.0, delta=0.9)
        forming = solve(g)
        stuck = solve(g, init="status_quo")
        assert not forming.deadlock and stuck.deadlock
        assert forming.eps < 1e-6 and stuck.eps < 1e-6
        # the blocs are worse off in the government-forming equilibrium
        assert forming.V[A] < stuck.V[A] and forming.V[B] < stuck.V[B]

    def test_pivot_participation_bounds_the_forming_region(self):
        """A government forms iff the pivot's deal beats the status quo for the pivot."""
        for b, beta in [(0.3, 2.0), (0.3, 2.5), (0.3, 3.0), (0.3, 4.0), (0.0, 1.2), (0.0, 1.6)]:
            ell = triad.limit_concession(b, beta)
            forms = (0.5 - ell) <= (b + 0.5) / (1 + beta)
            assert triad.solve_symmetric(b, beta, 1 - 1e-6).forms == forms
            assert (not solve(triad.make(J=40, b=b, beta=beta, delta=0.999)).deadlock) == forms

    def test_recognition_washes_out_as_delta_to_one(self):
        """Cor: in the patient limit rho does not matter, so seat-proportional
        recognition is not a repair."""
        gaps = []
        for delta in (0.9, 0.99, 0.999):
            u = triad.solve_symmetric(0.3, 2.0, delta, rho_K=1 / 3).pivot_loss(0, 0, 1 / 3)
            s = triad.solve_symmetric(0.3, 2.0, delta, rho_K=0.02).pivot_loss(0, 0, 0.02)
            gaps.append(abs(u - s))
        assert gaps[0] > gaps[1] > gaps[2] and gaps[2] < 0.01

    def test_seats_enter_only_through_the_winning_sets(self):
        """Quantisation: with uniform recognition the equilibrium ignores v_K."""
        ref = solve(triad.make(J=20, b=0.3, beta=1.0, v_K=0.02, jitter=0.2))
        for v_K in (0.001, 0.1, 0.3):
            sol = solve(triad.make(J=20, b=0.3, beta=1.0, v_K=v_K, jitter=0.2))
            assert np.allclose(sol.y_mean, ref.y_mean, atol=1e-8)


# --- power --------------------------------------------------------------------

class TestPower:
    def test_success_is_power_plus_luck(self):
        g = triad.make(J=12, c=0.5, k=0.8, b=0.3, beta=1.0, jitter=0.3)
        rep = power(g)
        assert np.allclose(rep.success, rep.r + rep.luck)
        assert np.allclose(rep.S, 1.0 - solve(g).exp_loss, atol=1e-6)

    def test_random_dictator_is_power_proportional(self):
        """The benchmark: Pi_p = s_p exactly, so power per vote is 1."""
        rng = np.random.default_rng(1)
        g = Game(z=rng.integers(0, 2, (4, 8)).astype(float), lam=rng.dirichlet(np.ones(8), 4),
                 s=np.array([0.4, 0.3, 0.2, 0.1]))
        rep = power(g, random_dictator)
        assert np.allclose(rep.Pi, g.s)
        assert np.allclose(rep.kappa(s=g.s), 1.0)

    def test_majority_party_is_all_power_and_the_rest_all_luck(self):
        rng = np.random.default_rng(2)
        g = Game(z=rng.integers(0, 2, (3, 10)).astype(float), lam=rng.dirichlet(np.ones(10), 3),
                 s=np.array([0.55, 0.30, 0.15]))
        rep = power(g)
        assert rep.Pi[0] == pytest.approx(1.0) and rep.Luck[0] == pytest.approx(0.0)
        assert np.allclose(rep.Pi[1:], 0.0)
        agree = (g.lam * (g.z == g.z[0])).sum(axis=1)
        assert np.allclose(rep.S[1:], agree[1:])          # success = agreement = luck

    def test_blocs_have_no_power_under_full_extraction(self):
        """The flagship case: cordon, beta = 0. Blocs are lucky, not powerful."""
        g = triad.make(J=12, b=0.3, beta=0.0, delta=0.999, jitter=0.3)
        rep = power(g)
        assert rep.Pi[K] > 0.98
        assert abs(rep.Pi[A]) < 0.02 and abs(rep.Pi[B]) < 0.02
        assert rep.S[A] > 0.3 and rep.S[B] > 0.3          # yet they often get their way

    def test_floor_voting_denies_the_pivot_its_minority_demands(self):
        """Unbundling: on consensus issues the pivot has no power at all."""
        g = triad.make(J=12, c=0.5, k=0.8)
        rep = power(g, floor_voting)
        n3 = 6
        assert np.allclose(rep.r[K, -n3:], 0.0)           # T3: A + B outvote it
        assert np.allclose(rep.r[K, :-n3], 1.0)           # T1, T2: it is the median

    def test_regret_is_margin_weighted_disagreement(self):
        g = triad.make(J=12, c=0.5, k=0.8)
        y_opt = social_optimum(g)
        assert regret(g, y_opt) == pytest.approx(0.0)
        v = g.s
        direct = lambda y: float(v @ loss(g, y) - v @ loss(g, y_opt))
        rng = np.random.default_rng(3)
        for _ in range(20):
            y = rng.random(g.J)
            assert regret(g, y) == pytest.approx(direct(y), abs=1e-12)

    def test_full_extraction_is_optimal_without_consensus_issues(self):
        """With opposed blocs the pivot is the median on every issue, so z_K is the
        welfare optimum and extraction costs nothing; the cost is all on T3."""
        g0 = triad.make(J=12, c=0.0)
        assert np.allclose(social_optimum(g0), g0.z[K])
        g1 = triad.make(J=12, c=0.5, k=0.8, b=0.3, beta=0.0, delta=0.999)
        sol = solve(g1)
        assert regret(g1, sol.y_mean) > 0.4               # ~ c * (0.98 - 0.02 * k/c)

    def test_pivot_power_includes_the_choice_of_partner(self):
        """Reversing a contested position tips which bloc the pivot governs with, so its
        power exceeds its extraction share e = 2 l*: the solver gives about (1 + e) / 2.
        Supported by computation, not proved (Remark on partner choice)."""
        b, beta = 0.3, 2.0
        g = triad.make(J=20, c=0.0, b=b, beta=beta, delta=0.995)
        e = 2 * triad.limit_concession(b, beta)
        rep = power(g)
        assert rep.Pi[K] > e + 0.1
        assert rep.Pi[K] == pytest.approx((1 + e) / 2, abs=0.03)
        assert rep.S[K] == pytest.approx((1 + e) / 2, abs=0.03)       # success, unconditional


def test_banzhaf_with_cordons_separates_the_pivot():
    """NZ 2017 seats: seats alone give National 1/2; among coalitions the cordons allow,
    NZ First is critical in all four and the others in two each."""
    from kingmaker.games import banzhaf, banzhaf_feasible, simple_game
    s = np.array([56, 46, 9, 8, 1]) / 120
    G = simple_game(s)
    np.testing.assert_allclose(banzhaf(G, 5), [0.5, 1 / 6, 1 / 6, 1 / 6, 0], atol=1e-12)
    np.testing.assert_allclose(banzhaf_feasible(G, 5, ((0, 1), (0, 3))),
                               [0.2, 0.2, 0.4, 0.2, 0.0], atol=1e-12)
    np.testing.assert_allclose(banzhaf_feasible(G, 5), banzhaf(G, 5), atol=1e-12)


def test_power_is_invariant_to_relabelling_the_blocs():
    """Swapping the two cordoned parties swaps their power and leaves the third's alone:
    the solver has no preference between party indices."""
    from kingmaker.power import power
    rng = np.random.default_rng(3)
    z = rng.integers(0, 2, size=(3, 6)).astype(float)
    lam = rng.dirichlet(np.ones(6), size=3)
    kw = dict(s=np.array([0.4, 0.35, 0.25]), b=0.3, beta=1.0, delta=0.95, cordon=((0, 1),))
    a = power(Game(z=z, lam=lam, **kw))
    perm = [1, 0, 2]
    b = power(Game(z=z[perm], lam=lam[perm], **kw))
    np.testing.assert_allclose(b.Pi, a.Pi[perm], atol=2e-3)
    assert a.cf_n == 18 and a.cf_max_eps < 1e-3
