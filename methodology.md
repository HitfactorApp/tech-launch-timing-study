# Methodology: Study 007

This file explains how the study was done. The plan in [preregistration.md](./preregistration.md)
governs every rule. Where this file and the plan differ, the plan is correct.

## Study type

An observational study with a plan fixed in advance. The plan was tagged `007-v1-preregistration`
and archived on Zenodo ([10.5281/zenodo.25109535](https://doi.org/10.5281/zenodo.25109535)) before
any view count was read. Nothing was randomized, so no result here proves cause.

## Data

- **Videos:** long-form videos (over 180 seconds) from the channels in the Hitfactor tech YouTube
  corpus, published from 2021-01-01. The frozen title table holds 3,879,238 videos on 75,954
  channels. Its sha256 is in the plan.
- **Views:** one read of lifetime views, taken on 2026-12-12 at 01:15:26 UTC. Every video in the
  study was at least 180 days old at its reading. The read covers 3,624,170 videos. Its sha256 is in
  [freeze/manifest-fingerprint.txt](./freeze/manifest-fingerprint.txt).
- **Dropped:** deleted and private videos, videos with 0 views, and readings older than 2026-11-11.

## Topics, from titles only

A topic is a phrase in video titles that:

1. at most 1 channel used before its onset day;
2. at least 3 channels used in a 7-day burst (the first day of the burst is day 0, the "onset");
3. at least 8 channels used within 30 days;
4. passes the plan's rules for new words, common words, series words and late fragments of older
   names (see the plan's Locked constants).

Phrases of one launch merge into one topic. 715 topics passed these rules, and 432 had an onset from
2022-01-01 to 2026-05-08. After the eligibility rules, 414 topics have videos in the study.
`pilot_topics.py` holds the exact rules and word lists. No rule read a view count.

**Topic kinds.** Before the tag, an AI assistant working for the study author labeled each topic
"release" (a new product, model, version or tool), "security" or "other", from titles and public
web pages. No person checked each label. 355 of the 414 topics are releases, 8 are security topics
and 51 are other.

## The onset check

Before the tag, an AI assistant working for the study author compared the onset day of 61 randomly
drawn topics with the vendor's first public launch date. 60 topics had a launch date. The median
error was 1 day, but only 86.7% were within 7 days, and the plan needed 90%. So the check failed,
and the plan merged days 0-6 and 7-29 into one first bin, 0-29. The table is in
[freeze/onset-gate.md](./freeze/onset-gate.md).

## Unit and outcome

- **Unit:** a channel's first video on a topic, in days 0 to 364 after the onset. Later videos of
  the same channel on the same topic are left out of the headline. A video that names two topics goes
  to the newer one.
- **Time groups:** days 0-29, 30-89, 90-179 and 180-364 after the onset. A topic adds videos to a
  group only if the whole group was over before 2026-05-15, so no group is part-filled.
- **Multiple:** the video's views divided by its baseline. The baseline is the median views of the
  k nearest uploads before and the k nearest uploads after the video on the same channel, where k is
  up to 15 and at least 5. Baseline uploads are never topic videos.
- **Outcome:** the natural log of the multiple.

## Model

Least squares of the log multiple on the time groups, with one fixed effect per topic and one per
channel. Days 180-364 are the comparison group. The fixed effects are removed by alternating
weighted demeaning, at most 1,000 passes, until no value changes by more than 1e-9.

Each time group has one 95% interval from a two-way cluster bootstrap: in each of 2,000 resamples
(seed 7), draw channels with replacement, then topics with replacement, and weight each video by
(times its channel was drawn) x (times its topic was drawn). The interval is the 2.5th to 97.5th
percentile of the resample estimates.

**Classes**, first match wins: "unclear" if more than 5% of resamples give no estimate; "better" if
the lower bound is above 0; "worse" if the upper bound is below 0; "no better" if the interval is
inside -16.7% to +20%; otherwise "unclear". The verdict comes from the class of the first group, in
the fixed wordings of the plan.

## Holdout and power

The channels were split by a hash of the channel key: about 30% held back (1,163 channels with
3,945 videos in the headline) and 70% used to build the analysis (2,601 channels, 9,019 videos).
The headline is the fit on the held-back channels, read once.

Before that read, a power check on the build channels projected the interval width for the held-back
channels. It projected a half-width of 0.355 on the log scale for the first group, above the 0.182
limit, so the smallest first-month advantage that the test could detect was about 66%. This was
published before the read ([aggregates/power.json](./aggregates/power.json)).

## Checks

- **12 confirmatory checks** can each stop the headline. Each one changes one choice: rows,
  weights, topic set, baseline or fixed effects. The plan lists them with their veto rules. One
  check vetoed: "same channel and same topic", which the plan said in advance leans toward "early
  is better".
- **Three-Analysis Rule:** the headline (least squares), the same with the log multiple winsorized at
  the 1st and 99th percentiles, and median regression with topic fixed effects.
- **H2 and H3:** the first-group estimate, and the rate of 2x, 3x, 5x, 10x and 20x hits in the
  first group against the comparison group, with a Benjamini-Hochberg correction.
- **Exploratory analyses** (no veto): subgroups by channel type, channel size, topic size, onset
  year and version-number topics, and E5, which compares topic videos with the same channel's other
  videos from the same month.

## Software and run

Python 3.11.14, pandas 3.0.3, numpy 2.4.6, scipy 1.17.1, statsmodels 0.14.6 and DuckDB 1.5.3 on
Linux. The holdout stage ran as `run_analysis.py holdout` through
[rerun/official_rerun.py](./rerun/official_rerun.py), which sets DuckDB to one thread and changes no
study code. The command also set `OPENBLAS_NUM_THREADS=1` and `OMP_NUM_THREADS=1`. See Transparent Changes in [report.md](./report.md).

## What the dataset proves and what it does not

The [dataset](./dataset/README.md) lets a reader repeat every fit, every bootstrap draw and every
baseline. It does not let a reader check the view counts or the topic detection against YouTube,
because it holds no YouTube ids or titles. It is a methods-reproduction dataset, not a
measurement-verification dataset.
