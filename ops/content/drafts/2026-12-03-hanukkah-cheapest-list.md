---
platform: telegram
format: short text post, one link, no hashtags
hook_pattern: "#9 destination-specific price ('cheapest this week' list)"
test_variable: bold_first_line (A = number-first, B = question). List, link and footer identical
angle: "Cheapest eSIM for a week (5GB+) in the top Hanukkah destinations, today"
utm: utm_source=telegram&utm_campaign=telegram_hanukkah-cheapest-list-a / telegram_hanukkah-cheapest-list-b
links:
  A: https://lucent-kulfi-f037ad.netlify.app/esim-deals?utm_source=telegram&utm_campaign=telegram_hanukkah-cheapest-list-a
  B: https://lucent-kulfi-f037ad.netlify.app/esim-deals?utm_source=telegram&utm_campaign=telegram_hanukkah-cheapest-list-b
data_checked_at: 2026-12-03 (global_plans scraped_at 2026-12-03T17:15:40; GET /api/esim/compare updated_at 2026-12-03T17:15:40)
rule_used: "per destination, the cheapest deal with days >= 7 and (gb >= 5 or unlimited) returned by GET /api/esim/compare?destination=<dest>, i.e. what the public page shows. Some cheaper rows exist in global_plans but are not on the page (bytesim Cyprus 17.99, bnesim UAE 21.24, terminalesim USA 10.83); they are deliberately NOT quoted so the post never shows a price the page does not"
fx: USD 3.27, EUR 3.546
sources:
  - {dest: 'אירופה', price: '9.81', carrier: esimgenius, plan_name: 'אירופה – 5GB – 7 ימים', coverage: 'ESIMGENIUS_EUROPE, 31 countries', scraped_at: '2026-12-03T17:15:40', note: 'replaces the Terminal 35-area row (coverage unpublished); re-checked in data/plans.db, revision 1'}
  - {dest: 'יוון', price: '9.81', carrier: esimgenius, plan_name: 'יוון – 5GB – 7 ימים', scraped_at: '2026-12-03T17:15:40'}
  - {dest: 'תאילנד', price: '11.51', carrier: terminalesim, plan_name: 'תאילנד – 5GB – 30 ימים', scraped_at: '2026-12-03T17:15:40'}
  - {dest: 'גאורגיה', price: '13.08', carrier: esimgenius, plan_name: 'גאורגיה – 5GB – 7 ימים', scraped_at: '2026-12-03T17:15:40'}
  - {dest: 'ארצות הברית', price: '16.35', carrier: esimgenius, plan_name: 'ארצות הברית – 5GB – 7 ימים', scraped_at: '2026-12-03T17:15:40'}
  - {dest: 'קפריסין', price: '19.30', carrier: esimax, plan_name: 'קפריסין – 5GB – 30 ימים', scraped_at: '2026-12-03T17:15:40'}
  - {dest: 'איחוד האמירויות', price: '29.43', carrier: esimgenius, plan_name: 'איחוד האמירויות – 5GB – 7 ימים', scraped_at: '2026-12-03T17:15:40'}
  - number: '159 ש"ח carrier comparison line'
    carrier: golan
    plan_name: 'גולן חו"ל 5GB – 50 דק׳ – 7 יום'
    price: 159
    scraped_at: 2026-12-03T17:02:39
  - note: "Cellcom targeted rows (קופצים לחו\"ל 29.9 / 5GB / 14d, גלישה בראש שקט 49.9 / 10GB / 14d, scraped 2026-12-03T17:02:39, terms_url NULL) are excluded and the exclusion is stated in the copy"
framing: "Numbers are the page's prices, framed as 'prices on the comparison page', never 'הכי זול': global_plans has cheaper rows the page does not show (USA terminalesim 10.83, Cyprus bytesim 17.99, UAE bnesim 21.24). Chief: dev look at the compare-API ladder cap"
channel: "MOCA has no public Telegram channel (none in ops/ or docs/marketing). Needs Alon's decision: open a channel, or re-target this list as a Facebook link post (utm_source=facebook) / IG story. If it stays Telegram, post ONE version only: an A/B in a single channel shows both to the same subscribers"
status: needs-alon-channel
revision_status: revised
revision: 1
---

# Cheapest this week, Hanukkah destinations - Telegram

## Variant A (number-first)

```
**פרסומת | שבוע גלישה בחו"ל בחנוכה: מ-9.81 ש"ח**

מחירי eSIM לשבוע (5GB לפחות) בדף ההשוואה, נבדק היום 3.12.2026:

אירופה (31 מדינות, 7 ימים): 9.81 ש"ח
יוון: 9.81 ש"ח
תאילנד: 11.51 ש"ח
גאורגיה: 13.08 ש"ח
ארה"ב: 16.35 ש"ח
קפריסין: 19.30 ש"ח
דובאי ואיחוד האמירויות: 29.43 ש"ח

לשם השוואה: חבילת חו"ל רגילה של מפעיל ל-7 ימים עם 5GB עולה 159 ש"ח (כולל 50 דקות). מבצעים ממוקדים לחלק מהלקוחות לא נכללו.
המחירים מתעדכנים פעמיים ביום, ובחלק מהיעדים החבילה הזולה היא ל-30 יום.

כל היעדים והספקים:
https://lucent-kulfi-f037ad.netlify.app/esim-deals?utm_source=telegram&utm_campaign=telegram_hanukkah-cheapest-list-a
בדף יש קישורי שותפים, המחיר לא משתנה בגללם.
```

## Variant B (question): only the bold line changes

```
**פרסומת | כמה עולה שבוע גלישה בחו"ל בחנוכה?**
```
(Rest identical; link uses `utm_campaign=telegram_hanukkah-cheapest-list-b`. If Alon picks a Telegram channel, post only ONE variant; keep B for a Facebook re-target instead.)

## Posting suggestion
Blocked until Alon decides the channel. If Telegram: one post, Fri 2026-12-04 12:00 (before candle lighting and Shabbat). If Facebook instead: Tue 2026-12-08 12:30 with utm_source=facebook. Re-run all seven destinations the morning of posting, and if the page starts showing the hidden cheaper rows, update the numbers to the page.

## Why this should work
- Hooks brief pattern #9 (destination-specific price beats generic) and the brief's destination list for this week (Europe, US, Dubai, Thailand, Georgia; Emirates Tel Aviv-Dubai resuming 3 Dec).
- SEO report, social topic 1 ("כמה עולה eSIM ל<יעד> השבוע", live price + link) feeds the "eSIM ל<יעד> הכי זול" query shape.
- Analyst instruction 3: numbers first, live MOCA price vs a carrier package, dated.
- One link only, unique utm_campaign per variant so the chief can ledger it 1:1 (insights "Try next" 4).
