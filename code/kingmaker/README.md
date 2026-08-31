# kingmaker

Toy models for *Kingmakers: Power Disproportionality in Proportional Systems*
(`papers/kingmakers/`). Every numbered claim in the paper has an executable
counterpart here.

```
python -m kingmaker.demo            # reproduce the paper's headline numbers
python -m kingmaker.make_figures    # regenerate papers/kingmakers/figures/
python -m pytest tests/test_kingmaker.py tests/test_negotiation.py -q
```

## Layout

| module | what it holds |
|---|---|
| `games.py` | simple games from seat shares; Banzhaf, Shapley–Shubik, Deegan–Packel, Holler, Johnston; arbiters, pivot multiplicity, ideological cordons |
| `spatial.py` | electorates, platforms, power as barycentric weight, `kappa`, `PD = E + R`, regret, distortion, marginal influence |
| `protocols.py` | the five government-formation protocols, incl. a brute-force solver for the arbiter auction |
| `apportionment.py` | threshold and majority-bonus rules; Gallagher and Loosemore–Hanby |
| `theory.py` | the paper's closed forms, isolated so the tests can attack them |
| `scenarios.py` | the configurations the paper argues from, plus NZ 1996/2017 |
| `experiments.py` | Monte-Carlo checks and the figures |
| `issues.py` | policy as a bundle of `J` binary issues; per-issue power; Lloyd's algorithm for the Level-0 party system; parties derived from their own voters |
| `negotiation.py` | the private, unordered, round-based bargaining game of §8; stationary-equilibrium solver; public-offer (Bertrand) comparison |

## Three things the code changed in the paper

Writing the tests was not a formality; it caught two errors and one gap.

**1. The `kappa` tail's validity range was wrong.** Lemma 6.3 claimed
`Pr[kappa_max >= K] = 1/(3K^2)` for `K >= 4/3`. It holds only from `K = 2`. Below
that, a party with a bare majority `v_p in (1/2, 1/K]` is a dictator with
`kappa = 1/v_p >= K`, contributing an extra `3[1/4 - (1 - 1/K)^2]`. At `K = 1.5` the
stated formula understates the truth roughly fourfold. The right-hand panel of
`hung-and-tail.png` shows the two curves separating exactly at 2.

**2. Theorem 6.7's hypothesis was spurious, and Proposition 6.8 was false.** The
draft required an office rent `b > Delta` for the arbiter to extract its ideal point,
and claimed a *partial*-extraction regime below that. Brute-forcing the offer game
shows `(z_K, z_K)` is an equilibrium for **every** `b > 0`, and the only one in the
continuum limit. The proof's error was comparing "govern" against a zero outside
option; the real alternative is *the rival governing at essentially the same policy*,
which matching beats by exactly `b`. So undercutting never stops short of `z_K`
however small `b` is. The apparent partial-extraction equilibria on a coarse grid are
a discretisation artefact — undercutting costs a whole step `h`, worth about
`2|y - z|h` — and they collapse onto `z_K` as `h -> 0`
(`test_prop_6_8_partial_extraction_is_a_discretisation_artefact`).

**3. Corollary 6.10 needs a modelling assumption the paper states only in passing.**
"Splitting the kingmaker destroys its power" compares `(0.46, 0.44, 0.10)` with
`(0.46, 0.44, 0.05, 0.05)`. But `0.46 + 0.44 > 1/2`, so arithmetically the two large
blocs can just govern together and the small party was never a monopolist. The
corollary needs *ideological* infeasibility, which lives outside the simple game
(deleting `{A,B,K}` while keeping `{A,K}` would make the game non-monotone and break
every power index). Hence `cordon` in `games.py`: a list of mutually-excluding pairs,
applied when counting pivot multiplicity but not when computing indices. NZ 2017 is
the clean illustration — National + Green was arithmetically winning at 64 seats, so
Banzhaf calls the Greens an arbiter too.

## What the model shows that the paper only asserted

- **E1/E2, on real data.** NZ 2017: Gallagher (seats vs votes) **1.92**, but PD
  (power vs votes) **23.07** — twelve times larger. NZ 1996: 2.86 against 12.16. The
  paper's headline empirical claim holds on both.
- **The threshold ledger** (`threshold-ledger.png`) is worse for thresholds than
  §9.2 argues. Over `tau` in [0, 10%] with six parties, PD and wasted votes rise
  monotonically and pivot multiplicity falls monotonically, while the hung rate
  barely moves (0.91 → 0.78). One caveat: `max_p kappa_p` *among survivors* is
  U-shaped with a minimum near 4%, because raising the bar first removes the tiny
  parties that generated the largest ratios. That statistic flatters the threshold by
  ignoring the voters it disenfranchises, whose power per vote goes to zero.


## The multi-issue rebuild (§8)

`issues.py` and `negotiation.py` are a second setting, not a refinement of the first.
The one-dimensional model cannot express what a kingmaker actually does, because
log-rolling leaves the convex hull: with `z_A = (0,0)` and `z_B = (1,1)` the hull is
the diagonal, and a coalition that trades issue 1 for issue 2 implements `(0,1)`,
which is off it. Assumption 4.9 fails and `phi` is undefined — exactly in the case of
interest. Ra'am did not move Israeli policy 4/120 of the way toward its ideal point on
everything; it got two specific things and nothing else.

Defining power **per issue** and aggregating by social salience fixes this, and
incidentally closes the `m > d+1` hole in Def. 4.2: each `phi^(j)` is in the simplex by
construction, so their salience-weighted average is too, with no hull assumption, no
affine independence, and no relation required between `m` and the dimension.

### What the negotiation game reproduces, and what it corrects

**Reproduced from disjoint assumptions.** With a cordon and `beta = 0`, every
government implements `y = z_K` *exactly* — not a compromise — and varying `v_K` from
1% to 30% leaves `phi_K` untouched, so `kappa_K` runs 75 → 2.5. Theorems 6.4 and 6.7
survive a setting that shares none of their geometry, which is the strongest evidence
available that neither depends on the one-dimensional picture.

**Corollary 6.10 overstates the "split the kingmaker" repair.** Splitting
redistributes the rent; it does not collapse it. 46/44/10 gives `phi_K = 0.750`;
46/44/5/5 gives 0.382 each — but **0.764 together**. The structural reason is a small
lemma the code prompted: if `K1` single-handedly completes `A` and `K2` single-handedly
completes `B`, then `A + K1 > 1/2` and `B + K2 > 1/2`, so the four shares exceed 1.
**No two small parties can each hold a bloc.** So the successors are inevitably
substitutes for one bloc and complements for the other, competition operates on one
side only, and the bloc needing both faces a pair with a joint veto.

**The price of privacy has a sign that depends on the cordon.** The first guess —
publicity makes rival bids provable, so it must help the pivot — is right only under a
cordon, where the blocs have no alternative to the pivot and the only provable rival
bid is the other bloc's; there the gap is non-negative across the whole `b × beta`
grid. Without a cordon, `{A, B}` is *itself* a bid, publicity makes that credible too,
and the gap ranges over roughly `[-0.17, +0.11]`. Opacity is cartel-enforcement
technology for the large parties only where they have no cartel available to enforce.

**Comparative statics, all monotone over the non-deadlocked range.** `phi_K` falls in
the blame parameter `beta`, rises in the office rent `b`, and rises in patience
`delta`. The first is a repair that is not an electoral-system change: anything making
voters attribute concessions to the party that demanded them cuts extraction. The
second says a *larger* office prize makes kingmakers worse, by buying off the blocs'
reluctance to govern at all.

### Two things to know before trusting a number

**Deadlock is an equilibrium of every such game**, and an attractor: nobody proposes,
so `V = 0`, so no offer clears anyone's floor. `V = 0` is *higher* than the governing
value of the large blocs, so a naive iteration falls into it and stays. It is also
real — Belgium 2010–11 — so the model keeps it. `solve` therefore initialises at each
party's worst feasible payoff to select the government-forming equilibrium where one
exists; `init="zero"` finds the deadlock instead, and over a modest parameter grid
both exist in a good fraction of cells. The selection is a modelling choice and is
stated as one.

**Credit assignment is a convention with real consequences.** Under the even split, a
pivot that obtains its *entire* platform still records only `phi_K = 0.75`, because a
large partner that happens to share its position on half the issues takes half the
credit for each of those. The `salience` convention weights credit by how much each
agreeing party cares, and gives a different answer. This is Def. 4.2's standing defect
— being in the room versus getting your way — finally in a place where it can be
measured rather than argued about.
