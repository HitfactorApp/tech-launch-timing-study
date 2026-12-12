#!/usr/bin/env python3
"""Study 007 data release (preregistration.md, "Data release plan"). Written after the holdout read.
It reads only the frozen store and writes files. It fits nothing and cannot change a result.

OUTPUT (dataset/):
    rows_headline.csv.gz     analysis_rows: the channel's first video on its topic (the headline table)
    rows_every_video.csv.gz  analysis_rows_all: every video, first or not
    rows_pairs.csv.gz        analysis_pairs: every video-topic pair
    rows_365.csv.gz          analysis_rows_365: every video at least 365 days old
    rows_spread5.csv.gz      analysis_rows_s5: the looser spread rule (5 channels in 30 days)
    baseline_neighbors.csv.gz  for each topic video in any table, each baseline neighbor, its side and views
aggregates/curve.csv        the bin estimates behind the chart (from aggregates/holdout.json)

Ids are HMAC-SHA256 with an unpublished salt (.internal/release-salt.txt, never committed), shown as
the first 16 hex characters. A row number gives the analysis order (video id, then topic id), so a reader
can repeat the bootstrap draws.

RUN
    labs/.venv/bin/python labs/studies/007-early-topic-coverage/build_release.py
"""

from __future__ import annotations

import csv
import gzip
import hashlib
import hmac
import io
import json
import math
import secrets
import sys
from pathlib import Path

import duckdb
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analysis_lib as al  # noqa: E402
import freeze as fz  # noqa: E402

STORE = HERE / "study_007.duckdb"
DS = HERE / "dataset"
AGG = HERE / "aggregates"
SALT_FILE = HERE / ".internal" / "release-salt.txt"
HASH_CHARS = 16

# release file -> (table, the view and baseline table suffix of its sequence)
TABLES = {
    "rows_headline": ("analysis_rows", ""),
    "rows_every_video": ("analysis_rows_all", ""),
    "rows_pairs": ("analysis_pairs", ""),
    "rows_365": ("analysis_rows_365", "_365"),
    "rows_spread5": ("analysis_rows_s5", "_s5"),
}


def salt() -> bytes:
    if not SALT_FILE.exists():
        SALT_FILE.parent.mkdir(exist_ok=True)
        SALT_FILE.write_text(secrets.token_hex(32) + "\n")
    return SALT_FILE.read_text().strip().encode()


def hasher(key: bytes):
    def h(x: str) -> str:
        return hmac.new(key, x.encode(), hashlib.sha256).hexdigest()[:HASH_CHARS]
    return h


def quarter(ts: pd.Timestamp) -> str:
    return f"{ts.year}Q{(ts.month - 1) // 3 + 1}"


def top10_channels(con: duckdb.DuckDBPyConnection) -> set[str]:
    """The 10 channels with the most holdout headline videos after the merged-bin rule, ties by channel id
    (the same rule as run_analysis.py)."""
    df = con.execute("SELECT channel_id FROM analysis_rows WHERE holdout AND complete_merged").df()
    counts = df["channel_id"].value_counts()
    return set(sorted(counts.index, key=lambda c: (-int(counts[c]), str(c)))[:10])


def write_rows(con, name: str, table: str, h, kinds: dict[str, str], top10: set[str]) -> int:
    df = con.execute(f"SELECT * FROM {table} ORDER BY video_id, topic_id").df()
    # The "topics with a reference-bin video" check, per split, on the rows the analysis keeps.
    ref = df["complete_merged"] & (df["bin_merged"] == al.REFERENCE_BIN)
    ref_pairs = set(zip(df.loc[ref, "holdout"], df.loc[ref, "topic_id"]))
    has_ref = [(hd, t) in ref_pairs for hd, t in zip(df["holdout"], df["topic_id"])]
    out = pd.DataFrame({
        "row_number": range(1, len(df) + 1),
        "video_hash": [h(v) for v in df["video_id"]],
        "channel_hash": [h(c) for c in df["channel_id"]],
        "topic": df["topic_id"],
        "topic_phrases": [" | ".join(p) for p in df["phrases"]],
        "topic_kind": [kinds.get(str(t), "") for t in df["topic_id"]],
        "onset_date": df["onset"].astype(str),
        "onset_year": df["onset_year"],
        "topic_channels_30d": df["ch_30d"],
        "topic_phrase_count": df["n_phrases"],
        "versioned_topic": df["versioned"],
        "days_since_onset": df["days_since_onset"],
        "bin_5": df["bin"],
        "bin_merged": df["bin_merged"],
        "bin_descriptive": df["bin_desc"],
        "complete_merged": df["complete_merged"],
        "publish_quarter": [quarter(t) for t in df["published_at"]],
        "age_days": df["age_days"],
        "views": df["views"],
        "baseline": df["base"],
        "baseline_k": df["k"],
        "multiple": df["multiple"],
        "log_multiple": df["log_mult"],
        "multiple_earlier_only": df["multiple_one_sided"],
        "holdout": df["holdout"],
        "first_video": df["first_video"],
        "onset_defining": df["onset_defining"],
        "vendor_channel": df["vendor_channel"],
        "topic_has_reference_video": has_ref,
        "top10_holdout_channel": df["channel_id"].isin(top10),
        "channel_type": df["channel_format"],
        "ad_label": df["traffic_type"].eq("AD"),
    })
    DS.mkdir(exist_ok=True)
    out.to_csv(DS / f"{name}.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
    return len(out)


def write_neighbors(con, h) -> tuple[int, int]:
    """Each baseline neighbor of each topic video in the five tables: the k nearest pool uploads before
    and after, in (publish time, video id) order (analysis_lib.build_baseline). The median of a video's
    neighbor views must equal its stored baseline; the script checks this and stops on a mismatch."""
    path = DS / "baseline_neighbors.csv.gz"
    n_rows = n_videos = 0
    with gzip.GzipFile(path, "wb", mtime=0) as gz, io.TextIOWrapper(gz, encoding="utf-8", newline="") as gz_text:
        w = csv.writer(gz_text)
        w.writerow(["sequence", "video_hash", "neighbor_hash", "side", "neighbor_views"])
        for seqname in ("", "_365", "_s5"):
            tables = [t for t, s in TABLES.values() if s == seqname]
            union = " UNION ".join(f"SELECT video_id, channel_id FROM {t}" for t in tables)
            nb = con.execute(f"""
                WITH tv AS ({union}),
                pos AS (
                  SELECT s.channel_id, s.video_id, s.in_pool, s.views,
                    coalesce(sum(s.in_pool::INT) OVER (PARTITION BY s.channel_id ORDER BY s.published_at, s.video_id
                             ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING), 0) AS c
                  FROM seq{seqname} s WHERE s.channel_id IN (SELECT channel_id FROM tv)),
                q AS (SELECT p.channel_id, p.video_id, CASE WHEN p.in_pool THEN p.c + 1 ELSE p.c + 0.5 END AS pos
                      FROM pos p WHERE p.video_id IN (SELECT video_id FROM tv)),
                pool AS (SELECT channel_id, c + 1 AS r, video_id AS nb, views FROM pos WHERE in_pool)
                SELECT q.video_id, pool.nb, CASE WHEN pool.r < q.pos THEN 'before' ELSE 'after' END AS side,
                       pool.views, b.base
                FROM q JOIN baseline{seqname} b USING (video_id)
                JOIN pool ON pool.channel_id = q.channel_id
                 AND pool.r BETWEEN q.pos - b.k AND q.pos + b.k AND pool.r <> q.pos
                WHERE b.base IS NOT NULL
                ORDER BY q.video_id, pool.r""").df()
            med = nb.groupby("video_id").agg(m=("views", "median"), base=("base", "first"))
            bad = med[(med["m"] - med["base"]).abs() > 1e-9 * med["base"].abs().clip(lower=1)]
            if len(bad):
                raise SystemExit(f"sequence {seqname or 'main'}: {len(bad)} videos whose neighbor median "
                                 "differs from the stored baseline")
            label = {"": "main", "_365": "365", "_s5": "spread5"}[seqname]
            for v, n, s, views in zip(nb["video_id"], nb["nb"], nb["side"], nb["views"]):
                w.writerow([label, h(v), h(n), s, int(views)])
            n_rows += len(nb)
            n_videos += len(med)
    return n_rows, n_videos


def write_curve() -> None:
    """The chart table: each bin's estimate and interval in percent, for the headline, the exploration
    refit and every confirmatory fork."""
    try:
        res = json.loads((AGG / "holdout.json").read_text())
    except (OSError, ValueError) as e:
        raise SystemExit(f"aggregates/holdout.json is missing or not valid JSON: {e}") from e
    sets = {"headline (holdout)": res["headline"], "exploration channels": res["exploration"],
            "winsorized": res["winsorized"],
            **{f"fork: {k}": v for k, v in res["confirmatory_forks"].items()}}
    def pct(x):
        return "" if x is None or (isinstance(x, float) and math.isnan(x)) else round(100 * math.expm1(x), 2)
    lines: list[list[object]] = [["analysis", "bin", "percent_vs_180_364", "ci_low_percent", "ci_high_percent", "p", "class",
              "verdict", "rows"]]
    for name, r in sets.items():
        for b in r["order"]:
            lo, hi = r["ci"].get(b, [None, None])
            lines.append([name, b, pct(r["beta"].get(b)), pct(lo), pct(hi), r["p"].get(b), r["classes"].get(b),
                          r["verdict"], r.get("rows", res["rows"])])
    buf = io.StringIO()
    csv.writer(buf).writerows(lines)
    try:
        (AGG / "curve.csv").write_text(buf.getvalue())
    except OSError as e:
        raise SystemExit(f"cannot write aggregates/curve.csv: {e}") from e


def main() -> None:
    con = duckdb.connect(str(STORE), read_only=True)
    h = hasher(salt())
    kinds = fz.read_kinds()
    top10 = top10_channels(con)
    for name, (table, _) in TABLES.items():
        print(f"{name}: {write_rows(con, name, table, h, kinds, top10)} rows")
    rows, videos = write_neighbors(con, h)
    print(f"baseline_neighbors: {rows} rows for {videos} topic videos (medians match the stored baselines)")
    write_curve()
    print("aggregates/curve.csv written")


if __name__ == "__main__":
    main()
