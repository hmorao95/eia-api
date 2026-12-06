# CLAUDE.md

This project's agent instructions live in [AGENTS.md](AGENTS.md). Read and follow
them.

@AGENTS.md

Key reminders for this repo:

- No response cache: never store API answers on disk (see AGENTS.md).
- Run the full quality gate before committing (see AGENTS.md): version check,
  ruff, ruff-format, codespell, deptry, interrogate, mypy, pytest.
- Branch, open a PR, squash-merge when CI is green.
- Commit as the repository owner.
- The API key is a secret: never log it or write it to a file.
- Releases bump the version in `pyproject.toml`, `CITATION.cff`, the README
  citation and `uv.lock` together; a published GitHub release publishes
  to PyPI through `publish.yml`.
- Citation and data terms: keep `CITATION.cff`, the README citation and the README
  "Data and terms" section up to date; commit or ship nothing that EIA's terms forbid redistributing.
