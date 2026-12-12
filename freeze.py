#!/usr/bin/env python3
"""Study 007 freeze: topics from the frozen titles, then one view read, then the analysis tables.

Implements preregistration.md ("Frozen inputs", "Locked constants"). Where they differ, the
pre-registration governs.

DO NOT RUN the view read before the pre-registration is tagged (007-v1-preregistration) on the public
repository and archived. This is the first script that reads view counts. It refuses to read them
unless that tag is on the public remote.

RUN
    # Onset gate sample (titles only, no views, allowed before the tag):
    labs/.venv/bin/python labs/studies/007-early-topic-coverage/freeze.py --onset-sample
    # Topics in the analysis range for the kind labels (titles only, no views, before the tag):
    labs/.venv/bin/python labs/studies/007-early-topic-coverage/freeze.py --kind-sheet
    # The sha256 of each locked file, for the pre-registration table (before the tag):
    labs/.venv/bin/python labs/studies/007-early-topic-coverage/freeze.py --print-hashes
    # The freeze (after the tag):
    doppler run --project infra --config prd -- labs/.venv/bin/python \
      labs/studies/007-early-topic-coverage/freeze.py

OUTPUT (study_007.duckdb, gitignored)
    analysis_rows        one row per topic video (newest topic per video) that is its channel's first
                         video on the topic, with the outcome (the headline rows)
    analysis_rows_all    the same with every video, first or not (check, and the same-channel fork)
    analysis_pairs       one row per eligible video-topic pair, with first_video (confirmatory fork)
    analysis_rows_365    analysis_rows rebuilt with LAST_PUBLISH 2025-11-11 (confirmatory fork)
    analysis_rows_s5     analysis_rows with topics found by a 5-channel spread rule (confirmatory fork)
    channel_videos       every pool upload of the topic channels with its multiple (exploratory E5)
    freeze/manifest-fingerprint.txt  row counts and hashes (committed)
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import re
import subprocess
import sys
from pathlib import Path

import duckdb
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analysis_lib as al  # noqa: E402
import pilot_topics as pt  # noqa: E402

STORE = HERE / "study_007.duckdb"
TITLES_STORE = HERE / "pilot_titles.duckdb"  # holds the frozen `titles` table
TAG = "007-v1-preregistration"
PUBLIC_REPO = Path.home() / "dev" / "tech-launch-timing-study"
# The Zenodo DOI of the tagged pre-registration. preregistration.md ("Frozen inputs") allows exactly one
# commit after the tag: it sets this value and changes nothing else.
PREREG_DOI = "10.5281/zenodo.25109535"
EXPECTED_TOPICS = 715
FORK_SPREAD_MIN_CHANNELS = 5  # confirmatory fork: looser spread rule
LAST_PUBLISH_365 = "2025-11-11"  # READING_FIRST minus 365 days (confirmatory fork)
ONSET_SAMPLE_N = 60  # verified launches needed
ONSET_DRAW_MAX = 120  # topics drawn at most
VENDOR_WORD = r"[a-z]{4,}"  # a topic word that names a vendor channel
# Files whose sha256 the tagged pre-registration lists ("Locked files"). freeze.py is hashed with its
# PREREG_DOI line reset to the empty value, so the one allowed commit after the tag keeps the hash.
LOCKED_FILES = ["analysis_lib.py", "freeze.py", "pilot_topics.py", "run_analysis.py", "topic-kinds.tsv",
                "freeze/onset-gate.md"]
KINDS = ("release", "security", "other")


def locked_hash(name: str) -> str:
    data = (HERE / name).read_bytes()
    if name == "freeze.py":
        lines = data.decode().splitlines(keepends=True)
        data = "".join('PREREG_DOI = ""\n' if ln.startswith("PREREG_DOI = ") else ln for ln in lines).encode()
    return hashlib.sha256(data).hexdigest()


def require_locked_files() -> None:
    """The local pre-registration must equal the tagged one on the public remote, and every locked file
    must match the sha256 that the tagged pre-registration lists."""
    def git(*a: str) -> str:
        r = subprocess.run(["git", "-C", str(PUBLIC_REPO), *a], capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit(f"Refusing to run: git {' '.join(a)} failed: {r.stderr.strip()}")
        return r.stdout
    remote = git("ls-remote", "--tags", "origin", f"refs/tags/{TAG}").split()
    if not remote or remote[0] != git("rev-parse", f"refs/tags/{TAG}").strip():
        raise SystemExit(f"Refusing to run: local tag {TAG} is missing or differs from the public remote.")
    tagged = git("show", f"{TAG}:preregistration.md")
    if tagged != (HERE / "preregistration.md").read_text():
        raise SystemExit("Refusing to run: preregistration.md differs from the tagged version.")
    listed = dict(re.findall(r"^\| `([^`]+)` \| `([0-9a-f]{64})` \|", tagged, flags=re.M))
    for name in LOCKED_FILES:
        if listed.get(name) != locked_hash(name):
            raise SystemExit(f"Refusing to run: {name} does not match the sha256 in the tagged pre-registration.")


GATE_ROW = re.compile(r"^\| (\d+) \| ([^|]+?) \| (\d{4}-\d{2}-\d{2}) \| (\d{4}-\d{2}-\d{2}|no launch) \| (release|security|other) \|")
GATE_VERIFIED = 60


def gate_rows() -> list[tuple[int, str, dt.date, dt.date | None]]:
    """(draw, topic id, onset, launch date or None) for each row of the gate table, in file order."""
    out = []
    for ln in (HERE / "freeze" / "onset-gate.md").read_text().splitlines():
        m = GATE_ROW.match(ln)
        if m:
            launch = None if m.group(4) == "no launch" else dt.date.fromisoformat(m.group(4))
            out.append((int(m.group(1)), m.group(2), dt.date.fromisoformat(m.group(3)), launch))
    return out


def gate_result(rows: list[tuple[int, str, dt.date, dt.date | None]]) -> tuple[str, dict]:
    """The pass rule, computed from the table: draws 1, 2, ... in order, stopping at the 60th verified
    launch. Pass: 60 verified, median absolute onset error at most 2 days, at least 90% within 7 days."""
    if [r[0] for r in rows] != list(range(1, len(rows) + 1)):
        raise SystemExit("freeze/onset-gate.md: draws must be numbered 1, 2, 3, ... with no gap.")
    errs = [abs((r[2] - r[3]).days) for r in rows if r[3] is not None]
    if len(errs) > GATE_VERIFIED or (len(errs) == GATE_VERIFIED and rows[-1][3] is None):
        raise SystemExit("freeze/onset-gate.md: checking must stop at the 60th verified launch.")
    if len(errs) < GATE_VERIFIED and len(rows) != ONSET_DRAW_MAX:
        raise SystemExit("freeze/onset-gate.md: fewer than 60 verified launches before draw 120.")
    ok = (len(errs) == GATE_VERIFIED and float(np.median(errs)) <= 2
          and sum(e <= 7 for e in errs) >= 0.9 * GATE_VERIFIED)
    stats = {"checked": len(rows), "verified": len(errs),
             "no_launch_share": (len(rows) - len(errs)) / max(len(rows), 1),
             "median_abs_error_days": float(np.median(errs)) if errs else None,
             "share_within_7_days": sum(e <= 7 for e in errs) / max(len(errs), 1)}
    return ("pass" if ok else "fail"), stats


def read_gate() -> str:
    """The onset gate result, fixed before the tag in freeze/onset-gate.md. The 'result: pass|fail' line
    must equal the result computed from the table."""
    m = re.search(r"^result: (pass|fail)$", (HERE / "freeze" / "onset-gate.md").read_text(), flags=re.M)
    if not m:
        raise SystemExit("freeze/onset-gate.md has no 'result: pass' or 'result: fail' line.")
    computed, stats = gate_result(gate_rows())
    if computed != m.group(1):
        raise SystemExit(f"freeze/onset-gate.md says {m.group(1)}, the table gives {computed} ({stats}).")
    return computed


def check_gate_draws(con: duckdb.DuckDBPyConnection) -> dict:
    """The gate table must follow the --onset-sample order, with the onsets it prints."""
    sample = onset_sample(con)
    for draw, topic, onset, _ in gate_rows():
        want = sample[draw - 1]
        if (topic, onset) != (want[0], want[2]):
            raise SystemExit(f"freeze/onset-gate.md draw {draw}: {topic} {onset}, the sample gives "
                             f"{want[0]} {want[2]}.")
    return gate_result(gate_rows())[1]


def read_gate_kinds() -> dict[str, str]:
    """Topic id -> kind from the gate table rows: | draw | topic id | onset | launch date or 'no launch' |
    kind | source |. The report prints how often these agree with topic-kinds.tsv."""
    out: dict[str, str] = {}
    for ln in (HERE / "freeze" / "onset-gate.md").read_text().splitlines():
        m = GATE_ROW.match(ln)
        if m:
            out[m.group(2)] = m.group(5)
    return out


def read_kinds() -> dict[str, str]:
    """topic id TAB kind, fixed before the tag in topic-kinds.tsv (first line is the header)."""
    out: dict[str, str] = {}
    for ln in (HERE / "topic-kinds.tsv").read_text().splitlines()[1:]:
        topic_id, kind = ln.split("\t")[:2]
        if kind not in KINDS:
            raise SystemExit(f"topic-kinds.tsv: unknown kind {kind!r} for {topic_id!r}")
        out[topic_id] = kind
    return out


def require_tag() -> None:
    """The pre-registration tag must exist on the public repository's remote."""
    res = subprocess.run(["git", "-C", str(PUBLIC_REPO), "ls-remote", "--tags", "origin", TAG],
                         capture_output=True, text=True)
    if res.returncode != 0 or f"refs/tags/{TAG}" not in res.stdout:
        raise SystemExit(f"Refusing to read view counts: tag {TAG} is not on the public remote. "
                         "Tag and push the pre-registration first.")
    if not PREREG_DOI:
        raise SystemExit("Refusing to read view counts: PREREG_DOI is empty. Archive the tag on Zenodo first.")
    res = subprocess.run(["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}", f"https://doi.org/{PREREG_DOI}"],
                         capture_output=True, text=True)
    if res.stdout.strip() not in ("301", "302", "303"):
        raise SystemExit(f"Refusing to read view counts: DOI {PREREG_DOI} does not resolve ({res.stdout}).")


def load_titles(con: duckdb.DuckDBPyConnection) -> None:
    """Copy the frozen titles and stop unless they match the locked fingerprint."""
    con.execute(f"ATTACH '{TITLES_STORE}' AS frozen (READ_ONLY)")
    con.execute("CREATE OR REPLACE TABLE titles AS SELECT * FROM frozen.titles")
    con.execute("DETACH frozen")
    n, digest = pt.titles_fingerprint(con)
    if n != pt.TITLES_ROWS or digest != pt.TITLES_SHA256:
        raise SystemExit(f"Frozen titles do not match the pre-registration: {n} rows, sha256 {digest}")


def detect_topics(con: duckdb.DuckDBPyConnection) -> None:
    pt.find_topics(con)
    n = con.execute("SELECT count(*) FROM topic_ok").fetchone()[0]
    if n != EXPECTED_TOPICS:
        raise SystemExit(f"Topic detection gave {n} topics, the pre-registration says {EXPECTED_TOPICS}")


def onset_sample(con: duckdb.DuckDBPyConnection) -> list[tuple]:
    """The onset gate draw order: numpy default_rng(7).choice without replacement over the sorted topic
    ids with onsets in range, the first 120. Topics are checked in this order until 60 have a
    verified launch date."""
    rows = con.execute(
        f"""SELECT topic_id, term, onset, phrases FROM topic_ok
            WHERE onset BETWEEN DATE '{al.ONSET_FIRST}' AND DATE '{al.ONSET_LAST}' ORDER BY topic_id"""
    ).fetchall()
    rng = np.random.default_rng(7)
    pick = rng.choice(len(rows), size=min(ONSET_DRAW_MAX, len(rows)), replace=False)
    return [rows[int(i)] for i in pick]


def freeze_views(con: duckdb.DuckDBPyConnection) -> None:
    """One read of the latest view count of every corpus video published in the frozen titles' date range,
    with a one-day margin and no duration filter, so a frozen video whose duration changed is still read.
    Only the rows that join the frozen titles by video id are used; fingerprint() counts frozen videos
    with no view row."""
    con.execute("INSTALL postgres; LOAD postgres;")
    con.execute(f"ATTACH '{pt.pg_dsn()}' AS pg (TYPE postgres, READ_ONLY)")
    views_sql = f"""
        SELECT v.id AS video_id, v.latest_views AS views,
               (v.latest_views_at AT TIME ZONE 'UTC') AS views_at,
               (v.deleted_at IS NOT NULL OR coalesce(v.privacy_status, '') = 'private') AS deleted,
               v.traffic_type
        FROM youtube."AttentionCorpusVideo" acv
        JOIN youtube."Video" v ON v.id = acv.video_id
        WHERE v.published_at >= TIMESTAMPTZ '{pt.FIRST_DAY} 00:00:00+00' - INTERVAL '1 day'
          AND v.published_at < TIMESTAMPTZ '{al.LAST_PUBLISH} 00:00:00+00' + INTERVAL '2 day'
    """
    chan_sql = """
        SELECT c.channel_id, c.channel_format, c.audience_focus, ch.title AS channel_title
        FROM youtube."AttentionCorpusChannel" c
        LEFT JOIN youtube."Channel" ch ON ch.id = c.channel_id
    """
    for name, sql in (("views", views_sql), ("channel_info", chan_sql)):
        quoted = sql.replace("'", "''")  # postgres_query takes a constant string literal
        con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM postgres_query('pg', '{quoted}')")
    con.execute("DETACH pg")
    con.execute("CREATE OR REPLACE TABLE views_read AS SELECT (now() AT TIME ZONE 'UTC') AS read_at")


def build_topic_videos(con: duckdb.DuckDBPyConnection, ts: str = "") -> None:
    """Topic videos (any topic, any onset, day 0-364) and assignment to the newest topic BEFORE any
    eligibility filter. Ties: larger ch_30d, then smaller topic id. Reads the current topic_ok and
    t2_cluster; ts is the suffix of the output tables."""
    con.execute(
        f"""
        CREATE OR REPLACE TABLE all_pairs{ts} AS
        SELECT DISTINCT u.video_id, u.channel_id, u.day, t.topic_id, t.term AS topic_label, t.phrases,
               t.onset, t.ch_30d, t.n_phrases, datediff('day', t.onset, u.day) AS days_since_onset
        FROM t2_cluster cl JOIN topic_ok t ON t.topic_id = cl.root
        JOIN term_use u ON u.term = cl.term
        WHERE u.day >= t.onset AND u.day < t.onset + {pt.FOLLOW_DAYS};

        CREATE OR REPLACE TABLE assigned{ts} AS
        SELECT * FROM all_pairs{ts}
        QUALIFY row_number() OVER (PARTITION BY video_id ORDER BY onset DESC, ch_30d DESC, topic_id) = 1;

        -- Onset-defining videos: the first video of each of the first 3 channels of a topic.
        CREATE OR REPLACE TABLE onset_def{ts} AS
        WITH ch AS (SELECT topic_id, channel_id, min(day) AS d FROM all_pairs{ts} GROUP BY 1, 2),
        r AS (SELECT *, row_number() OVER (PARTITION BY topic_id ORDER BY d, channel_id) AS k FROM ch)
        SELECT a.topic_id, a.video_id FROM all_pairs{ts} a JOIN r USING (topic_id, channel_id)
        WHERE r.k <= {pt.ONSET_MIN_CHANNELS} AND a.day = r.d;
        """
    )
    build_first_videos(con, ts)


def build_first_videos(con: duckdb.DuckDBPyConnection, ts: str = "") -> None:
    con.execute(
        f"""
        -- First videos: each channel's earliest video on each topic (days 0-364), ties by video id.
        -- Set from titles only, before any eligibility filter: a later video whose first video is not
        -- eligible is dropped, never moved up to "first".
        CREATE OR REPLACE TABLE first_vid{ts} AS
        SELECT topic_id, video_id FROM all_pairs{ts}
        QUALIFY row_number() OVER (PARTITION BY topic_id, channel_id ORDER BY day, video_id) = 1;
        """
    )


def build_holdout(con: duckdb.DuckDBPyConnection) -> None:
    chans = [r[0] for r in con.execute("SELECT DISTINCT channel_id FROM titles").fetchall()]
    con.execute("CREATE OR REPLACE TABLE holdout_flag (channel_id VARCHAR, holdout BOOLEAN)")
    con.executemany("INSERT INTO holdout_flag VALUES (?, ?)", [(c, al.is_holdout(c)) for c in chans])


def _bin_case(col: str, bins: list[tuple[int, int]]) -> str:
    whens = " ".join(f"WHEN {col} BETWEEN {a} AND {b} THEN '{a}-{b}'" for a, b in bins)
    return f"CASE {whens} END"


def build_outcome(con: duckdb.DuckDBPyConnection, last_publish: str, suffix: str = "", ts: str = "") -> None:
    """Baseline, outcome and analysis tables for one LAST_PUBLISH and one topic set (ts). The onset range
    ends 7 days before LAST_PUBLISH and the complete-bin rule uses it. complete_merged flags the rows
    that also pass the complete-bin rule for the merged 0-29 bin (used if the onset gate fails)."""
    onset_last = (dt.date.fromisoformat(last_publish) - dt.timedelta(days=7)).isoformat()
    cut = f"TIMESTAMP '{last_publish}' + INTERVAL '1 day'"
    con.execute(
        f"""
        -- Videos with a usable reading: published by the cutoff, not deleted or private, read on or after
        -- READING_FIRST, at least VIEW_FLOOR views. Pool = not a topic video.
        CREATE OR REPLACE TABLE seq{suffix} AS
        SELECT t.channel_id, t.video_id, t.published_at, v.views, v.views_at,
               (t.video_id NOT IN (SELECT video_id FROM all_pairs{ts})) AS in_pool
        FROM titles t JOIN views v USING (video_id)
        WHERE t.published_at < {cut}
          AND NOT v.deleted
          AND v.views_at >= TIMESTAMP '{al.READING_FIRST}'
          AND v.views >= {al.VIEW_FLOOR};
        """
    )
    al.build_baseline(con, seq=f"seq{suffix}", out=f"baseline{suffix}")
    cmp_ = _bin_case("a.days_since_onset", al.CONF_BINS)
    desc = _bin_case("a.days_since_onset", al.DESC_BINS)
    merged = _bin_case("a.days_since_onset", al.MERGED_BINS)
    bin_end = "CAST(split_part(bin, '-', 2) AS INT)"
    merged_end = "CAST(split_part(bin_merged, '-', 2) AS INT)"
    vendor = (f"list_bool_or(list_transform(list_filter(string_split(array_to_string(a.phrases, ' '), ' '), "
              f"w -> regexp_full_match(w, '{VENDOR_WORD}')), "
              f"w -> regexp_matches(lower(coalesce(ci.channel_title, '')), '(^|[^a-z])' || w || '($|[^a-z])')))")
    con.execute(
        f"""
        CREATE OR REPLACE TABLE outcome{suffix} AS
        SELECT s.video_id, s.channel_id, s.published_at, s.views, s.views_at, s.in_pool,
               datediff('day', s.published_at, s.views_at) AS age_days,
               b.base, b.k, b.base_prior,
               s.views / b.base AS multiple, ln(s.views / b.base) AS log_mult,
               s.views / b.base_prior AS multiple_one_sided, h.holdout
        FROM seq{suffix} s JOIN baseline{suffix} b USING (video_id) JOIN holdout_flag h USING (channel_id);

        CREATE OR REPLACE TABLE pairs_binned{suffix} AS
        SELECT a.*, {cmp_} AS bin, {desc} AS bin_desc, {merged} AS bin_merged,
               (od.video_id IS NOT NULL) AS onset_defining,
               (fv.video_id IS NOT NULL) AS first_video,
               coalesce({vendor}, false) AS vendor_channel
        FROM all_pairs{ts} a
        LEFT JOIN onset_def{ts} od ON od.topic_id = a.topic_id AND od.video_id = a.video_id
        LEFT JOIN first_vid{ts} fv ON fv.topic_id = a.topic_id AND fv.video_id = a.video_id
        LEFT JOIN channel_info ci ON ci.channel_id = a.channel_id
        WHERE a.onset BETWEEN DATE '{al.ONSET_FIRST}' AND DATE '{onset_last}';

        -- Eligible pairs: complete bin, a baseline, at least MIN_AGE_DAYS old at the reading.
        CREATE OR REPLACE TABLE analysis_pairs{suffix} AS
        SELECT p.*, o.published_at, o.views, o.views_at, o.age_days, o.base, o.k, o.multiple, o.log_mult,
               o.multiple_one_sided, o.holdout, ci.channel_format, v.traffic_type,
               list_bool_or(list_transform(p.phrases, x -> regexp_matches(x, '{pt.NAME_VERSION}')
                                                        OR regexp_matches(x, '{pt.NAME_MIXED}'))) AS versioned,
               year(p.onset) AS onset_year,
               p.onset + {merged_end} <= DATE '{last_publish}' AS complete_merged
        FROM pairs_binned{suffix} p
        JOIN outcome{suffix} o USING (video_id)
        LEFT JOIN channel_info ci ON ci.channel_id = p.channel_id
        LEFT JOIN views v USING (video_id)
        WHERE o.base IS NOT NULL AND o.age_days >= {al.MIN_AGE_DAYS}
          AND p.onset + {bin_end} <= DATE '{last_publish}';

        -- One row per video, the topic assigned before eligibility. A video whose assigned topic is
        -- not eligible is dropped, never moved to an older topic. analysis_rows_all keeps every video
        -- (the "every video" check and the same-channel-and-topic fork); the primary unit is each
        -- channel's first video on the topic.
        CREATE OR REPLACE TABLE analysis_rows_all{suffix} AS
        SELECT ap.* FROM analysis_pairs{suffix} ap JOIN assigned{ts} a USING (video_id, topic_id);
        CREATE OR REPLACE TABLE analysis_rows{suffix} AS
        SELECT * FROM analysis_rows_all{suffix} WHERE first_video;

        CREATE OR REPLACE TABLE channel_videos{suffix} AS
        SELECT o.* FROM outcome{suffix} o
        WHERE o.in_pool AND o.base IS NOT NULL AND o.age_days >= {al.MIN_AGE_DAYS}
          AND o.channel_id IN (SELECT DISTINCT channel_id FROM analysis_rows{suffix});
        """
    )


def fingerprint(con: duckdb.DuckDBPyConnection) -> None:
    read_at = con.execute("SELECT read_at FROM views_read").fetchone()[0]
    lines = [f"study 007 freeze; views read at {read_at} UTC",
             f"titles sha256 (locked): {pt.TITLES_SHA256}"]
    for t in ("titles", "views", "topic_ok", "all_pairs", "analysis_pairs", "analysis_rows_all", "analysis_rows",
              "analysis_rows_365", "analysis_rows_s5", "channel_videos"):
        lines.append(f"{t}: {con.execute(f'SELECT count(*) FROM {t}').fetchone()[0]} rows")
    h = hashlib.sha256()
    for (vid, views, at) in con.execute("SELECT video_id, views, views_at FROM views ORDER BY video_id").fetchall():
        h.update(f"{vid}\t{views}\t{at}\n".encode())
    lines.append(f"views sha256 (video_id TAB views TAB views_at): {h.hexdigest()}")
    missing = con.execute(
        f"""SELECT count(*) FROM titles t WHERE t.published_at < TIMESTAMP '{al.LAST_PUBLISH}' + INTERVAL '1 day'
            AND t.video_id NOT IN (SELECT video_id FROM views)""").fetchone()[0]
    lines.append(f"frozen titles published by LAST_PUBLISH with no view row (dropped): {missing}")
    ids = con.execute("SELECT string_agg(video_id, ',' ORDER BY video_id) FROM analysis_rows").fetchone()[0] or ""
    lines.append(f"analysis_rows video_id sha256: {hashlib.sha256(ids.encode()).hexdigest()}")
    hold = con.execute("SELECT count(*) FILTER (WHERE holdout), count(*) FROM analysis_rows").fetchone()
    lines.append(f"holdout rows: {hold[0]} of {hold[1]}")
    out = HERE / "freeze" / "manifest-fingerprint.txt"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--onset-sample", action="store_true", help="print the onset gate sample (no views)")
    ap.add_argument("--kind-sheet", action="store_true", help="print topics for the kind labels (no views)")
    ap.add_argument("--print-hashes", action="store_true", help="print the locked-file table")
    ap.add_argument("--check-gate", action="store_true",
                    help="check freeze/onset-gate.md against the sample and print its result (no views)")
    args = ap.parse_args()
    if args.print_hashes:
        for name in LOCKED_FILES:
            print(f"| `{name}` | `{locked_hash(name)}` |")
        return
    titles_only = args.onset_sample or args.kind_sheet or args.check_gate
    if not titles_only:
        require_tag()
        require_locked_files()
        read_gate()
        read_kinds()
        # One view read only. The committed fingerprint holds the hash of that read.
        # One view read only. After a finished freeze (fingerprint written) it refuses. After a crash it
        # reuses the views already stored and does not read them again.
        if (HERE / "freeze" / "manifest-fingerprint.txt").exists():
            raise SystemExit("The freeze is done (freeze/manifest-fingerprint.txt exists). It runs once.")
    views_stored = False
    if STORE.exists():
        c = duckdb.connect(str(STORE), read_only=True)
        views_stored = "views_read" in {r[0] for r in c.execute("SHOW TABLES").fetchall()}
        c.close()
    con = duckdb.connect(str(STORE))
    con.execute("SET memory_limit = '12GB'; SET threads = 4;")
    load_titles(con)
    pt.build_terms(con)
    if not titles_only:
        # Confirmatory fork: topics found with the looser spread rule. Built first, because the main
        # detection below overwrites the topic tables.
        locked = pt.SPREAD_MIN_CHANNELS
        pt.SPREAD_MIN_CHANNELS = FORK_SPREAD_MIN_CHANNELS
        pt.find_topics(con)
        pt.SPREAD_MIN_CHANNELS = locked
        build_topic_videos(con, ts="_s5")
    detect_topics(con)
    if args.check_gate or not titles_only:
        stats = check_gate_draws(con)
        print("onset gate", read_gate(), stats)
        if args.check_gate:
            return
    if args.onset_sample:
        for topic_id, term, onset, phrases in onset_sample(con):
            print(f"{topic_id}\t{term}\t{onset}\t{phrases[:4]}")
        return
    if args.kind_sheet:
        # Topic id, phrases and up to 5 titles from days 0-6 (earliest first, ties by video id).
        for row in con.execute(
            f"""WITH v AS (
                  SELECT DISTINCT t.topic_id, t.phrases, ti.title, ti.published_at, ti.video_id
                  FROM topic_ok t JOIN t2_cluster cl ON cl.root = t.topic_id JOIN term_use u ON u.term = cl.term
                  JOIN titles ti ON ti.video_id = u.video_id
                  WHERE t.onset BETWEEN DATE '{al.ONSET_FIRST}' AND DATE '{al.ONSET_LAST}'
                    AND u.day BETWEEN t.onset AND t.onset + 6)
                SELECT topic_id, phrases, list(title ORDER BY published_at, video_id)[1:5]
                FROM v GROUP BY 1, 2 ORDER BY 1""").fetchall():
            print("\t".join([row[0], " | ".join(row[1]), " || ".join(row[2])]))
        return
    if views_stored:
        print("reusing the stored view read of", con.execute("SELECT read_at FROM views_read").fetchone()[0])
    else:
        freeze_views(con)
    build_holdout(con)
    build_topic_videos(con)
    build_outcome(con, al.LAST_PUBLISH)
    build_outcome(con, LAST_PUBLISH_365, suffix="_365")
    build_outcome(con, al.LAST_PUBLISH, suffix="_s5", ts="_s5")
    fingerprint(con)


if __name__ == "__main__":
    main()
