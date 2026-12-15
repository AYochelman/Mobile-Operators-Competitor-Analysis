---
platform: facebook
format: link post + static image
hook_pattern: "#2 family multiplication, closed with #3 honest verdict"
test_variable: first_line (A = number-first, B = question). Body from line 2, link and image identical
angle: "Family of four, a week in Europe over Hanukkah: 4 x eSIM vs a carrier family roaming package, with an honest 'when the carrier package wins' line"
utm: utm_source=facebook&utm_campaign=facebook_family-of-four-europe-a / facebook_family-of-four-europe-b
links:
  A: https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=%D7%90%D7%99%D7%A8%D7%95%D7%A4%D7%94&utm_source=facebook&utm_campaign=facebook_family-of-four-europe-a
  B: https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=%D7%90%D7%99%D7%A8%D7%95%D7%A4%D7%94&utm_source=facebook&utm_campaign=facebook_family-of-four-europe-b
data_checked_at: 2026-12-03 (global_plans scraped_at 2026-12-03T17:15:40, abroad_plans scraped_at 2026-12-03T17:02:39)
fx: USD 3.27
sources:
  - number: '19.62 ש"ח per person, 4 x = 78.48 ש"ח (10GB, 7 days, Europe, 31 countries)'
    carrier: esimgenius
    plan_name: 'אירופה – 10GB – 7 ימים'
    price: '19.62 ILS (6.00 USD)'
    scraped_at: 2026-12-03T17:15:40
    query: "global_plans WHERE json_extract(extras,'$[0]')='אירופה' AND days=7 AND data_gb>=10 ORDER BY price; listed on GET /api/esim/compare?destination=אירופה. Coverage: ESIMGENIUS_EUROPE in globalCountries.js = 31 countries"
  - number: '9.81 ש"ח per person, 4 x = 39.24 ש"ח (5GB, 7 days, Europe, 31 countries)'
    carrier: esimgenius
    plan_name: 'אירופה – 5GB – 7 ימים'
    price: '9.81 ILS (3.00 USD)'
    scraped_at: 2026-12-03T17:15:40
    query: "global_plans WHERE carrier='esimgenius' AND json_extract(extras,'$[0]')='אירופה' AND days=7 AND data_gb=5 (re-checked in revision 1). Replaces the Terminal 35-area row, whose coverage is not published"
  - number: 'Cellcom targeted rows, disclosed and excluded (4 x 49.9 = 199.60 for 10GB / 14 days each)'
    carrier: cellcom
    plan_names: ['קופצים לחו"ל' 29.9 5GB 14d, 'גלישה בראש שקט' 49.9 10GB 14d]
    scraped_at: 2026-12-03T17:02:39
    note: "Silent Roamers (targeted) page, terms_url NULL, eligibility unknown. eSIM still cheaper on data: 4 x 19.62 = 78.48 vs 199.60"
  - number: '279 ש"ח - cheapest carrier family package (30GB shared + 4 gift 5GB packs, 100 minutes, 14 days)'
    carrier: golan
    plan_name: 'גולן חו"ל 30GB – 100 דק׳ – 14 יום'
    extras: 'FAMILY MINI, 4 חבילות של 5GB במתנה'
    price: 279
    scraped_at: 2026-12-03T17:02:39
  - number: '299 ש"ח - partner family package (50GB shared, 300 minutes, 30 days, 2-10 lines)'
    carrier: partner
    plan_name: 'חופשה משפחתית'
    price: 299
    scraped_at: 2026-12-03T17:02:39
    query: "abroad_plans: family packages = partner חופשה משפחתית 299, golan FAMILY MINI 279, golan FAMILY PLUS 359, wecom wefly50GBFamily 399 (a fifth family package at 299 exists and is deliberately not named)"
  - claim: "'in today's check we found no carrier package cheaper than eSIM for data only (Europe)'"
    basis: "Every abroad_plans row with data vs the cheapest Europe eSIM with >= the same GB and >= the same days. Lowest carrier data prices: cellcom 'קופצים לחו\"ל' 29.9 (5GB/14d, eligibility unknown) vs terminalesim 8.93 (5GB/30d); rami_levy daily 19.9 (150MB/1d) vs a 512MB/1d Europe eSIM at 1.64 (yesim, on the compare page). eSIM cheaper in every case checked."
status: revised
revision: 1
---

# Family of four, a week in Europe - Facebook

## Post text, variant A (number-first)

```
פרסומת | ארבעה eSIM לאירופה: 78.48 ש"ח. חבילה משפחתית של מפעיל: מ-279 ש"ח.
בדקנו לפני החג, על נתונים של היום (3.12.2026):
משפחה של ארבעה, שבוע באירופה.
ב-eSIM: כל אחד מקבל 10GB ל-7 ימים ב-19.62 ש"ח. כפול 4 = 78.48 ש"ח.
גלישה קלה יותר? 5GB לכל אחד ל-7 ימים: 9.81 ש"ח לאדם, 39.24 ש"ח לכולם.
חבילה משפחתית של מפעיל ישראלי: 279 עד 299 ש"ח (ל-14 עד 30 יום, 30-50GB, כולל דקות שיחה).
ההפרש: בערך 200 ש"ח. ארוחת ערב משפחתית אחת בחו"ל.
לא כללנו חבילות ממוקדות שסלקום מציעה רק לחלק מהלקוחות (מ-29.9 ש"ח לקו), כי תנאי הזכאות שלהן לא מפורסמים. גם מולן ה-eSIM זול יותר: 4 חבילות של 10GB שם עולות 199.60 ש"ח.

מתי חבילת המפעיל עדיפה? בבדיקה של היום לאירופה לא מצאנו חבילת מפעיל שזולה יותר בגלישה בלבד.
היא כן עדיפה כשצריכים הרבה שיחות רגילות (בחבילות המשפחתיות יש 100 עד 300 דקות),
כשלאחד הילדים יש טלפון שלא תומך ב-eSIM,
או כשממש לא בא לכם להתקין כלום לפני הטיסה.

כל המחירים לאירופה, מתעדכנים פעמיים ביום:
https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=%D7%90%D7%99%D7%A8%D7%95%D7%A4%D7%94&utm_source=facebook&utm_campaign=facebook_family-of-four-europe-a
בדף יש קישורי שותפים. המחיר שלכם לא משתנה בגללם.
```

## Post text, variant B (question): only line 1 changes

```
פרסומת | כמה עולה גלישה לארבעה אנשים לשבוע באירופה?
```
(Line 1 keeps the same `פרסומת |` prefix as A, so the test variable is unchanged. Lines 2 onward identical to A; link uses `utm_campaign=facebook_family-of-four-europe-b`.)

## Suggested image
A 1200x630 card in MOCA colors, two columns:
- Right: `ארבעה eSIM` / big `78.48 ש"ח` / small `גלישה של 10GB לכל אחד, 7 ימים`
- Left: `חבילה משפחתית של מפעיל` / big `279 ש"ח` / small `נפח משותף 30GB + 4 חבילות 5GB, כולל 100 דקות, ל-14 יום`
- Bottom strip (Hebrew first): `נבדק ב-3.12.2026 | MOCA eSIM`
No carrier logos (rule: no carrier/competitor logos). Image file to be made by the designer; suggested name `2026-12-03-family-of-four-europe.png` under the FB image dir.

## Posting suggestion
FB prior: Tue-Thu midday. A on Sun 2026-12-06 is outside the prior, so suggest A Tue 2026-12-08 12:30 and B Wed 2026-12-09 12:30 (families still booking for the second half of Hanukkah, which ends 2026-12-12). Add both to `docs/marketing/b2c-launch/fb-content-calendar.json` as `pending` only after Alon approves; the creator does not edit that file.

## Notes for the reviewer
- The 279 package is 14 days and the 299 is 30 days, the eSIMs are 7 days. No 7-day family package exists in abroad_plans today, and the copy now says "ל-14 עד 30 יום" on the carrier side (text and image).
- Revision 1: the Terminal 35-area line was swapped for the verifiable eSIM Genius 5GB / 7 days row (31 countries); the Cellcom targeted rows are disclosed; פרסומת opens line 1 in both variants. Re-run 19.62 / 9.81 / 279 / 299 / 49.9 the morning of each post.
- The eSIM side assumes each phone supports eSIM. The honest paragraph says so.
- "ארוחת ערב משפחתית" is a soft comparison, not a priced claim.

## Why this should work
- Insights "Do more" 1: Facebook link posts with a specific destination had the best pick rate seen so far (~35%, low confidence). Link sits in the post body, per analyst instruction 2.
- Hooks brief pattern #2 (family multiplication, parents on the Hanukkah break) and angle 3, closed with pattern #3 (honest verdict) and angle 5. The honest line is only what our data supports: on price we found no case where roaming wins on data, so the post says where it does win (calls, older phones, convenience) instead of inventing a price case.
- A/B: first line number vs question, everything else identical.
