---
platform: tiktok (primary) + instagram reels (cross-post, own UTM)
format: video 9:16, screen recording of the PUBLIC /esim-deals page on a phone + text overlays + voiceover, 25s
hook_pattern: "hooks brief #2 (ski-trip price ladder for one named country), performance-insights 'Try next' 1"
test_variable: "first_line hook type (A = number first 'שבוע סקי באוסטריה: 17 ש\"ח', B = pain 'שילמתם על נדידה בסקי?'). On-screen text + voiceover of 0:00-0:02 only. Everything from 0:02, caption, link target and slot hour identical"
angle: "A ski week in Austria: the three cheapest 10GB week options on the page, then one carrier 7-day package for scale"
utm:
  tiktok_A: utm_source=tiktok&utm_campaign=tiktok_ski-ladder-austria-a
  tiktok_B: utm_source=tiktok&utm_campaign=tiktok_ski-ladder-austria-b
  reels_A: utm_source=instagram&utm_campaign=instagram_ski-ladder-austria-a
  reels_B: utm_source=instagram&utm_campaign=instagram_ski-ladder-austria-b
links:
  tiktok_A: https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=%D7%90%D7%95%D7%A1%D7%98%D7%A8%D7%99%D7%94&utm_source=tiktok&utm_campaign=tiktok_ski-ladder-austria-a
  tiktok_B: https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=%D7%90%D7%95%D7%A1%D7%98%D7%A8%D7%99%D7%94&utm_source=tiktok&utm_campaign=tiktok_ski-ladder-austria-b
  reels_A: https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=%D7%90%D7%95%D7%A1%D7%98%D7%A8%D7%99%D7%94&utm_source=instagram&utm_campaign=instagram_ski-ladder-austria-a
  reels_B: https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=%D7%90%D7%95%D7%A1%D7%98%D7%A8%D7%99%D7%94&utm_source=instagram&utm_campaign=instagram_ski-ladder-austria-b
link_note: "/ski is a logged-in dashboard view, so the video records and links the public /esim-deals with Austria preselected (dest=אוסטריה, URL-encoded). The static page /esim/austria/ also answers 200 but is a build-time snapshot; the live page is the one whose numbers match the video. Analyst suggested utm_campaign tiktok_ski-week-a/-b; renamed to the slug so the campaign joins to this file. Chief may keep the analyst's names if preferred, just use them consistently."
data_checked_at: "2026-12-13 21:33-21:36 +02:00 (GET http://localhost:5000/api/esim/compare?destination=אוסטריה, feed updated_at 2026-12-13T17:11:39, fx usd 3.324 / eur 3.59; GET http://localhost:5000/api/abroad-plans read 21:36:26, rows scraped 2026-12-13T17:02:36)"
rule_used: "The page's own filters: duration chip 'שבוע' = 7 to 13 days, data chip 'רגיל' = 10GB or more (EsimComparePage.jsx t.days / t.data). Ladder = the 3 cheapest rows of the compare feed under those two filters. Carrier side = cheapest abroad_plans row with exactly 7 days and >= 5GB whose coverage includes Austria (COUNTRIES_GOLAN contains אוסטריה; the 129 ש\"ח Golan TAVERNA TRIP covers only Cyprus and Greece and is excluded)"
status: draft
revision: 1
revision_log: "r1 (2026-12-13, review round 1): overlays, VO and A hook use the rounded prices the page displays (17 / 26 / 28 ש\"ח, page priceMain = Math.round); spoken carrier line scoped to 'the cheapest 7-day 5GB we found'; caption 'מ-17 ש\"ח בעמוד של אוסטריה' + Cellcom 14-day rows (29.9 / 49.9) disclosed with 'we did not find published eligibility terms' wording (aligned with the Italy review, not 'רק לחלק מהלקוחות'); TikTok commercial-content toggle added; hashtag line reworded; success metric named. Prices unchanged (re-read in round 1 by the reviewer)."
success_metric: "Primary: sessions with utm_campaign=tiktok_ski-ladder-austria-a|b (and instagram_... for Reels) that reach a destination pick (esim_events), per 1,000 views, read 72h after each post. Secondary: 3-second view rate / average watch time from TikTok analytics. Directional only: A and B run on different weekends (12-26 is in the holiday week), n=1 pair."
---

# Ski week in Austria, price ladder - TikTok / Reels (A/B on the first line)

No ski-aggregator name anywhere. No Pelephone-group brand on screen.

## Hook (0:00-0:02): the ONLY part that differs

**Variant A (number first)**
- On-screen (center, big, 2 lines): `שבוע סקי באוסטריה:` / `17 ש"ח לכל השבוע`
- Spoken: "שבוע סקי באוסטריה? הגלישה לכל השבוע: שבע עשרה שקל."

**Variant B (pain)**
- On-screen (center, big, 1 line): `שילמתם על נדידה בסקי?`
- Spoken: "שילמתם על חבילת חו"ל בשבוע סקי?"

Both variants: small tag at the top of the center safe zone for the whole video: `פרסומת`.

## Script from 0:02 (identical in A and B)

| Time | Visual | On-screen text (center safe zone only; never the bottom 20% or the right edge) | Spoken |
|---|---|---|---|
| 0:02-0:06 | Screen-record: /esim-deals opens, destination אוסטריה already selected | `בודקים לפי יעד: אוסטריה` | "נכנסים לעמוד, אוסטריה כבר נבחרה." |
| 0:06-0:10 | Tap chip "שבוע", then chip "רגיל" (10GB) | `שבוע, 10GB` | "בוחרים שבוע, וגלישה רגילה, עשרה ג'יגה." |
| 0:10-0:16 | The list: highlight the top 3 rows one by one | `17 ש"ח` / `26 ש"ח` / `28 ש"ח (10 ימים)` | "שלוש האפשרויות הזולות: 17, 26, ו-28 לעשרה ימים." |
| 0:16-0:21 | Cut to a plain text card (MOCA palette, no logos) | `חבילת 7 ימים של מפעיל: 159 ש"ח` / small: `גלישה של 5GB, כולל 50 דקות שיחה` | "לשם השוואה: חבילת 7 ימים עם 5GB אצל מפעיל ישראלי, הזולה שמצאנו, עולה 159 שקל. חצי מהגלישה, אבל יש בה גם חמישים דקות שיחה." |
| 0:21-0:25 | End card, small centered text, mid-screen | `נבדק ב-13.12.2026` / `הקישור בביו` / `lucent-kulfi-f037ad.netlify.app/esim-deals` | "המחירים מתעדכנים פעמיים ביום. הקישור בביו." |

(The URL line is a bare URL with no Hebrew, so it carries no BiDi risk; render it small and centered, not full width.)

## Production rules (blocking)

1. Record on the live Netlify page on the recording day. Re-read `GET /api/esim/compare?destination=אוסטריה` that morning. If the top 3 under "שבוע" + "רגיל" changed, every overlay, the spoken numbers and the variant A hook follow the SCREEN, and the date on the end card changes to the recording date. The page shows prices rounded to whole shekels (`₪17` with `$5` underneath), so overlays and VO use the rounded number. If the top row is no longer ₪17, variant B is unaffected but A's hook number changes with it (same number in both places).
2. Re-read the carrier side (`/api/abroad-plans`, exactly 7 days, >= 5GB, covers Austria) the same morning; 159 ש"ח today (Golan, 5GB + 50 min). Do not name the carrier on screen.
3. Do not show provider logos as a feature; the provider name that appears in the page row is fine (it is the page). If the top row is ever a Pelephone-group brand (Tuki / GlobalSIM), re-shoot or crop that name out; never present it as a pick.
4. No claim of "the cheapest eSIM for Austria": the page's Europe bundles are not in this ladder. The copy only says "the three cheapest" under the shown filters, which is what the page's "הזול ביותר בסינון" badge says too.
5. Quiet commercial-library music bed under the voice; comments, duet and stitch on.
6. On TikTok, switch on the commercial-content disclosure ("Your brand" / promotional content) when posting, in addition to the on-screen `פרסומת` tag. On Reels the on-screen tag + caption is enough (own brand, no paid partner).

## Caption (same for A and B)

```
פרסומת | שבוע סקי באוסטריה, 10GB גלישה: מ-17 ש"ח בעמוד של אוסטריה, בבדיקה של היום.
חבילת 7 ימים עם 5GB אצל מפעיל ישראלי, הזולה שמצאנו: 159 ש"ח, כולל 50 דקות שיחה.
לא כללנו את חבילות סלקום ל-14 יום (29.9 ש"ח ל-5GB, 49.9 ש"ח ל-10GB), כי לא מצאנו פרסום של תנאי הזכאות שלהן. גם מולן ה-eSIM זול יותר.
המחירים נבדקו ב-13.12.2026 ומתעדכנים פעמיים ביום.
הקישור בביו. בדף יש קישורי שותפים, בלי עלות נוספת לכם.
חופשת סקי: #סקי #אוסטריה #eSIM
```

## Pinned first comment (copyable)

```
הקישור המלא, עם אוסטריה כבר נבחרה:
https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=%D7%90%D7%95%D7%A1%D7%98%D7%A8%D7%99%D7%94&utm_source=tiktok&utm_campaign=tiktok_ski-ladder-austria-a
```
B: same, `utm_campaign=tiktok_ski-ladder-austria-b`. Bio link = that variant's URL on its posting day.

## Reels cross-post

Same video. If the caption runs past the TikTok fold, drop the date line (the date is on the end card), never the Cellcom line. Caption line 5 (the link line) becomes `הקישור בסטורי של היום. בדף יש קישורי שותפים, בלי עלות נוספת לכם.`; end card `הקישור בסטורי`. Story link sticker = the `instagram_ski-ladder-austria-a|b` URL.

## Suggested posting slots

- TikTok: A Sat 2026-12-19 20:30, B Sat 2026-12-26 20:30 (weekend 20:30 prior, same hour; the week is a confound, log it: direction only until about 3 pairs).
- Success metric (see front matter): destination-pick sessions per 1,000 views for each utm_campaign, read 72h after each post.
- Reels: A Wed 2026-12-23 21:00, B Wed 2026-12-30 21:00 (IG Tue-Thu evening; Tue/Thu 12-15 and 12-17 20:30 are taken by `install-at-home-japan`).

## Prices used

| Price | Provider / carrier | Plan | GB / days | Source call | Read at |
|---|---|---|---|---|---|
| 16.62 ש"ח (5.00 USD), page shows ₪17 | esimgenius (eSIM Genius) | `אוסטריה – 10GB – 7 ימים` | 10GB / 7 | GET http://localhost:5000/api/esim/compare?destination=אוסטריה (feed updated_at 2026-12-13T17:11:39); same row in data/plans.db global_plans, scraped_at 2026-12-13T17:11:39 | 2026-12-13 21:35:03 +02:00 |
| 26.26 ש"ח (7.90 USD), page shows ₪26 | bytesim | `אוסטריה – 10GB – 7 ימים` | 10GB / 7 | same call | 2026-12-13 21:35:03 +02:00 |
| 28.26 ש"ח (8.50 USD; page math 28.25), page shows ₪28 | bytesim | `אוסטריה – 10GB – 10 ימים` | 10GB / 10 | same call | 2026-12-13 21:35:03 +02:00 |
| 159 ש"ח | golan (not named in copy) | `גולן חו"ל 5GB – 50 דק' – 7 יום` (כלל העולם, covers Austria) | 5GB + 50 min / 7 | GET http://localhost:5000/api/abroad-plans, row scraped_at 2026-12-13T17:02:36; cross-checked read-only in abroad_plans | 2026-12-13 21:36:26 +02:00 |

Checked and not used: Golan TAVERNA TRIP 129 ש"ח (5GB / 7d, Cyprus + Greece only); hotmobile Easy Trip 159 (4GB only); mobile019 160 (8 days); Cellcom 29.9 (5GB / 14d) and 49.9 (10GB / 14d) are not used as the comparison but are disclosed in the caption (terms_url NULL in abroad_plans, i.e. we found no published eligibility terms); no Breeze row used (Breeze last scraped 2026-12-08T17:17, older than 48h).

## Why this should work

- Performance insights "Try next" 1 asked for exactly this: TikTok + Reels, ski-week ladder screen recording for one named country, first-line test number vs pain, weekend 20:30, A 12-19 / B 12-26. Only the link target moved from /ski (login-gated) to the public page.
- Hooks brief #2 (ski ladder, number first, season live now) and #3's carrier gap as the closing beat, so the pain variant has a payoff.
- Lessons (high): Netlify host only, utm_source/utm_campaign, all text in the center safe zone; lesson (low, n=2) that a bio link alone barely converts, hence pinned comment + story sticker.
- Builds on `2026-12-03-ski-week-data` (IG carousel) without repeating it: a video, one country, the page's own filter state, today's numbers.
