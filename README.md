# Kingmakers

*Power and luck in proportional parliaments.* MMP allocates seats in proportion to
votes, but not power: a small party that two larger blocs both need can choose the
government and much of its programme. This repo holds the paper and the code behind it.

The paper defines a party's power as the extent to which the policy outcome depends on
what the party wants (counterfactual responsiveness, after Napel and Widgrén), splits
success into power and luck, solves government formation between two blocs and a pivot
in closed form, and simulates the rest.

Split out of [`govern-mechanisms`](https://github.com/act65/govern-mechanisms)
(research-agenda item 9) in December 2026, with its git history.

## Layout

| path | what it holds |
|---|---|
| `paper/` | the LaTeX write-up: `main.tex`, `sections/`, `references.bib`; `figures/` and `generated/` are written by `code/experiments/figures.py` |
| `code/kingmaker/` | the models (see `code/kingmaker/README.md`) |
| `code/experiments/` | `run.py` (cached, resumable experiments writing `results/*.json`), `figures.py` (figures, tables and every number quoted in the text), `all.sh` |
| `code/tests/` | `test_bargain.py` checks the paper's results; the other two files test the earlier draft's models |
| `results/` | experiment outputs the paper is generated from |

## Running

```
uv run pytest -q                                        # tests
sh code/experiments/all.sh 8                            # all experiments, 8 workers (hours)
uv run python code/experiments/figures.py               # figures, tables, numbers
cd paper && make                                        # build main.pdf
```

Dependencies are in `pyproject.toml` (`numpy`, `scipy`, `matplotlib`; `pytest` for tests).
