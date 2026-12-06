# Agent guide

Instructions for AI coding agents working in this repository. Human contributors
may find it useful too.

## What this is

`pyeia-client` is a small, typed Python wrapper around the U.S. Energy Information
Administration (EIA) API v2. It authenticates with an API key, walks the API's
route tree, inspects a dataset's facets/frequencies/columns, and pulls its rows
into tidy pandas DataFrames — paginating past the 5000-row limit — with
CSV/Excel/Parquet/JSON export, incremental updates and a python-fire CLI.

Layout:

- `src/eia_api/`: the package (`core.py` is the whole implementation;
  `__init__.py` re-exports; `__main__.py` enables `python -m`).
- `tests/`: network-mocked pytest suite (no API calls).
- `outputs/`: default destination for CLI extracts (contents gitignored).

## Setup

Managed with [uv](https://docs.astral.sh/uv/). One command:

```bash
uv sync
```

`.python-version` pins the local environment to Python 3.12, the supported
floor. CI runs the checks there by setting `UV_PYTHON` for the job. Keep that
variable. A `--python` flag on `uv sync` alone does not hold, because the next
`uv run` reads `.python-version` and rebuilds `.venv` on 3.12.

Run anything through `uv run` (the console script lives in `.venv`):

```bash
uv run pyeia-client browse
uv run python -m eia_api --help
```

Live use needs a free API key in the `EIA_API_KEY` environment variable
(register at https://www.eia.gov/opendata/). The test suite does not need one.

## Quality gate (must pass before every commit)

CI runs exactly these; run them locally first:

```bash
uv run ruff check .
uv run ruff format --check .
uv run codespell src tests README.md CHANGELOG.md
uv run deptry src
uv run interrogate -c pyproject.toml src tests         # docstring coverage >= 95%
uv run mypy                                             # strict
uv run pytest                                           # also checks pyproject == CITATION
```

`uv run pytest` also enforces test coverage >= 92% (`fail_under` in
`[tool.coverage.report]`).

Do not weaken the gate to make it pass. Fix the code, or if a rule is genuinely
wrong for a case, add a narrowly-scoped ignore with a comment explaining why.

## Conventions

- **Docstrings**: verbose Google style: a summary line, an explanatory
  paragraph, then typed `Args:` / `Returns:` / `Raises:`. Every public and most
  private functions are documented; `interrogate` and the ruff `D`/`DOC` rules
  enforce this. Comment non-obvious lines.
- **Typing**: `mypy --strict` must pass; annotate everything. `from __future__
  import annotations` is on.
- **Exceptions**: assign the message to a `msg` variable, then `raise` (ruff
  `EM`). User-facing messages are fine.
- **HTTP**: every request goes through the single `EIA._request` choke point,
  which handles the API's top-level `error` field. Tests mock that
  method (or `session.get`); never hit the network in tests.
- **Secrets**: the API key is never logged or written to a file. Keep it that
  way.
- **No response cache**: the package keeps no copy of API answers on disk;
  every call goes to the API (provider terms restrict storing their content).
  Do not add one back. The only memo is the per-client, in-memory route
  metadata (`_meta_cache`), which saves a metadata request on every
  `get_data` call. Files are written only when the user asks (`to_*`,
  `update_csv`, `--out`).
- **Line length**: formatter targets 88; `E501` allows up to 150.
- **Imports**: fire is imported lazily (inside wrapkit's CLI helpers) on purpose.
- **Shared plumbing**: logging and redaction, the throttle,
  tidy/polars helpers, incremental updates, writers and Fire helpers come from
  [wrapkit](https://github.com/hmorao95/wrapkit), installed from PyPI within
  the range set in `pyproject.toml`. Fix shared bugs there, release it, then
  update the lock (and the range for a new minor version).

## Tests

- Never hit the network. Feed a synthetic API by monkeypatching `EIA._request`,
  or stub `session.get` with a fake response. See the `client` fixture and
  `_fake_request` in `tests/test_eia_api.py`.
- CLI tests drive fire directly: `fire.Fire(cli, command=[...])`.
- Add tests for every new behavior; keep coverage healthy.

## Dependencies

- Add runtime deps with `uv add <pkg>`; dev/typing deps go in the `dev`/`typing`
  groups in `pyproject.toml`.
- A dependency used only at runtime by pandas (e.g. `openpyxl`, `pyarrow`) must
  be added to `[tool.deptry.per_rule_ignores] DEP002`, since it is not imported
  directly.

## Citation and data terms

Keep `CITATION.cff` and the README citation in step with each release (the
author e-mail is the GitHub no-reply address), and keep the README "Data and
terms" section true: the MIT License covers the code only, EIA's public-domain
terms, credit line and API terms of service are stated, and nothing that EIA's
terms forbid redistributing is committed or shipped in the package.

## Git and releases

- Work on a branch (`feature/…`, `fix/…`, `chore/…`), open a PR, and squash-merge
  once CI is green. Reference issues with `Closes #N`.
- **Commit as the repo owner.** Do not skip hooks or bypass signing.
- **Releasing** (SemVer): after merging to `main`,
  1. move the `[Unreleased]` changelog items under a new `## [X.Y.Z] - <date>`
     section and update the compare links at the bottom;
  2. bump the version in **`pyproject.toml`**, **`CITATION.cff`**, the README
     citation line, and **`uv.lock`** (`uv lock`);
  3. commit, push, wait for CI;
  4. `git tag -a vX.Y.Z` and `gh release create vX.Y.Z`.
- The package is published to PyPI as `pyeia-client`: a published GitHub release
  triggers `.github/workflows/publish.yml` (uv build + `uv publish` via PyPI
  Trusted Publishing, no token). The workflow can also be run by hand.
