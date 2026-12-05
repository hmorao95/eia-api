API reference
=============

Clients
-------

.. autoclass:: eia_api.EIA
   :members:
   :undoc-members:
   :show-inheritance:

.. autoclass:: eia_api.AsyncEIA
   :members:
   :undoc-members:
   :show-inheritance:

Constants
---------

.. data:: eia_api.DEFAULT_CACHE_DIR

   Default value of every client's ``cache_dir`` argument: cache raw API
   responses in ``~/.cache/eia_api``. The home directory is looked up when the
   client is built, not when the package is imported. Pass ``cache_dir=None``
   (or ``""``) to disable the on-disk cache, or a path to use that directory.

.. data:: eia_api.RATE_LIMIT

   The request limit both clients enforce, a ``wrapkit.http.RateLimit``: 2
   requests per second. EIA publishes no number, so this is the client's
   choice. ``requests_per_second`` may be lower, never higher; a higher value
   raises ``wrapkit.http.RateLimitError``.

Data objects
------------

.. autoclass:: eia_api.Route
   :no-members:

Command line
------------

.. autofunction:: eia_api.main
