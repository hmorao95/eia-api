# Installation

Requires Python 3.12 or newer.

Install the package from [PyPI](https://pypi.org/project/eia-api/):

```bash
pip install eia-api
```

Or, in a [uv](https://docs.astral.sh/uv/) project:

```bash
uv add eia-api
```

For polars output, install the optional extra: `pip install "eia-api[polars]"`.

## API key

Live use needs a free EIA API key. Register at
<https://www.eia.gov/opendata/register.php>, then make it available to the
client — either in the environment:

```bash
export EIA_API_KEY=your_key_here          # PowerShell: $env:EIA_API_KEY="your_key_here"
```

or by passing it explicitly:

```python
from eia_api import EIA

eia = EIA(api_key="your_key_here")
```

The test suite does not need a key.
