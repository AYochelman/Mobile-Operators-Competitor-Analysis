---
platform: instagram (carousel; slide 2 also works as a 12s TikTok later)
format: carousel, 6 slides (1080x1350)
hook_pattern: "hooks brief #5 (NEW): pre-flight hard stop, *#06# EID check; utility that prevents refund regret"
test_variable: "slide1_hook (A = instruction 'חייגו *#06#', B = question 'הטלפון בכלל תומך ב-eSIM?'). Slides 2-6, caption and slot hour identical"
angle: "Three checks before buying a travel eSIM (supported? unlocked? when does validity start?), then one live price for a New Year USA week. Not tied to Hanukkah."
utm:
  A: utm_source=instagram&utm_campaign=instagram_esim-precheck_a
  B: utm_source=instagram&utm_campaign=instagram_esim-precheck_b
links:
  A: https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=%D7%90%D7%A8%D7%A6%D7%95%D7%AA%20%D7%94%D7%91%D7%A8%D7%99%D7%AA&utm_source=instagram&utm_campaign=instagram_esim-precheck_a
  B: https://lucent-kulfi-f037ad.netlify.app/esim-deals?dest=%D7%90%D7%A8%D7%A6%D7%95%D7%AA%20%D7%94%D7%91%D7%A8%D7%99%D7%AA&utm_source=instagram&utm_campaign=instagram_esim-precheck_b
link_placement: "Bio link set to that variant's URL on its posting day + same-day story link sticker. dest=ארצות הברית (URL-encoded) preselects the USA on /esim-deals (EsimComparePage reads _initParam('dest'))."
data_checked_at: "2026-12-06 10:09:37 +02:00 (GET http://127.0.0.1:5000/api/esim/compare?destination=ארצות הברית, feed updated_at 2026-12-06T07:41:43, fx usd 3.284); cross-checked in data/plans.db global_plans, scraped_at 2026-12-06T07:41:43"
sources:
  - number: '16.42 ש"ח, USA, 5GB, 7 days'
    endpoint: GET /api/esim/compare?destination=ארצות הברית
    provider: esimgenius
    plan_name: 'ארצות הברית – 5GB – 7 ימים'
    value: '16.42 ILS (5.00 USD)'
    read_at: 2026-12-06T10:09:37+02:00
    check: "cheapest plan with exactly 7 days and >=5GB for ארצות הברית in global_plans (next: bytesim 21.34). NOT the cheapest 'week or more': terminalesim 5GB/30d 10.87 is in the DB but not on the page (ladder cap), so the copy says 'לשבוע' and never 'הכי זול'."
  - number: '29.55 ש"ח, USA, 10GB, 7 days'
    endpoint: GET /api/esim/compare?destination=ארצות הברית
    provider: esimgenius
    plan_name: 'ארצות הברית – 10GB – 7 ימים'
    value: '29.55 ILS (9.00 USD)'
    read_at: 2026-12-06T10:09:37+02:00
factual_basis_for_checks: "EID via *#06# and the carrier-lock limitation: TheMarker guide cited in the hooks brief (https://www.supermarker.themarker.com/bills/guides/esim-or-roaming-package). Wording is hedged ('ברוב הטלפונים', 'בדקו בהגדרות') because the dialer output differs by model. Validity start: varies by provider, so the slide tells people to check, it does not state a rule."
status: draft
revision: 1
revision_log: "r1 (2026-12-06): schedule note only, records that the bill-check Reels B moved to Mon 12-14 21:00 so Thu 12-10 20:30 (A) is the only IG post that evening. Copy and prices unchanged (USA 16.42 / 29.55 not touched)."
---

# Three checks before buying an eSIM - Instagram carousel (A/B on slide 1)

## Slides

**Slide 1, variant A (instruction)**
```
לפני שקונים eSIM לטיול:
חייגו *#06#
```

**Slide 1, variant B (question)**
```
לפני שקונים eSIM לטיול:
הטלפון בכלל תומך?
```

**Slide 2**
```
בדיקה 1: תמיכה
מחייגים *#06#
מופיע מספר EID? יש eSIM.
לא מופיע? בודקים בהגדרות לפני שמוותרים.
```

**Slide 3**
```
בדיקה 2: הטלפון פתוח
טלפון שנקנה אצל ספק בחו"ל עלול להיות נעול.
בטלפון נעול, eSIM של ספק אחר לא יעבוד.
```

**Slide 4**
```
בדיקה 3: מתי מתחיל התוקף
בהתקנה או בחיבור הראשון ביעד?
זה משנה כמה ימים נשארים לכם בטיול.
```

**Slide 5**
```
ואז משווים.
שבוע בארה"ב עם 5GB: 16.42 ש"ח
שבוע עם 10GB: 29.55 ש"ח
נבדק ב-6.12.2026, גלישה בלבד
```

**Slide 6 (CTA)**
```
כל הספקים לארה"ב, מתעדכן פעמיים ביום
הקישור בביו
שומרים את הפוסט לטיסה הבאה
```

## Caption (same for A and B)

```
פרסומת | שלוש בדיקות של דקה לפני שקונים eSIM, כדי לא לגלות בשדה שהוא לא עובד.
אחת: מחייגים *#06# ומחפשים EID.
שתיים: מוודאים שהטלפון לא נעול לספק.
שלוש: בודקים בתנאי הספק מתי מתחיל התוקף.
ובסוף משווים: חבילת 7 ימים בארה"ב עם 5GB עולה היום 16.42 ש"ח (נבדק ב-6.12.2026).
הקישור בביו. בדף יש קישורי שותפים, המחיר שלכם לא משתנה בגללם.
טיסה #eSIM #טיפים_לטיסה #ארצות_הברית
```

## Design notes

- Big check number per slide (1 / 2 / 3), dial-pad graphic on slide 2 (drawn, not a screenshot of any carrier or phone maker's UI). No provider or carrier logos.
- Slide 5: the two prices as large numerals; the provider is not named on the slide (the page shows it). If the chief wants it named, add `(eSIM Genius)` under the numbers.
- 1080x1350, text centered, max ~12 words per slide line block.

## Posting suggestion

IG Tue-Thu evening prior: A on Thu 2026-12-10 20:30, B on Sun 2026-12-13 20:30 (Israel hero window). Tue/Wed 20:30 are kept free for the waiting `ski-week-data` carousel. IG clash check (review 2026-12-06): the `bill-check-demo` Reels B was moved from Thu 12-10 21:00 to Mon 2026-12-14 21:00, so Thu 12-10 carries only this carousel (one IG feed post per evening). Sun 12-13 20:30 (B) has no other IG post. Re-read the USA prices the morning of each post; if 16.42 or 29.55 moved, update slide 5 and the caption.

## Why this should work

- Hooks brief #5 (NEW, utility, "differentiates from affiliate spam") with a carousel adaptation of its A/B variable: instruction vs question on the first slide (the dial-pad-vs-voiceover variable only exists in video).
- Performance insights "Do less" 1: no Hanukkah wording; the USA anchor fits New Year trips and stays valid after 12-12.
- Saveable checklist format, CTA asks for a save; one live, verifiable price, defined narrowly (exactly 7 days) after the 2026-12-03 review found "הכי זול" claims that our own DB contradicted.
- Lessons (high): Netlify host only, utm_source/utm_campaign, every Hebrew line opens with a Hebrew word (the `*#06#` line opens with "חייגו" / "מחייגים").
