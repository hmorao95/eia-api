# Usage

## Discover, then fetch

The API is a tree of routes. Walk it with {py:meth}`~eia_api.EIA.browse`, inspect
a dataset with {py:meth}`~eia_api.EIA.facets`,
{py:meth}`~eia_api.EIA.facet_values`, {py:meth}`~eia_api.EIA.frequencies` and
{py:meth}`~eia_api.EIA.data_columns`, then pull rows with
{py:meth}`~eia_api.EIA.get_data`.

```python
from eia_api import EIA

eia = EIA()

eia.browse()                                   # top-level routes
eia.browse("electricity")                      # child routes
eia.data_columns("electricity/retail-sales")   # value columns: price, revenue, ...
eia.facets("electricity/retail-sales")         # stateid, sectorid, ...
eia.facet_values("electricity/retail-sales", "stateid")

eia.get_data(
    "electricity/retail-sales",
    data="price",                              # omit for every value column
    facets={"stateid": "CO", "sectorid": ["RES", "COM"]},
    frequency="monthly",
    start="2015-01",
    end="2024-12",
)
```

The tidy frame has a parsed `date` column first, then the API's `period`, the
facet columns, and each requested value column with its `<column>-units`
companion. Pagination past the 5000-row cap is automatic.

## Tidy output and polars

Both are opt-in; the default frame above never changes.

`tidy=True` (on `get_data`, the writers, `update_csv`, and `--tidy` on the CLI)
returns exactly these columns: `date` (period start, `datetime64[ns]`), the facet
ids as string dimension columns (snake_case codes, plus `<facet>_name` for a
facet's label where the API sends one), `variable` (the measure id), `value`
(float64; non-numeric cells become NaN) and `unit` (from the `<measure>-units`
column, `<NA>` when absent). Each requested measure becomes its own block of
rows, sorted by the dimensions, then `date`.

```python
eia.get_data("electricity/retail-sales", data=["price", "sales"], tidy=True)
```

`as_polars=True` returns a [polars](https://pola.rs/) DataFrame instead (with or
without `tidy`). Install the optional extra first: `pip install "eia-api[polars]"`.

## Export and incremental updates

```python
eia.to_csv("retail_price.csv", route="electricity/retail-sales", data="price")
eia.to_excel("retail_price.xlsx", route="electricity/retail-sales", data="price")

eia.to_parquet("retail_price.parquet", route="electricity/retail-sales", data="price")

# Append only newer periods (and overwrite revised values):
eia.update_csv("retail_price.csv", route="electricity/retail-sales", data="price",
               frequency="monthly")

# The same, keeping the file in the tidy shape (use the same setting every run):
eia.update_csv("retail_tidy.csv", route="electricity/retail-sales", data="price",
               tidy=True)
```

`update_csv` upserts on the row key (`period` plus the facet columns; in the
tidy shape the dimensions, `variable` and `date`), compares keys as text so they
survive the CSV round-trip, keeps stored history the fresh pull no longer
covers, and leaves the file untouched when nothing changed.
`new_observations(existing, ...)` returns the same delta in memory.

## Request limits

EIA publishes no number. Its
[API documentation](https://www.eia.gov/opendata/documentation.php) (read 5
December 2026) asks programs to throttle their requests per second and per
hour, and suspends a key for a while when they do not. This client therefore
sends at most **2 requests per second** (`eia_api.RATE_LIMIT`), its own choice.

- Every network request waits its turn: pages, metadata calls, retries and
  concurrent async tasks. Cache hits never wait.
- All clients in one process share the budget, sync and async alike.
- `requests_per_second=None` (the default) means 2 per second. A smaller number
  slows down, e.g. `EIA(requests_per_second=0.5)`. A larger one raises
  `wrapkit.http.RateLimitError`; the throttle cannot be turned off.
- 429, 500, 502, 503 and 504 answers and dropped connections are retried up to
  four times with a growing wait; a numeric `Retry-After` is waited out in full
  (up to 120 s; a longer one ends the retries).
- The limit counts per key, and separate processes do not coordinate: two
  scripts running at once send twice as many requests.

```python
eia = EIA(requests_per_second=0.5)  # one request every 2 s
```

## Async

For concurrent fetches, use {py:class}`~eia_api.AsyncEIA` (also reachable as
`EIA.AsyncAPI`), the [httpx](https://www.python-httpx.org/)-backed counterpart to
{py:class}`~eia_api.EIA`. It mirrors the read surface as coroutines, with the
same pagination, caching and throttling, and works as an async context manager.

```python
import asyncio
from eia_api import AsyncEIA

async def main():
    async with AsyncEIA() as eia:
        gas, power = await asyncio.gather(
            eia.get_data("natural-gas/pri/fut", frequency="monthly"),
            eia.get_data("electricity/retail-sales", data="price", frequency="monthly"),
        )
    return gas, power

gas, power = asyncio.run(main())
```

## Caching

Raw API responses are cached on disk for 24 hours (`cache_ttl_hours`). Where
is set by `cache_dir`:

| `cache_dir` | Cache |
|---|---|
| omitted, or `DEFAULT_CACHE_DIR` | `~/.cache/eia_api` (the home directory is looked up when the client is built) |
| `None` (or `""`) | off: nothing is read from or written to disk |
| a path | that directory (created if missing) |

```python
from eia_api import DEFAULT_CACHE_DIR, EIA

EIA()  # ~/.cache/eia_api
EIA(cache_dir=DEFAULT_CACHE_DIR)  # the same, explicitly
EIA(cache_dir=None)  # no disk cache
EIA(cache_dir="data/cache")  # a cache of your own
```

`AsyncEIA` takes the same values and shares the cache with `EIA`. On the
command line the default directory is used; `--no-cache` (before or after the
command) turns the cache off: `eia-api --no-cache browse`.

## Logging

The library logs to the `eia_api` logger and stays silent until you attach a
handler. Requests, cache hits, throttle sleeps and each page go out at `DEBUG`;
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
eia-api get-data electricity/retail-sales --data price --log-level info

# Also append a full DEBUG log with timestamps (bare names go to outputs/)
eia-api update-csv price.csv --route electricity/retail-sales --data price     --log-file eia.log
```

`--log-level` takes `debug`, `info`, `warning` (the default, which keeps the
CLI quiet) or `error`. When a command fails, the short error is printed as before
and the full traceback goes to the log (visible with `--log-level debug`, always
kept in `--log-file`).

## Command line

The CLI is generated from the library with python-fire — every method is a
subcommand and every parameter a flag.

```bash
eia-api browse
eia-api facets electricity/retail-sales
eia-api to-csv price.csv --route electricity/retail-sales --data price --frequency monthly
eia-api --help
```

Facet codes keep their leading zeros, quoted or not: `--facets '{generatorid: 01}'`
filters on the generator id `01`.
