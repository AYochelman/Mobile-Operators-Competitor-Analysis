---
draft: ops/content/drafts/2026-12-13-telegram-ski-board.md
reviewer: content-reviewer
reviewed_at: 2026-12-13 21:40-21:55 +02:00 (round 1, unattended run)
verdict: FIX (copy); distribution blocked on Alon (no MOCA Telegram channel, board task 13)
total: 8/12
---

# Review: telegram-ski-board (Telegram, A/B on the bold first line, week 1 vs week 2)

## Fact check (re-run 2026-12-13 ~21:45, GET http://localhost:5000/api/esim/compare?destination=<country> for all six, updated_at 2026-12-13T17:11:39, fx usd 3.324; /api/abroad-plans rows scraped 2026-12-13T17:02:36; read-only data/plans.db)

Rule stated in the post: cheapest row with exactly 7 days and 5GB on each country's page.

| Line | Page (exactly 7d, >= 5GB) | DB check (>= 7d, >= 5GB, single country) | Result |
|---|---|---|---|
| אוסטריה / שוויץ / איטליה / צרפת / בולגריה 9.97 | esimgenius 5GB/7d 9.97 in all five | same minimum in all five | TRUE |
| גאורגיה 13.30 | esimgenius 13.30 | same (next bnesim 5GB/30d 14.32) | TRUE |
| 10GB: באלפים 16.62, בולגריה 19.95, גאורגיה 26.60 | esimgenius 10GB/7d: 16.62 in all four Alpine countries, 19.95 Bulgaria, 26.60 Georgia | consistent | TRUE |
| Carrier: 7 days, 5GB, 159, 50 min | golan כלל העולם 159; COUNTRIES_GOLAN contains all six | cheapest published 7-day 5GB+ covering them (TAVERNA 129 = Cyprus + Greece only) | TRUE, but the Cellcom 14-day rows (29.9 / 5GB, 49.9 / 10GB, terms_url NULL) are not disclosed. See fix 2. |

Not claimed, correctly: multi-country Europe bundles (e.g. terminalesim `אירופה (31 מדינות) – 10GB – 31 ימים` 13.93) are not on the country pages. The per-provider cap hides nothing for these six countries. The link (no dest) returns HTTP 200 on the live Netlify origin.

Compliance: BiDi lint passes. No em-dash, no mocaintel.com, no src=esim. `פרסומת |` opens the bold line, and the affiliate disclosure is there. No provider or carrier named, no Pelephone-group brand. Gender-neutral. No Hanukkah wording. Ski aggregator not named.

## Scores

| # | Criterion | Score | Reason |
|---|---|---|---|
| 1 | Facts | 1 | All 10 numbers verified; the carrier comparison line lacks the Cellcom 14-day disclosure that the Italy post carries. |
| 2 | Compliance | 2 | Lint, UTM, host, פרסומת, disclosure. |
| 3 | Hook | 1 | Uses the SEO report's ski angle in the hooks brief #7 Telegram format, but drops #7's poll (its actual test variable), and there is no Telegram evidence at all. |
| 4 | Clarity | 1 | Five identical "9.97" lines read as one fact stretched over five lines; the 10GB line packs three numbers. |
| 5 | Platform fit | 1 | Right format for Telegram, but MOCA has no channel (board task 13), so it can't run. |
| 6 | Test design | 1 | One named variable, but week 1 vs week 2 in the same channel, with numbers re-read between weeks, so the body may differ too; no metric named. |

**Total 8 -> FIX** (copy). Even after the fixes it stays blocked until Alon decides on a channel.

## Fix list

1. **Lines 28-32, clarity (blocking for the score, simple).** Collapse the five identical lines into one: `אוסטריה, שוויץ, איטליה, צרפת ובולגריה: 9.97 ש"ח` and keep `גאורגיה: 13.30 ש"ח` on its own line. Why: it is the same price five times, and one line says so faster on a phone. If the prices diverge on the posting day, go back to one line per country.
2. **Line 35, blocking.** Replace with: `לשם השוואה, חבילת חו"ל ל-7 ימים עם 5GB אצל מפעיל ישראלי, הזולה שמצאנו: 159 ש"ח (כולל 50 דקות שיחה). לא כללנו את חבילות סלקום ל-14 יום (מ-29.9 ש"ח), כי לא מצאנו פרסום של תנאי הזכאות שלהן.` Why: it scopes 159 to what we checked and discloses the Cellcom 14-day rows, the same way as today's Italy and Austria reviews. It still opens with a Hebrew word.
3. **Line 5 / suggested slots, test design (non-blocking).** Freeze the body for the B repost unless a price moves; if one moves, log which line changed. Name the metric: link clicks per post view (Telegram view counter + `utm_campaign=telegram_ski-board-a|b` sessions), directional only.
4. **Hook (non-blocking, chief's call).** Consider adding hooks brief #7's poll (`לאן טסים לסקי?` with country options) under the board. That is the brief's tested variable, and it gives audience data even from a small channel. If it is added, the bold first line must stay identical between weeks, and the poll becomes the variable instead.
5. **Channel (Alon).** Unchanged from the 12-06 Telegram review: do not re-target without the chief. On Facebook the `**...**` markup becomes plain text, and utm_source / utm_campaign change.

## Round 2 (2026-12-13 ~22:00 +02:00, draft revision 1)

Re-check (feed updated_at 2026-12-13T17:11:39, unchanged): 9.97 for exactly 7 days and >= 5GB in Austria, Switzerland, Italy, France and Bulgaria; Georgia 13.30. 10GB: 16.62 in the four Alpine countries, Bulgaria 19.95, Georgia 26.60. Carrier: golan 159; Cellcom 14-day rows from 29.9, terms_url NULL. BiDi lint OK, no em-dash, no Hanukkah wording, no src=esim, no mocaintel.com. Link returns HTTP 200.

| Round-1 fix | Status |
|---|---|
| 1 Five identical 9.97 lines collapsed | DONE (one line + Georgia), with a fallback to per-country lines if prices diverge |
| 2 Carrier line scoped to "הזולה שמצאנו" + Cellcom 14-day disclosure ("לא מצאנו פרסום של תנאי הזכאות") | DONE |
| 3 B body frozen + metric named | DONE |
| 4 Poll | Left optional, as the chief's call (correctly) |
| 5 No re-target without the chief | DONE |

Scores: Facts 2, Compliance 2, Hook 1 (no Telegram evidence; the poll is not adopted), Clarity 2, Platform fit 1 (no channel exists), Test design 1 (week 1 vs week 2 in one channel, metric named). **Total 9 -> PASS (copy).** Distribution is still BLOCKED on Alon (board task 13: no MOCA Telegram channel). Status for the board: needs-alon-channel, not needs-alon-copy.
