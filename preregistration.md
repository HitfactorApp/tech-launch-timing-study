# Pre-registration: Early Coverage of New Tech Topics vs. Views

> Phase 2 deliverable. This file is committed and pushed to a public repository, tagged
> `007-v1-preregistration`, and archived on Zenodo BEFORE any view count is related to topic timing.
> The Zenodo record date is the outside timestamp. Deviations after that go in Transparent Changes.
> The code at the tag (`pilot_topics.py`, `analysis_lib.py`, `freeze.py`, `run_analysis.py`) implements
> this file. Where code and text differ, this text governs, and the difference is logged as a deviation.
> `freeze.py` refuses to read view counts until the tag is on the public remote and the Zenodo DOI of
> the tagged release resolves. The DOI exists only after the archive, so exactly one commit after the
> tag is allowed before the view read: it sets `PREREG_DOI` in `freeze.py` and changes nothing else.
> The report links that commit and its one-line diff.
> Two judgment steps are done and committed BEFORE the tag, from titles and public web pages only:
> the onset gate (`freeze/onset-gate.md`) and the topic kinds (`topic-kinds.tsv`). No later choice
> can change them. `freeze.py` and `run_analysis.py` refuse to run unless the local
> `preregistration.md` equals the tagged one and every file in "Locked files" matches its sha256.

**Status:** Final. Tagged as `007-v1-preregistration`.

**Onset gate result (fixed before the tag): fail.** 61 topics were checked, and 60 had a public
launch date. The median onset error was 1 day, but only 86.7% of the 60 were within 7 days (the gate
needs 90%). Most misses are products that were announced weeks or months before people could use
them. So bins 0-6 and 7-29 merge into one first bin, 0-29, as the rule below says. This study can
tell "the first month" apart from later months. It cannot tell the first week apart from the rest
of the first month.

## Locked files

The sha256 of each file at the tag. `freeze.py` is hashed with its `PREREG_DOI` line set to the empty
value, so the one allowed commit after the tag keeps its hash. The code files are released with the
report, so a reader can check them against this table.

| File | sha256 |
|---|---|
| `analysis_lib.py` | `b467bbb36d29f4bc5269213253294b75a588296c1546f026c2b14caf1427f739` |
| `freeze.py` | `b2f66214e83453b16b737065bb825f5537fdf837bf39b86b1dc0999547d6cf3a` |
| `pilot_topics.py` | `958e5c8443e08ae90e9c8b2bc34c196eb9da10116236bf9f1d3f3144906688be` |
| `run_analysis.py` | `71fc9ab8203554317598002affffc5b04a5074955080281950532963334b04f4` |
| `topic-kinds.tsv` | `e1a9be2cd8cdc78a8c8fcd6d7001ff01ce72764220781554b7068872b965197d` |
| `freeze/onset-gate.md` | `c9d812512f8176bb2bb8a4167da35a2585158fcef888ff3ab6859c6adf94b6c3` |

**Design spec:** [design-spec.md](./design-spec.md)

## Prior exposure

- **Have we seen this relationship before?** Not on this corpus and not as an early-versus-later
  contrast in days. Related exposure, stated in full:
  - Study 006 (published) and its working notes saw that the "I asked AI to make me money" format
    did best on the channels that used it first, and that later copies did worse. That was one format
    on 85 channels, not topic timing on the tech corpus.
  - An internal October 2026 feature set for an attention model computed a "days since the first
    corpus video on the topic" input. The analyst found no recorded result that relates it to views
    and did not read one.
  - An internal 2026-11-11 backtest for a story-idea ranking tool measured how fast the chance of a
    breakout video on a news story falls with the story's age in hours (about half after 2 to 3 days).
    It measured hours after a news post, used breakouts as the outcome, and did not use channel
    multiples or a 6-to-12-month comparison. The analyst knew its result when writing this file.
  - The Better Stack channel study (one channel, internal) found that topic choice drives most of that
    channel's results. It did not measure timing.
- **Data touched before this file:** row counts by year, view-count freshness counts, counts of the
  corpus ad label, delete flag, the app's hidden flag and privacy status, and the title-only pilot
  (`pilot_topics.py`), which reads titles, channels, durations and publish dates and no views. The
  pilot set the topic rules from title text only, in five runs. Each change fixed a topic quality
  problem seen in a random sample of topic phrases. No run read a view count. The sample counts in the
  design spec come from the same title-only data, plus a dry run of `freeze.py` and `run_analysis.py`
  with fake view counts (a hash of the video id). The dry-run script, `dryrun_fake_views.py`, is in
  the study folder. Its verdicts are noise and were not used for any choice.
- **Judgment steps before the tag:** the onset gate and the topic kinds (see Gates and Topic kinds)
  read titles and public launch pages only. Both are committed before the tag.
- **Priors:** the backtest above makes us expect a short news advantage of days, not months. We expect
  early videos to do somewhat better, more on news-style channels. A null or a reversal is plausible,
  because later videos can win search traffic.
- This pre-registration fixes the analysis to prevent specification searching. It does not claim that
  the analyst is blind to the corpus. The channel holdout is the main protection.

## Feature provenance and leakage audit

| Predictor or filter | Built from | Outcome in it? | Selected by view fit? | Use |
|---|---|---|---|---|
| Topic membership and onset day | Title text and publish dates of the frozen titles | No | No: constants set from titles only | Predictor |
| Days since onset | Publish date minus onset day | No | No | Predictor |
| Corpus ad label | A classifier that reads view and like counts | Yes | No | One exploratory fork only, never the headline or a veto |
| Vendor channel | Topic phrase words and the channel title | No | No | One confirmatory fork |
| Topic kind | Topic phrases and first-week titles, labeled before the tag | No | No | One confirmatory fork, one exploratory fork |

## Estimand

Among long-form videos whose titles name a new tech topic, counting only each channel's first video on
each topic: the ratio of the channel multiple of a video
published in a given number of days after the topic's onset to the channel multiple of a video
published 180 to 364 days after onset. The channel multiple compares a video with the same channel's
non-topic uploads made at about the same time. The model holds the topic and the channel fixed (see
Primary analysis). It compares videos inside each topic and inside each channel, and joins these
comparisons across topics and channels. A topic with no video in the reference bin still adds to the
estimates through its other bins. In the title-only data, 176 of 432 topics have a reference-bin
video, so part of each contrast is indirect. The indirect part assumes three things: (1) the bin
effect is the same across topics and launch years, (2) a channel's own level stays the same between
its early and its late topic videos, apart from the bin effect, and (3) the bin effect is the same on
every channel. If (3) fails, least squares gives each bin a weighted mean of the channel effects,
with more weight on channels with topic videos in several bins, and a bin's coefficient can take in
part of the other bins' effects. The "equal weight per topic" and "without the 10 channels with the
most topic videos" forks check the weighting. A confirmatory fork keeps only the topics
that have a reference-bin video. Under the veto rule, that fork vetoes when it shows the window ends in
a different bin, so a failure of assumption (1) that moves the window is reported.

The question is when a creator should make their one video on a new topic. A channel's second or later
video on a topic it already covered is a different choice: its audience saw the first one. So the
headline keeps only each channel's first video on each topic, found from titles alone before any rule
that reads views and before the newest-topic assignment: among all of the channel's videos that use
any phrase of the topic in days 0-364, the earliest publish day, ties by video id. A later video
whose first video fails a rule, or was assigned to a newer topic, is dropped. It is never moved up to
"first". A channel that covered the launch earlier under a name the topic does not merge can still
have a follow-up counted as its first video (see Known limits).

The sample holds only videos whose titles name a new topic. That is a creator choice. The estimand does
not say whether covering a new topic beats not covering it. That second question is exploratory (E5).

## Frozen inputs

- **Titles (topic detection):** the table `titles` frozen on 2026-12-11 by `pilot_topics.py` from the
  accepted, non-excluded Tech YouTube Corpus channels: long-form videos (duration over 180 s) published
  from 2021-01-01, with a title. 3,879,238 videos on 75,954 channels, last publish 2026-12-11 17:37 UTC.
  Fingerprint: sha256 over the rows sorted by video id, one line per row,
  `video id TAB channel key TAB publish time (UTC, %Y-%m-%dT%H:%M:%S) TAB duration in seconds TAB title LF`.
  The channel key is `channel_` followed by the YouTube channel id (`channel_UC...`)
  = `9600776909a03a3dbb9701318ca054659187ac9d5ede54b25b29ede3772c1669`.
  Topic detection runs on this table only. `freeze.py` checks the fingerprint and stops on a mismatch.
- **Views (outcome):** one read of `latest_views` and `latest_views_at`, taken once after the DOI
  resolves. The read takes every corpus video published from one day before `FIRST_DAY` to the end of
  the day after `LAST_PUBLISH` (UTC; no duration filter) and keeps the rows that match a frozen video
  id. Videos published after `LAST_PUBLISH` are never used, so the read stops there. A frozen video with no view row is
  dropped, and the manifest gives the count. Each video has one reading; there is no choice between
  readings. Accepted readings are dated from `READING_FIRST` to the time of the read. `freeze.py` writes
  the read time (UTC) and the sha256 of the read to `freeze/manifest-fingerprint.txt`. The study uses
  the first complete read. `freeze.py` refuses to run after `freeze/manifest-fingerprint.txt` exists.
  If it stops before that file is written, a rerun reuses the views already stored and does not
  read them again. Sample eligibility uses only the fixed dates below, not the read date.
- **Deleted and private videos:** a video with a delete date or the privacy status "private" at the
  views read is dropped, as a topic video and as a baseline neighbor. Unlisted
  videos and videos with no privacy status stay: an unlisted video keeps its views, and dropping it
  would remove launch videos that a creator hid after a poor start. The app's own "hidden" flag is
  a display setting inside Hitfactor, not a YouTube state, and is not used. Before the tag, 1,711 corpus
  videos in the date range had a delete date and 1,149 were unlisted.

## Locked constants

**Topic detection (title only, `pilot_topics.py` at the tagged commit):**

| Name | Value | Meaning |
|---|---|---|
| `FIRST_DAY` | 2021-01-01 | First publish date in the frozen titles |
| `LOOKBACK_DAYS` | 365 | Onset must be at least this many days after `FIRST_DAY`. The novel-token and late-fragment rules look back this many days. The prior-use rule counts every use since `FIRST_DAY`, so its lookback is 365 days or more and grows with the onset date. |
| `MAX_PRIOR_CHANNELS` | 1 | Channels that may use the phrase before onset |
| `ONSET_WINDOW_DAYS` / `ONSET_MIN_CHANNELS` | 7 / 3 | First-use burst that sets the onset day |
| `SPREAD_DAYS` / `SPREAD_MIN_CHANNELS` | 30 / 8 | The topic must reach 8 channels in 30 days |
| `NOVEL_TOKEN_MAX_CHANNELS` | 5 | A new word: at most 5 channels used it in the year before onset |
| `SUB_GAP_DAYS` | 7 | Late-fragment rule: a name-like part used by 2+ channels more than 7 days before onset, within the 365-day lookback |
| `DUP_TITLE_MAX_SHARE` | 0.3 | Shared-assignment rule |
| `MERGE_ONSET_DAYS` / `MERGE_OVERLAP` / `MERGE_WINDOW_DAYS` | 7 / 0.6 / 180 | Merge phrases of one launch, using videos in the first 180 days. Merges chain (union-find), so two phrases of one topic can have onsets more than 7 days apart; the topic onset is the earliest. |
| Topic id | the alphabetically first phrase of the merged topic | Does not depend on processing order |
| Topic size (`ch_30d`) | the largest 30-day channel count of the topic's phrases | Used by E3 and one exploratory fork |
| Word lists and patterns | as in `pilot_topics.py` at the tagged commit | Stopwords, series words, month names, name-like patterns |

**Topic videos and assignment:**

- A **topic video** is a video whose title holds a phrase of a detected topic (any of the 715 topics,
  any onset) and that was published on day 0 to 364 after that topic's onset.
- **Assignment comes before eligibility.** Each topic video goes to its newest topic: the latest onset
  among all detected topics it names. Ties on onset go to the topic with the larger `ch_30d`, then the
  smaller topic id. The video then enters the study only if that topic and the video pass the filters
  below. A video is never moved to an older topic.

**Sample and outcome:**

| Name | Value | Meaning |
|---|---|---|
| `READING_FIRST` | 2026-11-11 | Earliest accepted view reading. Videos with an older or missing reading are dropped (about 0.05%). |
| `MIN_AGE_DAYS` | 180 | Every video in the outcome, topic video and baseline neighbor, is at least this old at its view reading |
| `LAST_PUBLISH` | 2026-05-15 | `READING_FIRST` minus `MIN_AGE_DAYS`. No video published after this day enters the study. |
| `ONSET_FIRST` / `ONSET_LAST` | 2022-01-01 / 2026-05-08 | Onset range. `ONSET_LAST` is `LAST_PUBLISH` minus 7 days, so every topic has a complete first bin. |
| `COMPLETE_BIN_RULE` | a topic adds videos to a bin only if onset + the bin's last day is on or before `LAST_PUBLISH` | No topic adds a part-filled bin. After a failed onset gate, the rule uses the merged bin 0-29. |
| `DAY_BINS` (confirmatory) | 0-6, 7-29, 30-89, 90-179, 180-364 | Days from onset to publish (UTC dates) |
| `DAY_BINS` (descriptive) | 0-2, 3-6, 7-13, 14-29, 30-59, 60-89, 90-179, 180-364 | Printed, not tested |
| `REFERENCE_BIN` | 180-364 | "Made 6 to 12 months after launch" |
| Baseline pool | the same channel's long-form uploads in the frozen titles that are not topic videos, published by `LAST_PUBLISH`, not deleted or private, with a reading on or after `READING_FIRST` and at least 1 view | Topic videos never sit in a baseline |
| `BASELINE_SIDE_N` / `MIN_SIDE_N` | 15 / 5 | k = min(15, pool uploads before, pool uploads after), k at least 5. The baseline is the median views of the k nearest pool uploads before and the k nearest after. Uploads are ordered by publish time, then by video id. |
| `VIEW_FLOOR` | 1 | A topic video with 0 views is dropped, not clamped |
| `HOLDOUT_RULE` | first byte of `sha256(channel key + ':study-007')` below 77 | About 30% of channels (77/256 = 30.1%). The channel key is `channel_` followed by the YouTube channel id (`channel_UC...`). |
| `MULTIPLE_BANDS` | 2, 3, 5, 10, 20 | Outlier bands |
| `PRACTICAL_THRESHOLD` | +20% / -16.7% | The same size in log terms (log 1.2) |
| `BOOT_N` / seeds | 2,000 / 7 (two-way intervals and E5), 11 (bands) | Bootstrap resamples, numpy `default_rng` |
| `MAX_NAN_SHARE` | 0.05 | A bin with no estimate in more than 5% of resamples is "unclear" |

**Livestream recordings and premieres:** YouTube labels a finished livestream "none", the same as an
upload, and the corpus stores no stream start time. A long-form recording therefore stays in the
sample. This is stated as a limit.

## Topic kinds (fixed before the tag)

Every topic with an onset from `ONSET_FIRST` to `ONSET_LAST` gets one kind. `freeze.py --kind-sheet`
prints each topic's phrases (all of them) and its first 5 titles from days 0-6 (earliest first, ties
by video id). It reads no views,
no channel names and no channel statistics. The labeler sees only that sheet, plus public web pages
to check what a name refers to.

- **release:** the topic names one new product, AI model, software or hardware version, library,
  framework, tool, app, service or feature that a company or project made public.
- **security:** the topic names one vulnerability, exploit or security incident.
- **other:** anything else: a game, film, person, creator, news event, lawsuit, ongoing subject,
  ordinary words, or part of a longer name (for example "r1 explained").

When the titles do not show which of these it is, the kind is "other". The labels were made by an AI
assistant working for the study author. No person checked each label. The file `topic-kinds.tsv` (topic
id, kind) is committed before the tag. The onset gate also records the kind of each topic it checks;
the report prints how often the two agree. "Release" topics are the new products and versions that
the study question is about, with or without a version number in the name.

## Hypotheses (directional)

- **H1 (primary, the window):** With topic and channel fixed effects, videos in the first bin after
  onset have a higher channel multiple than reference-bin videos, and the advantage ends in a later
  bin. The analysis states how many bins, in order from the first, show an advantage.
- **H2 (launch week):** Videos published on day 0 to 6 have a higher channel multiple than the
  reference bin.
- **H3 (outliers):** Videos in the 0-6 bin reach each outlier band (2x, 3x, 5x, 10x, 20x of the
  baseline) more often than reference-bin videos of the same topic.

After a failed onset gate, "0-6" in H2 and H3 reads "0-29" (see Gates).

## Gates checked before the holdout is read

- **Onset measurement gate (title data and public launch dates only, done before the tag).** The
  checked topics, their found dates, sources and the result are committed in `freeze/onset-gate.md`
  before the tag. `freeze.py --check-gate` (no views) and every later run check the table against the
  draw order and onsets, compute the result from the rows, and stop if the `result:` line differs. The
  draw order is
  `numpy.random.default_rng(7).choice(n, size=min(120, n), replace=False)`, where n is the number of
  topics with onsets in range and index i is the i-th of those topics sorted by topic id
  (`freeze.py --onset-sample` prints it and reads no views). Topics are checked in
  that order. For each, find the date the vendor first made the launch public (announcement, release,
  or public preview, whichever is first). Run one web search for the topic phrase with the vendor
  name and read the first page of results, plus the official pages it links. Official sources are (1)
  the vendor's own blog, changelog, release notes or release page, (2) the project's code host
  releases or tags, and (3) the vendor's own social media post. The earliest official date counts.
  Only if no official source gives a date, use (4) the earliest dated news report on that page. For a security topic, the date of
  the first public advisory: the earliest of the vendor advisory and the CVE record, then a news
  report. If none of these gives a date, the topic is "no launch". If the phrase names a product line and not one release (for example a model family
  that ships every few months), or no single public event exists, the topic is "no launch". Checking stops at
  60 topics with a verified launch date. Each checked topic is one row of the gate table:
  `| draw | topic id | onset | launch date or no launch | kind | source URL |`. Pass: among those 60, the median absolute onset error is at
  most 2 days and at least 90% are within 7 days. The onset error is the onset minus the launch date,
  in days. The gate fails if the 120 draws give fewer than 60 verified launches. The draws are
  numbered 1, 2, 3, ... with no gap, and the table ends at the 60th verified launch or at draw 120.
  The share of "no launch" topics among the topics checked is printed. The gate
  measures the onset clock only. The "product and software releases only" fork tests whether non-launch
  topics change the result.
- **If the onset gate fails,** bins 0-6 and 7-29 merge into one bin, 0-29, everywhere. A video enters
  0-29 only if its topic passes the complete-bin rule for day 29. The sequence below becomes 0-29,
  30-89, 90-179. H2 and H3 use 0-29. The verdicts use 0-29 as the first bin, and the wordings name
  it "the first month (days 0-29)". Day 0 is then not a verified launch date, so the wordings say
  "the day a new topic first spread on YouTube" in place of "a launch".
- **What "the holdout read" means.** `freeze.py` reads the view counts of every channel in one read
  and builds the outcome for both splits. That is not the holdout read. The holdout read is the first
  time any script fits, prints or summarizes an outcome of a holdout channel. Only
  `run_analysis.py holdout` does that. The power stage loads exploration rows only and counts the
  holdout channels.
- **Power check (exploration channels only).** Before the holdout read, `run_analysis.py power` fits
  the headline model on the exploration channels. It writes only the projected half-widths, the
  minimum detectable effect, the onset gate result and the channel counts (after a failed gate, both
  counts use the rows that pass the merged rule). It writes no estimate, class or verdict. The holdout
  stage refuses to run unless `aggregates/power.json` exists with the same gate result. The
  projected holdout half-width of each bin is its interval half-width (log scale), times the square
  root of exploration channels over holdout channels. The go/no-go uses the first bin; the other
  bins are printed, because the window end depends on them. Both splits share the topics, so the topic part of the width grows less than this, and
  the projection is conservative. The minimum detectable effect (80% power, two-sided 5%) is printed. If the
  projected half-width is above log 1.2, the report states before the holdout read that the study
  cannot reliably separate "no meaningful advantage" from "inconclusive". The holdout is still read
  once, and the rules below do not change.

## Primary analysis (H1): the window

- **Unit:** one video, the channel's first on its topic. Clusters: channels and topics.
- **Row order:** every fit loads its rows sorted by video id, then topic id. The bootstrap numbers
  channels and topics in the order they first appear in that list, so the seed gives the same
  intervals to every reproducer.
- **Fit:** the fixed effects are removed by alternating weighted demeaning, at most 1,000 passes,
  until no value changes by more than 1e-9. The report gives the number of fits that reached the
  pass limit.
- **Outcome:** `log(multiple)`, where multiple = views / the baseline.
- **Model (headline):** `log(multiple) ~ confirmatory day bin + topic fixed effects + channel fixed
  effects`, reference bin 180-364, fit by least squares on the holdout channels. Channels with topic
  videos in only one bin add no within-channel contrast between bins, but they help fix the topic
  effects. Their count is reported.
- **Curve:** for each bin, `exp(beta_bin) - 1` against the reference bin. We also print the median
  multiple of each bin and the number of videos, channels and topics behind each bin.
- **Intervals:** a two-way cluster bootstrap (the "pigeonhole" bootstrap). In each of 2,000
  resamples, draw the channels with replacement, then the topics with replacement, from one generator
  (seed 7): `rng.integers(0, C, C)`, then `rng.integers(0, T, T)`, for C channels and T topics. Each video gets the weight (times its channel was drawn) x (times its topic was drawn), and
  the same model is fit by weighted least squares; videos with weight 0 are left out. This one
  interval carries both the channel and the topic part of the error. Each bin gets one 95% interval,
  the 2.5th to 97.5th percentiles of its resample estimates. A resample in which the data do not
  identify a bin's coefficient gives that bin no estimate: the bin has no variation left after the
  fixed effects, or its column is a linear combination of the other bin columns (for example, a
  resample with no reference rows). The test: the coefficient's unit vector is not orthogonal to the
  null space of the demeaned design, with eigenvalues of its Gram matrix at most 1e-12 times the
  largest counted as zero. If more than 5% of resamples give
  no estimate, the bin is "unclear"; otherwise the missing resamples are left out.
- **Class of each bin**, from its interval on the log scale, first match wins:
  1. **Unclear:** no interval, or more than 5% of resamples with no estimate.
  2. **Better:** the lower bound is above zero.
  3. **Worse:** the upper bound is below zero.
  4. **No better:** the interval is inside -16.7% to +20%.
  5. **Unclear:** anything else.

  An interval such as +5% to +15% is "better" by rule 2. It then counts in the window, and verdict 2
  calls it a small advantage.
- **Window:** the bins are taken in a fixed sequence: 0-6, 7-29, 30-89, 90-179. The window is the run
  of "better" bins from the start of the sequence. It ends at the first bin that is not "better" (the
  closing bin), and that bin's class is reported. No bin after it can join the window. A closing bin
  that is "unclear" sets no end to the advantage, and the wording says so. With a fixed sequence, each step
  is tested at the 5% level with no further correction.
- **Verdicts, first match wins.** The first bin is 0-6, or 0-29 after a failed onset gate.
  1. **Window found:** the first bin is "better" and its estimate is +20% or more.
  2. **Small advantage:** the first bin is "better" and its estimate is below +20%.
  3. **No meaningful advantage:** the first bin is "no better".
  4. **Early videos did worse:** the first bin is "worse".
  5. **Inconclusive:** anything else.
- **Fixed wordings.** F names the first bin: "launch week (days 0-6)", or "the first month (days
  0-29)" after a failed onset gate. P is the first-bin estimate in percent with its interval, written
  "X% (95% interval L% to H%)". N is the last day of the last window bin. M is the day range of the
  closing bin, for example "30-89". After a failed onset gate, "a launch" reads "the day a new topic
  first spread on YouTube" and "after launch" reads "after that day". After a passed gate, the
  report puts this line under every verdict: "A launch here is the day a new topic first spread on
  YouTube. For checked topics with a public launch, that day was a median of D days from the launch.
  S% of the checked topics had no single public launch." D and S come from the gate table.
  - Verdicts 1 and 2: "Videos published within N days of a launch did better than videos made 6 to 12
    months after launch, each against its own channel's typical video. In F the gain was P."
    Verdict 2 adds: "That is below the 20% we set as meaningful." If H2 fails the
    Benjamini-Hochberg correction, add: "After the correction for the number of tests, this result is
    not significant." Then, by the class of the closing bin: "no better": "In days M, the
    difference was too small to matter (between -16.7% and +20%)."; "worse": "By days M, videos did worse than the
    6-to-12-month videos."; "unclear": "From days M on, the data cannot tell." After any of these
    three, add: "Later bins are shown in the chart but are not part of this test." (A later bin can be
    "better" again; the fixed sequence does not test it.) If every bin to 90-179 is "better": "The
    advantage lasted through day 179, the last day we tested."
  - Verdict 3: "We can rule out an early advantage of 20% or more, and an early penalty of 16.7% or
    more."
  - Verdict 4: "Videos published in F did worse (P)." If H2 fails the correction, add the same
    "not significant" sentence.
  - Verdict 5: "The data cannot tell whether early videos do better."
- **Holdout reconciliation:** the headline is the refit on the holdout channels. The same model on the
  exploration channels is printed next to it.

## Secondary analyses (confirmatory, holdout)

- **H2:** the first-bin coefficient of the headline model, its class and its p-value.
- **H3:** for each band, the raw shares of first-bin and reference-bin videos at or above it, and the
  Mantel-Haenszel risk ratio of the first bin against the reference bin, stratified by topic. Only
  topics with videos in both bins add to the ratio, so the different topic mix of the two bins cannot
  make a difference. The interval comes from 2,000 channel cluster resamples (seed 11). A band is
  testable only if, among the topics with videos in both bins, each bin has at least 30 videos at or
  above the band. Other bands and bins are printed as a description.
- **Bootstrap p-value:** two-sided, `2 * min(share of resample estimates <= null, share >= null)`,
  capped at 1. H2 uses the 2,000 two-way resamples with null 0. Each risk ratio uses its 2,000 channel
  resamples with null 1.
- **Multiple comparisons:** H2 and the testable H3 bands form one family; Benjamini-Hochberg at 0.05.
  The window, classes and verdict use the unadjusted intervals and the fixed sequence above. If H2
  fails the correction, the verdict stays. Verdicts 1, 2 and 4 claim a difference, so their wording
  adds the fixed sentence above. Verdicts 3 and 5 claim none and add nothing.

## Robustness forks, classified now

**Confirmatory (each can veto the headline).** Each fork runs the full primary analysis on its rows. A
fork vetoes the headline if any of these is true:

- (a) the fork's verdict is not "inconclusive" and differs from the headline verdict. "Window found"
  and "small advantage" count as one verdict here, because rule (c) checks the size;
- (b) on a bin from the first bin through the headline's closing bin (every bin if all are
  "better"), one of the two analyses classes the bin "better" and the other classes it "no better" or
  "worse";
- (c) the headline has a window and the fork's first-bin estimate is missing or below half of the
  headline's first-bin estimate (log scale). For example, a headline of +40% is vetoed by a fork
  below +18.3%.

A fork that only loses precision (an "unclear" bin or an "inconclusive" verdict) does not veto by (a)
or (b). Confirmatory forks are never skipped for size. A fork with no rows in a bin has no estimate
there, and the rules above apply as written. If any fork vetoes, the report gives the curve and adds:
"A pre-registered check disagrees with this result, so it is uncertain."

- [ ] Onset-defining videos removed: every topic video that one of the topic's first 3 channels
  (ordered by the day each first used the topic, ties by channel key) published on that day, removed
  from every bin (these videos all fall in days 0-6).
- [ ] Equal weight per topic (each topic's videos weighted to sum to 1).
- [ ] Every video-topic pair in place of one newest topic per video (still the channel's first video on
  each topic).
- [ ] Launches from 2022 to 2025 only.
- [ ] Only topics that have at least one eligible video in the reference bin.
- [ ] Every video at least 365 days old: `LAST_PUBLISH` 2025-11-11, with the complete-bin rule and the
  baseline pool moved to the same day, and `ONSET_LAST` moved to 2025-11-04 (7 days before). This checks for growth that continues after 180 days, such as
  guides that still gain search views.
- [ ] Vendor channels removed: topic videos from channels whose title holds a letters-only word of 4
  or more letters from any phrase of the topic (a vendor's own channel, which may promote its launch).
- [ ] A looser spread rule: topics that reach 5 channels in 30 days in place of 8, with every other
  rule the same. Other creators may copy a topic because its first videos did well, so the 8-channel
  rule can favor topics with strong early videos. This fork includes topics that spread less.
- [ ] Product and software releases only: topics of kind "release" (see Topic kinds). This removes
  security advisories, fragments of a launch name and the few games.
- [ ] Same channel and same topic: one fixed effect per channel-topic pair in place of the topic and
  channel effects. Each bin is then compared with the same channel's own videos on the same topic in
  other bins, so neither assumption of the Estimand is needed. It needs two or more videos of one
  channel on one topic, so it runs on every video, not only the first. The later video of such a pair
  is always a follow-up, so this fork leans toward "early is better". Only pairs with videos in two or
  more bins add to it (in the dry run, 539 holdout pairs and 2,279 videos).
- [ ] Without the 10 channels with the most holdout topic videos (ties by channel id). Least squares
  gives more weight to channels with many topic videos in several bins.
- [ ] Baseline from earlier uploads only: the baseline is the median of up to 30 pool uploads before
  the video, at least 10. A hit video can bring subscribers who lift the channel's later uploads, which
  raises a two-sided baseline and makes the hit look smaller. The rows are those of the headline that
  also have at least 10 earlier pool uploads.

**Exploratory (descriptive, no veto):**

- Topics with 2+ merged phrases only, and single-phrase topics only.
- Security topics only (kind "security").
- Reference bin 90-179.
- Topics with `ch_30d` of at least 20 only.
- Topic fixed effects only (no channel fixed effects), and a simple contrast with no fixed effects.
- Every video, not only each channel's first on the topic (follow-up videos included).
- The 8 descriptive bins.
- Videos with the corpus ad label AD removed. The label is built from view and like counts, so it
  is never a confirmatory filter.
- The share of holdout topic videos (one per video, its assigned topic, the channel's first video on
  that topic, complete bins only; after a failed gate, the merged bins and their complete-bin rule)
  that have no usable reading, and the share that have no baseline, by bin and by channel type.

An exploratory subgroup or fork with fewer than 300 rows, or with no reference-bin rows, is not fit
and is reported as skipped.

## Exploratory analyses (labeled as such in the report)

- E1: by channel type (the corpus channel format label).
- E2: by channel size. Quartiles are cut over the holdout channels in the sample, one value per
  channel: the median views of the channel's eligible non-topic videos.
- E3: by topic size. Terciles are cut over topics, one value per topic (`ch_30d`), sorted by
  `ch_30d` and then topic id.
- E4: by onset year, and for topics with any phrase that is name-like by the version rule or the
  letters-and-digits rule (for example "opus 4.5", "gpt-4o", "h100"). 2026 launches have no
  reference-bin videos, so the 2026 group is reported as skipped.
- E5: topic videos against the same channel's non-topic videos in the same month.

## Outlier handling

The log multiple handles skew. Three-Analysis Rule: (1) least squares on the log multiple, (2) the same
on the log multiple winsorized at the 1st and 99th percentiles, (3) median regression with topic fixed
effects. No video is dropped as an outlier. The headline uses (1); (2) and (3) are printed next to it.

## Known limits, stated in advance

- **Surprise launches.** The burst rule needs at most 1 channel to use a phrase before onset, so
  launches that were announced and discussed long before release are under-represented.
- **Topics that spread.** A topic needs 8 channels in 30 days. The 5-channel fork checks this rule,
  but topics that fewer than 5 channels covered are not in the study.
- **"No launch" topics.** The onset gate leaves noise phrases and ongoing subjects out of the error,
  but they stay in the headline. The gate prints their share, and the "releases only" fork can veto.
- **Creators choose when to publish.** A creator makes a late video mostly when they still expect
  interest in the topic. A launch-week video is made before anyone knows. This can make late videos
  look better and bias the result toward "no window".
- **Copying.** Creators who post after the first 3 channels may copy a topic because its first
  videos did well. The onset-defining fork removes only the first 3 channels' first-day videos, and
  the 5-channel fork only loosens the spread rule. Neither removes this selection fully.
- **Retitles and deletions.** Titles and status are read today. A creator who later renamed or deleted
  a launch video removes it from the study; a video retitled to add the topic phrase joins it. Unlisted
  videos stay, which keeps launch videos that a creator hid after a poor start.
- **Baseline near the cutoff.** A video published close to `LAST_PUBLISH` needs 5 later pool uploads
  before that day, so slow channels lose more such videos. The drop share is reported by bin and
  channel type.
- **Lifetime views.** Views at the reading do not show retention, watch time or traffic source. The
  outcome is lifetime views at one reading, so videos differ in age. The baseline neighbors have the
  same age as the video, so the multiple is fair only if topic videos and their non-topic neighbors
  gain views at the same rate after day 180. That is an assumption, and this study does not test it.
  The daily view history (from July 2025) could test it for videos published from mid-2025; that is
  left for a later study. Early-bin videos are older at the reading than reference-bin videos of the same topic, by
  180 to 364 days. The 365-day fork checks for growth that continues after 180 days. A fixed-age
  outcome (views at day 180 for every video) is not possible: the daily view history starts in July
  2025, so videos published before then have no reading at a fixed age.
- **Videos that name two versions.** A video that names an old and a new version ("X 4 vs X 5") goes
  to the newer topic, so it counts as an early video of the newer launch, not a late video of the old
  one. Late videos that still name only the old version are the late coverage that the question asks
  about, with one exception: if a channel's first video on the old topic also named the newer one, it
  went to the newer topic, and the channel's later videos on the old topic are dropped (they are not
  its first). The "every video-topic pair" fork, which can veto, keeps each such video in both topics.
- **Follow-ups under another name.** "First video" is decided from the topic's own phrases. A channel
  that covered a launch early under a name the topic does not merge, and later used the topic's
  phrase, has the later video counted as its first. Follow-ups tend to do worse, so this can make
  late bins look worse and bias the result toward "publish early".
- **Later uploads in the baseline.** The headline baseline uses up to 15 uploads after the video. A
  hit can lift those, which biases the result toward "no window". The "baseline from earlier uploads
  only" fork can veto.
- **Which channels are in the corpus.** The corpus holds channels that were found and accepted up to
  2026. A creator who quit after poor launch videos, before the corpus found the channel, is missing.
  This can favor early videos. The study cannot measure this.
- **Paid promotion.** The corpus has no reliable ad flag. The confirmatory fork removes vendor
  channels only. Paid videos on other channels stay in the headline. The ad-label fork is
  exploratory, because its classifier reads view and like counts and covers part of the corpus.

## Data release plan

- Aggregates: every table behind every chart.
- Row-level, with `video_hash` and `channel_hash` (HMAC-SHA256, unpublished salt) in place of
  YouTube ids. Topic phrases and dates are public words and dates, not YouTube ids. The dataset
  README calls it "methods reproduction, not measurement verification". Five row files, one per
  analysis table: the headline rows, every video (first or not), every video-topic pair, the 365-day
  rows and the 5-channel rows. Each row also has its first-video flag and its row number in the
  analysis order (video id, then topic id), so a reader can repeat the bootstrap draws exactly.
  Each row has the topic phrase, onset date, days since onset, bin, channel multiple, holdout flag,
  publish quarter, topic kind, and the flags that put it in or out of each confirmatory fork.
- A baseline file: for each topic video in any of the five tables, the `video_hash` of each baseline
  neighbor, its side (before or after) and its views, so a reader can check the baseline rule.
- The release script reads only the frozen store and writes these files. It is written after the
  holdout read and cannot change a result.
- After the holdout read, `freeze/holdout-read.md` and `aggregates/holdout.json` are committed and
  pushed to the public repository at once. `run_analysis.py` refuses a second read if that file is
  in the local folder or on the public repository's main branch. It checks every input before it
  writes the mark. If it stops after the mark, the same code runs once more on the same data, and
  the report logs the error and the rerun in Transparent Changes.
- [ ] Reviewed against the current YouTube API terms before the release.

## Transparent Changes

- None yet.
