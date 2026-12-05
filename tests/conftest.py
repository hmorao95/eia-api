"""Shared pytest fixtures for the whole suite."""

from __future__ import annotations

import pytest
import wrapkit.http


@pytest.fixture(autouse=True)
def fresh_throttle(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Give every test an empty shared throttle history.

    Throttles keyed by host share one request history per process, so without
    this a request in one test would make the first request of the next test
    wait.

    Args:
        monkeypatch (pytest.MonkeyPatch): Restores the real registry afterwards.
    """
    monkeypatch.setattr(wrapkit.http, "_SHARED", {})
