---
platform: facebook
format: link post + static price card
hook_pattern: "hooks brief #2 (promo-expiry, loss aversion) merged with SEO report social angle 1 (cheapest plan by data tier)"
test_variable: "first_line (A = number-first statement, B = question). Line 2 onward, link, image and slot hour identical"
angle: "Ten agorot a month separate the cheapest 170GB plan from an 800GB plan today, but one price is 'fixed for life' and the other holds 24 months. First Facebook post into /mobile-deals."
utm:
  A: utm_source=facebook&utm_campaign=facebook_data-tier-10-agorot_a
  B: utm_source=facebook&utm_campaign=facebook_data-tier-10-agorot_b
links:
  A: https://lucent-kulfi-f037ad.netlify.app/mobile-deals?utm_source=facebook&utm_campaign=facebook_data-tier-10-agorot_a
  B: https://lucent-kulfi-f037ad.netlify.app/mobile-deals?utm_source=facebook&utm_campaign=facebook_data-tier-10-agorot_b
link_placement: "Link in the body (analyst instruction, accepted by the reviewer on 2026-12-03 for the FB family post); if the chief prefers the skill's first-comment rule, move the link line to the first comment unchanged."
data_checked_at: "2026-12-06 10:08:17 +02:00 (read of GET http://127.0.0.1:5000/api/mobile/compare, feed updated_at 2026-12-06T07:31:10; same rows in data/plans.db `plans`, scraped_at 2026-12-06T07:31:10)"
rule_used: "single line, smartphone plan (not data-only SIM), not kosher, not price_conditional (multi-line), non-null price; carrier rate cards only (resellers are not on /mobile-deals)"
sources:
  - number: '25.9 ש"ח, 170GB'
    endpoint: GET /api/mobile/compare
    carrier: mobile019
    plan_name: 'הגזמנו'
    value: 'price 25.9, data_gb 170, five_g true, extras ["170GB גלישה בדור 5", "5000 דק + 5000 הודעות", "מחיר קבוע לכל החיים"]'
    read_at: 2026-12-06T10:08:17+02:00
    check: "cheapest plan with >=100GB under the rule. Cheaper rows with >=100GB exist only as data-only SIM (hotmobile 150GB Data only 21.9) or multi-line (rami_levy 4 lines 27.9 per line is not cheaper anyway); both excluded and the copy says 'קו בודד לסמארטפון'"
  - number: '26 ש"ח, 800GB, 24 months then 31.90, one-time 29.90'
    endpoint: GET /api/mobile/compare
    carrier: rami_levy
    plan_name: '800GB ULTRA'
    value: 'price 26.0, data_gb 800, 5000 min; info: "מחיר החבילה הינו 26 ₪ לחודש. דמי מעבר חד פעמי לחבילה הינו 29.90 ₪ ... לאחר 24 חודשים ראשונים מחיר התוכנית למנוי יעמוד על סך של 31.90 ₪ לחודש"'
    read_at: 2026-12-06T10:08:17+02:00
    check: "cheapest plan with >=300GB under the rule (next: xphone FOREVER PLUS 29.9 / 500GB, wecom 32 / 300GB)"
  - number: '35 ש"ח, unlimited 5G'
    endpoint: GET /api/mobile/compare
    carrier: wecom
    plan_name: 'גלישה חופשית 5G'
    value: 'price 35.0, unlimited true, extras ["גלישה חופשית בארץ בדור 5", "5,000 דקות / 5,000 SMS", "ללא דמי חיבור", "ללא עלות סים", "חיבור מיידי ב eSim"]'
    read_at: 2026-12-06T10:08:17+02:00
    check: "the cheaper of the two unlimited rows (other: wecom חו\"ל כלול 49.9)"
  - number: '10 אגורות'
    derivation: '26.0 - 25.9 = 0.1 ש"ח a month'
not_used: "xphone rows (Young 50GB 24.9 etc.): CLAUDE.md lists the xphone site as returning 503 since 2026-11-16, so its prices may be stale; it does not change any tier above (its >=100GB rows are 29.9+). Golan 300GB 34.9 says 'המחיר ל-12 חודשים ראשונים' but the feed has no after-promo price, so it is not quoted."
status: draft
revision: 1
revision_log: "r1 (2026-12-06, review round 1): line 1 A now says 'ההפרש במחיר החודשי' (was 'כל ההפרש'); dropped 'ואף מפעיל לא משלם לנו'; image row 2 now carries the 29.90 one-time fee; 'בדקנו הבוקר' -> 'בדקנו' (optional fix 5). Prices re-read 2026-12-06 10:20:33 +02:00 from GET /api/mobile/compare (updated_at 07:31:10): 25.9 / 26.0 (29.90 fee, 31.90 after 24 months) / 35.0, unchanged."
---

# Ten agorot between 170GB and 800GB - Facebook (A/B on line 1)

## Post text, variant A (number-first)

```
פרסומת | עשר אגורות. זה ההפרש במחיר החודשי בין 170GB ל-800GB.
בדקנו את המחירונים של כל 10 המפעילים, קו בודד לסמארטפון:
מעל 100GB, הזולה: 25.9 ש"ח לחודש, 170GB בדור 5 (019, "הגזמנו"). לפי המפעיל: מחיר קבוע לכל החיים.
עם 800GB: 26 ש"ח לחודש (רמי לוי תקשורת, "800GB ULTRA"). המחיר ל-24 חודשים, אחר כך 31.90 ש"ח, ויש דמי מעבר חד פעמיים של 29.90 ש"ח.
גלישה ללא הגבלה בדור 5: 35 ש"ח לחודש (We-Com, "גלישה חופשית 5G").
המסקנה: מחיר החודש הראשון הוא חצי סיפור. שווה לבדוק כמה זמן הוא מחזיק ומה עולה להצטרף.
כל החבילות לפי נפח, מתעדכן פעמיים ביום:
https://lucent-kulfi-f037ad.netlify.app/mobile-deals?utm_source=facebook&utm_campaign=facebook_data-tier-10-agorot_a
המחירים נבדקו ב-6.12.2026. בעמוד אין קישורי שותפים.
```

## Post text, variant B (question): only line 1 changes

```
פרסומת | כמה עולה לקפוץ מ-170GB ל-800GB בחודש?
```
(Line 1 keeps the same `פרסומת |` prefix, so only the framing changes. Lines 2 onward identical to A; the link uses `utm_campaign=facebook_data-tier-10-agorot_b`.)

## Suggested image (1200x1200 static card, MOCA palette, no carrier logos)

Title: `כמה עולה גלישה החודש` / three rows, each a big number + small label:
- `25.9 ש"ח` / `נפח 170GB, מחיר קבוע לפי המפעיל`
- `26 ש"ח` / `נפח 800GB, ל-24 חודשים, אחר כך 31.90, דמי מעבר 29.90`
- `35 ש"ח` / `ללא הגבלה, דור 5`
Footer: `קו בודד, מחירוני המפעילים, 6.12.2026`. Carrier names as plain text only (no logos, no carrier fonts or colors).

## Posting suggestion

FB Tue-Thu midday prior: A on Tue 2026-12-08 12:30, B on Thu 2026-12-10 12:30. If the 2026-12-03 `family-of-four-europe` post is approved for Tuesday, move A to Wed 12-09 12:30 (one FB post a day). Re-read `/api/mobile/compare` the morning of each post; if any of the three prices moved, update the numbers and the "עשר אגורות" line (it only works while 800GB costs 0.1 more than 170GB). FB calendar entry (`fb-content-calendar.json`) to be added by the chief only after Alon approves.

## Notes for the reviewer

- "הזולה" is claimed only for the >=100GB tier under the stated rule (single line, smartphone). Data-only SIMs and multi-line deals are excluded and the post says "קו בודד לסמארטפון".
- The 800GB row is not called "the cheapest 800GB" (it is, under the rule, but the post does not need the claim).
- 019's "מחיר קבוע לכל החיים" is attributed to the carrier ("לפי המפעיל"), not asserted by us. Its connection fee is not in our data, so the post says "שווה לבדוק ... מה עולה להצטרף" instead of comparing fees.
- No Pelephone brand in the post.

## Why this should work

- Performance insights "Try next" 2: the first /mobile-deals post should be a Facebook link post; FB link posts with a concrete subject are the best historical lead (~35% pick rate, low confidence, n~5).
- Hooks brief #2 (promo-expiry, loss aversion) grounded in a live row whose price rises after 24 months, plus SEO report angle 1 ("כמה עולה חבילת סלולר עם 100GB השבוע"), which also feeds the "חבילת סלולר הכי זולה" query.
- A little humor with a number behind it (ten agorot), per the voice.
- Unique utm_campaign per variant so the analyst can join each post to sessions (insights "Do more" 3).
