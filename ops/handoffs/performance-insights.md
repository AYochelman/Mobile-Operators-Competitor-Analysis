# Performance insights

Writer: content-analyst. Run: 2026-12-13 (weekly, unattended). Window: this week 2026-12-06 to 2026-12-12 (UTC dates), previous week 2026-11-29 to 2026-12-05. Earlier runs (12-03 baseline, 12-06) are in the git history of this file.

## Read this first

- **Nothing was published in either week, so for the third week running there is no content to evaluate.** Postiz lists 0 posts between 2026-11-29 and 2026-12-13 on all 4 channels. `ops/content/published.json` still holds only the 2 July TikToks (backfilled 2026-12-03). 8 drafts are waiting (`ops/content/drafts/2026-12-03-*` and `2026-12-06-*`; board tasks 25 and 33). The Hanukkah wording expired on 12-12.
- Every number below is site traffic with no campaign behind it, at single-digit visitor counts. Treat all comparisons as direction only.
- Search Console via Supermetrics: not retried (trial expired 2026-07-24, see the 12-06 run). Impact conversions: nothing exported to `ops/finance/`.

## Week over week

| Metric | Prev week (11-29 to 12-05) | This week (12-06 to 12-12) | Note |
|---|---|---|---|
| Posts published | 0 | 0 | Postiz + published.json |
| Affiliate click-outs, non-bot | 0 | 0 | Also 0 bot rows. Newest row in the table is still the 2026-11-16 internal probe (board task 28 open). |
| /esim-deals sessions (distinct sid) | 6 (4 IPs) | 1 (1 IP) | The one IP this week (`46d8d774`) has shown up every week and ran 31 mobile events on 12-05, so it is most likely internal. **Real outside eSIM traffic this week: about 0.** |
| /esim-deals destination picks | 1 | 0 | |
| /mobile-deals sessions | 14 (8 IPs) | 10 sids / 14 IPs | 11 IPs never seen before vs 5 the week before |
| /mobile-deals tab picks | 37 (bill 8, domestic 12, roaming 7, content 5, coverage 5) | 7 (bill 4, domestic 2, roaming 1) | All 7 came from 4 IPs on 12-06; 3 of those 4 are the recurring IPs |
| /mobile-deals coverage checks | 7 (3 sessions) | 10 (10 IPs) | **Likely automated, see below** |
| Bill check use (`bill_scan` / `bill_manual` events, `bill_stats` rows) | 0 | 0 | Zero ever: no scan attempt, no typed bill and not even an `is_test` stats row exists in `data/plans.db` since the 12-05 launch. The bill tab was opened 12 times across the two weeks. |
| Sessions with utm_campaign or an outside referrer | 0 | 0 | Every session is `direct` or referred by the site's own Netlify host |
| Facebook (Postiz) | 6 media views (12-01), 0 engagement | 0 media views, 0 impressions, 0 engagement, 0 new followers | |
| Instagram (Postiz) | reach 0 | reach 0 | |
| TikTok (Postiz, lifetime counters) | 122,402 views, 32 likes, 2 followers, 7 videos | 122,404 views, 32 likes, 1 share, 2 followers, 7 videos | +2 lifetime views in a week, i.e. noise from old videos |

**The coverage-check spike is probably not people.** All 10 "coverage visitors" this week have the same footprint: a different IP each, one visit each, source `direct`, Hebrew, and the three events `page_view(coverage)` + `page_view(bill)` + `coverage_check` inside the same second, about once a day (12-06 to 12-11). A person cannot land and run a coverage check in under a second. Most likely a crawler or link-preview bot that executes JS on a `?tab=coverage` URL. Unverified (the beacon table stores no user agent). Leave these 10 IPs out of the "new visitors" count: without them, genuinely new human-looking mobile IPs this week are about 1 (`0c8dcc90`, 12-06, opened the bill tab).

So: the "new IPs" number rose (5 to 11), but real human engagement fell (tab picks 37 to 7, eSIM sessions 6 to 1). The 12-04/12-05 bump was the launch week with internal testing in it; with nothing published, it decayed to almost zero.

## What worked / what did not

- Worked: nothing measurable. No post, no tracked source, no click-out.
- Did not work: launching /mobile-deals publicly (12-04) with no distribution. In 9 days it got 0 utm sessions, 0 outside referrers, 0 bill scans and about 1 new human visitor in week 2 (observed; this is about distribution, not content, so it says nothing about any hook).
- Open question, not a finding: why the bill check has 0 scan attempts ever. It may be no demand (12 tab opens, most from internal IPs), or something in production stopping the request before the server logs it. The scan endpoint logs `bill_scan` before calling Claude and `bill_scan_enabled` is on by default, so even one real upload would show up.

## Do more

1. **Publish something with a unique utm_campaign.** 3 weeks, 0 posts = 0 tracked sessions and 0 click-outs (n=0 posts, observed). The only social traffic MOCA ever had came from posts (July: ~23 FB sessions, ~35% destination-pick rate, low confidence, about 5 posts). No content variable can be tested until something goes out.
2. **Facebook link posts naming a specific destination** remain the best lead in the history (~35% pick rate vs 0.5% for paid TikTok, July). Low confidence (about 5 posts); no new evidence.
3. **utm_campaign per post with `-a` / `-b` suffix on the Netlify host**, as in the 12-03 and 12-06 drafts. Keep it; it is the only way to join a post to sessions.

## Do less

1. **Hanukkah copy: retire it.** The holiday ended 12-12 (board task 33). Judgement, not data.
2. **Paid TikTok as a route to click-outs** (unchanged from 12-03: 1,055 sessions, 1 click-out, medium confidence, one campaign).
3. **Any mocaintel.com link** (unchanged, high confidence: host is down by design).

## Try next (3 recommendations for this week's batch)

1. **TikTok + IG Reels: the ski-week price ladder (screen recording of /ski, one named country) as the first post, test variable = first-line hook type: number first ("שבוע סקי באוסטריה: X ₪ לכל השבוע") vs pain ("שילמתם על נדידה בסקי?").** Same country, same body from 0:02, same slot (weekend 20:30 Israel time), A on Sat 12-19 and B on Sat 12-26 (week confound, so direction only; needs about 3 pairs before a verdict). Built from `2026-12-03-ski-week-data` plus hook 2 in `hooks-brief.md`; utm_campaign `tiktok_ski-week-a` / `-b`. This replaces the expired Hanukkah pair and reuses the variable we never got to run.
2. **Facebook link post, Tue or Wed 12:30: carrier roaming package vs eSIM for the same winter week, gap in ILS (A) vs gap in percent (B)**, linking to a specific `/esim/<country>/` page or `/esim-deals` with `utm_source=facebook&utm_campaign=facebook_roaming-gap-a`. FB link posts with a destination are our only historic signal of engagement (low confidence). Re-read live prices the morning of posting; no Pelephone-group brand as a recommended pick.
3. **Hold the bill-check posts (`2026-12-06-bill-check-demo`, the FB `?tab=bill` post) until one end-to-end test scan works on the live page**, then post the FB version first, test variable = first line (savings number vs "כמה אתם משלמים על הסלולר?"). Reason: 0 scan attempts ever in the DB means we cannot tell "nobody tried" from "it fails silently", and sending the first paid-for attention to a broken step would waste it. Log the time of the test scan so its `bill_stats` row can be dropped (it will be `is_test=1` if run from the box).

## Funnel bottleneck

views -> site visits -> destination pick / tab pick -> /go click-out (eSIM) or bill scan / carrier click (mobile) -> conversion

- **Weakest step: the top. There are no views.** Nothing published for 3 weeks: 0 FB impressions, 0 IG reach, TikTok +2 lifetime views this week.
- Second (mobile): tab pick -> bill scan, 12 bill-tab opens over 2 weeks -> 0 scan attempts. Too few real visitors to call it a conversion problem; first rule out a production fault (recommendation 3).
- eSIM: 0 destination picks and 0 click-outs this week. The click log has been empty since 11-16, so a future zero still cannot be trusted until one live test click goes through `/go` (board task 28, still open).

## Best slot per platform

Not determinable (no posts in any of the last 3 windows; only 2 TikToks ever, 419 vs 406 views at Fri 20:00 vs Sat 21:00, n=1 each). Keep the prior: IG Tue-Thu evening, FB Tue-Thu midday, TikTok weekend evening, Israel Sun-Thu 20:00-22:00.

## Lessons file

Nothing appended to `ops/memory/lessons.md` this run: no post was published, so no content claim has new evidence. The 0-distribution observation and the likely-bot coverage pattern are recorded here only (one data-quality note for future runs: exclude `/mobile-deals` visits whose `page_view` + `coverage_check` land in the same second).
