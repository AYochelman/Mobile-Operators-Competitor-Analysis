---
platform: telegram
format: one short post, bold first line, one link, no hashtags
hook_pattern: "SEO report 2026-12-13 social angle 1 ('eSIM לסקי: כמה עולה גלישה באוסטריה, שווייץ, בולגריה וג'ורג'יה השבוע') in the Telegram format of hooks brief #7"
test_variable: "bold first line (A = number first 'שבוע סקי, 5GB: 9.97 ש\"ח לגלישה', B = question 'כמה עולה גלישה לשבוע סקי?'). Body, link target and posting hour identical. One channel shows every post to the same subscribers, so A runs in week 1 and B in week 2 as a repost with fresh numbers"
angle: "Six ski countries, one line each: the page's price for an exactly-7-day 5GB eSIM, plus a 10GB line and one carrier package for scale"
channel_status: "BLOCKED ON ALON (board task #13): MOCA has no Telegram channel yet. Written ready for a public channel; nothing here can run until Alon decides to open one (name, handle, who posts). Do not re-target to another platform without the chief."
utm:
  A: utm_source=telegram&utm_campaign=telegram_ski-board-a
  B: utm_source=telegram&utm_campaign=telegram_ski-board-b
links:
  A: https://lucent-kulfi-f037ad.netlify.app/esim-deals?utm_source=telegram&utm_campaign=telegram_ski-board-a
  B: https://lucent-kulfi-f037ad.netlify.app/esim-deals?utm_source=telegram&utm_campaign=telegram_ski-board-b
data_checked_at: "2026-12-13 21:33:26-21:35:03 +02:00 (GET http://localhost:5000/api/esim/compare?destination=<country> for אוסטריה, שוויץ, איטליה, צרפת, בולגריה, גאורגיה; feed updated_at 2026-12-13T17:11:39, fx usd 3.324; carrier row from GET http://localhost:5000/api/abroad-plans 21:36:26)"
rule_used: "Per country: the cheapest row with EXACTLY 7 days and >= 5GB on that country's page (compare feed). Cross-checked in global_plans: for all six it is also the lowest single-country row with >= 7 days and >= 5GB. Not claimed as 'the cheapest eSIM for X': multi-country Europe bundles (e.g. terminalesim 'אירופה (35 מדינות)' 9.08 / 30d, coverage list unpublished) are not on the country pages and are not counted"
status: draft
revision: 1
revision_log: "r1 (2026-12-13, review round 1): the five identical 9.97 lines collapsed into one; carrier line scoped to 'the cheapest 7-day 5GB we found' and the Cellcom 14-day rows disclosed with 'we did not find published eligibility terms' wording; B repost body frozen unless a price moves (log the changed line); success metric named; optional poll noted as the chief's call. Still BLOCKED on board task 13 (no channel). Prices unchanged."
success_metric: "Link clicks per post view: Telegram view counter for the post + sessions with utm_campaign=telegram_ski-board-a|b. Directional only (same channel, week 1 vs week 2, n=1 pair)."
---

# Ski-country price board - Telegram (A/B on the bold first line, week 1 vs week 2)

## Post, variant A (number first)

```
**פרסומת | שבוע סקי, 5GB: 9.97 ש"ח לגלישה**
נבדק: 13.12.2026
גלישה ל-7 ימים בדיוק, 5GB, המחיר הזול בעמוד של כל מדינה:
אוסטריה, שוויץ, איטליה, צרפת ובולגריה: 9.97 ש"ח
גאורגיה: 13.30 ש"ח
סטוריז מהמסלול כל ערב? עם 10GB לשבוע: באלפים 16.62 ש"ח, בבולגריה 19.95, בגאורגיה 26.60.
לשם השוואה, חבילת חו"ל ל-7 ימים עם 5GB אצל מפעיל ישראלי, הזולה שמצאנו: 159 ש"ח (כולל 50 דקות שיחה). לא כללנו את חבילות סלקום ל-14 יום (מ-29.9 ש"ח), כי לא מצאנו פרסום של תנאי הזכאות שלהן.
כל הספקים לכל מדינה:
https://lucent-kulfi-f037ad.netlify.app/esim-deals?utm_source=telegram&utm_campaign=telegram_ski-board-a
בעמוד יש קישורי שותפים, בלי עלות נוספת לכם.
```

## Post, variant B (question): only line 1 changes

```
**פרסומת | כמה עולה גלישה לשבוע סקי?**
```
Body frozen, identical to A, link `utm_campaign=telegram_ski-board-b`. Re-read the numbers on the day; change a line only if its price moved, and log which line changed (otherwise the body becomes a second variable). If the five countries stop sharing one price, go back to one line per country.

Optional, chief's call (review fix 4): add hooks brief #7's poll under the board (`לאן טסים לסקי?` with the six countries + `עוד לא החלטנו`). If added, the bold first line must stay the same in both weeks and the poll options become the variable instead.

Notes:
- "באלפים" covers Austria, Switzerland, Italy and France, each 16.62 ש"ח today (checked per country).
- No provider names in the board: five of the six 5GB rows and the 10GB rows are the same provider (eSIM Genius), and naming it six times reads like an ad for one shop. The page shows the provider next to each price.
- No hashtags, one link, bold first line opening with `פרסומת |` (provider prices + affiliate links on the page).
- Does not overlap `2026-12-06-telegram-price-board` (Europe / USA / UAE / Georgia board + poll); the chief can merge them into one pinned board once the channel exists.

## Suggested posting slots

Once a channel exists (still blocked on board task 13): A on a Sunday 20:00 (Israel hero window), B the following Sunday 20:00, each with numbers re-read that morning. If the 12-06 price board is pinned, post this as a normal message, not a second pin. Success metric (see front matter): link clicks per post view. Do not re-target to Facebook without the chief (the `**...**` markup and the utm_source would change).

## Prices used

| Price | Provider / carrier | Plan | GB / days | Source call | Read at |
|---|---|---|---|---|---|
| 9.97 ש"ח (3.00 USD) | esimgenius | `אוסטריה – 5GB – 7 ימים` | 5GB / 7 | GET /api/esim/compare?destination=אוסטריה; global_plans scraped_at 2026-12-13T17:11:39 | 2026-12-13 21:33:26 +02:00 |
| 9.97 ש"ח | esimgenius | `שוויץ – 5GB – 7 ימים` | 5GB / 7 | GET /api/esim/compare?destination=שוויץ | 2026-12-13 21:33:55 +02:00 |
| 9.97 ש"ח | esimgenius | `איטליה – 5GB – 7 ימים` | 5GB / 7 | GET /api/esim/compare?destination=איטליה | 2026-12-13 21:33:38 +02:00 |
| 9.97 ש"ח | esimgenius | `צרפת – 5GB – 7 ימים` | 5GB / 7 | GET /api/esim/compare?destination=צרפת | 2026-12-13 21:33:41 +02:00 |
| 9.97 ש"ח | esimgenius | `בולגריה – 5GB – 7 ימים` | 5GB / 7 | GET /api/esim/compare?destination=בולגריה | 2026-12-13 21:33:32 +02:00 |
| 13.30 ש"ח (4.00 USD) | esimgenius | `גאורגיה – 5GB – 7 ימים` | 5GB / 7 | GET /api/esim/compare?destination=גאורגיה | 2026-12-13 21:33:35 +02:00 |
| 16.62 ש"ח (5.00 USD) | esimgenius | `<אוסטריה / שוויץ / איטליה / צרפת> – 10GB – 7 ימים` | 10GB / 7 | the four calls above | 2026-12-13 21:33:26-21:33:55 +02:00 |
| 19.95 ש"ח (6.00 USD) | esimgenius | `בולגריה – 10GB – 7 ימים` | 10GB / 7 | GET /api/esim/compare?destination=בולגריה | 2026-12-13 21:33:32 +02:00 |
| 26.60 ש"ח (8.00 USD) | esimgenius | `גאורגיה – 10GB – 7 ימים` | 10GB / 7 | GET /api/esim/compare?destination=גאורגיה | 2026-12-13 21:33:35 +02:00 |
| 159 ש"ח | golan (not named) | `גולן חו"ל 5GB – 50 דק' – 7 יום` (כלל העולם; COUNTRIES_GOLAN includes all six countries) | 5GB + 50 min / 7 | GET http://localhost:5000/api/abroad-plans, scraped_at 2026-12-13T17:02:36 | 2026-12-13 21:36:26 +02:00 |

Not used as the comparison: Golan TAVERNA TRIP 129 (Cyprus + Greece only); Cellcom `קופצים לחו"ל` 29.9 (5GB / 14d) and `גלישה בראש שקט` 49.9 (10GB / 14d), terms_url NULL, disclosed in the post as 'מ-29.9'; Breeze (last scraped 2026-12-08); Andorra (not re-checked today).

## Why this should work

- SEO report social angle 1 names exactly these ski countries; the board format is Telegram-native (hooks brief #7: habit loop, one short post, one link).
- Narrow, checkable definition ("7 ימים בדיוק", "בעמוד של כל מדינה") after the 12-03 review found "הכי זול" claims that our own DB contradicted.
- Bold-first-line A/B (number vs question) mirrors the variable used on the other platforms, so results can be compared once a channel exists.
- Lessons (high): Netlify host only, utm_source/utm_campaign only, never the old src tag.
