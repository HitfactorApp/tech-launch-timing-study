# Dataset: Study 007, early coverage of new tech topics

This is a **methods-reproduction** dataset, not a measurement-verification dataset. With it, a reader
can repeat every fit, every bootstrap draw and every baseline in the study. A reader cannot check the
view counts or the topic detection against YouTube, because the files hold no YouTube ids, channel
names or video titles.

## Files

| File | Rows | What it is |
|---|---|---|
| `rows_headline.csv.gz` | 13,067 | Each channel's first video on each topic. The headline and most checks use it. |
| `rows_every_video.csv.gz` | 21,857 | Every topic video, first or not. The "same channel and same topic" check uses it. |
| `rows_pairs.csv.gz` | 23,608 | Every video-topic pair, for videos that name more than one topic. |
| `rows_365.csv.gz` | 7,472 | The rows of the "every video at least 365 days old" check. |
| `rows_spread5.csv.gz` | 17,863 | The rows of the "5 channels in 30 days" check. |
| `baseline_neighbors.csv.gz` | 1,260,144 | Each baseline neighbor of each topic video in the five tables. |

## Row file columns

| Column | Meaning |
|---|---|
| `row_number` | Order of the row in the analysis (sorted by video id, then topic). Sort by it before a fit. |
| `video_hash`, `channel_hash` | Keyed hashes of the YouTube ids (see De-identification). |
| `topic`, `topic_phrases` | The topic name and all of its merged title phrases. |
| `topic_kind` | release, security or other. AI-made labels. No person checked each label. |
| `onset_date`, `onset_year` | Day 0: the first day of the topic's first-use burst. |
| `topic_channels_30d`, `topic_phrase_count` | Topic size (channels in the first 30 days) and the number of merged phrases. |
| `versioned_topic` | The topic has a version-number or letters-and-digits phrase. |
| `days_since_onset` | Publish day minus onset day. |
| `bin_5`, `bin_merged`, `bin_descriptive` | The time group: the 5 planned groups, the merged groups used after the onset check failed, and the 8 descriptive groups. |
| `complete_merged` | The row passes the complete-group rule for the merged groups. The analysis keeps only these rows. |
| `publish_quarter` | Year and quarter of publishing. |
| `age_days`, `views` | Age at the view reading and lifetime views. |
| `baseline`, `baseline_k` | The baseline (median views of the k nearest uploads on each side) and k. |
| `multiple`, `log_multiple` | Views divided by the baseline, and its natural log (the outcome). |
| `multiple_earlier_only` | Views divided by the one-sided baseline (earlier uploads only), or empty. |
| `holdout` | The row is on a held-back channel. The headline uses only these rows. |
| `first_video` | The channel's first video on this topic. |
| `onset_defining` | Removed by the "first 3 channels' launch-day videos" check. |
| `vendor_channel` | Removed by the "vendor's own channels" check. |
| `topic_has_reference_video` | The topic has a days 180-364 video on the same split. |
| `top10_holdout_channel` | One of the 10 held-back channels with the most headline videos. |
| `channel_type` | The corpus channel format label (exploratory analysis E1). |
| `ad_label` | The corpus ad label (one exploratory check only). |

## Baseline file columns

| Column | Meaning |
|---|---|
| `sequence` | main (headline, every video, pairs), 365 or spread5. Each has its own upload sequence. |
| `video_hash` | The topic video. |
| `neighbor_hash` | One baseline upload of the same channel. |
| `side` | before or after the topic video, in publish-time order. |
| `neighbor_views` | That upload's views. |

The median of `neighbor_views` for each topic video equals its `baseline`. The release script
checked this for all 47,219 topic videos.

## Reproduce the headline

1. Read `rows_headline.csv.gz`. Keep `holdout` and `complete_merged` rows, sorted by `row_number`.
2. Set the time group to `bin_merged`. Days 180-364 are the comparison group.
3. Fit `log_multiple` on the time groups with one fixed effect per `topic` and per `channel_hash`.
4. For the interval, use the two-way bootstrap in `analysis_lib.py` (`analyse`), seed 7, 2,000
   resamples. Channels and topics are numbered in the order they first appear.

The point estimate for days 0-29 is 0.1467 on the log scale (+15.8%).

## De-identification

`video_hash` and `channel_hash` are the first 16 hex characters of HMAC-SHA256 with a secret salt
that we do not publish. The same id always gives the same hash, so the channel and topic structure
stays. The files hold no YouTube ids, titles, descriptions or thumbnails. Topic phrases are short
public names, such as product names and version numbers.

## License

CC BY 4.0.
