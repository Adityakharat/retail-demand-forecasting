# Development

Create a branch, install `python -m pip install -e ".[dev]"` and run `python -m pytest -q`.
Add a regression test when changing a temporal split, diagnostic evidence rule or data-cleaning rule.
Keep raw data, credentials, private records and virtual environments out of Git.
Describe whether a change affects the evaluation protocol or invalidates previous metrics.
Use a fresh held-out dataset when iterating on model performance after inspecting the existing test results.
