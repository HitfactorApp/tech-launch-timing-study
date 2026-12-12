# Does It Pay to Be Early on a New Tech Topic?

Hitfactor Labs, Study 007. Pre-registration DOI:
[10.5281/zenodo.25109535](https://doi.org/10.5281/zenodo.25109535).

When a new model, framework or tool comes out (for example Bun 1.0 or Claude Sonnet 4.5), how
fast must a channel post its video on it? A week? A month? Six months? We measured this on 12,964
videos about 414 new tech topics that took off from January 2022 to May 2026, on 3,764 YouTube tech
channels. We made the plan public before we looked at any view counts.

## The short answer

**We cannot tell.** Videos posted in the first month after a topic took off did about 16% better
than videos posted 6 to 12 months later, each compared with its own channel's usual video. But the
likely range runs from 20% worse to 66% better. That range includes "no difference" and also
includes "a large advantage".

The fixed sentence that our plan gives for this result is:

> The data cannot tell whether early videos do better. A pre-registered check disagrees with this
> result, so it is uncertain.

We knew before the final test that it could not be precise. Our power check, published before the
final test, said that the test could only detect a first-month advantage of about 66% or more.

## What we can say

| Question | Answer | How sure |
|---|---|---|
| Does a first-month video beat a video made 6 to 12 months later? | +16% (range -20% to +66%) | Cannot tell |
| Does a video in months 2 to 3 beat one made 6 to 12 months later? | +9% (range -27% to +60%) | Cannot tell |
| Does a video in months 4 to 6 beat one made 6 to 12 months later? | 0% (range -30% to +52%) | Cannot tell |
| Does a video on a new topic beat the same channel's other videos that month? | +17% (range +12% to +24%) | Clear, but exploratory |
| Does a channel's first video on a topic beat its own later videos on that topic? | +77% in the first month (range +21% to +169%) | Clear, but later videos are follow-ups |
| Do first-month videos become big hits (2x, 3x, 5x, 10x the usual) more often? | About the same rate as late videos | Cannot tell |

"Exploratory" means that the plan listed this analysis but did not make it a test of the main
question.

## Finding 1: the timing window is not clear

<!-- chart: aggregates/curve.csv, analysis "headline (holdout)" -->

| When the video came out, after the topic took off | Videos | vs. 6 to 12 months later | 95% range |
|---|---|---|---|
| Days 0-29 (the first month) | 2,246 | +16% | -20% to +66% |
| Days 30-89 | 665 | +9% | -27% to +60% |
| Days 90-179 | 500 | 0% | -30% to +52% |
| Days 180-364 (the comparison group) | 534 | | |

These numbers come from the held-back channels: 1,163 channels and 400 topics that we did not use
while we built the analysis. The estimate falls a little as time passes, which is the shape you
would expect if early is better. But every range crosses zero, so the data cannot separate a real
drop from chance.

On the other 2,601 channels, which we used to build the analysis, the first month came out at +27%
(range +1% to +62%). That was just past our line for "better". The held-back channels did not
confirm it.

We also split the first month into smaller pieces as a description, not a test. Days 0-2 and days
3-6 each came out at about +24%, and days 7-13 at +5%. All of these ranges are wide and cross zero.

**Why not the first week?** Our clock starts on the day a topic first spread on YouTube, found
from video titles alone. Before the final test we checked that day against the public launch date
of 60 topics. The median error was 1 day, but only 87% were within 7 days, and the plan needed 90%.
Many products were announced weeks before people could use them. So the plan merged the first week
into the first month. This study can compare "the first month" with later months. It cannot compare
the first week with the rest of the first month.

## Finding 2: covering a new topic beats your usual video

Videos on a new topic did about 17% better than the same channel's other videos from the same month
(range +12% to +24%). This was an exploratory analysis. It does not show that a new-topic video
causes more views: creators choose which topics to cover, and they may pick the topics they expect
to do well.

The middle topic video in every time group also beat its channel's usual video:

| Group | Median multiple of the channel's usual video |
|---|---|
| Days 0-29 | 1.24x |
| Days 30-89 | 1.07x |
| Days 90-179 | 1.02x |
| Days 180-364 | 1.18x |

## Finding 3: a channel's first video on a topic beats its own later ones

One of the 12 checks in the plan compares each channel only with itself, on the same topic. When
a channel made videos on one topic in different months, its first-month video did 77% better than
its own video from 6 to 12 months later (range +21% to +169%).

The plan said in advance that this check leans toward "early is better": a channel's later video on
a topic it already covered is a follow-up, and its audience already saw the first one. So this
result mixes two things that the data cannot separate: being early, and being the first video
versus a follow-up. Because this check found an advantage and the main result did not, the plan
adds the sentence "A pre-registered check disagrees with this result, so it is uncertain." The
other 11 checks agreed with the main result.

## Finding 4: early videos do not become big hits more often

We counted how often videos reached 2, 3, 5, 10 and 20 times their channel's usual views. Within
the same topics, first-month videos reached each level at about the same rate as videos made 6 to
12 months later. No difference passed the test.

| Level | First-month videos that reached it | 6-to-12-month videos that reached it | Ratio, same topics only (range) |
|---|---|---|---|
| 2x | 33% | 34% | 1.10 (0.89 to 1.30) |
| 3x | 23% | 25% | 1.03 (0.81 to 1.28) |
| 5x | 14% | 15% | 1.10 (0.80 to 1.52) |
| 10x | 6% | 6% | 1.13 (0.71 to 1.85) |
| 20x | 2% | 3% | Too few hits to test |

## What this means for a creator

- **Covering a new release is a good bet.** On average, a video on a new topic did better than the
  channel's usual video. That was true in every time group, including 6 to 12 months later.
- **There is no proven deadline.** We cannot say that a video made in month six loses to one made in
  week one. Our best estimate leans toward early (+16% in the first month), but the range is wide.
- **Your first video on a topic is your strongest.** Your later videos on the same topic did worse
  than your first one. Part of that is timing and part is that a follow-up has less new to say.
- **If you can be early, be early.** Nothing in the data says that early is worse. If being early
  costs you quality, the data gives no reason to rush.

## The checks

The plan fixed 12 checks before the final test. Each one changes one choice and can stop the
headline. 11 of 12 agreed with "cannot tell":

| Check | First month vs. 6 to 12 months | Agrees |
|---|---|---|
| Remove the first 3 channels' launch-day videos | +9% (-26% to +62%) | Yes |
| Equal weight per topic | +15% (-24% to +71%) | Yes |
| Every topic a video names, not only the newest | +12% (-21% to +57%) | Yes |
| Topics from 2022 to 2025 only | +17% (-21% to +73%) | Yes |
| Only topics with a 6-to-12-month video | +3% (-40% to +63%) | Yes |
| Every video at least 365 days old | +23% (-31% to +99%) | Yes |
| Remove the vendor's own channels | +14% (-23% to +67%) | Yes |
| Looser rule for a topic (5 channels in 30 days, not 8) | +26% (-7% to +75%) | Yes |
| Product and software releases only | +12% (-25% to +67%) | Yes |
| Same channel and same topic | +77% (+21% to +169%) | **No** |
| Baseline from earlier uploads only | +8% (-24% to +64%) | Yes |
| Without the 10 busiest channels | +4% (-33% to +55%) | Yes |

The two other analyses that the plan requires next to the headline agree with it. With the most
extreme 1% of videos at each end pulled in, the first month came out at +16% (-19% to +67%). The
median version came out at +6%.

## What this study cannot show

- **Cause.** Creators choose when to post. A creator who posts six months late often does so
  because the topic still gets interest. That can make late videos look better.
- **The first week.** See Finding 1.
- **Topics that did not spread.** A topic needed 8 channels in its first 30 days to count.
  Launches that were discussed long before release are under-represented.
- **Small differences.** The held-back channels were too few to detect an advantage under about 66%.
- **Watch time or revenue.** We measured lifetime views at one reading, at least 180 days after
  each video came out.

## How we did it

The full method is in [methodology.md](./methodology.md), and the plan is in
[preregistration.md](./preregistration.md). In short:

1. We found new tech topics from video titles alone: a phrase that almost no channel used before
   and that at least 8 channels used within 30 days. Day 0 is the day the phrase first spread.
2. For each channel, we kept only its first video on each topic.
3. We compared each video's views with the median views of its own channel's nearby uploads that
   were not about a new topic. This is the "multiple".
4. We compared multiples across time groups, inside each topic and inside each channel.
5. We built the method on 70% of channels and ran it once on the other 30%. Those results are the
   headline.

## Transparent Changes

These are the ways the study differed from the plan or needed a record. None of them changed the
analysis code or the data.

1. **The first final-test run crashed, and the plan's one rerun was used.** The first run started at
   2026-12-12 01:25:05 UTC and crashed at 02:12:40 UTC with a memory error inside a compiled library,
   before it wrote any result. No estimate was written or seen. We published a record of this
   ([freeze/holdout-read-1-stopped.md](./freeze/holdout-read-1-stopped.md)) before the rerun. The
   plan allows one rerun of the same code on the same data, and it started at 21:35:16 UTC
   ([freeze/holdout-read.md](./freeze/holdout-read.md)).
2. **The rerun ran on one processor thread.** Test runs on the 70% build channels crashed at random
   places in the same way. Two of three runs on one thread finished, and the third crashed while the
   database library still had 31 background threads. We believe the crash comes from the computer
   setup or a compiled library, because it moved between runs of the same code on the same data. The
   rerun put every library on one thread. It used the same locked code, the same Python packages and the same
   data. Two small files set the database library and the math library to one thread
   ([rerun/single_thread.py](./rerun/single_thread.py) and
   [rerun/official_rerun.py](./rerun/official_rerun.py)). On the build channels, one-thread runs gave
   the same numbers as the normal runs, with the largest difference at 0.0000005%. We did not find
   the root cause of the crash.
3. **A twin run checked the result.** A second copy of the final test ran at the same time on the
   same data and wrote its result to a separate file. The two result files are byte-identical.
4. **Fits that reached the pass limit.** The plan fixes the fit at 1,000 passes at most and asks the
   report to give the number that reached that limit. The code counts each removal of the fixed
   effects, and each fit has two (one for the time groups, one for the views). 30,382 of the
   140,070 removals reached the limit, nearly all inside the 2,000 resamples of each analysis. To
   measure the effect, we took 200 resamples of the headline on the build channels. 109 of them
   reached the limit, and we refit those 109 with 50,000 passes. The largest change in any estimate
   was 0.0008%. This is too small to change any number in this report.
5. **Data release.** Hashed ids show the first 16 characters of the keyed hash. The baseline file
   covers the two-sided baseline of the headline. It does not cover the one-sided baseline of the
   "earlier uploads only" check.
