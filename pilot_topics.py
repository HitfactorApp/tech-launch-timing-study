#!/usr/bin/env python3
"""Study 007 title-only pilot: find new tech topics from title text and publish dates.

WHAT THIS DOES
    1. Freezes the title, channel, publish date and duration of every long-form video
       (over 180 s) from 2021 on accepted, non-excluded Tech YouTube Corpus channels.
       It pulls NO view counts and NO other outcome. The pre-registration rule allows
       predictor-only work before the plan is fixed.
    2. Finds topic terms: word sequences (1 to 3 words) that are new in titles and then
       spread across channels fast. The rule:
         - at most MAX_PRIOR_CHANNELS channel used the phrase before the onset day;
         - at least ONSET_MIN_CHANNELS channels used it for the first time within
           ONSET_WINDOW_DAYS days from the onset day;
         - at least SPREAD_MIN_CHANNELS channels used it within SPREAD_DAYS days;
         - the onset is at least LOOKBACK_DAYS days after the first frozen day, so
           "new" always has a full year of history behind it.
    3. Prints counts and a random sample of topics for a hand check of topic quality.

RUN
    doppler run --project infra --config prd -- labs/.venv/bin/python \
      labs/studies/007-early-topic-coverage/pilot_topics.py [--refreeze]

    Needs MONITORING_PG_PASSWORD. Reads the read replica (PG_HOST to override).
    All SQL below interpolates only the fixed module constants, never outside input.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import random
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent
STORE = HERE / "pilot_titles.duckdb"

PG_HOST = os.environ.get("PG_HOST", "hitfactor-db-ovh-2.taile2a768.ts.net")
PG_DB = os.environ.get("PG_DB", "dbhitfactor")
PG_USER = os.environ.get("PG_USER", "monitoring")

# Topic rules (pilot values; the pre-registration fixes the final values).
FIRST_DAY = "2021-01-01"
LOOKBACK_DAYS = 365
MAX_PRIOR_CHANNELS = 1
ONSET_WINDOW_DAYS = 7
ONSET_MIN_CHANNELS = 3
SPREAD_DAYS = 30
SPREAD_MIN_CHANNELS = 8
FOLLOW_DAYS = 365  # topic videos are counted up to this many days after onset
MERGE_WINDOW_DAYS = 180  # videos used for the merge overlap (the value of the hand-checked pilot run)

TOKEN_RE = r"[a-z0-9][a-z0-9.+#\-]*[a-z0-9+#]|[a-z0-9]"
STOPWORDS = sorted(
    set(
        """a an the and or but of to in on for with at by from as is are was were be been it its this that these
        those i you he she we they my your our their me us them how what why when where who which vs not no do does
        did can will just new best top full free first one two three part ep episode video videos official live
        stream tutorial guide course review reviews update news week weekly daily vlog shorts short""".split()
    )
)


def pg_dsn() -> str:
    pwd = os.environ.get("MONITORING_PG_PASSWORD")
    if not pwd:
        raise SystemExit("MONITORING_PG_PASSWORD is missing. Run under doppler (infra/prd).")
    return f"host={PG_HOST} port=5432 dbname={PG_DB} user={PG_USER} password={pwd} sslmode=disable"


def freeze(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("INSTALL postgres; LOAD postgres;")
    con.execute(f"ATTACH '{pg_dsn()}' AS pg (TYPE postgres, READ_ONLY)")
    # postgres_query runs the join on the server and streams one result. A plain scan of
    # pg.youtube."Video" splits the large table into parallel ctid ranges, and the replica
    # closed that connection.
    pg_sql = f"""
        SELECT v.id AS video_id, v.channel_id, v.title,
               (v.published_at AT TIME ZONE 'UTC') AS published_at, v.duration_seconds
        FROM youtube."AttentionCorpusVideo" acv
        JOIN youtube."Video" v ON v.id = acv.video_id
        JOIN youtube."AttentionCorpusChannel" c ON c.channel_id = v.channel_id
        WHERE c.gate_status = 'accepted' AND c.status <> 'excluded'
          AND v.duration_seconds > 180
          AND v.published_at >= TIMESTAMPTZ '{FIRST_DAY} 00:00:00+00'
          AND v.title IS NOT NULL
    """
    quoted = pg_sql.replace("'", "''")  # postgres_query takes a constant string literal
    con.execute(f"CREATE OR REPLACE TABLE titles AS SELECT * FROM postgres_query('pg', '{quoted}')")
    con.execute("DETACH pg")


# The titles frozen on 2026-12-11 (preregistration.md, "Frozen inputs"). freeze.py stops on a mismatch.
TITLES_SHA256 = "9600776909a03a3dbb9701318ca054659187ac9d5ede54b25b29ede3772c1669"
TITLES_ROWS = 3_879_238


def titles_fingerprint(con: duckdb.DuckDBPyConnection, table: str = "titles") -> tuple[int, str]:
    """sha256 over the rows sorted by video id: video_id TAB channel_id TAB published_at
    (%Y-%m-%dT%H:%M:%S) TAB duration_seconds TAB title LF."""
    h = hashlib.sha256()
    n = 0
    cur = con.execute(
        f"""SELECT video_id, channel_id, strftime(published_at, '%Y-%m-%dT%H:%M:%S'), duration_seconds, title
            FROM {table} ORDER BY video_id"""
    )
    while rows := cur.fetchmany(100_000):
        for r in rows:
            h.update(("\t".join(str(x) for x in r) + "\n").encode())
        n += len(rows)
    return n, h.hexdigest()


def build_terms(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("CREATE OR REPLACE TABLE stopword AS SELECT unnest(?::VARCHAR[]) AS w", [STOPWORDS])
    con.execute(
        f"""
        CREATE OR REPLACE TABLE tok AS
        SELECT video_id, channel_id, CAST(published_at AS DATE) AS day,
               list_filter(regexp_extract_all(lower(title), '{TOKEN_RE}'),
                           x -> length(x) >= 2 OR regexp_full_match(x, '[0-9]+')) AS t
        FROM titles;

        CREATE OR REPLACE TABLE term_use AS
        WITH g AS (
          SELECT video_id, channel_id, day, t[i : i + n - 1] AS words
          FROM tok, (VALUES (1), (2), (3)) AS ns(n), range(1, len(t) - n + 2) AS r(i)
        )
        SELECT DISTINCT array_to_string(words, ' ') AS term, video_id, channel_id, day
        FROM g
        WHERE words[1] NOT IN (SELECT w FROM stopword)
          AND words[-1] NOT IN (SELECT w FROM stopword)
          AND NOT list_bool_and(list_transform(words, x -> regexp_full_match(x, '[0-9]+')))
          AND list_bool_or(list_transform(words, x -> length(x) >= 3 AND regexp_matches(x, '[a-z]')));
        """
    )


def find_topics(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(
        f"""
        -- First use of each term by each channel.
        CREATE OR REPLACE TABLE first_use AS
        SELECT term, channel_id, min(day) AS d FROM term_use GROUP BY 1, 2;

        CREATE OR REPLACE TABLE cand AS
        SELECT term FROM first_use GROUP BY term HAVING count(*) >= {SPREAD_MIN_CHANNELS};

        -- Rank channels by first use. With at most MAX_PRIOR_CHANNELS earlier channels, the onset is the
        -- first use of channel k (k = 1 .. MAX_PRIOR_CHANNELS + 1) when channel k + ONSET_MIN_CHANNELS - 1
        -- also first used the term within ONSET_WINDOW_DAYS days.
        CREATE OR REPLACE TABLE ranked AS
        SELECT f.term, f.d, row_number() OVER (PARTITION BY f.term ORDER BY f.d, f.channel_id) AS k
        FROM first_use f JOIN cand USING (term);

        CREATE OR REPLACE TABLE onset AS
        SELECT a.term, min(a.d) AS onset
        FROM ranked a JOIN ranked b
          ON b.term = a.term AND b.k = a.k + {ONSET_MIN_CHANNELS - 1}
        WHERE a.k <= {MAX_PRIOR_CHANNELS + 1}
          AND b.d - a.d <= {ONSET_WINDOW_DAYS - 1}
        GROUP BY a.term;
        -- k <= MAX_PRIOR_CHANNELS + 1 already means at most MAX_PRIOR_CHANNELS channels used the term earlier.

        CREATE OR REPLACE TABLE topic AS
        SELECT o.term, o.onset,
          count(DISTINCT u.channel_id) FILTER (WHERE u.day < o.onset + {SPREAD_DAYS}) AS ch_30d,
          count(*) FILTER (WHERE u.day < o.onset + {MERGE_WINDOW_DAYS}) AS videos_180d,
          count(DISTINCT u.channel_id) FILTER (WHERE u.day < o.onset + {MERGE_WINDOW_DAYS}) AS ch_180d
        FROM onset o JOIN term_use u ON u.term = o.term AND u.day >= o.onset
        WHERE o.onset >= DATE '{FIRST_DAY}' + {LOOKBACK_DAYS}
        GROUP BY 1, 2;

        CREATE OR REPLACE TABLE topic_spread AS
        SELECT * FROM topic WHERE ch_30d >= {SPREAD_MIN_CHANNELS};
        """
    )
    clean_topics(con)


MONTHS = "jan|january|feb|february|mar|march|apr|april|may|jun|june|jul|july|aug|august|sep|sept|september|oct|october|nov|november|dec|december"
MERGE_ONSET_DAYS = 7  # phrases from one launch start within a week of each other
MERGE_OVERLAP = 0.6  # shared videos / videos of the smaller phrase
NOVEL_TOKEN_MAX_CHANNELS = 5  # a word used by at most this many channels in the year before onset is a new name
SUB_GAP_DAYS = 7  # a name-like part of the phrase that other channels used more than this many days earlier
DUP_TITLE_MAX_SHARE = 0.3  # max share of first-30-day videos whose full title another channel also used
# Name-like phrase: a token that mixes letters and digits (k3, gpt-4o, 27b), or a word followed by a
# version number (opus 5.5, gemma 4, 2026.12). A bare 4-digit year is not a version.
NAME_MIXED = r"(^| )[^ ]*([a-z][^ ]*[0-9]|[0-9][^ ]*[a-z])[^ ]*( |$)"
NAME_VERSION = r"[a-z][a-z0-9+#.\-]* (v?[0-9]+(\.[0-9]+)+|v?[0-9]{1,3})( |$)"
# Course, puzzle and series words (Day 2, Lab 3, Lesson 4, Challenge 1).
SERIES_WORDS = sorted(
    set(
        """day lab labs labsession challenge lesson lessons chapter module session lecture lec assignment task
        problem exercise question level season unit class practical experiment tp week part ep episode quiz
        homework hw""".split()
    )
)


def clean_topics(con: duckdb.DuckDBPyConnection) -> None:
    """Title-only quality rules: drop dates and problem numbers, keep name-like phrases, merge one launch."""
    SERIES_SQL = "[" + ", ".join(f"'{w}'" for w in SERIES_WORDS) + "]::VARCHAR[]"  # fixed constants
    con.execute("CREATE OR REPLACE TABLE stopword AS SELECT unnest(?::VARCHAR[]) AS w", [STOPWORDS])
    con.execute(
        f"""
        -- Rule 1: no month names; no bare integer of 3+ digits unless it is a year 2000-2039.
        CREATE OR REPLACE TABLE t1 AS
        SELECT * FROM topic_spread
        WHERE NOT regexp_matches(term, '(^| )({MONTHS})( |$)')
          AND NOT list_bool_or(list_transform(string_split(term, ' '),
                x -> regexp_full_match(x, '[0-9]{{3,}}') AND NOT regexp_full_match(x, '20[0-3][0-9]')));

        -- Rule 2a: no course, puzzle or series words.
        CREATE OR REPLACE TABLE t1s AS
        SELECT * FROM t1
        WHERE NOT list_has_any(string_split(term, ' '), {SERIES_SQL});

        -- Rule 2b: name-like phrase, or a phrase with a new word. A new word has 3+ letters, no digit,
        -- is not a stopword, and at most N channels used it in the year before onset.
        CREATE OR REPLACE TABLE t1_tok AS
        SELECT term, onset, unnest(string_split(term, ' ')) AS tok FROM t1s;
        CREATE OR REPLACE TABLE tok_prior AS
        SELECT k.term, k.tok, count(DISTINCT u.channel_id) AS prior_ch
        FROM t1_tok k LEFT JOIN term_use u
          ON u.term = k.tok AND u.day < k.onset AND u.day >= k.onset - {LOOKBACK_DAYS}
        WHERE regexp_full_match(k.tok, '[a-z][a-z.+#\\-]*[a-z+#]') AND length(k.tok) >= 3
          AND k.tok NOT IN (SELECT w FROM stopword)
        GROUP BY 1, 2;
        CREATE OR REPLACE TABLE t2a AS
        SELECT t1s.* FROM t1s
        WHERE regexp_matches(term, '{NAME_MIXED}')
           OR regexp_matches(term, '{NAME_VERSION}')
           OR term IN (SELECT term FROM tok_prior WHERE prior_ch <= {NOVEL_TOKEN_MAX_CHANNELS});

        -- Rule 2c: no late fragment. Drop the phrase if a name-like part of it (opus 5.5 in
        -- "code opus 5.5") was used by more than MAX_PRIOR_CHANNELS channels in the year before,
        -- up to SUB_GAP_DAYS before onset. Those videos stay with the older topic.
        CREATE OR REPLACE TABLE sub AS
        WITH s AS (SELECT term, onset, string_split(term, ' ') AS w FROM t2a)
        SELECT term, onset, array_to_string(w[i : i + n - 1], ' ') AS sub
        FROM s, range(1, len(w)) AS ns(n), range(1, len(w) - n + 2) AS r(i);
        CREATE OR REPLACE TABLE sub_prior AS
        SELECT s.term, s.sub, count(DISTINCT u.channel_id) AS prior_ch
        FROM sub s JOIN term_use u
          ON u.term = s.sub AND u.day < s.onset - {SUB_GAP_DAYS} AND u.day >= s.onset - {LOOKBACK_DAYS}
        WHERE regexp_matches(s.sub, '{NAME_MIXED}') OR regexp_matches(s.sub, '{NAME_VERSION}')
        GROUP BY 1, 2;
        CREATE OR REPLACE TABLE t2b AS
        SELECT * FROM t2a
        WHERE term NOT IN (SELECT term FROM sub_prior WHERE prior_ch > {MAX_PRIOR_CHANNELS});

        -- Rule 2d: no shared-assignment uploads. Drop the phrase if over DUP_TITLE_MAX_SHARE of its
        -- first-30-day videos have a full title (letters and digits only) that another channel also used.
        CREATE OR REPLACE TABLE dup AS
        WITH v AS (
          SELECT t.term, u.video_id, u.channel_id FROM t2b t JOIN term_use u
            ON u.term = t.term AND u.day >= t.onset AND u.day < t.onset + {SPREAD_DAYS}
        ),
        n AS (
          SELECT v.*, trim(regexp_replace(lower(ti.title), '[^a-z0-9]+', ' ', 'g')) AS nt
          FROM v JOIN titles ti USING (video_id)
        ),
        c AS (SELECT term, nt, count(DISTINCT channel_id) AS ch FROM n GROUP BY 1, 2)
        SELECT n.term, avg(CASE WHEN c.ch >= 2 THEN 1.0 ELSE 0.0 END) AS dup_share
        FROM n JOIN c USING (term, nt) GROUP BY 1;
        CREATE OR REPLACE TABLE t2 AS
        SELECT t2b.* FROM t2b LEFT JOIN dup USING (term)
        WHERE coalesce(dup.dup_share, 0) <= {DUP_TITLE_MAX_SHARE};

        -- Rule 3: merge phrases of one launch (onsets within a week, heavy video overlap).
        CREATE OR REPLACE TABLE t2_vid AS
        SELECT t2.term, t2.onset, u.video_id
        FROM t2 JOIN term_use u ON u.term = t2.term
         AND u.day >= t2.onset AND u.day < t2.onset + {MERGE_WINDOW_DAYS};
        CREATE OR REPLACE TABLE t2_n AS SELECT term, count(*) AS n FROM t2_vid GROUP BY 1;
        CREATE OR REPLACE TABLE t2_edge AS
        SELECT a.term AS a, b.term AS b
        FROM t2_vid a JOIN t2_vid b ON a.video_id = b.video_id AND a.term < b.term
         AND abs(a.onset - b.onset) <= {MERGE_ONSET_DAYS}
        GROUP BY 1, 2
        HAVING count(*) >= {MERGE_OVERLAP} * least(
          (SELECT n FROM t2_n WHERE term = a.term), (SELECT n FROM t2_n WHERE term = b.term));
        """
    )
    terms = [r[0] for r in con.execute("SELECT term FROM t2").fetchall()]
    parent = {t: t for t in terms}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in con.execute("SELECT a, b FROM t2_edge ORDER BY a, b").fetchall():
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    # The topic id is the alphabetically first phrase of the merged group, so it does not depend on
    # the order of the edges.
    first: dict[str, str] = {}
    for t in terms:
        r = find(t)
        first[r] = min(first[r], t) if r in first else t
    con.execute("CREATE OR REPLACE TABLE t2_cluster (term VARCHAR, root VARCHAR)")
    con.executemany("INSERT INTO t2_cluster VALUES (?, ?)", [(t, first[find(t)]) for t in terms])
    con.execute(
        f"""
        -- One topic per cluster: label = the phrase used by the most channels; onset = earliest onset.
        CREATE OR REPLACE TABLE topic_ok AS
        WITH m AS (SELECT c.root, t2.* FROM t2_cluster c JOIN t2 USING (term))
        SELECT root AS topic_id,
               arg_max(term, ch_30d * 1000 - length(term)) AS term,
               min(onset) AS onset, max(ch_30d) AS ch_30d, count(*) AS n_phrases,
               list(term ORDER BY term) AS phrases
        FROM m GROUP BY root;

        -- Rule 4: each video gets the newest topic it names (latest onset on or before its publish day,
        -- within the follow window). Ties on onset: larger ch_30d, then smaller topic id.
        CREATE OR REPLACE TABLE video_topic AS
        WITH hits AS (
          SELECT DISTINCT u.video_id, u.channel_id, u.day, t.topic_id, t.onset, t.ch_30d
          FROM t2_cluster c JOIN topic_ok t ON t.topic_id = c.root
          JOIN term_use u ON u.term = c.term
          WHERE u.day >= t.onset AND u.day < t.onset + {FOLLOW_DAYS}
        )
        SELECT video_id, channel_id, day, topic_id, onset, datediff('day', onset, day) AS days_since_onset
        FROM hits
        QUALIFY row_number() OVER (PARTITION BY video_id ORDER BY onset DESC, ch_30d DESC, topic_id) = 1;
        """
    )


def report(con: duckdb.DuckDBPyConnection) -> None:
    n_titles, n_ch = con.execute("SELECT count(*), count(DISTINCT channel_id) FROM titles").fetchone()
    print(f"titles frozen: {n_titles:,} videos on {n_ch:,} channels")
    steps = [("topic_spread", "burst rule"), ("t1", "no dates"), ("t1s", "no series words"),
             ("t2a", "name-like"), ("t2b", "no late fragment"), ("t2", "no shared titles"),
             ("topic_ok", "merged")]
    for (name, label) in steps:
        print(f"{label} ({name}): {con.execute(f'SELECT count(*) FROM {name}').fetchone()[0]:,}")
    random.seed(11)
    for before, after, label in (("t1s", "t2a", "name-like"), ("t2a", "t2b", "late fragment"), ("t2b", "t2", "shared titles")):
        dropped = [r[0] for r in con.execute(
            f"SELECT term FROM {before} WHERE term NOT IN (SELECT term FROM {after}) ORDER BY term").fetchall()]
        print(f"dropped by {label}: {len(dropped):,}; sample: {random.sample(dropped, min(15, len(dropped)))}")
    from analysis_lib import LAST_PUBLISH, ONSET_FIRST, ONSET_LAST

    usable = con.execute(
        f"""SELECT count(DISTINCT t.topic_id), count(v.video_id), count(v.video_id) FILTER (WHERE v.days_since_onset < 7),
                  count(DISTINCT v.channel_id)
           FROM topic_ok t LEFT JOIN video_topic v USING (topic_id)
           WHERE t.onset BETWEEN DATE '{ONSET_FIRST}' AND DATE '{ONSET_LAST}'
             AND v.day <= DATE '{LAST_PUBLISH}'""").fetchone()
    print(f"usable (onset {ONSET_FIRST} to {ONSET_LAST}, published by {LAST_PUBLISH}, before the complete-bin "
          f"rule): {usable[0]:,} topics, {usable[1]:,} videos ({usable[2]:,} in days 0-6) on {usable[3]:,} channels")
    print("topics by onset year (after the quality rules; videos = one newest topic per video):")
    for yr, n, med_ch, vids, early, chans in con.execute(
        """SELECT year(t.onset), count(DISTINCT t.topic_id), median(t.ch_30d),
                  count(v.video_id), count(v.video_id) FILTER (WHERE v.days_since_onset < 14),
                  count(DISTINCT v.channel_id)
           FROM topic_ok t LEFT JOIN video_topic v USING (topic_id) GROUP BY 1 ORDER BY 1"""
    ).fetchall():
        print(f"  {yr}: {n:,} topics, median {med_ch} ch/30d, {vids:,} videos ({early:,} early) on {chans:,} channels")
    terms = [r[0] for r in con.execute("SELECT term FROM topic_ok ORDER BY term").fetchall()]
    random.seed(7)
    sample = random.sample(terms, min(80, len(terms)))
    print("random sample of 80 topics (for the hand check):")
    for t in sorted(sample):
        onset, ch, phrases = con.execute("SELECT onset, ch_30d, phrases FROM topic_ok WHERE term = ?", [t]).fetchone()
        print(f"  {t!r} onset {onset} ch_30d {ch} phrases {phrases[:4]}")
    print("largest 25 topics by channels in 30 days:")
    for t, onset, ch in con.execute("SELECT term, onset, ch_30d FROM topic_ok ORDER BY ch_30d DESC LIMIT 25").fetchall():
        print(f"  {t!r} onset {onset} channels_30d {ch}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--refreeze", action="store_true")
    ap.add_argument("--rebuild-terms", action="store_true")
    args = ap.parse_args()
    con = duckdb.connect(str(STORE))
    con.execute("SET memory_limit = '12GB'; SET threads = 4;")

    def has(table: str) -> bool:
        return bool(con.execute("SELECT count(*) FROM information_schema.tables WHERE table_name = ?", [table]).fetchone()[0])

    if args.refreeze or not has("titles"):
        freeze(con)
    if args.refreeze or args.rebuild_terms or not has("term_use"):
        build_terms(con)
    find_topics(con)
    report(con)


if __name__ == "__main__":
    main()
