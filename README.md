# Kingmakers

*Power disproportionality in proportional systems.* MMP allocates seats
proportionally but not power: a party with a few percent of the vote can be the
unique completer of a majority and price its support against the whole programme.
This repo holds the paper and the toy models that check it.

Split out of [`govern-mechanisms`](https://github.com/act65/govern-mechanisms)
(research-agenda item 9) in December 2026, with its git history.

## Layout

| path | what it holds |
|---|---|
| `paper/` | the LaTeX write-up: `main.tex`, `sections/`, `references.bib`, `figures/` |
| `code/kingmaker/` | the models; every numbered claim in the paper has an executable counterpart (see `code/kingmaker/README.md`) |
| `code/tests/` | `test_kingmaker.py`, `test_negotiation.py` |

## Running

```
cd paper && make                    # build main.pdf

cd code
python -m kingmaker.demo            # reproduce the paper's headline numbers
python -m kingmaker.make_figures    # regenerate paper/figures/
python -m pytest tests/ -q
```

Dependencies: `numpy`, `matplotlib`, `pytest`.
