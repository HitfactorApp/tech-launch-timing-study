"""Dry run of freeze.py + run_analysis.py with FAKE views (a hash of the video id). It reads no real view
count and no database: it copies the frozen titles, rebuilds the topics, and fakes views, channel labels
and topic kinds. Output goes to /tmp/study-007-dryrun, so the study folder gets none. The verdicts are noise.

    labs/.venv/bin/python labs/studies/007-early-topic-coverage/dryrun_fake_views.py [--reuse]
"""
import datetime as dt
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import duckdb
import analysis_lib as al
import freeze as fz
import pilot_topics as pt
import run_analysis as ra

NB = 30  # bootstrap resamples: 30 in place of 2,000, so the dry run takes minutes


def _defaults(fn) -> tuple:
    d = fn.__defaults__
    if d is None:
        raise SystemExit(f"{fn.__name__} has no default arguments to change")
    return d


al.analyse.__defaults__ = (NB,) + _defaults(al.analyse)[1:]
al.band_risk_ratios.__defaults__ = (_defaults(al.band_risk_ratios)[0], NB)
al.BOOT_N = NB
OUT = Path("/tmp/study-007-dryrun")
OUT.mkdir(exist_ok=True)
STORE = OUT / "smoke.duckdb"
ra.STORE, ra.AGG, ra.HOLDOUT_MARK = STORE, OUT / "aggregates", OUT / "holdout-read.md"
REUSE = "--reuse" in sys.argv  # the freeze tables did not change: skip the rebuild
OUTCOME = "--outcome" in sys.argv  # with --reuse: keep the topics and fake views, rebuild the outcome tables


def fake_kinds() -> dict:
    """FAKE topic kinds from a hash of the topic id (the real labels are fixed before the tag)."""
    import hashlib
    c = duckdb.connect(str(STORE), read_only=True)
    ids = [r[0] for r in c.execute("SELECT DISTINCT topic_id FROM analysis_rows").fetchall()]
    c.close()
    return {t: ("release", "release", "release", "security", "other")[hashlib.sha256(t.encode()).digest()[0] % 5]
            for t in ids}


if ra.HOLDOUT_MARK.exists():
    ra.HOLDOUT_MARK.unlink()

t0 = time.time()
if REUSE:
    print("reusing", STORE)
con = duckdb.connect(str(STORE))
if REUSE and OUTCOME:
    con.execute("SET memory_limit = '12GB'; SET threads = 4;")
    for ts in ("", "_s5"):
        fz.build_first_videos(con, ts)
    fz.build_outcome(con, al.LAST_PUBLISH)
    fz.build_outcome(con, fz.LAST_PUBLISH_365, suffix="_365")
    fz.build_outcome(con, al.LAST_PUBLISH, suffix="_s5", ts="_s5")
    for q in ["SELECT count(*), count(*) FILTER (WHERE holdout), count(DISTINCT topic_id) FROM analysis_rows",
              "SELECT count(*), count(*) FILTER (WHERE holdout) FROM analysis_rows_all",
              "SELECT bin, count(*) FROM analysis_rows WHERE holdout GROUP BY 1 ORDER BY 1",
              "SELECT count(*) FROM analysis_rows_365", "SELECT count(*) FROM analysis_rows_s5"]:
        print(q[:90], con.execute(q).fetchall())
    print("outcome rebuilt", round(time.time() - t0))
if not REUSE:
    con.execute("SET memory_limit = '12GB'; SET threads = 4;")
    con.execute(f"ATTACH '{fz.TITLES_STORE}' AS frozen (READ_ONLY)")
    for t in ("titles", "term_use"):
        con.execute(f"CREATE OR REPLACE TABLE {t} AS SELECT * FROM frozen.{t}")
    con.execute("DETACH frozen")
    print("copied", round(time.time() - t0))
    locked = pt.SPREAD_MIN_CHANNELS
    pt.SPREAD_MIN_CHANNELS = fz.FORK_SPREAD_MIN_CHANNELS
    pt.find_topics(con)
    pt.SPREAD_MIN_CHANNELS = locked
    print("s5 topics", con.execute("SELECT count(*) FROM topic_ok").fetchone())
    fz.build_topic_videos(con, ts="_s5")
    fz.detect_topics(con)
    print("main topics", con.execute("SELECT count(*) FROM topic_ok").fetchone(), round(time.time() - t0))
    con.execute("""CREATE OR REPLACE TABLE views AS
      SELECT video_id, (hash(video_id) % 100000)::BIGINT AS views,
             CASE WHEN hash(video_id || 'r') % 2000 = 0 THEN TIMESTAMP '2026-10-01' ELSE TIMESTAMP '2026-12-01' END AS views_at,
             hash(video_id || 'd') % 500 = 0 AS deleted,
             CASE WHEN hash(video_id || 'a') % 200 = 0 THEN 'AD' END AS traffic_type
      FROM titles WHERE published_at < TIMESTAMP '2026-05-16'""")
    con.execute("""CREATE OR REPLACE TABLE channel_info AS
      SELECT DISTINCT channel_id, CASE WHEN hash(channel_id) % 3 = 0 THEN 'news' ELSE 'tutorial' END AS channel_format,
             'y' AS audience_focus,
             CASE WHEN hash(channel_id) % 300 = 0 THEN 'Gemini Official' ELSE 'Some Channel' END AS channel_title FROM titles""")
    con.execute("CREATE OR REPLACE TABLE views_read AS SELECT now() AS read_at")
    fz.build_holdout(con)
    fz.build_topic_videos(con)
    fz.build_outcome(con, al.LAST_PUBLISH)
    fz.build_outcome(con, fz.LAST_PUBLISH_365, suffix="_365")
    fz.build_outcome(con, al.LAST_PUBLISH, suffix="_s5", ts="_s5")
    print("outcome built", round(time.time() - t0))
    for q in [
        "SELECT count(*), count(DISTINCT topic_id), count(*) FILTER (WHERE holdout) FROM analysis_rows",
        "SELECT count(*), count(DISTINCT topic_id) FROM analysis_rows_365",
        "SELECT count(*), count(DISTINCT topic_id) FROM analysis_rows_s5",
        "SELECT count(*) FILTER (WHERE complete_merged), count(*) FROM analysis_rows",
        "SELECT count(*) FROM analysis_rows WHERE NOT complete_merged AND bin IN ('0-6','7-29') AND onset + 29 <= DATE '2026-05-15'",
        "SELECT count(*) FILTER (WHERE vendor_channel), count(*) FILTER (WHERE traffic_type = 'AD') FROM analysis_rows",
    ]:
        print(q[:100], con.execute(q).fetchall())
con.close()

KINDS = fake_kinds()
fz.read_kinds = lambda: KINDS
fz.read_gate_kinds = lambda: dict(list(KINDS.items())[:60])  # FAKE gate table: agrees on all 60
_D0 = dt.date(2025, 3, 1)  # FAKE gate rows: 5 no-launch draws, then 60 launches 0 or 1 day off (a pass)
fz.gate_rows = lambda: [(i + 1, f"t{i}", _D0, None if i < 5 else _D0 - dt.timedelta(days=i % 2))
                        for i in range(65)]
for gate in ("pass", "fail"):
    rcon = duckdb.connect(str(STORE), read_only=True)
    p = ra.stage_power(rcon, gate)
    print(gate, "power go", p["go"], "hw", round(p["projected_halfwidth_log"], 3), "mde", round(p["mde_percent"], 3),
          "keys", sorted(p))
    if gate == "pass":  # the holdout stage below needs the power result of the same gate
        ra.AGG.mkdir(exist_ok=True)
        (ra.AGG / "power.json").write_text(json.dumps(p, default=str))
    rcon.close()

rcon = duckdb.connect(str(STORE), read_only=True)
t1 = time.time()
h = ra.stage_holdout(rcon, "pass")
(OUT / "holdout.json").write_text(json.dumps(h, indent=2, default=str))
print("holdout stage", round(time.time() - t1), "s")
print("verdict", h["headline"]["verdict"], "|", h["headline_wording"])
print("gate stats", h["onset_gate_stats"])
print("classes", h["headline"]["classes"])
print("forks", {k: (v["rows"], v["holds"], v["verdict"]) for k, v in h["confirmatory_forks"].items()})
print("h2", h["h2"])
print("expl forks", {k: v.get("rows", "-") for k, v in h["exploratory_forks"].items()})
print("E", {k: list(v) for k, v in h["exploratory"].items() if isinstance(v, dict) and "beta" not in v})
print("E5", h["exploratory"]["E5 topic vs non-topic, same channel and month"])
print("bands testable", [(r["band"], r.get("bh_pass")) for r in h["h3_bands"] if r["testable"]])
try:
    ra.stage_holdout(rcon, "pass")
    print("FAIL: second holdout read allowed")
except SystemExit as e:
    print("second holdout read refused:", str(e)[:60])
print("done", round(time.time() - t0))
