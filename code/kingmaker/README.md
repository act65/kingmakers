# kingmaker

Toy models for *Kingmakers: Power Disproportionality in Proportional Systems*
(`papers/kingmakers/`). Every numbered claim in the paper has an executable
counterpart here.

```
python -m kingmaker.demo            # reproduce the paper's headline numbers
python -m kingmaker.make_figures    # regenerate papers/kingmakers/figures/
python -m pytest tests/test_kingmaker.py -q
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
