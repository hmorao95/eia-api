# pyeia-client

[![PyPI](https://img.shields.io/pypi/v/pyeia-client.svg)](https://pypi.org/project/pyeia-client/)
[![CI](https://github.com/hmorao95/pyeia-client/actions/workflows/ci.yml/badge.svg)](https://github.com/hmorao95/pyeia-client/actions/workflows/ci.yml)
[![Docs](https://github.com/hmorao95/pyeia-client/actions/workflows/docs.yml/badge.svg)](https://hmorao95.github.io/pyeia-client/)
[![Python](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org/downloads/)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Checked with mypy](https://img.shields.io/badge/mypy-checked-2a6db2.svg)](https://mypy-lang.org/)
[![pre-commit](https://img.shields.io/badge/pre--commit-enabled-brightgreen?logo=pre-commit)](https://github.com/pre-commit/pre-commit)
[![Keep a Changelog](https://img.shields.io/badge/changelog-Keep%20a%20Changelog-orange.svg)](https://github.com/hmorao95/pyeia-client/blob/main/CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](https://github.com/hmorao95/pyeia-client/blob/main/LICENSE)

A small, dependency-light Python wrapper around the U.S. Energy Information
Administration (EIA) [API v2](https://www.eia.gov/opendata/).

The EIA publishes electricity, petroleum, natural gas, coal, nuclear and
renewables statistics behind a single versioned REST API. It is organised as a
*tree of routes* rather than a flat list of series: parent routes list child
routes, and each dataset exposes a `/data` endpoint plus metadata describing its
value columns, facets (filtering dimensions) and frequencies. Every response is
capped at 5000 rows. This wrapper handles that for you:

- Walks the route tree so you can discover datasets, their facets and their
  value columns from Python or the command line.
- Fetches a dataset into a tidy `pandas` DataFrame, **paginating automatically**
  past the 5000-row limit and encoding facet filters for you.
- Coerces value columns to numbers and adds a parsed `date` column alongside the
  API's native `period` label (year, month, quarter, date or hour). Hours are
  in UTC; `local-hourly` labels such as `2024-11-03T01-05` are converted to UTC.
- Exports straight to CSV/Excel/Parquet/JSON, and keeps a long CSV current with
  incremental upserts (append new periods, overwrite revisions).
- Stores nothing on disk by itself: every call goes to the API, and only the
  files you ask for (`to_csv`, `update_csv`, `--out`, ...) are written.

You need a free EIA API key — register at <https://www.eia.gov/opendata/>. The
wrapper reads it from the `EIA_API_KEY` environment variable (or a constructor
argument); it is never logged or written to disk.

## Quickstart

New to Python tooling? These steps take you from nothing to a spreadsheet of
energy data. You need [git](https://git-scm.com/downloads) and
[uv](https://docs.astral.sh/uv/) (a fast Python package manager) installed.

Install uv if you do not have it:

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
```

```powershell
# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Then:

```bash
# 1. Get the code
git clone https://github.com/hmorao95/pyeia-client.git
cd pyeia-client

# 2. Install it (uv creates a .venv and pulls dependencies; no manual Python setup)
uv sync

# 3. Tell the wrapper your free API key (get one at https://www.eia.gov/opendata/)
export EIA_API_KEY=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx   # PowerShell: $env:EIA_API_KEY="..."

# 4. Explore the catalog: top-level routes, then drill in
uv run pyeia-client browse
uv run pyeia-client browse electricity
uv run pyeia-client facets electricity/retail-sales

# 5. Save a series to a CSV you can open in Excel
uv run pyeia-client to-csv price.csv --route electricity/retail-sales --data price \
    --frequency monthly --facets '{"stateid": "CO", "sectorid": "RES"}'
```

A bare output filename is written into an `outputs/` folder under the current
directory (so `price.csv` becomes `outputs/price.csv`). In a clone, that
folder's contents are gitignored, so extracts stay out of version control. Pass a path
with a directory (e.g. `data/price.csv` or an absolute path) to write elsewhere.

See [Reference](https://github.com/hmorao95/pyeia-client#reference) for the full list of commands and options.

To install the library into your own Python environment instead, install it
from [PyPI](https://pypi.org/project/pyeia-client/):

```bash
uv add pyeia-client                # in a uv project
pip install pyeia-client           # or with pip
pip install "pyeia-client[polars]" # with the optional polars output
```

Requires Python 3.12 or newer.

> Note: the `pyeia-client` command lives inside the project's `.venv`, which is why
> each command starts with `uv run`. If you skip `uv run` and get "command not
> found", that is the reason. To get a global command, see
> [Command line](https://github.com/hmorao95/pyeia-client#command-line) below.

## Usage from Python

`get_data()` returns a [pandas](https://pandas.pydata.org/) DataFrame, the
standard table type for data work in Python.

```python
from eia_api import EIA

eia = EIA()  # reads EIA_API_KEY from the environment

# Discover: walk the route tree, then inspect a dataset
eia.browse()  # electricity, petroleum, natural-gas, ...
eia.browse("electricity")  # child routes under electricity
eia.data_columns(
    "electricity/retail-sales"
)  # value columns: price, revenue, sales, ...
eia.facets("electricity/retail-sales")  # filtering dimensions: stateid, sectorid
eia.facet_values("electricity/retail-sales", "stateid")  # CO, CA, TX, ...

# Fetch: tidy long DataFrame, paginated automatically
eia.get_data(
    "electricity/retail-sales",
    data="price",
    facets={"stateid": "CO", "sectorid": ["RES", "COM"]},
    frequency="monthly",
    start="2015-01",
    end="2024-12",
)

# One-liner to CSV or Excel
eia.to_csv(
    "retail_price.csv",
    route="electricity/retail-sales",
    data="price",
    facets={"stateid": "CO"},
    frequency="monthly",
)
eia.to_excel("retail_price.xlsx", route="electricity/retail-sales", data="price")

# Incremental update: only append periods newer than what's already saved
# (and overwrite any values EIA has since revised).
eia.update_csv(
    "retail_price.csv",
    route="electricity/retail-sales",
    data="price",
    facets={"stateid": "CO"},
    frequency="monthly",
)
```

What the arguments mean:

- `route` is the dataset path, e.g. `"electricity/retail-sales"` (browse to find
  it). A trailing `/data` is optional — the wrapper adds it.
- `data` names the value column(s) to return (see `data_columns()`). Pass a
  single name as a string, several as a list. **Omit it to request every value
  column** the dataset exposes.
- `facets` filters by dimension: a mapping of facet id to one value or a list of
  values (see `facets()` / `facet_values()`). Omit for no filter.
- `frequency` picks the periodicity (see `frequencies()`), e.g. `"monthly"`,
  `"annual"`, `"daily"`.
- `start` and `end` are inclusive period bounds in the dataset's own format
  (`"2015"`, `"2015-01"`, `"2015-01-01"`).
- `max_rows` caps how many rows are fetched; by default the whole result is
  paginated in.

The tidy frame has a parsed `date` column first, then the API's `period`, the
facet columns, and each requested value column with its `<column>-units`
companion. That default never changes; `tidy=True` and `as_polars=True` (below)
are opt-in.

### Tidy output

Pass `tidy=True` to `get_data` (or any writer, `update_csv` or the CLI's
`--tidy`) for a standard long shape with exactly these columns:

| Column | Type | Content |
|---|---|---|
| `date` | `datetime64[ns]` | Period start (year → 1 Jan, quarter → first month, ...) |
| facet ids, e.g. `stateid`, `sectorid` | string | One column per facet, snake_case, codes |
| `<facet>_name`, e.g. `stateid_name` | string | The facet's label, where the API sends one |
| `variable` | string | The measure id (`price`, `sales`, ...) |
| `value` | float64 | The number; non-numeric cells become NaN, rows kept |
| `unit` | string | From the `<measure>-units` column; `<NA>` when absent |

Each requested measure becomes its own block of rows, so
`data=["price", "sales"]` gives two rows per observation. Rows are sorted by the
dimensions, then `date`; the raw `period` is dropped.

```python
eia.get_data("electricity/retail-sales", data=["price", "sales"], tidy=True)
# columns: date, stateid, stateid_name, sectorid, sectorid_name,
#          variable, value, unit
```

### Polars

Pass `as_polars=True` (works with `tidy=True` too) to get a
[polars](https://pola.rs/) DataFrame. polars is an optional extra:

```bash
pip install "pyeia-client[polars]"
```

```python
eia.get_data("electricity/retail-sales", data="price", tidy=True, as_polars=True)
```

Type checkers see `pd.DataFrame` by default and `pl.DataFrame` when
`as_polars=True`.

### Parquet

`to_parquet()` (CLI: `to-parquet`, or `get-data --out file.parquet`) fetches
and writes a Parquet file in one step, in either shape:

```python
eia.to_parquet(
    "retail.parquet", route="electricity/retail-sales", data="price", tidy=True
)
```

### Async

For concurrent fetches, use `AsyncEIA` (also reachable as `EIA.AsyncAPI`), the
`httpx`-backed counterpart to `EIA`. It mirrors the read surface — `browse`,
`metadata`, `frequencies`, `facets`, `facet_values`, `data_columns` and
`get_data` — as coroutines, with the same pagination and throttling.

```python
import asyncio
from eia_api import AsyncEIA


async def main():
    async with AsyncEIA() as eia:  # closes the HTTP client on exit
        gas, power = await asyncio.gather(
            eia.get_data("natural-gas/pri/fut", frequency="monthly"),
            eia.get_data("electricity/retail-sales", data="price", frequency="monthly"),
        )
    return gas, power


gas, power = asyncio.run(main())
```

`AsyncEIA.get_data` takes the same `tidy` and `as_polars` flags and returns the
same frames as the sync client.

## Command line

The CLI is generated from the library with
[python-fire](https://github.com/google/python-fire): each method becomes a
subcommand and each parameter becomes a flag, so there is no separate set of
options to learn. Run `pyeia-client --help` to see them all.

Inside a uv project the console script lives in `.venv`, so call it with `uv run`
(or activate the venv first). `python -m eia_api` works too:

```bash
uv run pyeia-client browse electricity
```

To make the command available everywhere (outside this project, on your PATH),
install it as a uv tool once:

```bash
uv tool install pyeia-client       # from PyPI (`uv tool install .` in a clone)
pyeia-client browse electricity
```

The examples below use the bare command; prefix them with `uv run` if you have
not installed the tool globally.

```bash
# Walk the tree
pyeia-client browse                      # top-level routes
pyeia-client browse electricity          # child routes under a route

# Inspect a dataset
pyeia-client frequencies electricity/retail-sales
pyeia-client facets electricity/retail-sales
pyeia-client data-columns electricity/retail-sales
pyeia-client facet-values electricity/retail-sales stateid

# Print a table to the terminal
pyeia-client get-data electricity/retail-sales --data price --frequency monthly

# Filter by facets (JSON mapping; on Windows cmd use double quotes outside,
# single quotes inside: --facets "{'stateid': 'CO'}")
pyeia-client get-data electricity/retail-sales --data price \
    --facets '{"stateid": "CO", "sectorid": "RES"}' --start 2015-01

# Extract to a file (format chosen by extension for get-data --out)
pyeia-client get-data electricity/retail-sales --data price --out price.csv
pyeia-client to-csv price.csv --route electricity/retail-sales --data price
pyeia-client to-excel price.xlsx --route electricity/retail-sales --data price

# Incremental: add new and revised rows to an existing long CSV
pyeia-client update-csv price.csv --route electricity/retail-sales --data price \
    --facets '{"stateid": "CO"}' --frequency monthly
```

## Reference

Run `pyeia-client --help`, or `pyeia-client <command> --help` for a single command, to see
this from the CLI.

### CLI commands

| Command | Positional | Options |
|---|---|---|
| `browse` | `[ROUTE]` | (none) |
| `frequencies` | `ROUTE` | (none) |
| `facets` | `ROUTE` | (none) |
| `data-columns` | `ROUTE` | (none) |
| `facet-values` | `ROUTE FACET_ID` | (none) |
| `get-data` | `ROUTE` | `--data --facets --frequency --start --end --offset --length --max-rows --out --tidy` |
| `to-csv` | `PATH` | `--route --data --facets --frequency --start --end --max-rows --tidy` |
| `to-excel` | `PATH` | `--route --data --facets --frequency --start --end --max-rows --tidy` |
| `to-parquet` | `PATH` | `--route --data --facets --frequency --start --end --max-rows --tidy` |
| `to-json` | `PATH` | `--route --data --facets --frequency --start --end --max-rows --tidy` |
| `update-csv` | `PATH` | `--route --data --facets --frequency --start --end --tidy` |

For `get-data`, `--out` picks the format by extension (`.xlsx`/`.xls` Excel,
`.parquet` Parquet, `.json` JSON, otherwise CSV); without `--out` it prints a
table. A bare output filename (no directory) is written into the `outputs/`
folder; pass a path with a directory to write elsewhere.

### Options

| Option | Values | Meaning |
|---|---|---|
| `--route` | e.g. `electricity/retail-sales` | Dataset path (browse to find it). A trailing `/data` is optional. |
| `--data` | name or list of names | Value column(s) to return. Omit for all (see `data-columns`). |
| `--facets` | JSON mapping | Facet filters, e.g. `'{"stateid": "CO", "sectorid": ["RES", "COM"]}'`. Codes keep their leading zeros, quoted or not: `'{generatorid: 01}'` filters on `01`. |
| `--frequency` | e.g. `monthly`, `annual`, `daily` | Periodicity (see `frequencies`). |
| `--start`, `--end` | e.g. `2015`, `2015-01`, `2015-01-01` | Inclusive period bounds. |
| `--length` | int (≤ 5000) | Page size per request. Pagination is automatic. |
| `--max-rows` | int | Stop after this many rows. |
| `--tidy` | flag | Use the [tidy shape](https://github.com/hmorao95/pyeia-client#tidy-output) (`date`, dimensions, `variable`, `value`, `unit`). |
| `--log-level` | `debug`, `info`, `warning`, `error` | Console log threshold (default `warning`); log lines go to stderr. Works with any command. |
| `--log-file` | path | Append a full DEBUG log with timestamps. Works with any command. |

### Python API

```python
EIA(
    api_key=None,
    timeout=60.0,
    requests_per_second=None,  # 2/s, the most allowed
    session=None,
)
```

`requests_per_second` throttles network requests; see
[Request limits](https://github.com/hmorao95/pyeia-client#request-limits).

`AsyncEIA(...)` (also `EIA.AsyncAPI`) takes the same arguments (plus an optional
`client=` httpx client) and exposes the read methods as coroutines — see
[Async](https://github.com/hmorao95/pyeia-client#async).

| Method | Returns |
|---|---|
| `browse(route="")` | DataFrame of child routes `[id, name, description]` |
| `metadata(route="")` | Raw metadata dict for a route |
| `frequencies(route)` | DataFrame of supported frequencies |
| `facets(route)` | DataFrame of filtering dimensions |
| `data_columns(route)` | DataFrame of value columns `[id, alias, units]` |
| `facet_values(route, facet_id)` | DataFrame of a facet's allowed values |
| `get_data(route, data=None, facets=None, frequency=None, start=None, end=None, sort=None, offset=0, length=5000, max_rows=None, *, tidy=False, as_polars=False)` | Long DataFrame (tidy shape with `tidy=True`, polars with `as_polars=True`) |
| `to_csv(path, **kwargs)` | Writes CSV; returns the `Path` |
| `to_excel(path, **kwargs)` | Writes `.xlsx`; returns the `Path` |
| `to_parquet(path, **kwargs)` | Writes `.parquet`; returns the `Path` |
| `to_json(path, **kwargs)` | Writes JSON records; returns the `Path` |
| `update_csv(path, route, data=None, **kwargs)` | Upserts the CSV; returns the added/revised rows |
| `new_observations(existing, route, data=None, include_revisions=True, **kwargs)` | Rows missing from `existing` (DataFrame or CSV path) |

The `to_*` writers and `update_csv` forward `**kwargs` (including `tidy=True`)
to `get_data`. The default output columns are `date`, `period`, the facet
columns, and each requested value column plus its `<column>-units` companion;
see [Tidy output](https://github.com/hmorao95/pyeia-client#tidy-output) for the `tidy=True` shape.

## Request limits

EIA publishes no number. Its
[API documentation](https://www.eia.gov/opendata/documentation.php) (read 5
December 2026) asks programs to throttle their requests per second and per
hour, and suspends a key for a while when they do not. This client therefore
sends at most **2 requests per second** (`eia_api.RATE_LIMIT`), its own choice.

- Every network request waits its turn: pages, metadata calls, retries and
  concurrent async tasks, and the same call repeated.
- All clients in one process share the budget, sync and async alike.
- `requests_per_second=None` (the default) means 2 per second. A smaller number
  slows down, e.g. `EIA(requests_per_second=0.5)`. A larger one raises
  `wrapkit.http.RateLimitError`; the throttle cannot be turned off.
- 429, 500, 502, 503 and 504 answers and dropped connections are retried up to
  four times with a growing wait; a numeric `Retry-After` is waited out in full
  (up to 120 s; a longer one ends the retries).
- The limit counts per key, and separate processes do not coordinate: two
  scripts running at once send twice as many requests.

## Incremental updates

`update_csv()` (CLI: `update-csv`) keeps a long-format CSV current without
rewriting the whole file each run:

- First run (file missing) writes the full extract.
- Later runs read what's already saved and upsert on the row key (the `period`
  plus the facet columns): they append new observations and overwrite any values
  EIA has since revised.
- If nothing changed, the file is left untouched and an empty frame is returned.
- With `tidy=True` the file is kept in the [tidy shape](https://github.com/hmorao95/pyeia-client#tidy-output) and the
  key is the dimensions, `variable` and `date`. Use the same setting every run.
- Keys are compared as text, so facet ids such as `"01"` survive the CSV
  round-trip.

```python
new_rows = eia.update_csv(
    "retail_price.csv",
    route="electricity/retail-sales",
    data="price",
    facets={"stateid": "CO"},
    frequency="monthly",
)
print(f"added {len(new_rows)} observations")
```

### Just the delta, in memory

If you keep your data somewhere other than a CSV, `new_observations()` is the
file-free building block. Give it what you already have (a long DataFrame or a
long-CSV path) and it returns only the rows you are missing.

```python
have = my_store.load()  # any long DataFrame from a prior pull
missing = eia.new_observations(have, route="electricity/retail-sales", data="price")
my_store.append(missing)

# Strictly-new rows only (ignore EIA back-revisions):
missing = eia.new_observations(
    have, route="electricity/retail-sales", data="price", include_revisions=False
)
```

## Logging

The library logs to the `eia_api` logger and stays silent until you attach a
handler. Requests, throttle sleeps and each page go out at `DEBUG`;
one summary line per fetch, export or incremental update goes out at `INFO`. The
API key is never logged: it is left out of the package's own lines, and masked
as `***` in the URLs that `urllib3` and `httpx` log.

```python
import logging

logging.basicConfig(format="%(asctime)s %(name)s %(levelname)s %(message)s")
logging.getLogger("eia_api").setLevel(logging.INFO)
```

On the command line, two flags work with any command (before or after it):

```bash
# Colored log lines on stderr; stdout keeps only the command's output
pyeia-client get-data electricity/retail-sales --data price --log-level info

# Also append a full DEBUG log with timestamps (bare names go to outputs/)
pyeia-client update-csv price.csv --route electricity/retail-sales --data price     --log-file eia.log
```

`--log-level` takes `debug`, `info`, `warning` (the default, which keeps the
CLI quiet) or `error`. When a command fails, the short error is printed as before
and the full traceback goes to the log (visible with `--log-level debug`, always
kept in `--log-file`).

## Development

Managed with [uv](https://docs.astral.sh/uv/). The package lives under a `src/`
layout (`src/eia_api/`) and tests under `tests/`.

```bash
uv sync                     # create .venv and install deps (dev + typing groups)
uv run ruff check .         # lint
uv run ruff format .        # format
uv run mypy                 # strict type checking
uv run pytest               # tests + coverage (network-mocked, no API calls)
```

Full quality gate (mirrors CI):

```bash
uv run ruff check . && uv run ruff format --check .
uv run codespell src tests README.md CHANGELOG.md
uv run deptry src
uv run interrogate -c pyproject.toml src tests   # docstring coverage >= 95%
uv run mypy
uv run pytest
```

[pre-commit](https://pre-commit.com/) runs ruff, codespell, and mypy on every
commit:

```bash
uvx pre-commit install       # one-time, enables the git hook
uvx pre-commit run --all-files
```

CI (`.github/workflows/ci.yml`) runs the same gate on every push and pull
request.

### Build and publish

```bash
uv build
```

Publishing a GitHub release triggers `.github/workflows/publish.yml`, which runs
`uv build` and `uv publish` to PyPI using Trusted Publishing, so no API token is
stored in the repo.

In a clone, `uv sync` uses Python 3.12, set in `.python-version` (uv downloads
it if needed).

## Changelog

See [CHANGELOG.md](https://github.com/hmorao95/pyeia-client/blob/main/CHANGELOG.md) (Keep a Changelog format) or the
[GitHub releases](https://github.com/hmorao95/pyeia-client/releases) for per-version
notes.

## Citation

If you use this wrapper in your work, please cite it (see
[CITATION.cff](https://github.com/hmorao95/pyeia-client/blob/main/CITATION.cff); GitHub renders a "Cite this repository" button):

> Morão, H. (2026). *pyeia-client* (v0.6.0) [Software].
> https://github.com/hmorao95/pyeia-client

Credit the data as set out in [Data and terms](https://github.com/hmorao95/pyeia-client#data-and-terms).

## Data and terms

The MIT License covers this code only, not the data.

Data: U.S. Energy Information Administration (EIA), via the
[EIA Open Data API](https://www.eia.gov/opendata/). EIA data are U.S. government
works in the public domain
([copyright and reuse](https://www.eia.gov/about/copyrights_reuse.php)); credit
"Source: U.S. Energy Information Administration (<release month year>)".
Third-party material that EIA reproduces may be under copyright.

API use is subject to the EIA
[API terms of service](https://www.eia.gov/opendata/terms-of-service.php): use
the EIA name to identify the source, not to imply endorsement; do not modify or
misrepresent data while naming EIA as the source; the EIA logo needs EIA's
written permission; EIA may limit access to the API.

This project is not affiliated with or endorsed by the EIA.
