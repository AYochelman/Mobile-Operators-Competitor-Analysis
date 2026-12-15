---
platform: telegram
format: pinned price-board message (edited in place daily) + one poll
hook_pattern: "hooks brief #9 (NEW, Telegram-native): daily edited price board + poll"
test_variable: "poll_options (A = countries, B = trip types: סקי / עיר / ים / משפחה). Board text, link and posting hour identical. Run A in week 1 and B in week 2 of the channel, because one channel shows every post to the same subscribers (no split audience inside Telegram)."
angle: "One pinned message with today's price for a 7-day 5GB eSIM to 4 winter destinations, refreshed daily, plus a poll whose answer picks next week's content."
utm:
  A: utm_source=telegram&utm_campaign=telegram_price-board_a
  B: utm_source=telegram&utm_campaign=telegram_price-board_b
links:
  A: https://lucent-kulfi-f037ad.netlify.app/esim-deals?utm_source=telegram&utm_campaign=telegram_price-board_a
  B: https://lucent-kulfi-f037ad.netlify.app/esim-deals?utm_source=telegram&utm_campaign=telegram_price-board_b
channel_status: "BLOCKED ON ALON (board task #13): MOCA has no Telegram channel. This is written ready for a public channel. Alon decides whether to open one (name, handle, who edits the pinned board daily). Until then nothing here can run; do not re-target it to another platform without the chief."
data_checked_at: "2026-12-06 10:09:36-10:09:41 +02:00 (GET http://127.0.0.1:5000/api/esim/compare?destination=<dest>, feed updated_at 2026-12-06T07:41:43, fx usd 3.284 / eur 3.554); cross-checked in data/plans.db global_plans (scraped_at 2026-12-06T07:41:43)"
rule_used: "per destination, the cheapest plan with EXACTLY 7 days and >= 5GB in global_plans (all providers, rows scraped 2026-12-05 or later). Each one is also listed on the linked page. 'החל מ' / 'הזולה' is NOT claimed for 'a week or more': longer plans can be cheaper (see not_claimed)."
sources:
  - dest: אירופה
    endpoint: GET /api/esim/compare?destination=אירופה
    provider: esimgenius
    plan_name: 'אירופה – 5GB – 7 ימים'
    value: '9.85 ILS (3.00 USD)'
    coverage: 'ESIMGENIUS_EUROPE in globalCountries.js = 31 named countries (reviewer verified 2026-12-03)'
    read_at: 2026-12-06T10:09:36+02:00
  - dest: ארצות הברית
    endpoint: GET /api/esim/compare?destination=ארצות הברית
    provider: esimgenius
    plan_name: 'ארצות הברית – 5GB – 7 ימים'
    value: '16.42 ILS (5.00 USD)'
    read_at: 2026-12-06T10:09:37+02:00
  - dest: איחוד האמירויות
    endpoint: GET /api/esim/compare?destination=איחוד האמירויות
    provider: esimgenius
    plan_name: 'איחוד האמירויות – 5GB – 7 ימים'
    value: '29.55 ILS (9.00 USD)'
    read_at: 2026-12-06T10:09:38+02:00
  - dest: גאורגיה
    endpoint: GET /api/esim/compare?destination=גאורגיה
    provider: esimgenius
    plan_name: 'גאורגיה – 5GB – 7 ימים'
    value: '13.14 ILS (4.00 USD)'
    read_at: 2026-12-06T10:09:39+02:00
not_claimed: "Cheaper plans with MORE days exist and are shown as the board's second line per destination where they are on the page: UAE bnesim 5GB/30d 21.29 (on the page, first row); Georgia bnesim 5GB/30d 14.18; USA bnesim 5GB/30d 17.74 is dearer than 16.42. USA terminalesim 5GB/30d 10.87 is in the DB but NOT on /api/esim/compare (per-provider ladder cap, flagged by the reviewer on 2026-12-03), so the board does not quote it. Europe terminalesim 'אירופה (35 מדינות)' 8.96/30d is on the page but its coverage cannot be verified (Terminal publishes no list), so it is not quoted."
no_carrier_comparison: "Deliberately eSIM-only. A carrier column per destination is not like-for-like today: the public 7-day 5GB worldwide package is golan 159 (abroad_plans, 07:32:35), but the USA also has Cellcom 'American Style' 109 (30 days, 50GB) and Cellcom's targeted page lists 29.9 / 49.9 (14 days, eligibility unknown). A one-number 'מפעיל' column would mislead for at least one row."
status: draft
revision: 0
---

# Telegram price board (pinned, edited daily) + poll

## Pinned board message (A and B identical)

```
**פרסומת | לוח מחירים: eSIM לשבוע עם 5GB**
עודכן: 6.12.2026, 10:10
אירופה (31 מדינות): 9.85 ש"ח
ארצות הברית: 16.42 ש"ח
גאורגיה: 13.14 ש"ח
איחוד האמירויות: 29.55 ש"ח
טסים יותר משבוע? באיחוד האמירויות יש 5GB לחודש שלם ב-21.29 ש"ח.
המחיר הזול בנתונים שלנו לחבילה של 7 ימים בדיוק, גלישה בלבד. מתעדכן כל בוקר.
כל הספקים לכל יעד:
https://lucent-kulfi-f037ad.netlify.app/esim-deals?utm_source=telegram&utm_campaign=telegram_price-board_a
בעמוד יש קישורי שותפים. המחיר שלכם לא משתנה בגללם.
```

Notes:
- No hashtags (Telegram). One link. Bold first line via Telegram markdown; it opens with `פרסומת |` because the page carries affiliate links and the board quotes specific providers' prices.
- No provider names in the board: every row today is the same provider (eSIM Genius), and naming it four times reads like an ad for one shop. The page shows the provider next to each price. If the chief wants names, append `(eSIM Genius)` to each row.
- Daily edit routine (whoever runs the channel): re-run the rule above each morning after the 07:30 scrape, edit the numbers and the "עודכן" line in place, never post a new board. If a row's cheapest 7-day plan changes provider, just update the number.

## Poll (sent once, right after pinning)

**Variant A (week 1), options = countries**
```
לאן טסים בחודש הקרוב?
אירופה
ארצות הברית
גאורגיה
איחוד האמירויות
עוד לא החלטנו
```

**Variant B (week 2), options = trip types**
```
לאן טסים בחודש הקרוב?
סקי
עיר גדולה
ים ושמש
טיול משפחתי
עוד לא החלטנו
```
Same question text in both; only the options change. Week 2 also swaps the board link to `utm_campaign=telegram_price-board_b`, so clicks from each week stay separate.

## Posting suggestion

Once a channel exists: pin the board and send poll A on a Sunday at 20:00 (Israel hero window Sun-Thu 20:00-22:00), edit the board each weekday morning by 10:00, poll B the following Sunday 20:00. No more than one new post a day (hooks brief formats section).

## Why this should work

- Hooks brief #9 (NEW, Telegram-native): one message that updates builds a habit of returning, and a poll costs nothing and tells the scout what to brief next week. The brief's own A/B variable (countries vs trip types) is kept.
- Review lessons from 2026-12-03 (`hanukkah-cheapest-list`, FIX): "הכי זול" was false against our own data for 3 rows. This board defines "cheapest" narrowly (exactly 7 days, all providers in the DB), avoids the unverifiable Terminal "35 areas" bundle, and avoids a hidden-row number, so every line is checkable.
- Lessons (high): Netlify host only, utm_source/utm_campaign, no src=esim.
- Not tied to Hanukkah: winter destinations that stay relevant through New Year.
