# evalrun-cli

A small practice project for running prompt cases against a local stub.
I built it to understand how eval loops work without calling a real model.
Each case lives in an INI file and the local stub supplies the answer.

## What it does

- Reads every section in a cases file as one case.
- Requires `prompt`, `expected`, and `stub` keys in each section.
- Sends the prompt through a local stub that returns the `stub` value.
- Scores the stub answer with the `exact` scorer.
- Prints PASS or FAIL for each case and a summary line.
- Returns exit code 0 when every case passes and 1 when something fails.

## Edge cases I handle

- A missing cases file exits with code 2.
- A case section without `prompt`, `expected`, or `stub` exits with code 2.
- An empty cases file exits with code 2.
- Exact matching is case-sensitive and does not trim whitespace.
- A blank prompt returns an empty stub answer.

## Usage

```sh
python evalrun.py examples/cases.ini --scorer exact
```

Example output:

```text
PASS greeting score=1.00
FAIL farewell score=0.00
  expected: 'bye'
  actual:   'goodbye'
summary: 1/2 passed
```

Use `--json` when another script needs the details.

## Caveats

This is a learning tool, not a full eval platform. The local stub only
returns canned text, so it does not test model behaviour. The INI parser
uses Python's configparser, which treats `[DEFAULT]` specially and folds
duplicate keys in one section. If you need trimming or case folding, add
a new scorer in `SCORERS` instead of changing `exact`.

## Tests

```sh
python -m unittest discover -s tests -v
```
