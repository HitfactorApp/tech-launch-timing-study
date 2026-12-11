# Design Spec: Early Coverage of New Tech Topics vs. Views

> Phase 0 + Phase 1 deliverable. Written 2026-12-11, before the pre-registration and before any query
> that relates a view count to topic timing. The only data work done before this file was:
> (a) counts of corpus rows by year and by view-count freshness, and (b) a title-only pilot
> (`pilot_topics.py`) that reads titles, channels and publish dates, and no view counts.

## Research question (Phase 0)

**The question:** When a new tech topic appears on YouTube (a new model, framework, tool or launch),
how long is the window to publish a video on it? We measure how a video's views, against its own
channel's typical video, change with the days between the launch and the upload: day 0 to 6, 7 to 29,
30 to 89, 90 to 179 and 180 to 364. The practical answer is the day after which a launch video does no
better than a video on the same launch made 6 to 12 months later. (Matt set this framing on
2026-12-11: "is it a week, a month, six months, or does it not matter?")

**Why it matters:** Creators and DevRel teams ask "should we rush the launch video, or take the time
to make the complete guide?" The common belief is that being first wins. The opposite case is also
common: later videos are better made and rank in search for months. No public study measures this on a
large tech corpus with a channel-relative outcome.

**Why we can answer it:** The Tech YouTube Corpus holds about 3.6 million long-form videos from about
76,000 accepted tech channels, with full upload history from 2021 and view counts refreshed in the last
30 days for 99.9% of eligible videos. Topic onsets come from the titles of the whole corpus, so we see
when a topic starts across many channels, not on one channel only.

**Question-selection checklist:**
- [x] On-brand (needs the tech corpus at scale; topic onset needs many channels' upload dates)
- [x] Citable ("videos in a topic's first two weeks got X% more views than the channel's typical video")
- [x] Defensible (framed as a relationship; the main alternative explanations are named below)
- [x] Counter-intuitive or benchmark-filling (either answer is quotable; no published benchmark exists)
- [x] Written down before any outcome is related to topic timing

## Study design (Phase 1)

### 1. Observational vs. experimental
Observational. Every finding is correlational. Nothing was randomized.

### 2. Unit of analysis and clustering
**Unit:** one video. A video whose title names two topics belongs to the newest one (the latest onset
on or before its publish day, within 365 days). A confirmatory fork keeps every video-topic pair.
**Clustering:** videos are clustered in channels and in topics. Confidence intervals come from one
two-way cluster bootstrap: each resample draws channels and topics with replacement, and each video
gets the weight (times its channel was drawn) x (times its topic was drawn). One interval then carries
both parts of the error. Two separate one-way intervals would each miss one part.
**Channel control:** the outcome is already channel-relative (section 3), and the headline model adds
channel fixed effects to the topic fixed effects. The bin estimates then come from channels that posted
topic videos in two or more bins (in the title-only pilot, 81% to 90% of holdout topic videos in the
first four bins and 70% in the reference bin). Fast news channels cannot create an early advantage only
by being in the early bins.

### 3. Outcome metric
**Metric:** the channel multiple. Views of the video divided by the median views of the channel's
nearby non-topic long-form uploads: the k nearest before it and the k nearest after it, where k is the
smaller of 15, the eligible uploads before, and the eligible uploads after, and k is at least 5.
Analyzed as the natural log of the multiple. Topic videos never sit in a baseline, so a burst of
launch videos on one channel does not lower its own baseline.
**Why a symmetric two-sided baseline:** every view count is the latest reading, dated from
`READING_FIRST` (2026-11-11) to the view read, so a video's age is set mostly by its publish date. Uploads before it are older and have had more time to gain
views; uploads after it are younger. The same number on each side keeps the baseline at about the
video's own age.
**Why a 180-day minimum age for every video:** inside one topic, a video made 6 to 12 months after
launch is always 6 to 12 months younger than a launch-week video. Young videos still gain views. If
young videos were allowed, late videos would look weaker than they are and early videos would look
better. With every video (topic videos and baseline neighbors) at least 180 days old at its reading,
most growth is over. The design assumes that topic videos and their non-topic neighbors gain views at
the same rate after day 180; the data do not test this directly. A confirmatory fork with every video
at least 365 days old checks what is left (pre-registration). Views at a fixed age would be simpler,
but the daily view history starts in July 2025, so most videos have no reading at a fixed age.
**Known limits:** lifetime views do not show retention, watch time or traffic source. A topic video
that got paid promotion counts as organic. A confirmatory fork removes videos from a vendor's own
channel. An exploratory fork removes videos with the corpus ad label; it cannot veto, because that
label is built from view and like counts. Past livestream recordings are not marked in the corpus and
stay in the sample.

### 4. Sampling, inclusion and exclusion

| Filter | Rule | Rationale |
|---|---|---|
| Corpus | Accepted, non-excluded Tech YouTube Corpus channels | The study population is tech YouTube |
| Long form | Duration over 180 s | Shorts have different view dynamics |
| History | Titles from 2021-01-01 | Corpus upload history starts in 2021 |
| Topic onset | 2022-01-01 to 2026-05-08 | A full year of history before each onset; the last onset leaves a complete first week |
| Follow window | 365 days after onset | Covers the "six months or more" answer; the 180 to 364 day bin is the reference |
| Minimum age | 180 days at the view reading for every video, so published by 2026-05-15 | Removes the age gap between early and late videos inside a topic |
| Complete bins | A topic adds videos to a bin only if the whole bin ends by 2026-05-15 | No topic adds a part-filled bin |
| View reading | On or after 2026-11-11 | One measurement window; older readings are dropped (about 0.05%) |
| Baseline | k = min(15, non-topic uploads before, non-topic uploads after), k at least 5 | A stable channel median at the video's own age |
| View floor | Views at least 1 | log(0) is undefined |
| Deleted or private | Dropped if the video has a delete date or a private status at the views read. Unlisted videos stay. The app's own hidden flag is a display setting, not a YouTube state, and is not used. | Deleted videos keep old view counts. An unlisted video keeps its views, and a creator may unlist a launch video after a poor start. Survivorship is stated in the methodology. |

**Resulting population (title-only pilot, 2026-12-11):** the pilot found 715 topics with onsets from
2022-01-26 to 2026-12-08. Of these, 432 have an onset in the study range (2022-01-01 to 2026-05-08).
Topic videos in complete bins, before the baseline and reading filters:

| Days after launch | Videos | Channels | Topics | 2026 launches (topics) | Holdout videos | Holdout channels |
|---|---|---|---|---|---|---|
| 0 to 6 | 5,793 | 1,635 | 432 | 89 | 1,803 | 498 |
| 7 to 29 | 6,123 | 2,109 | 404 | 73 | 1,862 | 640 |
| 30 to 89 | 6,052 | 2,146 | 317 | 25 | 1,800 | 640 |
| 90 to 179 | 4,064 | 1,721 | 238 | 0 | 1,326 | 539 |
| 180 to 364 (reference) | 4,743 | 2,035 | 176 | 0 | 1,363 | 599 |

The holdout is about 30% of channels. Topic fixed effects compare bins inside each topic, so a topic
adds only its complete bins. 2026 launches inform only the bins up to 30 to 89 days. The "six months"
part of the answer rests on launches from 2022 to 2025. The baseline rule removes about 19% of these
videos (a dry run of `freeze.py` with placeholder view counts, which reads no real views: 21,808
videos on 429 topics, 6,633 in the holdout; 3,324 to 5,050 per bin). The report gives the final
counts. The 365-day fork keeps 13,445 videos on 286 topics in the same dry run.

### 5. Topic definition (from titles only)
A topic is a phrase of 1 to 3 words in video titles that passes all of these rules. The pilot
(`pilot_topics.py`) applies them in this order. The counts are phrases left after each rule.

| Rule | Phrases left |
|---|---|
| Burst: at most 1 channel used it before onset; 3 channels first used it within 7 days of onset; 8 channels within 30 days; onset a full year after 2021-01-01 | 3,463 |
| No month names and no bare numbers of 3+ digits other than years (dates, puzzle numbers) | 2,944 |
| No course or series words (day, lab, lesson, challenge, module, part, and so on) | 2,785 |
| Name-like: a token mixes letters and digits (gpt-4o, k3), or a word has a version number after it (opus 5.5; a bare year does not count), or a word of 3+ letters that at most 5 channels used in the year before | 1,417 |
| No late fragment: drop it if a name-like part of it (opus 5.5 in "code opus 5.5") was used by 2+ channels more than 7 days before onset | 1,106 |
| No shared assignments: drop it if over 30% of its first-30-day videos have a full title that another channel also used | 1,054 |
| Merge phrases of one launch: onsets within 7 days and 60%+ shared videos; the topic onset is the earliest | 715 topics |

**Hand check (title text only):** a random sample of 80 final topics held about 72 real launches
(for example Bun 1.0, GPT-4o, Flux Kontext, Claude Cowork, Ubuntu 23.04) and about 8 noise phrases
(a coding-puzzle title, Indonesian course words, a holiday phrase). The noise adds random error, not a
known direction. **Known gap:** launches named only by common words (Claude Code, OpenAI Deep Research)
fail the name-like rule. The study covers named, versioned or newly coined topics.
**Predictor:** days from topic onset to the video's publish day, in the 5 bins above (8 finer bins are
printed as a description only).

### 6. Confounds (DAG)

```
channel type (news vs tutorial) --> speed of coverage --> [early?]
channel type --------------------------------------------> multiple
topic size ---------> [early share] ; topic size --------> multiple
[early?] --> search/browse demand met --> multiple   (mechanism, not controlled)
title quality / production effort <-- time spent <-- [early?] (mediator, not controlled)
```

| Covariate | Role | Control it? |
|---|---|---|
| Channel (size, niche, audience) | confounder | yes: outcome is channel-relative, and channel fixed effects in the headline model |
| Topic (size, appeal) | confounder | yes: topic fixed effects |
| Channel type (news vs hands-on) | confounder | yes: subgroup and FE check |
| Publish era (year) | confounder | yes: onset-year subgroup |
| Production effort / video length | mediator | no: it is part of the timing effect a creator chooses |
| Got onto a recommendation shelf | collider | never |

### 7. Main threats, named in advance
1. **Fast channels differ.** Channels that post in the first two weeks may be news channels whose
   topical videos always beat their median. The channel fixed effects in the headline model answer this.
2. **Onset is set by the early videos.** The first three channels define the onset day, and they can
   be up to 6 days apart. A confirmatory fork drops the onset-defining videos from the 0 to 6 bin. An
   onset measurement gate compares the onset with official launch dates.
3. **Topic phrase may lag the topic.** Early videos may use a different name for the topic. This makes
   the early group smaller, not biased in a known direction; stated as a limit.
4. **Selection of topics that grew.** Only phrases that spread to 8 channels count. Other creators may
   copy a topic because its first videos did well, so this rule can favor topics with strong early
   videos. A creator on launch day cannot know whether a topic will spread. A confirmatory fork uses 5
   channels in place of 8.
5. **Late videos are a different kind of video.** A video that names a launch 6 to 12 months later is
   often a comparison or a "still worth it?" review, and it exists only if the topic lasted. The
   reference is "what a later video on a lasting topic gets", which is the creator's real alternative.
6. **Title edits and deletions.** Titles and status are read today. A video retitled to add the topic
   phrase later joins the topic. A creator who renamed or deleted a launch video that did poorly removes
   it, which can make early videos look better. Unlisted videos stay in the sample. Stated as a limit.
7. **Small samples.** If the intervals are wide, the study cannot tell "no advantage" from "unclear". A
   power check on the exploration channels states this before the holdout is read. It prints only
   the expected width, never an estimate.
8. **Not every topic is a launch.** The corpus is tech channels only, so almost every burst phrase is a
   tech release (about 72 of a random 80 pilot topics). A few are security advisories, fragments of a
   launch name ("r1 explained") or games. Each
   topic gets a kind (release, security, other) from its phrases and first-week titles before the tag,
   with no views. A confirmatory fork keeps only "release" topics, with or without a version number.
9. **The two-way model assumes a stable channel level.** A confirmatory fork uses one fixed effect per
   channel-topic pair, so each early video is compared with the same channel's later videos on the
   same topic.
10. **Creators choose when to publish.** A late video is made when the creator still expects interest.
   This can bias the result toward "no window". Stated as a limit.
11. **Follow-up videos.** A channel's second video on a topic it already covered speaks to an audience
   that saw the first one. About half of the late-bin videos in the dry run were such follow-ups. The
   question is about a creator's one video on a new topic, so the headline counts only each channel's
   first video on each topic (decided by Matt, round 5). Every video is an exploratory check. The
   same-channel-and-topic fork needs two videos of one channel on one topic, so it runs on every
   video and leans toward "early is better".

### 8. Locked holdout (by channel)
**Holdout rule:** 30% of channels by `sha256(channel key + ':study-007')`, first byte below 77 (77/256 = 30.1%).
The channel key is `channel_` followed by the YouTube channel id, so a reader can recompute the split.
The published headline comes from the holdout channels.
**Why by channel:** a random video split leaks channel-level signal.
**Committed before exploration:** in the pre-registration commit.

## Sign-off
- [ ] Question, unit and clustering, outcome, filters, topic rule, confounds and holdout are named
  with rationale. The pre-registration fixes the constants after the title-only hand check.
