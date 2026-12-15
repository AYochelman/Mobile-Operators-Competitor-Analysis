---
platform: tiktok (cross-post to instagram reels with its own UTM)
format: video, screen-record of /esim-deals + text overlays, 26s
hook_pattern: "#1 price shock comparison (variant A) vs pain hook (variant B, analyst's 'די עם החיובים' family)"
test_variable: hook_type (A = number-first price shock, B = pain / anger). Everything else identical - same script from 0:02, same destination, same hour, same caption body
angle: "Hanukkah Europe week: a 7-day 5GB Europe eSIM vs a carrier 7-day 5GB roaming package (like for like on days and GB)"
utm:
  tiktok_A: utm_source=tiktok&utm_campaign=tiktok_hanukkah-europe-week-a
  tiktok_B: utm_source=tiktok&utm_campaign=tiktok_hanukkah-europe-week-b
  reels_A: utm_source=instagram&utm_campaign=instagram_hanukkah-europe-week-a
  reels_B: utm_source=instagram&utm_campaign=instagram_hanukkah-europe-week-b
links:
  tiktok_A: https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=%D7%90%D7%99%D7%A8%D7%95%D7%A4%D7%94&utm_source=tiktok&utm_campaign=tiktok_hanukkah-europe-week-a
  tiktok_B: https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=%D7%90%D7%99%D7%A8%D7%95%D7%A4%D7%94&utm_source=tiktok&utm_campaign=tiktok_hanukkah-europe-week-b
  reels_A: https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=%D7%90%D7%99%D7%A8%D7%95%D7%A4%D7%94&utm_source=instagram&utm_campaign=instagram_hanukkah-europe-week-a
  reels_B: https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=%D7%90%D7%99%D7%A8%D7%95%D7%A4%D7%94&utm_source=instagram&utm_campaign=instagram_hanukkah-europe-week-b
link_placement: "TikTok and Reels comment URLs are NOT tappable. The tappable route is the profile bio link (TikTok) and a same-day story link sticker (IG), each set to that variant's UTM URL on its posting day; the end card shows the host as an on-screen pointer and the pinned comment keeps the full URL copyable. Do not use the existing /tt short link (it is tagged utm_campaign=tiktok_bio and would merge A and B). Chief: ask dev whether per-variant short redirects are worth adding."
data_checked_at: 2026-12-03 (global_plans scraped_at 2026-12-03T17:15:40, abroad_plans scraped_at 2026-12-03T17:02:39; re-checked in data/plans.db during revision 1)
fx: USD 3.27 (from /api/esim/compare fx block)
sources:
  - number: '9.81 ש"ח (eSIM Europe, 31 countries, 5GB, 7 days)'
    carrier: esimgenius
    plan_name: 'אירופה – 5GB – 7 ימים'
    price: '9.81 ILS (3.00 USD)'
    scraped_at: 2026-12-03T17:15:40
    query: "SELECT carrier,plan_name,price,original_price,data_gb,days,scraped_at FROM global_plans WHERE carrier='esimgenius' AND json_extract(extras,'$[0]')='אירופה' AND days=7 AND data_gb=5; listed on GET /api/esim/compare?destination=אירופה. Coverage: ESIMGENIUS_EUROPE (globalCountries.js) = 31 named countries"
    stability: no price_change rows for this plan in global_changes since 2026-11-01
    note: "Not the cheapest Europe deal on the page (a Terminal eSIM card at 8.93 with an unpublished '35 areas' coverage sits above it), so the copy never says 'הכי זול'"
  - number: '159 ש"ח (carrier roaming, 7 days, 5GB + 50 minutes, worldwide)'
    carrier: golan
    plan_name: 'גולן חו"ל 5GB – 50 דק׳ – 7 יום'
    price: 159
    scraped_at: 2026-12-03T17:02:39
    query: "abroad_plans ORDER BY carrier, price; cheapest publicly listed 7-day package with >=5GB valid all over Europe. hotmobile 'Easy Trip 4GB' 159 is 4GB; mobile019 'קפצתי לחו\"ל' 160 is 8 days; golan 'TAVERNA TRIP' 129 is Cyprus + Greece only (abroadCountries.js)"
  - number: '29.9 ש"ח (pinned-comment fairness line)'
    carrier: cellcom
    plan_name: 'קופצים לחו"ל'
    price: '29.9 (5GB, 14 days)'
    scraped_at: 2026-12-03T17:02:39
    note: "Cellcom Silent Roamers (targeted) page, terms_url NULL, eligibility unknown"
  - number: '49.9 ש"ח (pinned-comment fairness line)'
    carrier: cellcom
    plan_name: 'גלישה בראש שקט'
    price: '49.9 (10GB, 14 days)'
    scraped_at: 2026-12-03T17:02:39
    note: "Same targeted page, terms_url NULL, eligibility unknown"
status: revised
revision: 1
---

# Hanukkah Europe week - TikTok / Reels (A/B pair)

## Hook (0:00-0:02) - the ONLY thing that differs between A and B

**Variant A (number-first price shock)**
- On-screen (center, 2 lines, big):
  `שבוע באירופה: 159 ש"ח מול 9.81 ש"ח`
  `אותם 5GB, זול פי 16`
- Spoken: "שבוע באירופה: מאה חמישים ותשעה שקל, מול פחות מעשרה. אותם חמישה ג'יגה."

**Variant B (pain)**
- On-screen (center, 2 lines, big):
  `די לשלם 159 ש"ח`
  `על שבוע גלישה באירופה`
- Spoken: "די לשלם מאה חמישים ותשעה שקל על שבוע גלישה באירופה."

## Script from 0:02 (identical in A and B)

| Time | Visual | On-screen text (center safe zone, never the bottom 20% or the right edge) | Spoken |
|---|---|---|---|
| 0:02-0:06 | Screen-record: the /esim-deals page, typing "אירופה" in the picker | `בודקים: שבוע באירופה, 5GB` | "בדקנו את כל הספקים להיום, שלושה בדצמבר." |
| 0:06-0:11 | Static card, "מפעיל" | `חבילת חו"ל של מפעיל ישראלי` / `שבוע, 5GB: 159 ש"ח` / `כולל 50 דקות שיחה` | "חבילת חו"ל של מפעיל ישראלי לשבוע, חמישה ג'יגה: מאה חמישים ותשעה שקל. כולל חמישים דקות שיחה." |
| 0:11-0:17 | Screen-record: scroll to the eSIM Genius 5GB / 7-day card (not the top card) | `ספק eSIM לאירופה, 31 מדינות` / `חבילת 5GB ל-7 ימים: 9.81 ש"ח` / `גלישה בלבד, בלי שיחות` | "eSIM לאירופה, שלושים ואחת מדינות, חמישה ג'יגה לשבוע: תשע שמונים ואחת. רק גלישה, בלי שיחות." |
| 0:17-0:21 | Two prices side by side, the gap animates | `הפרש: כמעט 150 ש"ח` / `בערך 15 סופגניות` | "ההפרש: כמעט מאה חמישים שקל. זה בערך חמש עשרה סופגניות בשדה." |
| 0:21-0:24 | Phone shot: WhatsApp open abroad | `וואטסאפ עובד גם בלי חבילת שיחות` | "וואטסאפ ושיחות דרכו עובדים על הגלישה." |
| 0:24-0:26 | End card, small text centered mid-screen (not full width, not at the bottom) | `כל המחירים להיום: הקישור בביו` / `האתר: lucent-kulfi-f037ad.netlify.app/esim-deals` / `המחירים נבדקו 3.12.2026` | "הקישור בביו. חג שמח." |

Production notes:
- Screen-record the live page on the Netlify origin on the posting day and re-check 9.81 and 159 that morning (prices update twice a day; if either moved, re-cut the numbers and the "פי 16" line).
- Switch ON TikTok's content-disclosure setting (branded / promotional content) before posting: the page carries affiliate links. The caption's פרסומת stays.
- Set the bio link to that variant's UTM URL on its posting day (A on Friday, B on Saturday). Keep comments, duet and stitch ON.
- "15 סופגניות" assumes about 10 ש"ח a sufganiya (149 / 10). A soft joke, not a data claim.

## Caption (same for A and B)

```
פרסומת | שבוע באירופה בחנוכה? בדקנו את כל הספקים.
חבילת חו"ל של מפעיל ישראלי ל-7 ימים עם 5GB: 159 ש"ח (כולל 50 דקות).
ב-eSIM לאירופה ל-7 ימים עם 5GB: 9.81 ש"ח (31 מדינות).
המחירים נבדקו ב-3.12.2026 ומתעדכנים פעמיים ביום.
הקישור בביו.
חנוכה בחו"ל #eSIM #חנוכה #אירופה #טיולים
```

## Pinned first comment (copyable, not tappable)

A:
```
הקישור המלא להעתקה (וגם בביו):
https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=%D7%90%D7%99%D7%A8%D7%95%D7%A4%D7%94&utm_source=tiktok&utm_campaign=tiktok_hanukkah-europe-week-a
למען ההגינות: בעמוד מבצעים ממוקד של סלקום מופיעות היום גם חבילות של 29.9 ש"ח (5GB, 14 יום) ו-49.9 ש"ח (10GB, 14 יום). תנאי הזכאות לא מפורסמים, ולכן לא השווינו אליהן. גם הן יקרות יותר מה-eSIM.
בדף יש קישורי שותפים. המחיר שלכם לא משתנה בגללם.
```
B: same text, link with `utm_campaign=tiktok_hanukkah-europe-week-b`.

## Reels cross-post
Same video and caption, with the last line changed to `הקישור בסטורי של היום.` and the end card line `כל המחירים להיום: הקישור בסטורי`. A same-day story link sticker carries the `instagram_hanukkah-europe-week-a|b` URL. Same pinned-comment text with the instagram UTM.

## Posting suggestion
A on Fri 2026-12-04 20:00, B on Sat 2026-12-05 20:00 (TikTok weekend-evening prior). Same hour, so only the day differs. Log the day as a confound in the ledger.

## Why this should work
- Performance insights, instruction 3 + "Try next" 1: lead with destination + live price vs a carrier package in the first 3 seconds, and run the pain vs price-shock pair the analyst asked for (one variable: hook type).
- Insights "Do less" 2 + lessons 2026-12-03: link only to the live Netlify host. Comment links are not tappable, so the tappable route is the per-variant bio link (TikTok) / story sticker (IG), with the host shown on screen.
- Hooks brief pattern #1 (price shock) and angle 1 (Hanukkah Europe week, peak through 12 Dec). Both sides are now 7 days and 5GB, and the eSIM coverage (31 named countries) is verifiable.
- Lesson "comments off" (low confidence): comments stay ON.
- Fairness line: both targeted Cellcom rows are disclosed, without a ratio that breaks when a price moves.
