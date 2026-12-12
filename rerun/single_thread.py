"""Environment only: make DuckDB run on one thread. Import before run_analysis. The study code is unchanged."""
import duckdb

duckdb.default_connection().execute("SET threads=1")
_connect = duckdb.connect


def _connect_one_thread(*a, **k):
    cfg = dict(k.pop("config", None) or {})
    cfg["threads"] = 1
    return _connect(*a, config=cfg, **k)


duckdb.connect = _connect_one_thread
