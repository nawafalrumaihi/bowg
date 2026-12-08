# Contributing to BOWG

Thanks for your interest. BOWG is a small research project, so the most valuable contributions are careful ones: a question about a result, a bug report with a reproducible example, a new source of ground truth, or a well-designed experiment.

By taking part you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Ways to contribute

- **Report a bug or a wrong value.** Open an issue with the request you made, what you got and what you expected.
- **Question a result.** If a number in the docs looks wrong or overclaimed, open an issue. Retractions are part of how this project works (see `docs/EXPERIMENTS.md`).
- **Propose an experiment.** Use the experiment issue template: question, hypothesis, what result would falsify it, and the data needed.
- **Add ground truth.** Open temperature observations in Bahrain beyond the airport are the project's biggest gap.

## Setting up

Needs Python 3.11.

```bash
git clone https://github.com/nawafalrumaihi/bowg.git && cd bowg
python3.11 -m venv .venv && .venv/bin/pip install -r requirements.txt -e .
.venv/bin/python -m unittest discover -s tests -v     # offline tests (no network)
.venv/bin/python -m phase1.smoke_test                  # live end-to-end check (needs internet)
```

## Making a change

1. Branch from `main` and open a pull request. `main` is protected: changes land only through pull requests that pass the tests.
2. Keep each pull request to one purpose, and explain *why* in its description.
3. Run the offline tests. If you change the API's behaviour, add or update a test in `tests/`.
4. If you change a number the README states, update the README in the same pull request.

## Experiments

Every experiment follows the same protocol, so results can be trusted:

1. **Before running:** add an entry to `docs/EXPERIMENTS.md` with the question, the method, and your prediction.
2. **Run it** with a script in `phase1/experiment_*.py` that anyone can rerun.
3. **Record the result whether or not it supports the hypothesis.** If it overturns an earlier verdict, retract that verdict explicitly; don't edit it away.
4. Validate out of sample (e.g. leave one year out). Never score a correction on the data it was trained on.

## Project rules

- **Minimal stack.** New dependencies, services and data sources need a written entry in `docs/DECISIONS.md`, agreed in the pull request.
- **Don't commit data.** Caches go in `phase1/cache/` (gitignored) and must be regenerable by a script.
- **Credit everyone.** Any new data source, paper, dataset or tool gets an entry in [`CREDITS.md`](CREDITS.md), with the citation or notice its licence asks for, in the same pull request that first uses it. Verify DOIs resolve. People who help (data providers, reviewers, contributors) are credited by name with their permission.
- **Honesty over polish.** State the scope and uncertainty of any claim. A result that only holds at one station, in one season, says so.

## Licensing of contributions

Code contributions are licensed under [MIT](LICENSE); documentation and data under [CC BY 4.0](LICENSE-DOCS.md), the same as the rest of the project.
